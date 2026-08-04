from sqlalchemy.orm import Session
from sqlalchemy import func

from utils.responses import success_message, error_message
from schemas import authRequest
from models import Usuario, StatusUsuario
from core import create_access_token, verify_password
from core.config import ACCESS_TOKEN_EXPIRE_MINUTES
from core.identifiers import classify_identifier
from services.lgpd_service import lgpd_flags_usuario


GENERIC_AUTH_ERROR = "Identificador ou senha inválidos"


def _find_user_by_identifier(raw: str, db: Session) -> Usuario | None:
    tipo, valor = classify_identifier(raw)
    if not valor:
        return None

    if tipo == "email":
        return (
            db.query(Usuario)
            .filter(func.lower(Usuario.email) == valor)
            .first()
        )
    if tipo == "cpf":
        return db.query(Usuario).filter(Usuario.cpf == valor).first()
    if tipo == "siape":
        return db.query(Usuario).filter(Usuario.siape == valor).first()

    # Tentativa ampla: e-mail exato (case-insensitive) ou SIAPE textual
    by_email = (
        db.query(Usuario)
        .filter(func.lower(Usuario.email) == valor.lower())
        .first()
    )
    if by_email:
        return by_email
    return db.query(Usuario).filter(Usuario.siape == valor).first()


def login_service(user_data: authRequest, db: Session):
    identifier = user_data.resolved_identifier()
    user = _find_user_by_identifier(identifier, db)
    if not user:
        return error_message(GENERIC_AUTH_ERROR, 404)

    if user.status == StatusUsuario.INATIVO:
        return error_message("Conta desativada. Contate o coordenador.", 403)

    is_password_valid = verify_password(user_data.senha, user.senha)
    if not is_password_valid:
        return error_message(GENERIC_AUTH_ERROR, 404)

    token = create_access_token(
        {"sub": str(user.id)},
        expires_minutes=ACCESS_TOKEN_EXPIRE_MINUTES,
    )

    return success_message(
        data={
            "usuario_id": user.id,
            "siape": user.siape,
            "cpf": getattr(user, "cpf", None),
            "email": user.email,
            "nome": user.nome,
            "cargo": user.cargo,
            "access_token": token,
            "token_type": "bearer",
            "primeiro_acesso": bool(getattr(user, "primeiro_acesso", False)),
            **lgpd_flags_usuario(user),
        },
        message="Login realizado com sucesso",
    )
