import jinja2.exceptions
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import Response

from fief import schemas
from fief.apps.dashboard.dependencies import (
    BaseContext,
    DatatableColumn,
    DatatableQueryParameters,
    DatatableQueryParametersGetter,
    get_base_context,
)
from fief.apps.dashboard.forms.email_template import EmailTemplateUpdateForm
from fief.apps.dashboard.responses import HXRedirectResponse
from fief.db import AsyncSession
from fief.dependencies.admin_authentication import is_authenticated_admin_session
from fief.dependencies.db import get_main_async_session
from fief.dependencies.email_template import (
    get_email_template_by_id_or_404,
    get_paginated_email_templates,
)
from fief.dependencies.logger import get_audit_logger
from fief.dependencies.pagination import PaginatedObjects
from fief.dependencies.repositories import get_repository
from fief.dependencies.webhooks import get_trigger_webhooks
from fief.forms import FormHelper
from fief.logger import AuditLogger
from fief.models import AuditLogMessage, EmailTemplate
from fief.repositories import EmailTemplateRepository
from fief.schemas import email_template as email_template_schemas
from fief.services.email_template.contexts import EMAIL_TEMPLATE_CONTEXT_CLASS_MAP
from fief.services.email_template.renderers import (
    EmailSubjectRenderer,
    EmailTemplateRenderer,
)
from fief.services.email_template.types import EmailTemplateType
from fief.services.webhooks.models import EmailTemplateUpdated
from fief.services.webhooks.trigger import TriggerWebhooks
from fief.templates import templates

router = APIRouter(dependencies=[Depends(is_authenticated_admin_session)])


async def get_columns() -> list[DatatableColumn]:
    return [
        DatatableColumn("Type", "type", "type_column", ordering="type"),
        DatatableColumn("Subject", "subject", "subject_column"),
        DatatableColumn("Actions", "actions", "actions_column"),
    ]


async def get_list_context(
    columns: list[DatatableColumn] = Depends(get_columns),
    datatable_query_parameters: DatatableQueryParameters = Depends(
        DatatableQueryParametersGetter(["type", "subject", "actions"])
    ),
    paginated_email_templates: PaginatedObjects[EmailTemplate] = Depends(
        get_paginated_email_templates
    ),
) -> dict:
    email_templates, count = paginated_email_templates
    return {
        "email_templates": email_templates,
        "count": count,
        "datatable_query_parameters": datatable_query_parameters,
        "columns": columns,
    }


@router.get("/", name="dashboard.email_templates:list")
async def list_email_templates(
    request: Request,
    list_context: dict = Depends(get_list_context),
    context: BaseContext = Depends(get_base_context),
) -> Response:
    return templates.TemplateResponse(
        request,
        "admin/email_templates/list.html",
        {**context, **list_context},
    )


@router.api_route(
    "/{id:uuid}/edit",
    methods=["GET", "POST"],
    name="dashboard.email_templates:update",
)
async def update_email_template(
    request: Request,
    preview: bool = Query(False),
    email_template: EmailTemplate = Depends(get_email_template_by_id_or_404),
    repository: EmailTemplateRepository = Depends(
        get_repository(EmailTemplateRepository)
    ),
    session: AsyncSession = Depends(get_main_async_session),
    context: BaseContext = Depends(get_base_context),
    audit_logger: AuditLogger = Depends(get_audit_logger),
    trigger_webhooks: TriggerWebhooks = Depends(get_trigger_webhooks),
) -> Response:
    form_helper = FormHelper(
        EmailTemplateUpdateForm,
        "admin/email_templates/edit.html",
        object=email_template,
        request=request,
        context={**context, "email_template": email_template},
    )
    form = await form_helper.get_form()

    email_template_type = EmailTemplateType(email_template.type)
    sample_context = await EMAIL_TEMPLATE_CONTEXT_CLASS_MAP[
        email_template_type
    ].create_sample_context(session)

    submitted_and_valid = await form_helper.is_submitted_and_valid()

    if submitted_and_valid:
        override = EmailTemplate(
            type=email_template.type,
            subject=form.data["subject"],
            content=form.data["content"],
        )
        subject_renderer = EmailSubjectRenderer(
            repository, templates_overrides={email_template_type: override}
        )
        content_renderer = EmailTemplateRenderer(
            repository, templates_overrides={email_template_type: override}
        )
        try:
            subject_preview = await subject_renderer.render(
                email_template_type, sample_context  # type: ignore[call-overload]
            )
            content_preview = await content_renderer.render(
                email_template_type, sample_context  # type: ignore[call-overload]
            )
        except jinja2.exceptions.TemplateError as e:
            return await form_helper.get_error_response(
                f"The template is invalid: {e!r}", "invalid_template"
            )

        if not preview:
            form.populate_obj(email_template)
            await repository.update(email_template)
            audit_logger.log_object_write(
                AuditLogMessage.OBJECT_UPDATED, email_template
            )
            trigger_webhooks(
                EmailTemplateUpdated,
                email_template,
                schemas.email_template.EmailTemplate,
            )
            return HXRedirectResponse(
                request.url_for("dashboard.email_templates:list"),
            )
    else:
        subject_renderer = EmailSubjectRenderer(repository)
        content_renderer = EmailTemplateRenderer(repository)
        try:
            subject_preview = await subject_renderer.render(
                email_template_type, sample_context  # type: ignore[call-overload]
            )
            content_preview = await content_renderer.render(
                email_template_type, sample_context  # type: ignore[call-overload]
            )
        except jinja2.exceptions.TemplateError as e:
            return await form_helper.get_error_response(
                f"The template is invalid: {e!r}", "invalid_template"
            )

    form_helper.context["subject_preview"] = subject_preview
    form_helper.context["content_preview"] = content_preview

    return await form_helper.get_response()