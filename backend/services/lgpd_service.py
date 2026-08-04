"""Serviços LGPD: consentimento, auditoria, portabilidade e anonimização."""

from __future__ import annotations

from sqlalchemy.orm import Session

from core.lgpd import (
    FINALIDADES_PADRAO,
    POLITICA_TEXTO,
    POLITICA_TITULO,
    mask_cid,
    mask_cpf,
    mask_email,
    mask_telefone,
    precisa_aceitar_politica,
    politica_versao_atual,
    utcnow,
)
from models import (
    Aluno,
    Atendimento,
    Cargo,
    Documentacao,
    LgpdAuditoria,
    Ocorrencia,
    Responsavel,
    Reuniao,
    Solicitacao,
    StatusAluno,
    Turma,
    Usuario,
)
from utils import error_message, success_message


def registrar_auditoria(
    db: Session,
    *,
    usuario_id: int | None,
    acao: str,
    recurso: str,
    aluno_id: int | None = None,
    detalhes: str | None = None,
) -> None:
    db.add(
        LgpdAuditoria(
            usuario_id=usuario_id,
            acao=acao,
            recurso=recurso,
            aluno_id=aluno_id,
            detalhes=(detalhes or "")[:500] or None,
            criado_em=utcnow().replace(tzinfo=None),
        )
    )
    db.commit()


def get_politica_service():
    return success_message(
        data={
            "versao": politica_versao_atual(),
            "titulo": POLITICA_TITULO,
            "texto": POLITICA_TEXTO,
            "finalidades": FINALIDADES_PADRAO,
        },
        message="Política LGPD",
    )


def aceitar_politica_service(usuario: Usuario, db: Session):
    usuario.lgpd_aceitou_em = utcnow().replace(tzinfo=None)
    usuario.lgpd_politica_versao = politica_versao_atual()
    db.commit()
    db.refresh(usuario)
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        acao="consentimento_servidor",
        recurso="politica",
        detalhes=f"versão {politica_versao_atual()}",
    )
    return success_message(
        data={
            "lgpd_aceitou": True,
            "lgpd_precisa_aceitar": False,
            "lgpd_politica_versao": usuario.lgpd_politica_versao,
            "lgpd_aceitou_em": usuario.lgpd_aceitou_em.isoformat() if usuario.lgpd_aceitou_em else None,
        },
        message="Consentimento LGPD registrado com sucesso",
    )


def lgpd_flags_usuario(usuario: Usuario) -> dict:
    aceitou_em = getattr(usuario, "lgpd_aceitou_em", None)
    versao = getattr(usuario, "lgpd_politica_versao", None)
    precisa = precisa_aceitar_politica(versao, aceitou_em)
    return {
        "lgpd_aceitou": not precisa and aceitou_em is not None,
        "lgpd_precisa_aceitar": precisa,
        "lgpd_politica_versao": versao,
        "lgpd_aceitou_em": aceitou_em.isoformat() if aceitou_em else None,
        "lgpd_politica_atual": politica_versao_atual(),
    }


def mask_aluno_dict(data: dict) -> dict:
    masked = dict(data)
    masked["cpf"] = mask_cpf(data.get("cpf"))
    masked["telefone"] = mask_telefone(data.get("telefone"))
    masked["cid"] = mask_cid(data.get("cid"))
    if masked.get("observacao"):
        masked["observacao"] = "[observação mascarada — revele dados sensíveis no prontuário]"
    masked["dados_mascarados"] = True
    return masked


def mask_responsavel_dict(data: dict | None) -> dict | None:
    if not data:
        return data
    masked = dict(data)
    masked["telefone"] = mask_telefone(data.get("telefone"))
    masked["email"] = mask_email(data.get("email"))
    masked["dados_mascarados"] = True
    return masked


