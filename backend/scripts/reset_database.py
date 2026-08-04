"""Remove todos os dados e recria o ambiente de demonstração completo."""
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import text

from database import engine
from scripts.seed_demo_data import seed_demo_data


def reset_database(*, with_seed: bool = True) -> None:
    with engine.begin() as conn:
        tables = [
            "lgpd_auditoria",
            "solicitacoes",
            "reunioes",
            "ocorrencias",
            "atendimentos",
            "documentacoes",
            "professor_turmas",
            "turmas",
            "alunos",
            "responsaveis",
            "usuarios",
        ]
        conn.execute(text("PRAGMA foreign_keys = OFF"))
        for table in tables:
            try:
                conn.execute(text(f"DELETE FROM {table}"))
            except Exception:
                # Tabela pode não existir em DBs antigos
                pass
        conn.execute(text("PRAGMA foreign_keys = ON"))

    print("Banco limpo.")
    if with_seed:
        seed_demo_data(force=True)
    else:
        from scripts.create_initial_admin import create_initial_admin_script
        from scripts.create_super_admin import create_super_admin_script

        create_initial_admin_script()
        create_super_admin_script()
        print("Usuários admin recriados (sem dados pedagógicos).")


if __name__ == "__main__":
    reset_database(with_seed=True)
