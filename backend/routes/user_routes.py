from fastapi import APIRouter, Depends
from schemas import UserCreate, UserMeUpdate, CoordenadorTransferCreate
from database import get_db
from sqlalchemy.orm import Session
from core import require_admin, require_super_admin, get_current_user
from services import (
    create_user_service,
    deactivate_user_service,
    list_users_service,
    update_me_service,
    transfer_coordenador_service,
    list_coordenadores_service,
)

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/me")
def get_user_info(current_user: dict = Depends(get_current_user)):
    from services.lgpd_service import lgpd_flags_usuario

    status = (
        current_user.status.value
        if hasattr(current_user.status, "value")
        else current_user.status
    )
    cargo = (
        current_user.cargo.value
        if hasattr(current_user.cargo, "value")
        else current_user.cargo
    )
    return {
        "id": current_user.id,
        "siape": current_user.siape,
        "cpf": getattr(current_user, "cpf", None),
        "nome": current_user.nome,
        "cargo": cargo,
        "email": current_user.email,
        "status": status,
        "ativo": status == "Ativo",
        "primeiro_acesso": bool(getattr(current_user, "primeiro_acesso", False)),
        **lgpd_flags_usuario(current_user),
    }

@router.patch("/me")
def update_me(
    data: UserMeUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return update_me_service(current_user, data, db)


@router.get("/coordenadores")
def list_coordenadores(
    apenas_ativos: bool = False,
    db: Session = Depends(get_db),
    _super=Depends(require_super_admin),
):
    return list_coordenadores_service(db, apenas_ativos=apenas_ativos)


@router.post("/coordenador/transfer")
def transfer_coordenador(
    data: CoordenadorTransferCreate,
    db: Session = Depends(get_db),
    _super=Depends(require_super_admin),
):
    return transfer_coordenador_service(data, db)


@router.get("")
def list_users(
    cargo: str | None = None,
    apenas_ativos: bool = True,
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    return list_users_service(db, cargo=cargo, apenas_ativos=apenas_ativos)


@router.post("/create")
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
):
    return create_user_service(user_data, db, criador=admin)


@router.delete("/{user_id}")
def deactivate_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin=Depends(require_admin),
):
    return deactivate_user_service(user_id, db)
