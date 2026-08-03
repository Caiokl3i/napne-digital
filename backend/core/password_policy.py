"""Regras de senha forte e geração de senha temporária."""
import secrets
import string


def is_strong_password(senha: str) -> bool:
    """Senha forte: mínimo 8 caracteres, com letra e número."""
    if not senha or len(senha) < 8:
        return False
    has_letter = any(c.isalpha() for c in senha)
    has_digit = any(c.isdigit() for c in senha)
    return has_letter and has_digit


def generate_temporary_password(length: int = 10) -> str:
    """Gera senha temporária com letras e dígitos (sempre atende is_strong_password)."""
    alphabet = string.ascii_letters + string.digits
    while True:
        password = "".join(secrets.choice(alphabet) for _ in range(length))
        if is_strong_password(password):
            return password
