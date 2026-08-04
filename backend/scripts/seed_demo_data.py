"""Popula o banco com dados de demonstração para percorrer o sistema completo.

Uso (na pasta backend, com o venv ativo):

    python -m scripts.seed_demo_data
    python -m scripts.seed_demo_data --force   # apaga dados pedagógicos e reseeds

O script é idempotente: se já existirem alunos com matrícula DEMO-*, não faz nada
(a menos que --force seja passado).

Credenciais de demo (senha de todos: mudar123):

| Perfil          | SIAPE / identificador | E-mail                         |
|-----------------|-----------------------|--------------------------------|
| Super-Admin     | 9999999               | suporte.ti@ifms.edu.br         |
| Coordenador     | 1234567               | coordenacao.napne@ifms.edu.br  |
| Acompanhante 1  | 2345678               | maria.souza@ifms.edu.br        |
| Acompanhante 2  | 3456789               | joao.pereira@ifms.edu.br       |
| Acompanhante 3  | 4567890               | lucia.almeida@ifms.edu.br      |
"""

from __future__ import annotations

import argparse
import sys
import uuid
from datetime import date, datetime, time, timedelta
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import text
from sqlalchemy.orm import Session

from core.config import LGPD_DOC_ENCRYPTION, LGPD_POLITICA_VERSAO
from core.lgpd import FINALIDADES_PADRAO, encrypt_bytes, utcnow
from core.security import hash_password
from core.storage import DOCUMENTOS_DIR, ensure_upload_dirs
from database import engine
from models import (
    Aluno,
    Atendimento,
    Cargo,
    Documentacao,
    LgpdAuditoria,
    Ocorrencia,
    ProfessorTurma,
    Responsavel,
    Reuniao,
    Semestre,
    Solicitacao,
    StatusAluno,
    StatusProfessorTurma,
    StatusReuniao,
    StatusSolicitacao,
    StatusUsuario,
    Turma,
    Usuario,
)
from scripts.create_initial_admin import (
    DEMO_COORD_EMAIL,
    DEMO_COORD_NOME,
    DEMO_COORD_SENHA,
    DEMO_COORD_SIAPE,
)
from scripts.create_super_admin import (
    SUPER_EMAIL,
    SUPER_NOME,
    SUPER_SENHA,
    SUPER_SIAPE,
)

DEMO_PASSWORD = "mudar123"
DEMO_MATRICULA_PREFIX = "DEMO-"

# CPFs válidos (algoritmo oficial), exclusivos deste seed
_CPFS_ALUNOS = (
    "52998224725",
    "39053344705",
    "15350946056",
    "11144477735",
    "86496425000",
)

_MINIMAL_PDF = (
    b"%PDF-1.4\n"
    b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
    b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
    b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]"
    b"/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
    b"4 0 obj<</Length 68>>stream\n"
    b"BT /F1 18 Tf 72 720 Td (Documento demo NAPNE Digital) Tj ET\n"
    b"endstream\nendobj\n"
    b"5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\n"
    b"xref\n0 6\n0000000000 65535 f \n"
    b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n0\n%%EOF\n"
)


def _marcar_lgpd(usuario: Usuario) -> None:
    usuario.primeiro_acesso = False
    usuario.lgpd_aceitou_em = utcnow()
    usuario.lgpd_politica_versao = LGPD_POLITICA_VERSAO
    usuario.status = StatusUsuario.ATIVO


def _ensure_user(
    db: Session,
    *,
    siape: str,
    nome: str,
    email: str,
    cargo: Cargo,
    senha: str = DEMO_PASSWORD,
) -> Usuario:
    usuario = (
        db.query(Usuario)
        .filter((Usuario.siape == siape) | (Usuario.email == email))
        .first()
    )
    if usuario:
        usuario.siape = siape
        usuario.nome = nome
        usuario.email = email
        usuario.cargo = cargo
        usuario.senha = hash_password(senha)
        _marcar_lgpd(usuario)
        return usuario

    usuario = Usuario(
        siape=siape,
        nome=nome,
        email=email,
        senha=hash_password(senha),
        cargo=cargo,
        status=StatusUsuario.ATIVO,
        primeiro_acesso=False,
    )
    _marcar_lgpd(usuario)
    db.add(usuario)
    db.flush()
    return usuario


