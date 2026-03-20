import smtplib
from email.message import EmailMessage
from typing import Any


class SMTPEmailTool:
    """Tool simples para envio de email via SMTP."""

    name = "smtp_email"
    description = "Envia email usando SMTP com payload estruturado."

    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        sender_email: str,
        use_tls: bool = True,
        dry_run: bool = True,
    ) -> None:
        self._smtp_host = smtp_host
        self._smtp_port = smtp_port
        self._smtp_user = smtp_user
        self._smtp_password = smtp_password
        self._sender_email = sender_email
        self._use_tls = use_tls
        self._dry_run = dry_run

    def invoke(self, input: Any) -> dict[str, Any]:
        """Envia email e retorna metadados mínimos da execução."""
        payload = input if isinstance(input, dict) else {}
        recipient = (payload.get("to") or "").strip()
        subject = (payload.get("subject") or "").strip()
        body = (payload.get("body") or "").strip()

        if not recipient or not subject or not body:
            raise ValueError("Payload inválido para SMTP tool.")

        if self._dry_run:
            return {
                "status": "dry_run",
                "to": recipient,
                "subject": subject,
                "message": "Dry run ativo: email não foi enviado.",
            }

        msg = EmailMessage()
        msg["From"] = self._sender_email
        msg["To"] = recipient
        msg["Subject"] = subject
        msg.set_content(body)

        with smtplib.SMTP(self._smtp_host, self._smtp_port, timeout=15) as server:
            if self._use_tls:
                server.starttls()
            if self._smtp_user:
                server.login(self._smtp_user, self._smtp_password)
            server.send_message(msg)

        return {
            "status": "sent",
            "to": recipient,
            "subject": subject,
            "message": "Email enviado com sucesso.",
        }
