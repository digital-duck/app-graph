from typing import TYPE_CHECKING, Literal, overload

import jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment

from fief.services.email_template.types import EmailTemplateType

if TYPE_CHECKING:
    from fief.models import EmailTemplate
    from fief.repositories import EmailTemplateRepository
    from fief.services.email_template.contexts import (
        EmailContext,
        ForgotPasswordContext,
        VerifyEmailContext,
        WelcomeContext,
    )


def _templates_list_to_map(
    templates: list["EmailTemplate"],
) -> dict[EmailTemplateType, "EmailTemplate"]:
    return {template.type: template for template in templates}


class EmailTemplateLoader:
    def __init__(
        self,
        templates: list["EmailTemplate"],
        *,
        templates_overrides: dict[EmailTemplateType, "EmailTemplate"] | None = None,
    ):
        self.templates_map = _templates_list_to_map(templates)
        if templates_overrides is not None:
            self.templates_map.update(templates_overrides)

    def __call__(self, name: str) -> str:
        return self.templates_map[EmailTemplateType(name)].content


class EmailTemplateRenderer:
    def __init__(
        self,
        repository: "EmailTemplateRepository",
        *,
        templates_overrides: dict[EmailTemplateType, "EmailTemplate"] | None = None,
    ):
        self.repository = repository
        self.templates_overrides = templates_overrides
        self._environment: jinja2.Environment | None = None

    @overload
    async def render(
        self,
        type: Literal[EmailTemplateType.WELCOME],
        context: "WelcomeContext",
    ) -> str: ...

    @overload
    async def render(
        self,
        type: Literal[EmailTemplateType.VERIFY_EMAIL],
        context: "VerifyEmailContext",
    ) -> str: ...

    @overload
    async def render(
        self,
        type: Literal[EmailTemplateType.FORGOT_PASSWORD],
        context: "ForgotPasswordContext",
    ) -> str: ...

    async def render(self, type: EmailTemplateType, context: "EmailContext") -> str:
        environment = await self._get_environment()
        template = environment.get_template(type.value)
        return template.render(context.model_dump())

    async def _get_environment(self) -> jinja2.Environment:
        if self._environment is None:
            templates = await self.repository.all()
            loader = jinja2.FunctionLoader(
                EmailTemplateLoader(
                    templates, templates_overrides=self.templates_overrides
                )
            )
            self._environment = ImmutableSandboxedEnvironment(
                loader=loader, autoescape=True
            )
        return self._environment


class EmailSubjectLoader:
    def __init__(
        self,
        templates: list["EmailTemplate"],
        *,
        templates_overrides: dict[EmailTemplateType, "EmailTemplate"] | None = None,
    ):
        self.templates_map = _templates_list_to_map(templates)
        if templates_overrides is not None:
            self.templates_map.update(templates_overrides)

    def __call__(self, name: str) -> str:
        return self.templates_map[EmailTemplateType(name)].subject


class EmailSubjectRenderer:
    def __init__(
        self,
        repository: "EmailTemplateRepository",
        *,
        templates_overrides: dict[EmailTemplateType, "EmailTemplate"] | None = None,
    ):
        self.repository = repository
        self.templates_overrides = templates_overrides
        self._environment: jinja2.Environment | None = None

    @overload
    async def render(
        self,
        type: Literal[EmailTemplateType.WELCOME],
        context: "WelcomeContext",
    ) -> str: ...

    @overload
    async def render(
        self,
        type: Literal[EmailTemplateType.VERIFY_EMAIL],
        context: "VerifyEmailContext",
    ) -> str: ...

    @overload
    async def render(
        self,
        type: Literal[EmailTemplateType.FORGOT_PASSWORD],
        context: "ForgotPasswordContext",
    ) -> str: ...

    async def render(self, type: EmailTemplateType, context: "EmailContext") -> str:
        environment = await self._get_environment()
        template = environment.get_template(type.value)
        return template.render(context.model_dump())

    async def _get_environment(self) -> jinja2.Environment:
        if self._environment is None:
            templates = await self.repository.all()
            loader = jinja2.FunctionLoader(
                EmailSubjectLoader(
                    templates, templates_overrides=self.templates_overrides
                )
            )
            self._environment = ImmutableSandboxedEnvironment(
                loader=loader, autoescape=True
            )
        return self._environment