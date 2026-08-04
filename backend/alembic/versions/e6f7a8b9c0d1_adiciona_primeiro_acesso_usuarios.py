"""adiciona primeiro_acesso em usuarios

Revision ID: e6f7a8b9c0d1
Revises: d5e6f7a8b9c0
Create Date: 2026-08-03 18:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e6f7a8b9c0d1"
down_revision: Union[str, Sequence[str], None] = "d5e6f7a8b9c0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _colunas_existentes() -> set[str]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return {col["name"] for col in inspector.get_columns("usuarios")}


def upgrade() -> None:
    colunas = _colunas_existentes()
    if "primeiro_acesso" in colunas:
        return

    with op.batch_alter_table("usuarios") as batch_op:
        batch_op.add_column(
            sa.Column(
                "primeiro_acesso",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )

    # Usuários já existentes continuam sem bloqueio; novos cadastros setam True no app.
    with op.batch_alter_table("usuarios") as batch_op:
        batch_op.alter_column("primeiro_acesso", server_default=None)


def downgrade() -> None:
    colunas = _colunas_existentes()
    if "primeiro_acesso" not in colunas:
        return
    with op.batch_alter_table("usuarios") as batch_op:
        batch_op.drop_column("primeiro_acesso")
