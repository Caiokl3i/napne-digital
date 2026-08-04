from sqlalchemy import or_
from sqlalchemy.orm import Session

from core.dependencies import ids_alunos_visiveis_usuario
from core.niveis_ensino import (
    CURSOS_POR_NIVEL,
    DEFAULT_NIVEL_ENSINO,
    is_nivel_ensino_valido,
)
from models import Aluno, Cargo, Responsavel, StatusAluno, Usuario
from schemas import AlunoCreate, AlunoUpdate
from utils import error_message, success_message


def _aluno_data(aluno: Aluno, db: Session | None = None, *, mascarar: bool = False) -> dict:
    acompanhante_nome = None
    if aluno.acompanhante_id and db is not None:
        acompanhante = (
            db.query(Usuario)
            .filter(Usuario.id == aluno.acompanhante_id)
            .first()
        )
        if acompanhante:
            acompanhante_nome = acompanhante.nome

    nivel = getattr(aluno, "nivel_ensino", None) or DEFAULT_NIVEL_ENSINO

    data = {
        "id": aluno.id,
        "matricula": aluno.matricula,
        "nome": aluno.nome,
        "data_nascimento": aluno.data_nascimento,
        "cpf": aluno.cpf,
        "telefone": aluno.telefone,
        "nivel_ensino": nivel,
        "curso": aluno.curso,
        "ano": aluno.ano,
        "necessidade_especial": aluno.necessidade_especial,
        "cid": aluno.cid,
        "observacao": aluno.observacao,
        "responsavel_id": aluno.responsavel_id,
        "acompanhante_id": aluno.acompanhante_id,
        "acompanhante_nome": acompanhante_nome,
        "status": aluno.status.value if hasattr(aluno.status, "value") else aluno.status,
        "ativo": aluno.status == StatusAluno.ATIVO,
        "consentimento_lgpd": bool(getattr(aluno, "consentimento_lgpd", False)),
        "consentimento_em": (
            aluno.consentimento_em.isoformat()
            if getattr(aluno, "consentimento_em", None)
            else None
        ),
        "finalidade_tratamento": getattr(aluno, "finalidade_tratamento", None),
        "dados_anonimizados": bool(getattr(aluno, "dados_anonimizados", False)),
        "dados_mascarados": False,
    }
    if mascarar:
        from services.lgpd_service import mask_aluno_dict

        return mask_aluno_dict(data)
    return data


def _validate_nivel_e_curso(
    nivel_ensino: str | None,
    curso: str | None,
    curso_atual: str | None = None,
):
    if not is_nivel_ensino_valido(nivel_ensino):
        return error_message(
            "Nível de ensino inválido. Selecione uma modalidade acadêmica válida do IF.",
            400,
        )
    cursos_permitidos = CURSOS_POR_NIVEL.get(nivel_ensino or "", ())
    if curso and cursos_permitidos and curso not in cursos_permitidos:
        # Mantém cursos legados já salvos ao editar outros campos
        if curso_atual and curso == curso_atual:
            return None
        return error_message(
            "Curso incompatível com o nível de ensino selecionado.",
            400,
        )
    return None


def _validate_responsavel(responsavel_id: int | None, db: Session):
    if responsavel_id is None:
        return None
    responsavel = db.query(Responsavel).filter(Responsavel.id == responsavel_id).first()
    if not responsavel:
        return error_message("Responsável não encontrado", 404)
    return None


def _validate_acompanhante(acompanhante_id: int | None, db: Session):
    if acompanhante_id is None:
        return None
    acompanhante = db.query(Usuario).filter(Usuario.id == acompanhante_id).first()
    if not acompanhante:
        return error_message("Acompanhante não encontrado", 404)
    if acompanhante.cargo != Cargo.ACOMPANHANTE:
        return error_message("O usuário informado não é um acompanhante", 400)
    return None


def create_aluno_service(data: AlunoCreate, db: Session, usuario: Usuario | None = None):
    from core.lgpd import utcnow
    from services.lgpd_service import registrar_auditoria

    nivel = data.nivel_ensino or DEFAULT_NIVEL_ENSINO
    nivel_error = _validate_nivel_e_curso(nivel, data.curso)
    if nivel_error:
        return nivel_error

    if not data.consentimento_lgpd:
        return error_message(
            "É obrigatório registrar o consentimento LGPD do responsável legal (ou do aluno, quando aplicável).",
            400,
        )
    finalidade = (data.finalidade_tratamento or "").strip()
    if not finalidade:
        return error_message("Informe a finalidade do tratamento dos dados (LGPD).", 400)

    responsavel_error = _validate_responsavel(data.responsavel_id, db)
    if responsavel_error:
        return responsavel_error

    acompanhante_error = _validate_acompanhante(data.acompanhante_id, db)
    if acompanhante_error:
        return acompanhante_error

    existing = (
        db.query(Aluno)
        .filter((Aluno.cpf == data.cpf) | (Aluno.matricula == data.matricula))
        .first()
    )
    if existing:
        if existing.cpf == data.cpf:
            return error_message("CPF já cadastrado", 400)
        return error_message("Matrícula já cadastrada", 400)

    aluno = Aluno(
        matricula=data.matricula,
        nome=data.nome,
        data_nascimento=data.data_nascimento,
        cpf=data.cpf,
        telefone=data.telefone,
        nivel_ensino=nivel,
        curso=data.curso,
        ano=data.ano,
        necessidade_especial=data.necessidade_especial,
        cid=data.cid,
        observacao=data.observacao,
        responsavel_id=data.responsavel_id,
        acompanhante_id=data.acompanhante_id,
        status=StatusAluno.ATIVO,
        consentimento_lgpd=True,
        consentimento_em=utcnow().replace(tzinfo=None),
        consentimento_por_id=usuario.id if usuario else None,
        finalidade_tratamento=finalidade,
        dados_anonimizados=False,
    )
    db.add(aluno)
    db.commit()
    db.refresh(aluno)

    if usuario:
        registrar_auditoria(
            db,
            usuario_id=usuario.id,
            acao="consentimento_aluno",
            recurso="aluno",
            aluno_id=aluno.id,
            detalhes=finalidade[:200],
        )

    return success_message(
        data=_aluno_data(aluno, db),
        message="Aluno criado com sucesso",
    )


