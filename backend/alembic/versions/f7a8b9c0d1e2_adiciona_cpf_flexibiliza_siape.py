"""adiciona cpf e flexibiliza siape em usuarios

Revision ID: f7a8b9c0d1e2
Revises: e6f7a8b9c0d1
Create Date: 2026-08-03 19:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f7a8b9c0d1e2"
down_revision: Union[str, Sequence[str], None] = "e6f7a8b9c0d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _colunas_usuarios() -> dict[str, dict]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return {col["name"]: col for col in inspector.get_columns("usuarios")}


def upgrade() -> None:
    colunas = _colunas_usuarios()

    if "cpf" not in colunas:
        with op.batch_alter_table("usuarios") as batch_op:
            batch_op.add_column(sa.Column("cpf", sa.String(), nullable=True))
            batch_op.create_unique_constraint("uq_usuarios_cpf", ["cpf"])

    # SIAPE deixa de ser obrigatório (acompanhantes externos podem não ter)
    colunas = _colunas_usuarios()
    siape = colunas.get("siape")
    if siape is not None and not siape.get("nullable", False):
        with op.batch_alter_table("usuarios") as batch_op:
            batch_op.alter_column(
                "siape",
                existing_type=sa.String(),
                nullable=True,
            )


def downgrade() -> None:
    colunas = _colunas_usuarios()

    if "cpf" in colunas:
        with op.batch_alter_table("usuarios") as batch_op:
            batch_op.drop_constraint("uq_usuarios_cpf", type_="unique")
            batch_op.drop_column("cpf")

    # Reverter siape para NOT NULL só se não houver nulos
    bind = op.get_bind()
    nulos = bind.execute(sa.text("SELECT COUNT(*) FROM usuarios WHERE siape IS NULL")).scalar()
    if not nulos:
        with op.batch_alter_table("usuarios") as batch_op:
            batch_op.alter_column(
                "siape",
                existing_type=sa.String(),
                nullable=False,
            )
