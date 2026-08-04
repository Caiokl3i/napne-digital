"""Geração de PDF de ATA de atendimento com selo de autenticação digital."""
from __future__ import annotations

from datetime import datetime
from io import BytesIO
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors
from sqlalchemy.orm import Session

from core.ata_signature import build_ata_canonical, compute_ata_seal, format_seal_display
from core.dependencies import ids_alunos_visiveis_usuario
from models import Aluno, Atendimento, Usuario
from utils import error_message


def _register_font() -> str:
    candidates = [
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path(r"C:\Windows\Fonts\calibri.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    ]
    for path in candidates:
        if path.exists():
            try:
                pdfmetrics.registerFont(TTFont("AtaFont", str(path)))
                return "AtaFont"
            except Exception:
                continue
    return "Helvetica"


def _escape(text: str) -> str:
    return (
        (text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def export_ata_pdf_service(atendimento_id: int, usuario: Usuario, db: Session):
    atendimento = db.query(Atendimento).filter(Atendimento.id == atendimento_id).first()
    if not atendimento:
        return error_message("Atendimento não encontrado", 404)

    ids_visiveis = ids_alunos_visiveis_usuario(usuario, db)
    if ids_visiveis is not None and atendimento.aluno_id not in ids_visiveis:
        return error_message("Sem permissão para exportar esta ATA", 403)

    aluno = db.query(Aluno).filter(Aluno.id == atendimento.aluno_id).first()
    autor = db.query(Usuario).filter(Usuario.id == atendimento.usuario_id).first()
    if not aluno or not autor:
        return error_message("Dados incompletos para gerar a ATA", 400)

    descricao = (atendimento.descricao or "").strip()
    if len(descricao) < 3:
        return error_message("A ATA precisa ter conteúdo antes da exportação", 400)

    autor_id = autor.siape or autor.cpf or autor.email or str(autor.id)
    canonical = build_ata_canonical(
        atendimento_id=atendimento.id,
        aluno_id=aluno.id,
        usuario_id=autor.id,
        tipo=atendimento.tipo or "",
        descricao=descricao,
        data_atendimento=atendimento.data_solicitacao,
        autor_identificador=str(autor_id),
    )
    seal = compute_ata_seal(canonical)
    seal_short = format_seal_display(seal)
    emitido_em = datetime.now().strftime("%d/%m/%Y %H:%M")

    buffer = BytesIO()
    font_name = _register_font()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"ATA Atendimento #{atendimento.id}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AtaTitle",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=16,
        spaceAfter=8,
        textColor=colors.HexColor("#0D1C36"),
    )
    subtitle_style = ParagraphStyle(
        "AtaSubtitle",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=14,
    )
    body_style = ParagraphStyle(
        "AtaBody",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=11,
        leading=16,
        spaceAfter=8,
    )
    label_style = ParagraphStyle(
        "AtaLabel",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=9,
        textColor=colors.HexColor("#6B7280"),
    )
    mono_style = ParagraphStyle(
        "AtaMono",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#111827"),
    )

    data_fmt = (
        atendimento.data_solicitacao.strftime("%d/%m/%Y")
        if atendimento.data_solicitacao
        else "—"
    )
    author_cargo = autor.cargo.value if hasattr(autor.cargo, "value") else str(autor.cargo)

    story = [
        Paragraph("NAPNE Digital — Ata de Atendimento", title_style),
        Paragraph(
            "Documento oficial com selo de autenticação digital (HMAC-SHA256).",
            subtitle_style,
        ),
        Paragraph(f"<b>Aluno:</b> {_escape(aluno.nome)}", body_style),
        Paragraph(f"<b>Matrícula:</b> {_escape(aluno.matricula)}", body_style),
        Paragraph(f"<b>Tipo:</b> {_escape(atendimento.tipo or '—')}", body_style),
        Paragraph(f"<b>Data do atendimento:</b> {data_fmt}", body_style),
        Paragraph(
            f"<b>Registrado por:</b> {_escape(autor.nome)} ({_escape(author_cargo)})",
            body_style,
        ),
        Spacer(1, 0.4 * cm),
        Paragraph("<b>Conteúdo da ATA</b>", body_style),
        Paragraph(_escape(descricao).replace("\n", "<br/>"), body_style),
        Spacer(1, 0.8 * cm),
    ]

    seal_table = Table(
        [
            [Paragraph("<b>SELO DE AUTENTICAÇÃO DIGITAL</b>", label_style)],
            [Paragraph(f"Código: <b>{seal_short}</b>", body_style)],
            [Paragraph(f"Hash completo (SHA-256/HMAC): {_escape(seal)}", mono_style)],
            [
                Paragraph(
                    f"Emitido em {emitido_em}. Qualquer alteração no texto da ATA "
                    "invalida este selo quando recalculado pelo sistema.",
                    mono_style,
                )
            ],
        ],
        colWidths=[16 * cm],
    )
    seal_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#0E9A8C")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E6FFE7")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(seal_table)
    story.append(Spacer(1, 0.5 * cm))
    story.append(
        Paragraph(
            "IFMS — Câmpus Três Lagoas · Núcleo de Atendimento às Pessoas com "
            "Necessidades Educacionais Específicas (NAPNE).",
            label_style,
        )
    )

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()

    filename = f"ata-atendimento-{atendimento.id}.pdf"
    return {
        "pdf_bytes": pdf_bytes,
        "filename": filename,
        "selo": seal,
        "selo_curto": seal_short,
    }


def get_ata_selo_service(atendimento_id: int, usuario: Usuario, db: Session):
    atendimento = db.query(Atendimento).filter(Atendimento.id == atendimento_id).first()
    if not atendimento:
        return error_message("Atendimento não encontrado", 404)

    ids_visiveis = ids_alunos_visiveis_usuario(usuario, db)
    if ids_visiveis is not None and atendimento.aluno_id not in ids_visiveis:
        return error_message("Sem permissão para consultar o selo desta ATA", 403)

    aluno = db.query(Aluno).filter(Aluno.id == atendimento.aluno_id).first()
    autor = db.query(Usuario).filter(Usuario.id == atendimento.usuario_id).first()
    if not aluno or not autor:
        return error_message("Dados incompletos", 400)

    descricao = (atendimento.descricao or "").strip()
    if len(descricao) < 3:
        return error_message("A ATA ainda não possui conteúdo suficiente", 400)

    autor_id = autor.siape or autor.cpf or autor.email or str(autor.id)
    canonical = build_ata_canonical(
        atendimento_id=atendimento.id,
        aluno_id=aluno.id,
        usuario_id=autor.id,
        tipo=atendimento.tipo or "",
        descricao=descricao,
        data_atendimento=atendimento.data_solicitacao,
        autor_identificador=str(autor_id),
    )
    seal = compute_ata_seal(canonical)
    from utils import success_message

    return success_message(
        data={
            "atendimento_id": atendimento.id,
            "algoritmo": "HMAC-SHA256",
            "selo": seal,
            "selo_curto": format_seal_display(seal),
            "autor": autor.nome,
            "aluno": aluno.nome,
        },
        message="Selo da ATA calculado com sucesso",
    )
