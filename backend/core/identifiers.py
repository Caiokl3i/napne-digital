"""Utilitários de identificação de login (SIAPE, e-mail, CPF)."""

import re


def only_digits(value: str | None) -> str:
    return re.sub(r"\D", "", value or "")


def normalize_email(value: str | None) -> str:
    return (value or "").strip().lower()


def classify_identifier(raw: str) -> tuple[str, str]:
    """
    Classifica o identificador de login.
    Retorna (tipo, valor_normalizado) onde tipo é 'email' | 'cpf' | 'siape' | 'desconhecido'.
    """
    value = (raw or "").strip()
    if not value:
        return ("desconhecido", "")

    if "@" in value:
        return ("email", normalize_email(value))

    digits = only_digits(value)
    if len(digits) == 11:
        return ("cpf", digits)
    if len(digits) == 7:
        return ("siape", digits)

    # fallback: se parece e-mail sem @ válido já tratado; senão tenta como texto de SIAPE/e-mail
    if "." in value and not digits:
        return ("email", normalize_email(value))
    return ("desconhecido", value)


def is_valid_cpf_digits(cpf: str) -> bool:
    """Validação estrutural de CPF (11 dígitos, rejeita sequências iguais)."""
    digits = only_digits(cpf)
    if len(digits) != 11:
        return False
    if digits == digits[0] * 11:
        return False
    return True