def _ensure_admins(db: Session) -> tuple[Usuario, Usuario]:
    coordenador = _ensure_user(
        db,
        siape=DEMO_COORD_SIAPE,
        nome=DEMO_COORD_NOME,
        email=DEMO_COORD_EMAIL,
        cargo=Cargo.COORDENADOR,
        senha=DEMO_COORD_SENHA,
    )
    super_admin = _ensure_user(
        db,
        siape=SUPER_SIAPE,
        nome=SUPER_NOME,
        email=SUPER_EMAIL,
        cargo=Cargo.SUPER_ADMINISTRADOR,
        senha=SUPER_SENHA,
    )
    return coordenador, super_admin


def _demo_alunos_existem(db: Session) -> bool:
    return (
        db.query(Aluno)
        .filter(Aluno.matricula.like(f"{DEMO_MATRICULA_PREFIX}%"))
        .count()
        > 0
    )


def _limpar_dados_pedagogicos(db: Session) -> None:
    """Remove dados de domínio (mantém usuários)."""
    db.execute(text("PRAGMA foreign_keys = OFF"))
    for table in (
        "lgpd_auditoria",
        "solicitacoes",
        "reunioes",
        "ocorrencias",
        "atendimentos",
        "documentacoes",
        "professor_turmas",
        "turmas",
        "alunos",
        "responsaveis",
    ):
        try:
            db.execute(text(f"DELETE FROM {table}"))
        except Exception:
            pass
    db.execute(text("PRAGMA foreign_keys = ON"))
    db.commit()

    # Remove PDFs demo anteriores
    ensure_upload_dirs()
    for path in DOCUMENTOS_DIR.glob("demo_*.pdf"):
        try:
            path.unlink()
        except OSError:
            pass


def _salvar_pdf_demo(nome_logico: str) -> tuple[str, bool]:
    ensure_upload_dirs()
    nome_arquivo = f"demo_{uuid.uuid4().hex[:12]}_{nome_logico}"
    caminho_absoluto = DOCUMENTOS_DIR / nome_arquivo
    caminho_relativo = f"uploads/documentos/{nome_arquivo}"
    criptografado = False
    if LGPD_DOC_ENCRYPTION:
        caminho_absoluto.write_bytes(encrypt_bytes(_MINIMAL_PDF))
        criptografado = True
    else:
        caminho_absoluto.write_bytes(_MINIMAL_PDF)
    return caminho_relativo, criptografado


def _ciclo_atual() -> tuple[int, Semestre]:
    hoje = date.today()
    semestre = Semestre.PRIMEIRO if hoje.month <= 6 else Semestre.SEGUNDO
    return hoje.year, semestre


