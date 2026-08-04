"""Utilitários LGPD: mascaramento, versão da política e criptografia de documentos."""

from __future__ import annotations

import base64
import hashlib
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken

from core import config

# Texto da política exibido no aceite e em GET /lgpd/politica
POLITICA_TITULO = "Política de Privacidade e Proteção de Dados — NAPNE Digital"

POLITICA_TEXTO = """
O NAPNE Digital trata dados pessoais e dados pessoais sensíveis (incluindo informações
de saúde e necessidades educacionais específicas) para fins de acompanhamento pedagógico
e inclusão educacional no âmbito do IFMS — Câmpus Três Lagoas.

Finalidades principais:
• cadastrar e acompanhar estudantes com NEE;
• registrar atendimentos, reuniões e documentação de apoio (PEI, laudos, anamneses);
• comunicar compromissos aos profissionais autorizados e, quando houver e-mail, ao responsável legal;
• cumprir obrigações legais e regulatórias aplicáveis à instituição.

Bases e princípios (LGPD — Lei 13.709/2018):
• minimização: coleta apenas do necessário ao atendimento;
• necessidade e proporcionalidade do acesso (coordenador / acompanhante vinculado);
• segurança: controles de autenticação, auditoria de acesso ao prontuário e criptografia
  de arquivos sensíveis em repouso;
• transparência: esta política e o registro de consentimento por versão.

Direitos do titular (quando aplicável ao fluxo institucional):
• confirmação de tratamento e acesso; correção; portabilidade (exportação estruturada);
• anonimização/eliminação mediante procedimento institucional (coordenação NAPNE / TI).

Consentimento e responsabilidade:
• servidores devem aceitar esta política para utilizar o sistema;
• o cadastro de aluno exige registro de consentimento/autorização do responsável legal
  (ou do próprio aluno, quando maior e cabível) e a finalidade do tratamento.

Contato do controlador institucional: Coordenação do NAPNE / suporte TI do câmpus.
""".strip()

FINALIDADES_PADRAO = [
    "Acompanhamento pedagógico e inclusão educacional (NAPNE)",
    "Elaboração e execução de PEI / plano de atendimento",
    "Registro de atendimentos psicopedagógicos e documentação de apoio",
    "Comunicação de agenda e reuniões com a equipe e responsável legal",
]


def politica_versao_atual() -> str:
    return config.LGPD_POLITICA_VERSAO


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def precisa_aceitar_politica(versao_aceita: str | None, aceitou_em: datetime | None) -> bool:
    if aceitou_em is None:
        return True
    return (versao_aceita or "") != politica_versao_atual()


def mask_cpf(cpf: str | None) -> str:
    digits = "".join(ch for ch in (cpf or "") if ch.isdigit())
    if len(digits) != 11:
        return "***"
    return f"***.***.{digits[6:9]}-{digits[9:]}"


def mask_telefone(telefone: str | None) -> str | None:
    if not telefone:
        return telefone
    digits = "".join(ch for ch in telefone if ch.isdigit())
    if len(digits) < 4:
        return "****"
    return f"(**) *****-{digits[-4:]}"


def mask_cid(cid: str | None) -> str:
    raw = (cid or "").strip()
    if not raw or raw.lower() in {"não informado", "nao informado"}:
        return raw or "—"
    if len(raw) <= 2:
        return "**"
    return f"{raw[0]}**.**"


def mask_email(email: str | None) -> str | None:
    if not email or "@" not in email:
        return email
    local, _, domain = email.partition("@")
    if len(local) <= 2:
        masked_local = "*" * len(local)
    else:
        masked_local = f"{local[0]}***{local[-1]}"
    return f"{masked_local}@{domain}"


def _fernet() -> Fernet:
    raw = (config.SECRET_KEY or "napne-dev-key").encode("utf-8")
    digest = hashlib.sha256(raw).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt_bytes(data: bytes) -> bytes:
    return _fernet().encrypt(data)


def decrypt_bytes(data: bytes) -> bytes:
    try:
        return _fernet().decrypt(data)
    except InvalidToken as exc:
        raise ValueError("Não foi possível descriptografar o documento") from exc


def looks_encrypted(data: bytes) -> bool:
    # Token Fernet começa com gAAAAA
    return data.startswith(b"gAAAAA")
