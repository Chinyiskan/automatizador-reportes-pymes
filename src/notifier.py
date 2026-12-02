"""Envío automático de reportes por Correo Electrónico (SMTP) y Telegram Bot API."""

import os
import smtplib
from email.message import EmailMessage
from pathlib import Path
import requests


def format_summary_text(audit: dict, company_name: str) -> str:
    return (
        f"Reporte Consolidado de Ventas - {company_name}\n"
        f"Periodo: {audit['fecha_inicio']} al {audit['fecha_fin']}\n"
        f"- Ingresos totales: ${audit['ingresos_totales']:,.0f}\n"
        f"- Facturas válidas: {audit['registros_validos_finales']:,}\n"
        f"- Unidades vendidas: {audit['unidades_totales']:,}\n"
        f"- Ticket promedio: ${audit['ticket_promedio']:,.0f}\n"
        f"- Duplicados eliminados: {audit['duplicados_eliminados']} | "
        f"Anulados excluidos: {audit['pedidos_anulados_excluidos']}"
    )


def send_email_report(attachments: list[Path], audit: dict, company_name: str) -> None:
    """Envía el resumen y los archivos adjuntos (Excel y PDF) por SMTP."""
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASSWORD")
    recipient = os.getenv("EMAIL_TO")

    if not all([host, user, password, recipient]):
        raise ValueError("Faltan variables SMTP en el archivo .env (SMTP_HOST, SMTP_USER, SMTP_PASSWORD, EMAIL_TO).")

    msg = EmailMessage()
    msg["Subject"] = f"Reporte Consolidado de Ventas ({audit['fecha_inicio']} a {audit['fecha_fin']}) - {company_name}"
    msg["From"] = user
    msg["To"] = recipient
    msg.set_content(format_summary_text(audit, company_name))

    for file_path in attachments:
        file_path = Path(file_path)
        maintype = "application"
        subtype = "pdf" if file_path.suffix.lower() == ".pdf" else "vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        msg.add_attachment(file_path.read_bytes(), maintype=maintype, subtype=subtype, filename=file_path.name)

    with smtplib.SMTP(host, port) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)


def send_telegram_report(attachments: list[Path], audit: dict, company_name: str) -> None:
    """Envía el resumen ejecutivo y adjunta el Excel y PDF mediante Telegram Bot API."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not all([token, chat_id]):
        raise ValueError("Faltan variables de Telegram en el archivo .env (TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID).")

    base_url = f"https://api.telegram.org/bot{token}"
    resp = requests.post(
        f"{base_url}/sendMessage",
        data={"chat_id": chat_id, "text": format_summary_text(audit, company_name)},
        timeout=30,
    )
    resp.raise_for_status()

    for file_path in attachments:
        file_path = Path(file_path)
        with file_path.open("rb") as f:
            doc_resp = requests.post(
                f"{base_url}/sendDocument",
                data={"chat_id": chat_id, "caption": f"Adjunto: {file_path.name}"},
                files={"document": (file_path.name, f)},
                timeout=60,
            )
            doc_resp.raise_for_status()
