from pydantic import BaseModel, Field
from typing import Optional
from datetime import date

from core.niveis_ensino import DEFAULT_NIVEL_ENSINO

class AlunoCreate(BaseModel):
    matricula: str
    nome: str
    data_nascimento: date
    cpf: str
    telefone: Optional[str] = None
    nivel_ensino: str = Field(default=DEFAULT_NIVEL_ENSINO)
    curso: str
    ano: str
    necessidade_especial: str
    cid: str
    observacao: Optional[str] = None
    responsavel_id: Optional[int] = None
    acompanhante_id: Optional[int] = None
    consentimento_lgpd: bool = False
    finalidade_tratamento: Optional[str] = None


class AlunoUpdate(BaseModel):
    matricula: Optional[str] = None
    nome: Optional[str] = None
    data_nascimento: Optional[date] = None
    cpf: Optional[str] = None
    telefone: Optional[str] = None
    nivel_ensino: Optional[str] = None
    curso: Optional[str] = None
    ano: Optional[str] = None
    necessidade_especial: Optional[str] = None
    cid: Optional[str] = None
    observacao: Optional[str] = None
    status: Optional[str] = None
    responsavel_id: Optional[int] = None
    acompanhante_id: Optional[int] = None
    consentimento_lgpd: Optional[bool] = None
    finalidade_tratamento: Optional[str] = None

class AlunoResponse(BaseModel):
    id: int
    matricula: str
    nome: str
    data_nascimento: date
    cpf: str
    telefone: Optional[str]
    nivel_ensino: str
    curso: str
    ano: str
    necessidade_especial: str
    cid: str
    observacao: Optional[str]
    status: str
    responsavel_id: Optional[int]
    acompanhante_id: Optional[int] = None
    acompanhante_nome: Optional[str] = None

    class Config:
        from_attributes = True
