from calendar import monthrange
from datetime import date, time, timedelta

from sqlalchemy.orm import Session

from models import (
    Aluno,
    Cargo,
    ProfessorTurma,
    Reuniao,
    StatusProfessorTurma,
    StatusReuniao,
    Turma,
    Usuario,
)
from schemas import ReuniaoCreate, ReuniaoUpdate
from core.dependencies import usuario_tem_acesso_turma
from services.email_service import notify_reuniao_agendada
from utils import error_message, success_message

DEFAULT_INICIO = time(9, 0)
DEFAULT_FIM = time(10, 0)


def _parse_horario(value: str | None, default: time) -> time:
    if not value:
        return default
    hora, minuto = value.split(":")
    return time(int(hora), int(minuto))


def _add_months(base: date, months: int) -> date:
    month_index = base.month - 1 + months
    year = base.year + month_index // 12
    month = month_index % 12 + 1
    day = min(base.day, monthrange(year, month)[1])
    return date(year, month, day)


def _datas_recorrencia(inicio: date, tipo: str, quantidade: int) -> list[date]:
    if tipo == "nenhuma" or quantidade <= 1:
        return [inicio]

    datas: list[date] = []
    for index in range(quantidade):
        if tipo == "diaria":
            datas.append(inicio + timedelta(days=index))
        elif tipo == "semanal":
            datas.append(inicio + timedelta(weeks=index))
        elif tipo == "quinzenal":
            datas.append(inicio + timedelta(weeks=2 * index))
        elif tipo == "mensal":
            datas.append(_add_months(inicio, index))
        else:
            datas.append(inicio)
    return datas


def _reuniao_data(reuniao: Reuniao, db: Session) -> dict:
    turma = db.query(Turma).filter(Turma.id == reuniao.turma_id).first()
    status = reuniao.status.value if hasattr(reuniao.status, "value") else reuniao.status
    usuario_nome = None
    usuario_cargo = None
    if reuniao.usuario_id:
        usuario = db.query(Usuario).filter(Usuario.id == reuniao.usuario_id).first()
        if usuario:
            usuario_nome = usuario.nome
            usuario_cargo = usuario.cargo.value if hasattr(usuario.cargo, "value") else usuario.cargo
    return {
        "id": reuniao.id,
        "turma_id": reuniao.turma_id,
        "aluno_id": turma.aluno_id if turma else None,
        "titulo": reuniao.tipo,
        "descricao": reuniao.descricao,
        "data_reuniao": reuniao.data,
        "horario_inicio": reuniao.horario_inicio.strftime("%H:%M"),
        "horario_fim": reuniao.horario_fim.strftime("%H:%M"),
        "status": status,
        "usuario_id": reuniao.usuario_id,
        "usuario_nome": usuario_nome,
        "usuario_cargo": usuario_cargo,
    }


def _aluno_da_turma_acessivel(turma: Turma, usuario: Usuario, db: Session) -> bool:
    aluno = db.query(Aluno).filter(Aluno.id == turma.aluno_id).first()
    if not aluno:
        return False
    if usuario.cargo == Cargo.COORDENADOR:
        return True
    if usuario.cargo == Cargo.ACOMPANHANTE:
        return aluno.acompanhante_id == usuario.id
    return False


def _resolver_responsavel_reuniao(
    data: ReuniaoCreate, usuario: Usuario, db: Session
) -> int | dict:
    if usuario.cargo == Cargo.ACOMPANHANTE:
        return usuario.id

    responsavel_id = data.responsavel_id or usuario.id
    responsavel = db.query(Usuario).filter(Usuario.id == responsavel_id).first()
    if not responsavel:
        return error_message("Responsável não encontrado", 404)
    if responsavel.cargo not in (Cargo.COORDENADOR, Cargo.ACOMPANHANTE):
        return error_message("O responsável deve ser coordenador ou acompanhante", 400)
    return responsavel_id


