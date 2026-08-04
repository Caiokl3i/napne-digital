from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from core import require_admin, get_current_user
from database import get_db
from services.lgpd_service import (
    aceitar_politica_service,
    exportar_me_lgpd_service,
    get_politica_service,
    list_auditoria_service,
)

router = APIRouter(prefix="/lgpd", tags=["lgpd"])


@router.get("/politica")
def get_politica():
    return get_politica_service()


@router.post("/consentimento")
def aceitar_consentimento(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return aceitar_politica_service(current_user, db)


@router.get("/me/exportacao")
def exportar_me(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return exportar_me_lgpd_service(current_user, db)


@router.get("/auditoria")
def list_auditoria(
    aluno_id: int | None = Query(default=None),
    limite: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin=Depends(require_admin),
):
    return list_auditoria_service(db, aluno_id=aluno_id, limite=limite)
