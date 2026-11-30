from pathlib import Path

from fief import models
from fief.repositories.email_template import EmailTemplateRepository
from fief.services.email_template.types import EmailTemplateType


class EmailTemplateInitializer:
    def __init__(self, repository: EmailTemplateRepository):
        self.repository = repository
        self.templates_dir = Path(__file__).parent / "templates"

    async def init_templates(self):
        default_templates = (
            (EmailTemplateType.BASE, "", "base.html"),
            (EmailTemplateType.WELCOME, "Welcome to {{ tenant.name }}", "welcome.html"),
            (
                EmailTemplateType.VERIFY_EMAIL,
                "Verify your email for your {{ tenant.name }}'s account",
                "verify_email.html",
            ),
            (
                EmailTemplateType.FORGOT_PASSWORD,
                "Reset your {{ tenant.name }}'s password",
                "forgot_password.html",
            ),
        )
        for type, subject, filename in default_templates:
            if await self.repository.get_by_type(type) is None:
                await self.repository.create(
                    models.EmailTemplate(
                        type=type,
                        subject=subject,
                        content=self._load_template(filename),
                    )
                )

    def _load_template(self, name: str) -> str:
        return (self.templates_dir / name).read_text(encoding="utf-8")