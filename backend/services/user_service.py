from sqlalchemy.orm import Session
from schemas import UserCreate, UserMeUpdate, CoordenadorTransferCreate
from models import Usuario, StatusUsuario, Cargo
from utils import error_message, success_message
from core import hash_password, verify_password
from core.password_policy import generate_temporary_password, is_strong_password


def _user_data(user: Usuario, *, senha_temporaria: str | None = None) -> dict:
    status = user.status.value if hasattr(user.status, "value") else user.status
    data = {
        "id": user.id,
        "siape": user.siape,
        "cpf": getattr(user, "cpf", None),
        "nome": user.nome,
        "cargo": user.cargo.value if hasattr(user.cargo, "value") else user.cargo,
        "email": user.email,
        "status": status,
        "ativo": user.status == StatusUsuario.ATIVO,
        "primeiro_acesso": bool(getattr(user, "primeiro_acesso", False)),
    }
    if senha_temporaria is not None:
        data["senha_temporaria"] = senha_temporaria
    return data


def create_user_service(user_data: UserCreate, db: Session, criador: Usuario | None = None):
    """Cadastro pedagógico: apenas Acompanhante (Coordenador é gerido pelo Super-Admin)."""
    cargo_normalizado = user_data.cargo
    if cargo_normalizado == "Agente":
        cargo_normalizado = Cargo.ACOMPANHANTE.value
    if cargo_normalizado != Cargo.ACOMPANHANTE.value:
        return error_message(
            "Apenas acompanhantes podem ser cadastrados por aqui. "
            "Troca de coordenação é feita pelo Super-Administrador.",
            400,
        )

    if criador is not None and criador.cargo not in (Cargo.COORDENADOR,):
        return error_message("Usuário não autorizado a cadastrar equipe", 403)

    email_exists = db.query(Usuario).filter(Usuario.email == user_data.email).first()
    if email_exists:
        return error_message("E-mail já cadastrado", 400)

    if user_data.siape:
        siape_exists = db.query(Usuario).filter(Usuario.siape == user_data.siape).first()
        if siape_exists:
            return error_message("SIAPE já cadastrado", 400)

    if user_data.cpf:
        cpf_exists = db.query(Usuario).filter(Usuario.cpf == user_data.cpf).first()
        if cpf_exists:
            return error_message("CPF já cadastrado", 400)

    senha_temporaria = (user_data.senha or "").strip() or generate_temporary_password()
    if len(senha_temporaria) < 8:
        return error_message("A senha temporária deve ter no mínimo 8 caracteres", 400)

    user = Usuario(
        siape=user_data.siape,
        cpf=user_data.cpf,
        nome=user_data.nome,
        cargo=cargo_normalizado,
        email=user_data.email,
        senha=hash_password(senha_temporaria),
        primeiro_acesso=True,
        status=StatusUsuario.ATIVO,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return success_message(
        data=_user_data(user, senha_temporaria=senha_temporaria),
        message="Usuário criado com sucesso. No primeiro acesso será obrigatório redefinir a senha.",
    )


def transfer_coordenador_service(data: CoordenadorTransferCreate, db: Session):
    """Super-Admin: desativa coordenador atual (opcional) e cadastra/reativa o novo."""
    desativados: list[dict] = []
    if data.desativar_atual:
        atuais = (
            db.query(Usuario)
            .filter(
                Usuario.cargo == Cargo.COORDENADOR,
                Usuario.status == StatusUsuario.ATIVO,
            )
            .all()
        )
        for atual in atuais:
            atual.status = StatusUsuario.INATIVO
            desativados.append(_user_data(atual))
        db.flush()

    email_exists = db.query(Usuario).filter(Usuario.email == data.email).first()
    if email_exists and email_exists.status == StatusUsuario.ATIVO:
        return error_message("E-mail já cadastrado para outro usuário ativo", 400)
    if (
        email_exists
        and email_exists.status == StatusUsuario.INATIVO
        and email_exists.cargo not in (Cargo.COORDENADOR, Cargo.ACOMPANHANTE)
    ):
        return error_message("E-mail já cadastrado", 400)

    siape_exists = db.query(Usuario).filter(Usuario.siape == data.siape).first()
    if siape_exists and siape_exists.status == StatusUsuario.ATIVO:
        return error_message("SIAPE já cadastrado para outro usuário ativo", 400)

    cpf_exists = None
    if data.cpf:
        cpf_exists = db.query(Usuario).filter(Usuario.cpf == data.cpf).first()
        if cpf_exists and cpf_exists.status == StatusUsuario.ATIVO:
            return error_message("CPF já cadastrado para outro usuário ativo", 400)

    candidato = None
    if siape_exists and siape_exists.status == StatusUsuario.INATIVO:
        candidato = siape_exists
    elif email_exists and email_exists.status == StatusUsuario.INATIVO:
        candidato = email_exists
    elif cpf_exists and cpf_exists.status == StatusUsuario.INATIVO:
        candidato = cpf_exists

    senha_temporaria = (data.senha or "").strip() or generate_temporary_password()
    if len(senha_temporaria) < 8:
        return error_message("A senha temporária deve ter no mínimo 8 caracteres", 400)

    if candidato:
        # Evita colisão se reativarmos alguém e outro registro usa o novo SIAPE/e-mail
        if siape_exists and siape_exists.id != candidato.id and siape_exists.status == StatusUsuario.ATIVO:
            return error_message("SIAPE já cadastrado", 400)
        candidato.nome = data.nome
        candidato.email = data.email
        candidato.siape = data.siape
        candidato.cpf = data.cpf
        candidato.cargo = Cargo.COORDENADOR
        candidato.status = StatusUsuario.ATIVO
        candidato.senha = hash_password(senha_temporaria)
        candidato.primeiro_acesso = True
        db.commit()
        db.refresh(candidato)
        novo = candidato
    else:
        novo = Usuario(
            siape=data.siape,
            cpf=data.cpf,
            nome=data.nome,
            cargo=Cargo.COORDENADOR,
            email=data.email,
            senha=hash_password(senha_temporaria),
            primeiro_acesso=True,
            status=StatusUsuario.ATIVO,
        )
        db.add(novo)
        db.commit()
        db.refresh(novo)

    return success_message(
        data={
            "coordenador": _user_data(novo, senha_temporaria=senha_temporaria),
            "coordenadores_desativados": desativados,
        },
        message=(
            "Coordenador do NAPNE atualizado com sucesso. "
            "O novo coordenador deve redefinir a senha no primeiro acesso."
        ),
    )


def list_coordenadores_service(db: Session, apenas_ativos: bool = False):
    query = db.query(Usuario).filter(Usuario.cargo == Cargo.COORDENADOR)
    if apenas_ativos:
        query = query.filter(Usuario.status == StatusUsuario.ATIVO)
    usuarios = query.order_by(Usuario.status.asc(), Usuario.nome.asc()).all()
    return success_message(
        data=[_user_data(u) for u in usuarios],
        message="Coordenadores listados com sucesso",
    )


def list_users_service(db: Session, cargo: str | None = None, apenas_ativos: bool = True):
    query = db.query(Usuario).filter(Usuario.cargo != Cargo.SUPER_ADMINISTRADOR)
    if cargo is not None:
        query = query.filter(Usuario.cargo == cargo)
    if apenas_ativos:
        query = query.filter(Usuario.status == StatusUsuario.ATIVO)
    usuarios = query.order_by(Usuario.nome).all()
    return success_message(
        data=[_user_data(u) for u in usuarios],
        message="Usuários listados com sucesso",
    )


def update_me_service(usuario: Usuario, data: UserMeUpdate, db: Session):
    if usuario.status != StatusUsuario.ATIVO:
        return error_message("Conta inativa não pode ser atualizada", 403)

    updates = data.model_dump(exclude_unset=True)
    nova_senha = updates.pop("nova_senha", None)
    senha_atual = updates.pop("senha_atual", None)
    primeiro_acesso = bool(getattr(usuario, "primeiro_acesso", False))

    if primeiro_acesso and nova_senha is None:
        return error_message(
            "É obrigatório redefinir a senha no primeiro acesso antes de continuar",
            400,
        )

    if primeiro_acesso and (updates.get("nome") or updates.get("email")) and nova_senha is None:
        return error_message(
            "Redefina a senha antes de alterar outros dados do perfil",
            400,
        )

    if nova_senha is not None:
        if not senha_atual:
            return error_message("Informe a senha atual para definir uma nova senha", 400)
        if not verify_password(senha_atual, usuario.senha):
            return error_message("Senha atual incorreta", 400)
        if not is_strong_password(nova_senha):
            return error_message(
                "A nova senha deve ter no mínimo 8 caracteres, com letras e números",
                400,
            )
        if verify_password(nova_senha, usuario.senha):
            return error_message(
                "A nova senha deve ser diferente da senha temporária atual",
                400,
            )
        usuario.senha = hash_password(nova_senha)
        usuario.primeiro_acesso = False

    if "email" in updates and updates["email"] != usuario.email:
        email_em_uso = (
            db.query(Usuario)
            .filter(Usuario.email == updates["email"], Usuario.id != usuario.id)
            .first()
        )
        if email_em_uso:
            return error_message("E-mail já cadastrado para outro usuário", 400)
        usuario.email = updates["email"]

    if "nome" in updates:
        usuario.nome = updates["nome"]

    if not updates and nova_senha is None:
        return error_message("Nenhuma alteração informada", 400)

    db.commit()
    db.refresh(usuario)
    return success_message(
        data=_user_data(usuario),
        message="Perfil atualizado com sucesso",
    )


def deactivate_user_service(user_id: int, db: Session):
    user = db.query(Usuario).filter(Usuario.id == user_id).first()
    if not user:
        return error_message("Usuário não encontrado", 404)

    if user.status == StatusUsuario.INATIVO:
        return error_message("Usuário já está inativo", 400)

    if user.cargo == Cargo.SUPER_ADMINISTRADOR:
        return error_message("Não é possível desativar a conta de Super-Administrador por esta via", 403)

    if user.cargo == Cargo.COORDENADOR:
        return error_message(
            "Troca de coordenação deve ser feita pelo Super-Administrador (transferência).",
            400,
        )

    user.status = StatusUsuario.INATIVO
    db.commit()
    db.refresh(user)
    return success_message(
        data=_user_data(user),
        message="Usuário desativado com sucesso",
    )