def exportar_aluno_lgpd_service(aluno_id: int, usuario: Usuario, db: Session):
    if usuario.cargo != Cargo.COORDENADOR:
        return error_message("Apenas o coordenador pode exportar o dossiê LGPD do aluno", 403)

    from services.aluno_service import _aluno_data
    from services.atendimento_service import _atendimento_data
    from services.documentacao_service import _documentacao_data
    from services.ocorrencia_service import _ocorrencia_data
    from services.reuniao_service import _reuniao_data
    from services.solicitacao_service import _solicitacao_data

    aluno = db.query(Aluno).filter(Aluno.id == aluno_id).first()
    if not aluno:
        return error_message("Aluno não encontrado", 404)

    turmas = db.query(Turma).filter(Turma.aluno_id == aluno.id).all()
    turma_ids = [t.id for t in turmas]
    responsavel = None
    if aluno.responsavel_id:
        responsavel = db.query(Responsavel).filter(Responsavel.id == aluno.responsavel_id).first()

    payload = {
        "exportado_em": utcnow().isoformat(),
        "versao_politica": politica_versao_atual(),
        "finalidade_tratamento": aluno.finalidade_tratamento,
        "consentimento_lgpd": bool(aluno.consentimento_lgpd),
        "consentimento_em": aluno.consentimento_em.isoformat() if aluno.consentimento_em else None,
        "aluno": _aluno_data(aluno, db),
        "responsavel": (
            {
                "id": responsavel.id,
                "nome": responsavel.nome,
                "telefone": responsavel.telefone,
                "email": responsavel.email,
            }
            if responsavel
            else None
        ),
        "documentacoes": [
            _documentacao_data(d)
            for d in db.query(Documentacao).filter(Documentacao.aluno_id == aluno.id).all()
        ],
        "atendimentos": [
            _atendimento_data(a, db=db)
            for a in db.query(Atendimento).filter(Atendimento.aluno_id == aluno.id).all()
        ],
        "ocorrencias": [
            _ocorrencia_data(o, db=db)
            for o in (
                db.query(Ocorrencia).filter(Ocorrencia.turma_id.in_(turma_ids)).all()
                if turma_ids
                else []
            )
        ],
        "reunioes": [
            _reuniao_data(r, db)
            for r in (
                db.query(Reuniao).filter(Reuniao.turma_id.in_(turma_ids)).all() if turma_ids else []
            )
        ],
        "solicitacoes": [
            _solicitacao_data(s, db)
            for s in (
                db.query(Solicitacao).filter(Solicitacao.turma_id.in_(turma_ids)).all()
                if turma_ids
                else []
            )
        ],
    }

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        acao="exportacao_portabilidade",
        recurso="aluno",
        aluno_id=aluno.id,
        detalhes="exportação JSON LGPD",
    )
    return success_message(data=payload, message="Exportação LGPD gerada")


def exportar_me_lgpd_service(usuario: Usuario, db: Session):
    payload = {
        "exportado_em": utcnow().isoformat(),
        "versao_politica": politica_versao_atual(),
        "usuario": {
            "id": usuario.id,
            "siape": usuario.siape,
            "cpf": getattr(usuario, "cpf", None),
            "nome": usuario.nome,
            "email": usuario.email,
            "cargo": usuario.cargo.value if hasattr(usuario.cargo, "value") else usuario.cargo,
            **lgpd_flags_usuario(usuario),
        },
    }
    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        acao="exportacao_portabilidade",
        recurso="usuario",
        detalhes="exportação dos próprios dados",
    )
    return success_message(data=payload, message="Exportação dos seus dados gerada")


def anonimizar_aluno_service(aluno_id: int, usuario: Usuario, db: Session):
    if usuario.cargo != Cargo.COORDENADOR:
        return error_message("Apenas o coordenador pode anonimizar dados de aluno (LGPD)", 403)

    from services.aluno_service import _aluno_data

    aluno = db.query(Aluno).filter(Aluno.id == aluno_id).first()
    if not aluno:
        return error_message("Aluno não encontrado", 404)
    if getattr(aluno, "dados_anonimizados", False):
        return error_message("Aluno já está anonimizado", 400)

    aluno.nome = f"Aluno anonimizado #{aluno.id}"
    aluno.cpf = f"ANON{aluno.id:07d}"
    aluno.telefone = None
    aluno.cid = "Anonimizado"
    aluno.necessidade_especial = "Anonimizado"
    aluno.observacao = "Dados pessoais eliminados/anonimizados conforme solicitação LGPD."
    aluno.status = StatusAluno.INATIVO
    aluno.dados_anonimizados = True
    db.commit()
    db.refresh(aluno)

    registrar_auditoria(
        db,
        usuario_id=usuario.id,
        acao="anonimizacao",
        recurso="aluno",
        aluno_id=aluno.id,
        detalhes="direito à eliminação/anonimização",
    )
    return success_message(
        data=_aluno_data(aluno, db),
        message="Dados do aluno anonimizados com sucesso",
    )


def list_auditoria_service(db: Session, aluno_id: int | None = None, limite: int = 50):
    query = db.query(LgpdAuditoria).order_by(LgpdAuditoria.criado_em.desc())
    if aluno_id is not None:
        query = query.filter(LgpdAuditoria.aluno_id == aluno_id)
    rows = query.limit(max(1, min(limite, 200))).all()
    return success_message(
        data=[
            {
                "id": r.id,
                "usuario_id": r.usuario_id,
                "acao": r.acao,
                "recurso": r.recurso,
                "aluno_id": r.aluno_id,
                "detalhes": r.detalhes,
                "criado_em": r.criado_em.isoformat() if r.criado_em else None,
            }
            for r in rows
        ],
        message="Auditoria LGPD",
    )
