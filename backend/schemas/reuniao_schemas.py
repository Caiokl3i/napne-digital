from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


RecorrenciaTipo = Literal["nenhuma", "diaria", "semanal", "quinzenal", "mensal"]


class ReuniaoCreate(BaseModel):
    turma_id: int
    titulo: str = Field(min_length=3)
    descricao: str | None = None
    data_reuniao: date
    horario_inicio: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    horario_fim: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    responsavel_id: int | None = None
    recorrencia: RecorrenciaTipo = "nenhuma"
    # Total de ocorrências incluindo a data inicial (máx. 24)
    recorrencia_quantidade: int = Field(default=1, ge=1, le=24)

    @model_validator(mode="after")
    def normalize_recorrencia(self):
        if self.recorrencia == "nenhuma":
            self.recorrencia_quantidade = 1
        elif self.recorrencia_quantidade < 2:
            # Com recorrência, gera ao menos 2 ocorrências por padrão
            self.recorrencia_quantidade = 2
        return self


class ReuniaoUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=3)
    descricao: str | None = None
    data_reuniao: date | None = None
    horario_inicio: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    horario_fim: str | None = Field(default=None, pattern=r"^\d{2}:\d{2}$")
    status: str | None = None
    responsavel_id: int | None = None


class ReuniaoResponse(BaseModel):
    id: int
    turma_id: int
    aluno_id: int | None
    titulo: str
    descricao: str | None
    data_reuniao: date
    horario_inicio: str
    horario_fim: str
    status: str
    usuario_id: int
