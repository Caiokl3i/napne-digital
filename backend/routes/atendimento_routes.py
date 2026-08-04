from datetime import date

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from core import require_atendimento_permission
from database import get_db
from schemas import AtendimentoCreate, AtendimentoUpdate
from services import (
    create_atendimento_service,
    list_atendimentos_service,
    get_atendimento_service,
    update_atendimento_service,
)
from services.ata_pdf_service import export_ata_pdf_service, get_ata_selo_service

router = APIRouter(prefix="/atendimentos", tags=["atendimentos"])


@router.post("")
def create_atendimento(
    data: AtendimentoCreate,
    db: Session = Depends(get_db),
    current_user=Depends(require_atendimento_permission),
):
    return create_atendimento_service(data, current_user, db)


@router.get("")
def list_atendimentos(
    aluno_id: int | None = Query(default=None),
    data_inicial: date | None = Query(default=None),
    data_final: date | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user=Depends(require_atendimento_permission),
):
    return list_atendimentos_service(
        db,
        usuario=current_user,
        aluno_id=aluno_id,
        data_inicial=data_inicial,
        data_final=data_final,
    )


@router.get("/{atendimento_id}/ata.pdf")
def export_ata_pdf(
    atendimento_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_atendimento_permission),
):
    result = export_ata_pdf_service(atendimento_id, current_user, db)
    if isinstance(result, dict) and result.get("success") is False:
        return JSONResponse(status_code=result.get("error_code", 400), content=result)

    filename = result["filename"]
    return Response(
        content=result["pdf_bytes"],
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-NAPNE-ATA-SELO": result["selo"],
            "X-NAPNE-ATA-SELO-CURTO": result["selo_curto"],
        },
    )


@router.get("/{atendimento_id}/ata/selo")
def get_ata_selo(
    atendimento_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_atendimento_permission),
):
    return get_ata_selo_service(atendimento_id, current_user, db)


@router.get("/{atendimento_id}")
def get_atendimento(
    atendimento_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(require_atendimento_permission),
):
    return get_atendimento_service(atendimento_id, db, usuario=current_user)


@router.patch("/{atendimento_id}")
def update_atendimento(
    atendimento_id: int,
    data: AtendimentoUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(require_atendimento_permission),
):
    return update_atendimento_service(atendimento_id, data, db, usuario=current_user)
