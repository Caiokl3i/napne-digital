"""adiciona estruturas LGPD (consentimento, auditoria, criptografia docs)

Revision ID: g8a9b0c1d2e3
Revises: f7a8b9c0d1e2
Create Date: 2026-08-04 00:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "g8a9b0c1d2e3"
down_revision: Union[str, Sequence[str], None] = "f7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _cols(table: str) -> set[str]:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if table not in inspector.get_table_names():
        return set()
    return {col["name"] for col in inspector.get_columns(table)}


def upgrade() -> None:
    usuarios = _cols("usuarios")
    with op.batch_alter_table("usuarios") as batch_op:
        if "lgpd_aceitou_em" not in usuarios:
            batch_op.add_column(sa.Column("lgpd_aceitou_em", sa.DateTime(), nullable=True))
        if "lgpd_politica_versao" not in usuarios:
            batch_op.add_column(sa.Column("lgpd_politica_versao", sa.String(), nullable=True))

    alunos = _cols("alunos")
    with op.batch_alter_table("alunos") as batch_op:
        if "consentimento_lgpd" not in alunos:
            batch_op.add_column(
                sa.Column("consentimento_lgpd", sa.Boolean(), nullable=False, server_default=sa.false())
            )
        if "consentimento_em" not in alunos:
            batch_op.add_column(sa.Column("consentimento_em", sa.DateTime(), nullable=True))
        if "consentimento_por_id" not in alunos:
            batch_op.add_column(sa.Column("consentimento_por_id", sa.Integer(), nullable=True))
        if "finalidade_tratamento" not in alunos:
            batch_op.add_column(sa.Column("finalidade_tratamento", sa.String(), nullable=True))
        if "dados_anonimizados" not in alunos:
            batch_op.add_column(
                sa.Column("dados_anonimizados", sa.Boolean(), nullable=False, server_default=sa.false())
            )

    docs = _cols("documentacoes")
    with op.batch_alter_table("documentacoes") as batch_op:
        if "criptografado" not in docs:
            batch_op.add_column(
                sa.Column("criptografado", sa.Boolean(), nullable=False, server_default=sa.false())
            )

    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "lgpd_auditoria" not in inspector.get_table_names():
        op.create_table(
            "lgpd_auditoria",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("usuario_id", sa.Integer(), nullable=True),
            sa.Column("acao", sa.String(), nullable=False),
            sa.Column("recurso", sa.String(), nullable=False),
            sa.Column("aluno_id", sa.Integer(), nullable=True),
            sa.Column("detalhes", sa.String(), nullable=True),
            sa.Column("criado_em", sa.DateTime(), nullable=False),
        )


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "lgpd_auditoria" in inspector.get_table_names():
        op.drop_table("lgpd_auditoria")

    docs = _cols("documentacoes")
    with op.batch_alter_table("documentacoes") as batch_op:
        if "criptografado" in docs:
            batch_op.drop_column("criptografado")

    alunos = _cols("alunos")
    with op.batch_alter_table("alunos") as batch_op:
        for col in (
            "dados_anonimizados",
            "finalidade_tratamento",
            "consentimento_por_id",
            "consentimento_em",
            "consentimento_lgpd",
        ):
            if col in alunos:
                batch_op.drop_column(col)

    usuarios = _cols("usuarios")
    with op.batch_alter_table("usuarios") as batch_op:
        for col in ("lgpd_politica_versao", "lgpd_aceitou_em"):
            if col in usuarios:
                batch_op.drop_column(col)
