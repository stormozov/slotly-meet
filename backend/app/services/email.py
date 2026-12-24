import smtplib
import zoneinfo
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.core.config import settings


class EmailService:
    def __init__(self):
        self.host = settings.smtp_host
        self.port = settings.smtp_port
        self.user = settings.smtp_user
        self.password = settings.smtp_password
        self.sender = settings.smtp_from

    def _send(self, to: str, subject: str, html: str) -> bool:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.sender
            msg["To"] = to
            msg.attach(MIMEText(html, "html"))

            with smtplib.SMTP(self.host, self.port) as server:
                if self.user:
                    server.login(self.user, self.password)
                server.sendmail(self.sender, [to], msg.as_string())
            return True
        except Exception:
            return False

    def _format_datetime(self, dt: datetime, timezone: str) -> tuple[str, str]:
        tz = zoneinfo.ZoneInfo(timezone)
        local = dt.astimezone(tz)
        date_str = local.strftime("%d.%m.%Y")
        time_str = local.strftime("%H:%M")
        return date_str, time_str

    def send_booking_confirmation(
        self,
        to: str,
        client_name: str,
        specialist_name: str,
        start_utc: datetime,
        end_utc: datetime,
        timezone: str,
        booking_uid: str,
    ) -> bool:
        date_str, start_time = self._format_datetime(start_utc, timezone)
        _, end_time = self._format_datetime(end_utc, timezone)
        cancel_url = f"{settings.frontend_url}/cancel/{booking_uid}"

        html = f"""
        <html>
        <body>
            <h2>🗓 Ваша встреча с {specialist_name} подтверждена</h2>
            <p>Здравствуйте, {client_name}!</p>
            <p>Вы успешно забронировали время для встречи.</p>
            <ul>
                <li>Специалист: {specialist_name}</li>
                <li>Дата: {date_str}</li>
                <li>Время: {start_time} – {end_time}</li>
            </ul>
            <p><a href="{cancel_url}">Управлять бронированием и отменить встречу</a></p>
        </body>
        </html>
        """
        return self._send(to, f"🗓 Ваша встреча с {specialist_name} подтверждена", html)

    def send_booking_notification_to_specialist(
        self,
        to: str,
        specialist_name: str,
        client_name: str,
        client_email: str,
        start_utc: datetime,
        end_utc: datetime,
        timezone: str,
    ) -> bool:
        date_str, start_time = self._format_datetime(start_utc, timezone)
        _, end_time = self._format_datetime(end_utc, timezone)

        html = f"""
        <html>
        <body>
            <h2>🟢 Новая запись на встречу: {date_str} в {start_time}</h2>
            <p>Здравствуйте, {specialist_name}!</p>
            <ul>
                <li>Клиент: {client_name}</li>
                <li>Email: {client_email}</li>
                <li>Дата: {date_str}</li>
                <li>Время: {start_time} – {end_time}</li>
            </ul>
        </body>
        </html>
        """
        return self._send(
            to, f"🟢 Новая запись на встречу: {date_str} в {start_time}", html
        )

    def send_cancellation_notification(
        self,
        to: str,
        specialist_name: str,
        client_name: str,
        start_utc: datetime,
        end_utc: datetime,
        timezone: str,
        cancel_reason: str | None = None,
    ) -> bool:
        date_str, start_time = self._format_datetime(start_utc, timezone)
        _, end_time = self._format_datetime(end_utc, timezone)
        reason = cancel_reason or "Не указана"

        html = f"""
        <html>
        <body>
            <h2>❌ Встреча {date_str} отменена</h2>
            <p>Информируем вас о том, что запланированная встреча была отменена.</p>
            <ul>
                <li>Участники: {specialist_name} и {client_name}</li>
                <li>Дата: {date_str}</li>
                <li>Время: {start_time} – {end_time}</li>
                <li>Причина: {reason}</li>
            </ul>
        </body>
        </html>
        """
        return self._send(to, f"❌ Встреча {date_str} отменена", html)


email_service = EmailService()