def create_reuniao_service(data: ReuniaoCreate, usuario: Usuario, db: Session):
    turma = db.query(Turma).filter(Turma.id == data.turma_id).first()
    if not turma:
        return error_message("Turma não encontrada", 404)

    if not _aluno_da_turma_acessivel(turma, usuario, db):
        return error_message("Sem permissão para agendar reunião deste aluno", 403)

    responsavel_id = _resolver_responsavel_reuniao(data, usuario, db)
    if isinstance(responsavel_id, dict):
        return responsavel_id

    inicio = _parse_horario(data.horario_inicio, DEFAULT_INICIO)
    fim = _parse_horario(data.horario_fim, DEFAULT_FIM)
    datas = _datas_recorrencia(
        data.data_reuniao,
        data.recorrencia,
        data.recorrencia_quantidade,
    )

    criadas: list[Reuniao] = []
    total = len(datas)
    for indice, data_evento in enumerate(datas, start=1):
        descricao = data.descricao
        if total > 1:
            sufixo = f" (ocorrência {indice}/{total})"
            descricao = f"{descricao}{sufixo}" if descricao else sufixo.strip()

        reuniao = Reuniao(
            turma_id=data.turma_id,
            tipo=data.titulo,
            descricao=descricao,
            data=data_evento,
            horario_inicio=inicio,
            horario_fim=fim,
            status=StatusReuniao.AGENDADA,
            usuario_id=responsavel_id,
        )
        db.add(reuniao)
        criadas.append(reuniao)

    db.commit()
    for reuniao in criadas:
        db.refresh(reuniao)

    items = [_reuniao_data(r, db) for r in criadas]
    primeira = items[0]

    aluno = db.query(Aluno).filter(Aluno.id == turma.aluno_id).first()
    responsavel = db.query(Usuario).filter(Usuario.id == responsavel_id).first()
    notificacao = None
    if aluno:
        notificacao = notify_reuniao_agendada(
            db=db,
            aluno=aluno,
            responsavel=responsavel,
            agendado_por=usuario,
            tipo=data.titulo,
            descricao=data.descricao,
            datas=datas,
            horario_inicio=inicio,
            horario_fim=fim,
        ).to_dict()

    return success_message(
        data={
            **primeira,
            "ocorrencias_criadas": len(items),
            "recorrencia": data.recorrencia,
            "reunioes": items,
            "notificacao_email": notificacao,
        },
        message=(
            "Reunião agendada com sucesso"
            if len(items) == 1
            else f"{len(items)} reuniões agendadas com sucesso (recorrência)"
        ),
    )


def update_reuniao_service(reuniao_id: int, data: ReuniaoUpdate, db: Session):
    reuniao = db.query(Reuniao).filter(Reuniao.id == reuniao_id).first()
    if not reuniao:
        return error_message("Reunião não encontrada", 404)

    updates = data.model_dump(exclude_unset=True)
    if "titulo" in updates:
        updates["tipo"] = updates.pop("titulo")
    if "data_reuniao" in updates:
        updates["data"] = updates.pop("data_reuniao")
    if "horario_inicio" in updates:
        updates["horario_inicio"] = _parse_horario(
            updates.pop("horario_inicio"), reuniao.horario_inicio
        )
    if "horario_fim" in updates:
        updates["horario_fim"] = _parse_horario(
            updates.pop("horario_fim"), reuniao.horario_fim
        )
    if "status" in updates:
        try:
            updates["status"] = StatusReuniao(updates["status"])
        except ValueError:
            return error_message("Status de reunião inválido", 400)
    if "responsavel_id" in updates:
        responsavel_id = updates.pop("responsavel_id")
        if responsavel_id is not None:
            responsavel = db.query(Usuario).filter(Usuario.id == responsavel_id).first()
            if not responsavel:
                return error_message("Acompanhante não encontrado", 404)
            if responsavel.cargo not in (Cargo.COORDENADOR, Cargo.ACOMPANHANTE):
                return error_message("O acompanhante deve ser coordenador ou acompanhante", 400)
            updates["usuario_id"] = responsavel_id

    for field, value in updates.items():
        setattr(reuniao, field, value)

    db.commit()
    db.refresh(reuniao)
    return success_message(
        data=_reuniao_data(reuniao, db),
        message="Reunião atualizada com sucesso",
    )


def _turmas_visiveis(usuario: Usuario, db: Session) -> list[int] | None:
    if usuario.cargo == Cargo.COORDENADOR:
        return None
    if usuario.cargo == Cargo.ACOMPANHANTE:
        rows = (
            db.query(Turma.id)
            .join(Aluno, Turma.aluno_id == Aluno.id)
            .filter(Aluno.acompanhante_id == usuario.id)
            .all()
        )
        return [row[0] for row in rows]
    return []


def list_reunioes_service(
    db: Session,
    usuario: Usuario,
    turma_id: int | None = None,
    semestre: str | None = None,
    ano_letivo: int | None = None,
):
    query = db.query(Reuniao).join(Turma, Reuniao.turma_id == Turma.id)

    turmas_permitidas = _turmas_visiveis(usuario, db)
    if turmas_permitidas is not None:
        if not turmas_permitidas:
            return success_message(data=[], message="Reuniões listadas com sucesso")
        query = query.filter(Reuniao.turma_id.in_(turmas_permitidas))

    if turma_id is not None:
        query = query.filter(Reuniao.turma_id == turma_id)
    if semestre is not None:
        query = query.filter(Turma.semestre == semestre)
    if ano_letivo is not None:
        query = query.filter(Turma.ano_letivo == ano_letivo)

    reunioes = query.order_by(Reuniao.data.desc()).all()
    return success_message(
        data=[_reuniao_data(r, db) for r in reunioes],
        message="Reuniões listadas com sucesso",
    )


def get_reuniao_service(reuniao_id: int, usuario: Usuario, db: Session):
    reuniao = db.query(Reuniao).filter(Reuniao.id == reuniao_id).first()
    if not reuniao:
        return error_message("Reunião não encontrada", 404)

    if not usuario_tem_acesso_turma(usuario, reuniao.turma_id, db):
        return error_message("Sem acesso a esta reunião", 403)

    return success_message(
        data=_reuniao_data(reuniao, db),
        message="Reunião encontrada",
    )
