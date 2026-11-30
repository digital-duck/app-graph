from fastapi import APIRouter, Depends, HTTPException, status
from jinja2.exceptions import TemplateError

from fief import schemas
from fief.db import AsyncSession
from fief.dependencies.admin_authentication import is_authenticated_admin_api
from fief.dependencies.db import get_main_async_session
from fief.dependencies.email_template import (
    get_email_template_by_id_or_404,
    get_paginated_email_templates,
)
from fief.dependencies.logger import get_audit_logger
from fief.dependencies.pagination import PaginatedObjects
from fief.dependencies.repositories import get_repository
from fief.dependencies.webhooks import get_trigger_webhooks
from fief.errors import APIErrorCode
from fief.logger import AuditLogger
from fief.models import AuditLogMessage, EmailTemplate
from fief.repositories import EmailTemplateRepository
from fief.schemas.generics import PaginatedResults
from fief.services.email_template.contexts import EMAIL_TEMPLATE_CONTEXT_CLASS_MAP
from fief.services.email_template.renderers import (
    EmailSubjectRenderer,
    EmailTemplateRenderer,
)
from fief.services.email_template.types import EmailTemplateType
from fief.services.webhooks.models import EmailTemplateUpdated
from fief.services.webhooks.trigger import TriggerWebhooks

router = APIRouter(dependencies=[Depends(is_authenticated_admin_api)])


@router.get(
    "/",
    name="email_templates:list",
    response_model=PaginatedResults[schemas.email_template.EmailTemplate],
)
async def list_email_templates(
    paginated_email_templates: PaginatedObjects[EmailTemplate] = Depends(
        get_paginated_email_templates
    ),
) -> PaginatedResults[schemas.email_template.EmailTemplate]:
    email_templates, count = paginated_email_templates
    return PaginatedResults(
        count=count,
        results=[
            schemas.email_template.EmailTemplate.model_validate(email_template)
            for email_template in email_templates
        ],
    )


@router.get(
    "/{id:uuid}",
    name="email_templates:get",
    response_model=schemas.email_template.EmailTemplate,
)
async def get_email_template(
    email_template: EmailTemplate = Depends(get_email_template_by_id_or_404),
) -> schemas.email_template.EmailTemplate:
    return schemas.email_template.EmailTemplate.model_validate(email_template)


@router.patch(
    "/{id:uuid}",
    name="email_templates:update",
    response_model=schemas.email_template.EmailTemplate,
)
async def update_email_template(
    email_template_update: schemas.email_template.EmailTemplateUpdate,
    email_template: EmailTemplate = Depends(get_email_template_by_id_or_404),
    repository: EmailTemplateRepository = Depends(
        get_repository(EmailTemplateRepository)
    ),
    session: AsyncSession = Depends(get_main_async_session),
    audit_logger: AuditLogger = Depends(get_audit_logger),
    trigger_webhooks: TriggerWebhooks = Depends(get_trigger_webhooks),
) -> schemas.email_template.EmailTemplate:
    preview = EmailTemplate(
        type=email_template.type,
        subject=email_template_update.subject
        if email_template_update.subject is not None
        else email_template.subject,
        content=email_template_update.content
        if email_template_update.content is not None
        else email_template.content,
    )
    preview_type = EmailTemplateType[preview.type]
    context_class = EMAIL_TEMPLATE_CONTEXT_CLASS_MAP[preview_type]
    sample_context = await context_class.create_sample_context(session)
    subject_renderer = EmailSubjectRenderer(
        repository, templates_overrides={preview_type: preview}
    )
    template_renderer = EmailTemplateRenderer(
        repository, templates_overrides={preview_type: preview}
    )
    try:
        await subject_renderer.render(preview_type, sample_context)
        await template_renderer.render(preview_type, sample_context)
    except TemplateError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=APIErrorCode.EMAIL_TEMPLATE_INVALID_TEMPLATE,
        ) from e

    email_template_update_dict = email_template_update.model_dump(exclude_unset=True)
    for field, value in email_template_update_dict.items():
        setattr(email_template, field, value)

    await repository.update(email_template)
    audit_logger.log_object_write(AuditLogMessage.OBJECT_UPDATED, email_template)
    trigger_webhooks(
        EmailTemplateUpdated, email_template, schemas.email_template.EmailTemplate
    )

    return schemas.email_template.EmailTemplate.model_validate(email_template)