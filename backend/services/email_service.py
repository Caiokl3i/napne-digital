"""Notificações por e-mail (SMTP) — best-effort, não bloqueia o fluxo pedagógico."""

from __future__ import annotations

import logging
import smtplib
import ssl
from dataclasses import dataclass, field
from datetime import date, time
from email.message import EmailMessage
from typing import Iterable

from sqlalchemy.orm import Session

from core import config
from models import Aluno, Cargo, Responsavel, StatusUsuario, Usuario

logger = logging.getLogger(__name__)


@dataclass
class EmailSendResult:
    status: str  # sent | console | disabled | partial | failed | skipped
    destinatarios: list[str] = field(default_factory=list)
    enviados: int = 0
    erros: list[str] = field(default_factory=list)
    assunto: str | None = None

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "destinatarios": self.destinatarios,
            "enviados": self.enviados,
            "erros": self.erros,
            "assunto": self.assunto,
        }


def _smtp_ready() -> bool:
    return bool(config.SMTP_ENABLED and config.SMTP_HOST and config.SMTP_FROM)


def _normalize_emails(values: Iterable[str | None]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        email = (value or "").strip().lower()
        if not email or "@" not in email:
            continue
        if email in seen:
            continue
        seen.add(email)
        result.append(email)
    return result


def _build_message(*, to_address: str, subject: str, body: str) -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = f"{config.SMTP_FROM_NAME} <{config.SMTP_FROM}>"
    msg["To"] = to_address
    msg.set_content(body)
    return msg


def _deliver(to_addresses: list[str], subject: str, body: str) -> EmailSendResult:
    if not to_addresses:
        return EmailSendResult(status="skipped", assunto=subject)

    if _smtp_ready():
        enviados = 0
        erros: list[str] = []
        try:
            context = ssl.create_default_context()
            with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=20) as server:
                if config.SMTP_USE_TLS:
                    server.starttls(context=context)
                if config.SMTP_USER:
                    server.login(config.SMTP_USER, config.SMTP_PASSWORD)
                for address in to_addresses:
                    try:
                        server.send_message(_build_message(to_address=address, subject=subject, body=body))
                        enviados += 1
                    except Exception as exc:  # noqa: BLE001 — best-effort por destinatário
                        erros.append(f"{address}: {exc}")
                        logger.warning("Falha ao enviar e-mail para %s: %s", address, exc)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Falha na conexão SMTP")
            return EmailSendResult(
                status="failed",
                destinatarios=to_addresses,
                enviados=0,
                erros=[str(exc)],
                assunto=subject,
            )

        if enviados == 0:
            status = "failed"
        elif erros:
            status = "partial"
        else:
            status = "sent"
        return EmailSendResult(
            status=status,
            destinatarios=to_addresses,
            enviados=enviados,
            erros=erros,
            assunto=subject,
        )

    if config.SMTP_CONSOLE:
        for address in to_addresses:
            logger.info(
                "[SMTP_CONSOLE] Para: %s | Assunto: %s\n%s",
                address,
                subject,
                body,
            )
            print(f"\n===== [NAPNE E-MAIL CONSOLE] =====\nPara: {address}\nAssunto: {subject}\n{body}\n===============================\n")
        return EmailSendResult(
            status="console",
            destinatarios=to_addresses,
            enviados=len(to_addresses),
            assunto=subject,
        )

    return EmailSendResult(
        status="disabled",
        destinatarios=to_addresses,
        enviados=0,
        assunto=subject,
    )


def _emails_coordenadores(db: Session) -> list[str]:
    rows = (
        db.query(Usuario.email)
        .filter(
            Usuario.cargo == Cargo.COORDENADOR,
            Usuario.status == StatusUsuario.ATIVO,
        )
        .all()
    )
    return [row[0] for row in rows if row[0]]


def _email_responsavel_legal(aluno: Aluno, db: Session) -> str | None:
    if not aluno.responsavel_id:
        return None
    responsavel = db.query(Responsavel).filter(Responsavel.id == aluno.responsavel_id).first()
    return responsavel.email if responsavel else None


def _fmt_date(value: date) -> str:
    return value.strftime("%d/%m/%Y")


def _fmt_time(value: time) -> str:
    return value.strftime("%H:%M")


def notify_reuniao_agendada(
    *,
    db: Session,
    aluno: Aluno,
    responsavel: Usuario | None,
    agendado_por: Usuario,
    tipo: str,
    descricao: str | None,
    datas: list[date],
    horario_inicio: time,
    horario_fim: time,
) -> EmailSendResult:
    destinatarios = _normalize_emails(
        [
            responsavel.email if responsavel else None,
            agendado_por.email,
            _email_responsavel_legal(aluno, db),
            *_emails_coordenadores(db),
        ]
    )

    datas_txt = ", ".join(_fmt_date(d) for d in datas)
    ocorrencias = len(datas)
    subject = f"[NAPNE] Reunião agendada — {aluno.nome}"
    body = (
        f"Olá,\n\n"
        f"Uma reunião foi agendada no NAPNE Digital.\n\n"
        f"Aluno: {aluno.nome} (matrícula {aluno.matricula})\n"
        f"Tipo: {tipo}\n"
        f"Data(s): {datas_txt}\n"
        f"Horário: {_fmt_time(horario_inicio)} – {_fmt_time(horario_fim)}\n"
        f"Ocorrências: {ocorrencias}\n"
        f"Responsável: {responsavel.nome if responsavel else '—'}\n"
        f"Agendado por: {agendado_por.nome}\n"
    )
    if descricao:
        body += f"\nObservações:\n{descricao}\n"
    body += (
        "\nEste é um aviso automático do NAPNE Digital (IFMS — Câmpus Três Lagoas).\n"
        "Não responda a este e-mail.\n"
    )
    return _deliver(destinatarios, subject, body)


def notify_atendimento_registrado(
    *,
    db: Session,
    aluno: Aluno,
    responsavel: Usuario | None,
    registrado_por: Usuario,
    tipo: str,
    descricao: str | None,
    data_atendimento: date,
) -> EmailSendResult:
    destinatarios = _normalize_emails(
        [
            responsavel.email if responsavel else None,
            registrado_por.email,
            _email_responsavel_legal(aluno, db),
            *_emails_coordenadores(db),
        ]
    )

    subject = f"[NAPNE] Atendimento registrado — {aluno.nome}"
    body = (
        f"Olá,\n\n"
        f"Um atendimento foi registrado no NAPNE Digital.\n\n"
        f"Aluno: {aluno.nome} (matrícula {aluno.matricula})\n"
        f"Tipo: {tipo}\n"
        f"Data: {_fmt_date(data_atendimento)}\n"
        f"Responsável: {responsavel.nome if responsavel else '—'}\n"
        f"Registrado por: {registrado_por.nome}\n"
    )
    if descricao:
        body += f"\nDescrição:\n{descricao}\n"
    body += (
        "\nEste é um aviso automático do NAPNE Digital (IFMS — Câmpus Três Lagoas).\n"
        "Não responda a este e-mail.\n"
    )
    return _deliver(destinatarios, subject, body)
