from dotenv import load_dotenv
import os

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
)

_DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173,"
    "http://127.0.0.1:5173,"
    "http://localhost:3000,"
    "http://127.0.0.1:3000"
)

def _parse_cors_origins(raw: str) -> list[str]:
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


CORS_ORIGINS = _parse_cors_origins(
    os.getenv("CORS_ORIGINS", _DEFAULT_CORS_ORIGINS)
)

APP_HOST = os.getenv("APP_HOST", "127.0.0.1")
APP_PORT = int(os.getenv("APP_PORT", 8000))


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "sim"}


# SMTP / notificações por e-mail
SMTP_ENABLED = _env_bool("SMTP_ENABLED", False)
# Quando SMTP real está off, imprime o conteúdo no console (útil em demos locais)
SMTP_CONSOLE = _env_bool("SMTP_CONSOLE", True)
SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "").strip()
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", "").strip()
SMTP_FROM_NAME = os.getenv("SMTP_FROM_NAME", "NAPNE Digital").strip() or "NAPNE Digital"
SMTP_USE_TLS = _env_bool("SMTP_USE_TLS", True)

# LGPD
LGPD_POLITICA_VERSAO = os.getenv("LGPD_POLITICA_VERSAO", "1.0").strip() or "1.0"
LGPD_DOC_ENCRYPTION = _env_bool("LGPD_DOC_ENCRYPTION", True)

# Seed de demonstração no startup (idempotente; não sobrescreve dados existentes)
SEED_DEMO = _env_bool("SEED_DEMO", False)

