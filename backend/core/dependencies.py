from fastapi.security import OAuth2PasswordBearer
from core.auth import verify_token
from fastapi import Depends, HTTPException, Request
from models import Usuario, StatusUsuario, Cargo, Turma, Aluno, StatusAluno
from database import get_db
from sqlalchemy.orm import Session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# Endpoints liberados mesmo com primeiro acesso / LGPD pendente
_AUTH_GATE_ALLOW_SUFFIXES = (
    "/users/me",
    "/lgpd/politica",
    "/lgpd/consentimento",
)


def get_current_user(
    request: Request,
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
):
    try:
        payload = verify_token(token)
    except ValueError as error:
        raise HTTPException(status_code=401, detail=str(error))

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token inválido")

    user = db.query(Usuario).filter(Usuario.id == int(user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="Usuário não encontrado")

    if user.status == StatusUsuario.INATIVO:
        raise HTTPException(
            status_code=403,
            detail="Conta desativada. Contate o coordenador.",
        )

    path = request.url.path.rstrip("/") or "/"
    allow_pending = any(path.endswith(suffix) for suffix in _AUTH_GATE_ALLOW_SUFFIXES)
    method = request.method.upper()

    # PATCH /users/me liberado para redefinir senha no primeiro acesso
    if path.endswith("/users/me") and method == "PATCH":
        allow_pending = True

    if not allow_pending:
        from core.lgpd import precisa_aceitar_politica

        if bool(getattr(user, "primeiro_acesso", False)):
            raise HTTPException(
                status_code=403,
                detail="Redefina a senha no primeiro acesso antes de continuar.",
            )
        if precisa_aceitar_politica(
            getattr(user, "lgpd_politica_versao", None),
            getattr(user, "lgpd_aceitou_em", None),
        ):
            raise HTTPException(
                status_code=403,
                detail="Aceite a política de privacidade (LGPD) antes de continuar.",
            )

    return user


def require_admin(current_user: Usuario = Depends(get_current_user)):
    if current_user.cargo != Cargo.COORDENADOR:
        raise HTTPException(status_code=403, detail="Usuário não autorizado")
    return current_user


def require_super_admin(current_user: Usuario = Depends(get_current_user)):
    if current_user.cargo != Cargo.SUPER_ADMINISTRADOR:
        raise HTTPException(
            status_code=403,
            detail="Apenas Super-Administrador (Suporte/TI) pode executar esta ação",
        )
    return current_user


def require_gestor(current_user: Usuario = Depends(get_current_user)):
    if current_user.cargo not in (Cargo.COORDENADOR, Cargo.ACOMPANHANTE):
        raise HTTPException(status_code=403, detail="Usuário não autorizado")
    return current_user


def require_document_upload_permission(
    current_user: Usuario = Depends(get_current_user),
):
    if current_user.cargo not in (Cargo.COORDENADOR, Cargo.ACOMPANHANTE):
        raise HTTPException(status_code=403, detail="Usuário não autorizado")
    return current_user


def require_atendimento_permission(
    current_user: Usuario = Depends(get_current_user),
):
    if current_user.cargo not in (Cargo.COORDENADOR, Cargo.ACOMPANHANTE):
        raise HTTPException(status_code=403, detail="Usuário não autorizado")
    return current_user


def usuario_tem_acesso_turma(usuario: Usuario, turma_id: int, db: Session) -> bool:
    if usuario.cargo == Cargo.COORDENADOR:
        return True
    if usuario.cargo == Cargo.ACOMPANHANTE:
        turma = db.query(Turma).filter(Turma.id == turma_id).first()
        if not turma:
            return False
        aluno = db.query(Aluno).filter(Aluno.id == turma.aluno_id).first()
        return aluno is not None and aluno.acompanhante_id == usuario.id
    return False


def usuario_pode_registrar_em_turma(usuario: Usuario, turma_id: int, db: Session) -> bool:
    return usuario_tem_acesso_turma(usuario, turma_id, db)


def ids_alunos_visiveis_usuario(usuario: Usuario, db: Session) -> list[int] | None:
    if usuario.cargo == Cargo.COORDENADOR:
        return None
    if usuario.cargo == Cargo.ACOMPANHANTE:
        rows = (
            db.query(Aluno.id)
            .filter(
                Aluno.acompanhante_id == usuario.id,
                Aluno.status == StatusAluno.ATIVO,
            )
            .all()
        )
        return [row[0] for row in rows]
    return []


def require_professor_in_turma(
    turma_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    if not usuario_tem_acesso_turma(current_user, turma_id, db):
        raise HTTPException(
            status_code=403,
            detail="Sem acesso a esta turma",
        )
    return current_user


def usuario_pode_ver_prontuario(usuario: Usuario, aluno_id: int, db: Session) -> bool:
    if usuario.cargo == Cargo.COORDENADOR:
        return True
    if usuario.cargo == Cargo.ACOMPANHANTE:
        aluno = db.query(Aluno).filter(Aluno.id == aluno_id).first()
        return aluno is not None and aluno.acompanhante_id == usuario.id
    return False


def apply_prontuario_permissions(
    aluno_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    if not usuario_pode_ver_prontuario(current_user, aluno_id, db):
        raise HTTPException(
            status_code=403,
            detail="Sem permissão para visualizar este prontuário",
        )
    return current_user