def list_alunos_service(
    db: Session,
    usuario: Usuario | None = None,
    apenas_ativos: bool = False,
    busca: str | None = None,
):
    query = db.query(Aluno)

    if usuario is not None:
        ids_visiveis = ids_alunos_visiveis_usuario(usuario, db)
        if ids_visiveis is not None:
            if not ids_visiveis:
                return success_message(data=[], message="Alunos listados com sucesso")
            query = query.filter(Aluno.id.in_(ids_visiveis))

    if apenas_ativos:
        query = query.filter(Aluno.status == StatusAluno.ATIVO)
    if busca:
        termo = f"%{busca.strip()}%"
        query = query.filter(
            or_(
                Aluno.nome.ilike(termo),
                Aluno.cpf.ilike(termo),
                Aluno.matricula.ilike(termo),
            )
        )
    alunos = query.order_by(Aluno.nome).all()
    return success_message(
        data=[_aluno_data(a, db, mascarar=True) for a in alunos],
        message="Alunos listados com sucesso",
    )


def get_aluno_service(aluno_id: int, db: Session, usuario: Usuario | None = None):
    aluno = db.query(Aluno).filter(Aluno.id == aluno_id).first()
    if not aluno:
        return error_message("Aluno não encontrado", 404)

    if usuario is not None:
        if usuario.cargo == Cargo.ACOMPANHANTE:
            if aluno.acompanhante_id != usuario.id:
                return error_message("Sem permissão para visualizar este aluno", 403)
        elif usuario.cargo != Cargo.COORDENADOR:
            return error_message("Sem permissão para visualizar este aluno", 403)

        from services.lgpd_service import registrar_auditoria

        registrar_auditoria(
            db,
            usuario_id=usuario.id,
            acao="acesso_aluno",
            recurso="aluno",
            aluno_id=aluno.id,
            detalhes="consulta detalhada",
        )

    # Minimização: acompanhante vê dados mascarados; coordenador (edição) vê completo
    mascarar = bool(usuario is not None and usuario.cargo == Cargo.ACOMPANHANTE)

    return success_message(
        data=_aluno_data(aluno, db, mascarar=mascarar),
        message="Aluno encontrado",
    )


def update_aluno_service(aluno_id: int, data: AlunoUpdate, db: Session):
    aluno = db.query(Aluno).filter(Aluno.id == aluno_id).first()
    if not aluno:
        return error_message("Aluno não encontrado", 404)

    updates = data.model_dump(exclude_unset=True)

    nivel = updates.get("nivel_ensino", getattr(aluno, "nivel_ensino", DEFAULT_NIVEL_ENSINO))
    curso = updates.get("curso", aluno.curso)
    if "nivel_ensino" in updates or "curso" in updates:
        nivel_error = _validate_nivel_e_curso(nivel, curso, curso_atual=aluno.curso)
        if nivel_error:
            return nivel_error

    if "responsavel_id" in updates:
        responsavel_error = _validate_responsavel(updates["responsavel_id"], db)
        if responsavel_error:
            return responsavel_error

    if "acompanhante_id" in updates:
        acompanhante_error = _validate_acompanhante(updates["acompanhante_id"], db)
        if acompanhante_error:
            return acompanhante_error

    if "cpf" in updates and updates["cpf"] != aluno.cpf:
        cpf_exists = (
            db.query(Aluno).filter(Aluno.cpf == updates["cpf"], Aluno.id != aluno_id).first()
        )
        if cpf_exists:
            return error_message("CPF já cadastrado", 400)

    if "matricula" in updates and updates["matricula"] != aluno.matricula:
        matricula_exists = (
            db.query(Aluno)
            .filter(Aluno.matricula == updates["matricula"], Aluno.id != aluno_id)
            .first()
        )
        if matricula_exists:
            return error_message("Matrícula já cadastrada", 400)

    if "status" in updates:
        try:
            updates["status"] = StatusAluno(updates["status"])
        except ValueError:
            return error_message("Status inválido. Use 'Ativo' ou 'Inativo'", 400)

    for field, value in updates.items():
        setattr(aluno, field, value)

    db.commit()
    db.refresh(aluno)
    return success_message(
        data=_aluno_data(aluno, db),
        message="Aluno atualizado com sucesso",
    )


def deactivate_aluno_service(aluno_id: int, db: Session):
    aluno = db.query(Aluno).filter(Aluno.id == aluno_id).first()
    if not aluno:
        return error_message("Aluno não encontrado", 404)

    if aluno.status == StatusAluno.INATIVO:
        return error_message("Aluno já está inativo", 400)

    aluno.status = StatusAluno.INATIVO
    db.commit()
    db.refresh(aluno)
    return success_message(
        data=_aluno_data(aluno, db),
        message="Aluno desativado com sucesso",
    )
