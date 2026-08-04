from typing import Literal

from pydantic import BaseModel, Field, EmailStr, model_validator

from core.identifiers import is_valid_cpf_digits, only_digits


class UserCreate(BaseModel):
    siape: str | None = Field(default=None, min_length=7, max_length=7)
    cpf: str | None = None
    nome: str = Field(min_length=3)
    cargo: Literal["Acompanhante", "Agente"]
    email: EmailStr
    # Opcional: se omitida, o backend gera uma senha temporária
    senha: str | None = Field(default=None, min_length=8)

    @model_validator(mode="after")
    def require_siape_or_cpf(self):
        siape = (self.siape or "").strip() or None
        cpf_digits = only_digits(self.cpf) if self.cpf else ""
        cpf = cpf_digits or None

        if siape and len(siape) != 7:
            raise ValueError("SIAPE deve ter exatamente 7 dígitos")
        if cpf and not is_valid_cpf_digits(cpf):
            raise ValueError("CPF inválido")
        if not siape and not cpf:
            raise ValueError("Informe SIAPE ou CPF (acompanhantes externos podem usar só CPF)")

        self.siape = siape
        self.cpf = cpf
        return self


class CoordenadorTransferCreate(BaseModel):
    """Payload do Super-Admin para cadastrar/substituir o Coordenador do NAPNE."""

    siape: str = Field(min_length=7, max_length=7)
    nome: str = Field(min_length=3)
    email: EmailStr
    cpf: str | None = None
    senha: str | None = Field(default=None, min_length=8)
    desativar_atual: bool = True

    @model_validator(mode="after")
    def normalize(self):
        self.siape = (self.siape or "").strip()
        cpf_digits = only_digits(self.cpf) if self.cpf else ""
        if cpf_digits and not is_valid_cpf_digits(cpf_digits):
            raise ValueError("CPF inválido")
        self.cpf = cpf_digits or None
        return self


class UserUpdate(BaseModel):
    nome: str = Field(min_length=3)
    cargo: str
    email: EmailStr
    senha: str = Field(min_length=8)


class UserMeUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=3)
    email: EmailStr | None = None
    senha_atual: str | None = None
    nova_senha: str | None = Field(default=None, min_length=8)


class UserResponse(BaseModel):
    id: int
    siape: str | None = None
    cpf: str | None = None
    nome: str
    cargo: str
    email: EmailStr
    status: str
    primeiro_acesso: bool = False
