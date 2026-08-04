from core.config import LGPD_POLITICA_VERSAO
from core.lgpd import utcnow
from core.security import hash_password
from models import Usuario
from sqlalchemy.orm import Session
from database import engine

DEMO_COORD_SIAPE = "1234567"
DEMO_COORD_NOME = "Ana Paula Oliveira"
DEMO_COORD_EMAIL = "coordenacao.napne@ifms.edu.br"
DEMO_COORD_SENHA = "mudar123"


def _pronto_para_demo(usuario: Usuario) -> None:
    usuario.primeiro_acesso = False
    if usuario.lgpd_aceitou_em is None:
        usuario.lgpd_aceitou_em = utcnow()
        usuario.lgpd_politica_versao = LGPD_POLITICA_VERSAO


def create_initial_admin_script():
    db = Session(bind=engine)

    admin_exists = db.query(Usuario).filter(Usuario.cargo == "Coordenador").first()
    if admin_exists:
        # Migra identidade antiga de demo (pessoa real) para fictícia, se ainda estiver no banco
        if (
            admin_exists.siape == DEMO_COORD_SIAPE
            and (
                admin_exists.email == "eva.teles@ifms.edu.br"
                or admin_exists.nome == "Eva Maria Testa Teles"
            )
        ):
            admin_exists.nome = DEMO_COORD_NOME
            admin_exists.email = DEMO_COORD_EMAIL
            print(f"Coordenador de demo atualizado para {DEMO_COORD_NOME}")
        _pronto_para_demo(admin_exists)
        db.commit()
        db.close()
        return

    hash_pass = hash_password(DEMO_COORD_SENHA)

    coordenador = Usuario(
        siape=DEMO_COORD_SIAPE,
        nome=DEMO_COORD_NOME,
        email=DEMO_COORD_EMAIL,
        senha=hash_pass,
        cargo="Coordenador",
        status="Ativo",
        primeiro_acesso=False,
        lgpd_aceitou_em=utcnow(),
        lgpd_politica_versao=LGPD_POLITICA_VERSAO,
    )

    db.add(coordenador)
    db.commit()
    db.close()

    print(f"Coordenador criado: {DEMO_COORD_NOME} (SIAPE {DEMO_COORD_SIAPE})")
    return True