def seed_demo_data(*, force: bool = False) -> bool:
    db = Session(bind=engine)
    try:
        coordenador, _super_admin = _ensure_admins(db)
        db.commit()

        if _demo_alunos_existem(db) and not force:
            print(
                "Seed de demo já aplicado (alunos DEMO-* encontrados). "
                "Use --force para recriar."
            )
            return False

        if force:
            print("Removendo dados pedagógicos existentes...")
            _limpar_dados_pedagogicos(db)
            coordenador, _super_admin = _ensure_admins(db)
            db.commit()

        ano_letivo, semestre = _ciclo_atual()
        agora = utcnow()
        finalidade = FINALIDADES_PADRAO[0]

        # --- Acompanhantes ---
        acomp1 = _ensure_user(
            db,
            siape="2345678",
            nome="Maria Fernanda Souza",
            email="maria.souza@ifms.edu.br",
            cargo=Cargo.ACOMPANHANTE,
        )
        acomp2 = _ensure_user(
            db,
            siape="3456789",
            nome="João Carlos Pereira",
            email="joao.pereira@ifms.edu.br",
            cargo=Cargo.ACOMPANHANTE,
        )
        acomp3 = _ensure_user(
            db,
            siape="4567890",
            nome="Lúcia Helena Almeida",
            email="lucia.almeida@ifms.edu.br",
            cargo=Cargo.ACOMPANHANTE,
        )
        db.flush()

        # --- Responsáveis ---
        resp_specs = [
            ("Carlos Eduardo Mendes", "(67) 99912-3401", "carlos.mendes@email.com"),
            ("Patrícia Oliveira Santos", "(67) 99823-4512", "patricia.santos@email.com"),
            ("Roberto Lima Ferreira", "(67) 99734-5623", "roberto.ferreira@email.com"),
            ("Ana Beatriz Costa", "(67) 99645-6734", "ana.costa@email.com"),
            ("Marcos Vinícius Rocha", "(67) 99556-7845", "marcos.rocha@email.com"),
        ]
        responsaveis = [
            Responsavel(nome=n, telefone=t, email=e) for n, t, e in resp_specs
        ]
        db.add_all(responsaveis)
        db.flush()

        # --- Alunos (modalidades variadas) ---
        alunos_specs = [
            {
                "matricula": f"{DEMO_MATRICULA_PREFIX}2026001",
                "nome": "Gabriel Henrique Nunes",
                "data_nascimento": date(2008, 3, 14),
                "cpf": _CPFS_ALUNOS[0],
                "telefone": "(67) 99101-1001",
                "nivel_ensino": "Ensino Médio Integrado",
                "curso": "Técnico em Informática",
                "ano": "2º ano",
                "necessidade_especial": "Transtorno do Espectro Autista (TEA)",
                "cid": "F84.0",
                "observacao": "Beneficia-se de rotinas previsíveis e apoio visual nas atividades.",
                "responsavel": responsaveis[0],
                "acompanhante": acomp1,
            },
            {
                "matricula": f"{DEMO_MATRICULA_PREFIX}2026002",
                "nome": "Julia Rafaela Dias",
                "data_nascimento": date(2007, 11, 2),
                "cpf": _CPFS_ALUNOS[1],
                "telefone": "(67) 99102-2002",
                "nivel_ensino": "Ensino Médio Integrado",
                "curso": "Técnico em Administração",
                "ano": "3º ano",
                "necessidade_especial": "Deficiência visual (baixa visão)",
                "cid": "H54.2",
                "observacao": "Material ampliado e preferência por contraste alto.",
                "responsavel": responsaveis[1],
                "acompanhante": acomp1,
            },
            {
                "matricula": f"{DEMO_MATRICULA_PREFIX}2026003",
                "nome": "Pedro Augusto Barbosa",
                "data_nascimento": date(2003, 6, 21),
                "cpf": _CPFS_ALUNOS[2],
                "telefone": "(67) 99103-3003",
                "nivel_ensino": "Superior - Tecnologia",
                "curso": "Análise e Desenvolvimento de Sistemas",
                "ano": "4º período",
                "necessidade_especial": "TDAH",
                "cid": "F90.0",
                "observacao": "Tempo adicional em avaliações e orientações escritas das tarefas.",
                "responsavel": responsaveis[2],
                "acompanhante": acomp2,
            },
            {
                "matricula": f"{DEMO_MATRICULA_PREFIX}2026004",
                "nome": "Larissa Camila Freitas",
                "data_nascimento": date(2002, 9, 8),
                "cpf": _CPFS_ALUNOS[3],
                "telefone": "(67) 99104-4004",
                "nivel_ensino": "Superior - Licenciatura",
                "curso": "Licenciatura em Matemática",
                "ano": "6º período",
                "necessidade_especial": "Deficiência auditiva",
                "cid": "H90.3",
                "observacao": "Interpretação em Libras em aulas expositivas longas.",
                "responsavel": responsaveis[3],
                "acompanhante": acomp2,
            },
            {
                "matricula": f"{DEMO_MATRICULA_PREFIX}2026005",
                "nome": "Thiago Mendes Azevedo",
                "data_nascimento": date(1995, 1, 30),
                "cpf": _CPFS_ALUNOS[4],
                "telefone": "(67) 99105-5005",
                "nivel_ensino": "PROEJA",
                "curso": "PROEJA Informática",
                "ano": "1º ano",
                "necessidade_especial": "Deficiência física (mobilidade reduzida)",
                "cid": "G82.2",
                "observacao": "Acesso a salas no térreo e tempo de deslocamento entre aulas.",
                "responsavel": responsaveis[4],
                "acompanhante": acomp3,
            },
        ]

        alunos: list[Aluno] = []
        for spec in alunos_specs:
            aluno = Aluno(
                matricula=spec["matricula"],
                nome=spec["nome"],
                data_nascimento=spec["data_nascimento"],
                cpf=spec["cpf"],
                telefone=spec["telefone"],
                nivel_ensino=spec["nivel_ensino"],
                curso=spec["curso"],
                ano=spec["ano"],
                necessidade_especial=spec["necessidade_especial"],
                cid=spec["cid"],
                observacao=spec["observacao"],
                status=StatusAluno.ATIVO,
                responsavel_id=spec["responsavel"].id,
                acompanhante_id=spec["acompanhante"].id,
                consentimento_lgpd=True,
                consentimento_em=agora,
                consentimento_por_id=coordenador.id,
                finalidade_tratamento=finalidade,
                dados_anonimizados=False,
            )
            alunos.append(aluno)
        db.add_all(alunos)
        db.flush()

        # --- Turmas (1 por aluno no ciclo atual) ---
        turmas: list[Turma] = []
        for aluno in alunos:
            turma = Turma(
                ano_letivo=ano_letivo,
                semestre=semestre,
                aluno_id=aluno.id,
            )
            turmas.append(turma)
        db.add_all(turmas)
        db.flush()

        # --- ProfessorTurma (acompanhante vinculado à turma) ---
        materias = (
            "Acompanhamento pedagógico",
            "Adaptação curricular",
            "Orientação de estudos",
            "Mediação inclusiva",
            "Apoio psicopedagógico",
        )
        for i, turma in enumerate(turmas):
            aluno = alunos[i]
            acomp = next(a for a in (acomp1, acomp2, acomp3) if a.id == aluno.acompanhante_id)
            db.add(
                ProfessorTurma(
                    materia=materias[i % len(materias)],
                    status=StatusProfessorTurma.ATIVO,
                    turma_id=turma.id,
                    usuario_id=acomp.id,
                )
            )

        # --- Atendimentos ---
        atendimentos = [
            Atendimento(
                tipo="Atendimento individual",
                descricao=(
                    "ATA — Acolhida inicial e levantamento de barreiras de aprendizagem. "
                    "Definidos combinados de rotina e canal preferencial de comunicação com a família."
                ),
                data_solicitacao=date.today() - timedelta(days=45),
                aluno_id=alunos[0].id,
                usuario_id=acomp1.id,
            ),
            Atendimento(
                tipo="Atendimento individual",
                descricao=(
                    "ATA — Revisão das adaptações em avaliações. "
                    "Aluno demonstrou progresso na organização das tarefas semanais."
                ),
                data_solicitacao=date.today() - timedelta(days=12),
                aluno_id=alunos[0].id,
                usuario_id=acomp1.id,
            ),
            Atendimento(
                tipo="Orientação a docentes",
                descricao=(
                    "Orientações sobre contraste, tipografia ampliada e tempo adicional "
                    "nas provas práticas de Administração."
                ),
                data_solicitacao=date.today() - timedelta(days=30),
                aluno_id=alunos[1].id,
                usuario_id=acomp1.id,
            ),
            Atendimento(
                tipo="Atendimento individual",
                descricao=(
                    "ATA — Estratégias de foco e fragmentação de entregas em projetos de ADS. "
                    "Combinado checklist semanal com o estudante."
                ),
                data_solicitacao=date.today() - timedelta(days=20),
                aluno_id=alunos[2].id,
                usuario_id=acomp2.id,
            ),
            Atendimento(
                tipo="Reunião de acompanhamento",
                descricao=(
                    "Alinhamento com coordenação do curso sobre presença de intérprete "
                    "em seminários e defesa de TCC."
                ),
                data_solicitacao=date.today() - timedelta(days=8),
                aluno_id=alunos[3].id,
                usuario_id=acomp2.id,
            ),
            Atendimento(
                tipo="Atendimento individual",
                descricao=(
                    "Mapeamento de percursos acessíveis no câmpus e ajuste de horários "
                    "para reduzir deslocamentos consecutivos."
                ),
                data_solicitacao=date.today() - timedelta(days=5),
                aluno_id=alunos[4].id,
                usuario_id=acomp3.id,
            ),
            Atendimento(
                tipo="Atendimento individual",
                descricao=(
                    "Registro do coordenador: acompanhamento geral dos casos prioritários "
                    "do semestre e encaminhamentos pendentes."
                ),
                data_solicitacao=date.today() - timedelta(days=2),
                aluno_id=alunos[0].id,
                usuario_id=coordenador.id,
            ),
        ]
        db.add_all(atendimentos)

        # --- Reuniões ---
        reunioes = [
            Reuniao(
                tipo="Reunião com responsável",
                descricao="Devolutiva do PEI e combinados de apoio em casa e na escola.",
                data=date.today() - timedelta(days=18),
                horario_inicio=time(14, 0),
                horario_fim=time(15, 0),
                status=StatusReuniao.REALIZADA,
                turma_id=turmas[0].id,
                usuario_id=acomp1.id,
            ),
            Reuniao(
                tipo="Reunião de equipe",
                descricao="Alinhamento entre NAPNE e docentes do curso de Informática.",
                data=date.today() + timedelta(days=3),
                horario_inicio=time(10, 0),
                horario_fim=time(11, 0),
                status=StatusReuniao.AGENDADA,
                turma_id=turmas[0].id,
                usuario_id=coordenador.id,
            ),
            Reuniao(
                tipo="Reunião com coordenação de curso",
                descricao="Adequações de acessibilidade digital nas disciplinas online.",
                data=date.today() + timedelta(days=7),
                horario_inicio=time(9, 30),
                horario_fim=time(10, 30),
                status=StatusReuniao.AGENDADA,
                turma_id=turmas[1].id,
                usuario_id=acomp1.id,
            ),
            Reuniao(
                tipo="Reunião de acompanhamento",
                descricao="Revisão de estratégias de estudo e uso do tempo adicional.",
                data=date.today() - timedelta(days=4),
                horario_inicio=time(16, 0),
                horario_fim=time(16, 45),
                status=StatusReuniao.REALIZADA,
                turma_id=turmas[2].id,
                usuario_id=acomp2.id,
            ),
            Reuniao(
                tipo="Reunião com responsável",
                descricao="Pendência de confirmação de horário pelo responsável.",
                data=date.today() + timedelta(days=10),
                horario_inicio=time(15, 0),
                horario_fim=time(15, 40),
                status=StatusReuniao.PENDENTE,
                turma_id=turmas[4].id,
                usuario_id=acomp3.id,
            ),
        ]
        db.add_all(reunioes)

        # --- Ocorrências ---
        ocorrencias = [
            Ocorrencia(
                titulo="Solicitação de material ampliado",
                descricao=(
                    "Docente solicitou apoio do NAPNE para adaptação de apostila "
                    "da disciplina de Contabilidade."
                ),
                data_registro=date.today() - timedelta(days=15),
                turma_id=turmas[1].id,
                usuario_id=acomp1.id,
            ),
            Ocorrencia(
                titulo="Ausência justificada em avaliação",
                descricao=(
                    "Estudante ausente em prova por acompanhamento médico; "
                    "remarcação alinhada com a coordenação do curso."
                ),
                data_registro=date.today() - timedelta(days=9),
                turma_id=turmas[2].id,
                usuario_id=acomp2.id,
            ),
            Ocorrencia(
                titulo="Barreira de acessibilidade física",
                descricao=(
                    "Elevador do bloco B indisponível; aluno realocado temporariamente "
                    "para sala no térreo."
                ),
                data_registro=date.today() - timedelta(days=3),
                turma_id=turmas[4].id,
                usuario_id=acomp3.id,
            ),
        ]
        db.add_all(ocorrencias)

        # --- Solicitações ---
        solicitacoes = [
            Solicitacao(
                descricao="Solicitação de tempo adicional em avaliações escritas (50%).",
                data_solicitacao=date.today() - timedelta(days=25),
                status=StatusSolicitacao.DEFERIDO,
                turma_id=turmas[0].id,
                usuario_solicitante_id=acomp1.id,
            ),
            Solicitacao(
                descricao="Solicitação de intérprete de Libras para seminário de estágio.",
                data_solicitacao=date.today() - timedelta(days=6),
                status=StatusSolicitacao.EM_ANALISE,
                turma_id=turmas[3].id,
                usuario_solicitante_id=acomp2.id,
            ),
            Solicitacao(
                descricao="Solicitação de mobiliário adaptado na sala de informática.",
                data_solicitacao=date.today() - timedelta(days=40),
                status=StatusSolicitacao.INDEFERIDO,
                turma_id=turmas[4].id,
                usuario_solicitante_id=acomp3.id,
            ),
        ]
        db.add_all(solicitacoes)

        # --- Documentação (PDFs placeholder) ---
        docs = [
            ("laudo_tea_gabriel.pdf", "Laudo médico", alunos[0], acomp1),
            ("pei_gabriel_2026.pdf", "PEI", alunos[0], coordenador),
            ("relatorio_oftalmo_julia.pdf", "Laudo médico", alunos[1], acomp1),
            ("anamnese_pedro.pdf", "Anamnese", alunos[2], acomp2),
            ("relatorio_libras_larissa.pdf", "Relatório de acompanhamento", alunos[3], acomp2),
        ]
        semestre_int = int(semestre.value)
        for nome, tipo, aluno, usuario in docs:
            caminho, criptografado = _salvar_pdf_demo(nome)
            db.add(
                Documentacao(
                    nome=nome,
                    tipo_documento=tipo,
                    caminho_arquivo=caminho,
                    ano_letivo=ano_letivo,
                    semestre=semestre_int,
                    data_criacao=date.today() - timedelta(days=10),
                    criptografado=criptografado,
                    aluno_id=aluno.id,
                    usuario_id=usuario.id,
                )
            )

        # --- Auditoria LGPD de exemplo ---
        db.add(
            LgpdAuditoria(
                usuario_id=coordenador.id,
                acao="seed_demo",
                recurso="sistema",
                aluno_id=None,
                detalhes="Carga inicial de dados de demonstração",
                criado_em=agora,
            )
        )
        for aluno in alunos[:2]:
            db.add(
                LgpdAuditoria(
                    usuario_id=coordenador.id,
                    acao="consentimento_aluno",
                    recurso="aluno",
                    aluno_id=aluno.id,
                    detalhes=f"Consentimento registrado no seed; finalidade={finalidade}",
                    criado_em=agora,
                )
            )

        db.commit()

        print("Seed de demonstração aplicado com sucesso.")
        print()
        print("Logins (senha: mudar123):")
        print(f"  Super-Admin    SIAPE {SUPER_SIAPE}  | {SUPER_EMAIL}")
        print(f"  Coordenador    SIAPE {DEMO_COORD_SIAPE}  | {DEMO_COORD_EMAIL}")
        print("  Acompanhante 1 SIAPE 2345678  | maria.souza@ifms.edu.br")
        print("  Acompanhante 2 SIAPE 3456789  | joao.pereira@ifms.edu.br")
        print("  Acompanhante 3 SIAPE 4567890  | lucia.almeida@ifms.edu.br")
        print()
        print(
            f"Dados: {len(alunos)} alunos, {len(turmas)} turmas, "
            f"{len(atendimentos)} atendimentos, {len(reunioes)} reuniões, "
            f"{len(ocorrencias)} ocorrências, {len(solicitacoes)} solicitações, "
            f"{len(docs)} documentos."
        )
        return True
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed de dados de demonstração do NAPNE Digital")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Recria os dados pedagógicos mesmo se o seed já existir",
    )
    args = parser.parse_args()
    seed_demo_data(force=args.force)


if __name__ == "__main__":
    main()
