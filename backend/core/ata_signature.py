"""Selo criptográfico de autenticação digital para atas de atendimento."""
from __future__ import annotations

import hashlib
import hmac
from datetime import date

from core.config import SECRET_KEY


def _secret() -> bytes:
    key = (SECRET_KEY or "napne-dev-secret").encode("utf-8")
    return key


def build_ata_canonical(
    *,
    atendimento_id: int,
    aluno_id: int,
    usuario_id: int,
    tipo: str,
    descricao: str,
    data_atendimento: date | str,
    autor_identificador: str,
) -> str:
    return "|".join(
        [
            "NAPNE-ATA-V1",
            str(atendimento_id),
            str(aluno_id),
            str(usuario_id),
            (tipo or "").strip(),
            (descricao or "").strip(),
            str(data_atendimento),
            (autor_identificador or "").strip(),
        ]
    )


def compute_ata_seal(canonical: str) -> str:
    return hmac.new(_secret(), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def format_seal_display(seal: str) -> str:
    seal = (seal or "").lower()
    if len(seal) < 16:
        return seal.upper()
    return f"{seal[:8].upper()}-{seal[-8:].upper()}"
