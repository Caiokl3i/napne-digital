"""Cria (ou reativa) a conta de Super-Administrador (Suporte/TI).

Uso (na pasta backend, com o venv ativo):

    python -m scripts.create_super_admin

Credenciais padrão de desenvolvimento:
    SIAPE: 9999999
    Senha: mudar123
"""

from core import hash_password
from models import Usuario, Cargo, StatusUsuario
from sqlalchemy.orm import Session
from database import engine

SUPER_SIAPE = "9999999"
SUPER_EMAIL = "suporte.ti@ifms.edu.br"
SUPER_NOME = "Suporte TI NAPNE"
SUPER_SENHA = "mudar123"


def create_super_admin_script(*, force_reset_password: bool = False) -> bool:
    db = Session(bind=engine)
    try:
        existente = (
            db.query(Usuario)
            .filter(
                (Usuario.siape == SUPER_SIAPE)
                | (Usuario.email == SUPER_EMAIL)
                | (Usuario.cargo == Cargo.SUPER_ADMINISTRADOR)
            )
            .first()
        )

        if existente:
            existente.siape = SUPER_SIAPE
            existente.email = SUPER_EMAIL
            existente.nome = SUPER_NOME
            existente.cargo = Cargo.SUPER_ADMINISTRADOR
            existente.status = StatusUsuario.ATIVO
            if force_reset_password or not existente.senha:
                existente.senha = hash_password(SUPER_SENHA)
                existente.primeiro_acesso = False
            db.commit()
            print(
                f"Super-Administrador atualizado: SIAPE {SUPER_SIAPE} / e-mail {SUPER_EMAIL}"
            )
            return True

        usuario = Usuario(
            siape=SUPER_SIAPE,
            nome=SUPER_NOME,
            email=SUPER_EMAIL,
            senha=hash_password(SUPER_SENHA),
            cargo=Cargo.SUPER_ADMINISTRADOR,
            status=StatusUsuario.ATIVO,
            primeiro_acesso=False,
        )
        db.add(usuario)
        db.commit()
        print(
            f"Super-Administrador criado: SIAPE {SUPER_SIAPE} / senha {SUPER_SENHA}"
        )
        return True
    finally:
        db.close()


if __name__ == "__main__":
    create_super_admin_script()
