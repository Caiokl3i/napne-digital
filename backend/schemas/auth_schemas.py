from pydantic import BaseModel, Field, model_validator


class authRequest(BaseModel):
    """Login com SIAPE, e-mail institucional ou CPF (+ senha)."""

    identificador: str | None = Field(default=None, min_length=3)
    siape: str | None = Field(default=None, min_length=3)  # compatibilidade
    senha: str = Field(min_length=8)

    @model_validator(mode="after")
    def require_identifier(self):
        if not (self.identificador or self.siape):
            raise ValueError("Informe SIAPE, e-mail ou CPF para autenticação")
        return self

    def resolved_identifier(self) -> str:
        return (self.identificador or self.siape or "").strip()
