import csv
import html
import logging
import smtplib
from email.message import EmailMessage
from io import StringIO

from app.config import settings

log = logging.getLogger(__name__)


def send_event_registration_email(
    *,
    to_addr: str,
    user_display: str,
    event_title: str,
    event_location: str,
    start_human: str,
    organizer_name: str,
    extra_notes: str = "",
) -> None:
    subject = f"Вы записаны: {event_title}"
    body = (
        f"Здравствуйте, {user_display}!\n\n"
        f"Спасибо, что решили прийти на мероприятие «{event_title}».\n"
        f"Организатор: {organizer_name}.\n\n"
        f"Когда: {start_human}\n"
        f"Адрес / место: {event_location}\n"
    )
    if extra_notes:
        body += f"\nДополнительно:\n{extra_notes}\n"
    body += (
        "\n---\n"
        "Это автоматическое письмо сервиса EventBridge.\n"
        "Если вы не записывались, просто проигнорируйте сообщение.\n"
    )
    _send_plain_mail(to_addr, subject, body)


def send_organizer_guest_list_email(
    *,
    to_addr: str,
    organizer_display: str,
    event_title: str,
    event_id: int,
    guests: list[tuple[str, str, str]],
) -> None:
    """Письмо организатору: список гостей в теле (plain + HTML) и вложение CSV."""
    subject = f"Гости: «{event_title}»"
    lines = [
        f"Здравствуйте, {organizer_display}!",
        "",
        f"Список записавшихся на «{event_title}» (всего: {len(guests)}).",
        "Та же таблица во вложении guests.csv.",
        "",
    ]
    if not guests:
        lines.append("Пока никто не записался.")
    else:
        lines.append("Имя | Почта | Записан")
        for username, email_addr, registered_iso in guests:
            lines.append(f"{username} | {email_addr} | {registered_iso}")
    lines.extend(
        [
            "",
            "---",
            "EventBridge — автоматическое письмо.",
        ]
    )
    plain = "\n".join(lines)

    rows_html = []
    for username, email_addr, registered_iso in guests:
        rows_html.append(
            "<tr>"
            f"<td>{html.escape(username)}</td>"
            f"<td>{html.escape(email_addr)}</td>"
            f"<td>{html.escape(registered_iso)}</td>"
            "</tr>"
        )
    if not rows_html:
        rows_html.append('<tr><td colspan="3" style="padding:8px;">Пока никто не записался.</td></tr>')

    html_body = (
        "<!DOCTYPE html><html><head><meta charset=\"utf-8\"></head><body>"
        f"<p>Здравствуйте, {html.escape(organizer_display)}!</p>"
        f"<p>Событие: <strong>{html.escape(event_title)}</strong> (id {event_id}). "
        f"Записей: <strong>{len(guests)}</strong>.</p>"
        "<table style=\"border-collapse:collapse;width:100%;max-width:640px\">"
        "<thead><tr>"
        "<th style=\"border:1px solid #ccc;padding:8px;text-align:left\">Имя</th>"
        "<th style=\"border:1px solid #ccc;padding:8px;text-align:left\">Почта</th>"
        "<th style=\"border:1px solid #ccc;padding:8px;text-align:left\">Записан (UTC)</th>"
        "</tr></thead><tbody>"
        + "".join(rows_html)
        + "</tbody></table>"
        "<p style=\"margin-top:16px;color:#666;font-size:12px\">"
        "Во вложении — тот же список в CSV для Excel / Google Таблиц."
        "</p></body></html>"
    )

    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(["username", "email", "registered_at"])
    for username, email_addr, registered_iso in guests:
        w.writerow([username, email_addr, registered_iso])
    csv_bytes = ("\ufeff" + buf.getvalue()).encode("utf-8")
    filename = f"guests-{event_id}.csv"

    _send_multipart_mail(
        to_addr=to_addr,
        subject=subject,
        plain_body=plain,
        html_body=html_body,
        attachments=[(filename, "text/csv", csv_bytes)],
    )


def _send_plain_mail(to_addr: str, subject: str, body: str) -> None:
    if not settings.smtp_host:
        log.info("Письмо не отправлено\nКому: %s\nТема: %s\n%s", to_addr, subject, body)
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.mail_from
    msg["To"] = to_addr
    msg.set_content(body, subtype="plain", charset="utf-8")

    _smtp_send_message(msg, to_addr)


def _send_multipart_mail(
    *,
    to_addr: str,
    subject: str,
    plain_body: str,
    html_body: str,
    attachments: list[tuple[str, str, bytes]],
) -> None:
    if not settings.smtp_host:
        log.info(
            "Письмо не отправлено\nКому: %s\nТема: %s\n%s",
            to_addr,
            subject,
            plain_body[:2000],
        )
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = settings.mail_from
    msg["To"] = to_addr
    msg.set_content(plain_body, subtype="plain", charset="utf-8")
    msg.add_alternative(html_body, subtype="html", charset="utf-8")

    for filename, mime, raw in attachments:
        maintype, _, subtype = mime.partition("/")
        if not subtype:
            maintype, subtype = "application", "octet-stream"
        msg.add_attachment(
            raw,
            maintype=maintype,
            subtype=subtype,
            filename=filename,
        )

    _smtp_send_message(msg, to_addr)


def _smtp_send_message(msg: EmailMessage, to_addr: str) -> None:
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as smtp:
        if settings.smtp_user:
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg, from_addr=settings.mail_from, to_addrs=[to_addr])
