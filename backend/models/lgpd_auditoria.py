from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String

from database.database import Base


class LgpdAuditoria(Base):
    __tablename__ = "lgpd_auditoria"

    id = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)
    acao = Column(String, nullable=False)
    recurso = Column(String, nullable=False)
    aluno_id = Column(Integer, ForeignKey("alunos.id"), nullable=True)
    detalhes = Column(String, nullable=True)
    criado_em = Column(DateTime, nullable=False)
