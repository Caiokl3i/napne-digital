"""adiciona nivel_ensino em alunos

Revision ID: d5e6f7a8b9c0
Revises: c3d4e5f6a7b8
Create Date: 2026-08-03 18:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d5e6f7a8b9c0"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_NIVEL = "Ensino Médio Integrado"


def _colunas_existentes() -> set[str]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    return {col["name"] for col in inspector.get_columns("alunos")}


def upgrade() -> None:
    colunas = _colunas_existentes()
    if "nivel_ensino" in colunas:
        return

    with op.batch_alter_table("alunos") as batch_op:
        batch_op.add_column(
            sa.Column(
                "nivel_ensino",
                sa.String(),
                nullable=False,
                server_default=DEFAULT_NIVEL,
            )
        )

    # Registros técnicos existentes ficam no default (Ensino Médio Integrado).
    # Remove server_default para novos inserts exigirem valor explícito do app.
    with op.batch_alter_table("alunos") as batch_op:
        batch_op.alter_column("nivel_ensino", server_default=None)


def downgrade() -> None:
    colunas = _colunas_existentes()
    if "nivel_ensino" not in colunas:
        return
    with op.batch_alter_table("alunos") as batch_op:
        batch_op.drop_column("nivel_ensino")
