import json
import uuid

import fief.schemas as schemas
import fief.tasks as tasks
from fastapi import Request
from furl import furl
from jwcrypto import jws, jwt
from pydantic import UUID4

from fief.crypto.password import PasswordHelper
from fief.crypto.verify_code import generate_verify_code, get_verify_code_hash
from fief.logger import AuditLogger
from fief.models import (
    AuditLogMessage,
    EmailVerification,
    Tenant,
    User,
    UserField,
    UserFieldValue,
)
from fief.repositories import EmailVerificationRepository, UserRepository
from fief.services.password import PasswordValidation
from fief.services.user_roles import UserRolesService
from fief.services.webhooks.models import (
    UserCreated,
    UserForgotPasswordRequested,
    UserPasswordReset,
    UserUpdated,
)
from fief.services.webhooks.trigger import TriggerWebhooks
from fief.settings import settings
from fief.tasks import SendTask

RESET_PASSWORD_TOKEN_AUDIENCE = "fief:reset"


class UserManagerError(Exception):
    pass


class UserDoesNotExistError(UserManagerError):
    pass


class UserAlreadyExistsError(UserManagerError):
    pass


class UserInactiveError(UserManagerError):
    pass


class InvalidEmailVerificationCodeError(UserManagerError):
    pass


class InvalidResetPasswordTokenError(UserManagerError):
    pass


class InvalidPasswordError(UserManagerError):
    def __init__(self, messages: list[str]) -> None:
        self.messages = messages


class UserManager:
    def __init__(
        self,
        *,
        password_helper: PasswordHelper,
        user_repository: UserRepository,
        email_verification_repository: EmailVerificationRepository,
        user_fields: list[UserField],
        send_task: SendTask,
        audit_logger: AuditLogger,
        trigger_webhooks: TriggerWebhooks,
        user_roles: UserRolesService,
    ):
        self.password_helper = password_helper
        self.user_repository = user_repository
        self.email_verification_repository = email_verification_repository
        self.user_fields = user_fields
        self.send_task = send_task
        self.audit_logger = audit_logger
        self.trigger_webhooks = trigger_webhooks
        self.user_roles = user_roles

    async def get(self, id: UUID4, tenant: UUID4) -> User:
        user = await self.user_repository.get_by_id_and_tenant(id, tenant)
        if user is None:
            raise UserDoesNotExistError()
        return user

    async def get_by_email(self, user_email: str, tenant: UUID4) -> User:
        user = await self.user_repository.get_by_email_and_tenant(user_email, tenant)
        if user is None:
            raise UserDoesNotExistError()
        return user

    async def create(
        self,
        user_create: schemas.user.UserCreate[schemas.user.UF],
        tenant: UUID4,
        *,
        request: Request | None = None,
    ) -> User:
        await self.validate_password(user_create.password, user_create)

        existing_user = await self.user_repository.get_by_email_and_tenant(
            user_create.email, tenant
        )
        if existing_user is not None:
            raise UserAlreadyExistsError()

        user = User(
            **user_create.model_dump(exclude={"password", "fields", "tenant_id"}),
            hashed_password=self.password_helper.hash(user_create.password),
            tenant_id=tenant,
        )
        await self.user_repository.create(user)
        await self.user_repository.session.refresh(user)

        for user_field in self.user_fields:
            self._add_user_field_value(user, user_field, user_create.fields)
        await self.user_repository.update(user)

        await self.on_after_register(user, request=request)

        return user

    async def request_verify_email(
        self, user: User, email: str, *, request: Request | None = None
    ) -> None:
        if not user.is_active:
            raise UserInactiveError()

        if email != user.email:
            await self._check_email_availability(email, user)

        await self.email_verification_repository.delete_by_user(user.id)

        code, code_hash = generate_verify_code()
        email_verification = EmailVerification(code=code_hash, email=email, user=user)
        await self.email_verification_repository.create(email_verification)

        await self.on_after_request_verify_email(
            email_verification, code, request=request
        )

    async def verify_email(
        self, user: User, code: str, *, request: Request | None = None
    ) -> User:
        if not user.is_active:
            raise UserInactiveError()

        email_verification = (
            await self.email_verification_repository.get_by_code_and_user(
                get_verify_code_hash(code), user.id
            )
        )
        if email_verification is None:
            raise InvalidEmailVerificationCodeError()

        user.email = email_verification.email
        user.email_verified = True
        await self.user_repository.update(user)
        await self.email_verification_repository.delete(email_verification)

        return user

    async def forgot_password(
        self, user: User, *, request: Request | None = None
    ) -> None:
        if not user.is_active:
            raise UserInactiveError()

        key = user.tenant.get_sign_jwk()
        token = jwt.JWT(
            header={"alg": "RS256", "kid": key["kid"]},
            claims={
                "sub": str(user.id),
                "password_fgpt": self.password_helper.hash(user.hashed_password),
                "aud": RESET_PASSWORD_TOKEN_AUDIENCE,
            },
        )
        token.make_signed_token(key)

        await self.on_after_forgot_password(user, token.serialize(), request=request)

    async def reset_password(
        self,
        token: str,
        password: str,
        tenant: Tenant,
        *,
        request: Request | None = None,
    ) -> User:
        try:
            decoded_token = jwt.JWT(
                jwt=token,
                algs=["RS256"],
                key=tenant.get_sign_jwk(),
                check_claims={"aud": RESET_PASSWORD_TOKEN_AUDIENCE},
            )
            claims = json.loads(decoded_token.claims)
        except (
            ValueError,
            # jwcrypto doesn't derive signature failures from ValueError
            jws.InvalidJWSSignature,
            jwt.JWTExpired,
            jwt.JWTMissingClaim,
            jwt.JWTInvalidClaimValue,
        ) as e:
            raise InvalidResetPasswordTokenError() from e

        try:
            user_id = uuid.UUID(claims["sub"])
            password_fingerprint = claims["password_fgpt"]
        except (KeyError, ValueError, TypeError, AttributeError) as e:
            raise InvalidResetPasswordTokenError() from e

        user = await self.get(user_id, tenant.id)

        valid_fingerprint, _ = self.password_helper.verify_and_update(
            user.hashed_password, password_fingerprint
        )
        if not valid_fingerprint:
            raise InvalidResetPasswordTokenError()

        if not user.is_active:
            raise UserInactiveError()

        user = await self.set_user_attributes(user, password=password)
        await self.user_repository.update(user)

        await self.on_after_reset_password(user, request=request)

        return user

    async def update(
        self,
        user_update: schemas.user.UserUpdate[schemas.user.UF],
        user: User,
        *,
        request: Request | None = None,
    ) -> User:
        user = await self.set_user_attributes(
            user, **user_update.model_dump(exclude_unset=True, exclude={"fields"})
        )

        if user_update.fields is not None:
            for user_field in self.user_fields:
                user_field_value = user.get_user_field_value(user_field)
                if user_field_value is None:
                    self._add_user_field_value(user, user_field, user_update.fields)
                    continue
                try:
                    value = user_update.fields.get_value(user_field.slug)
                except AttributeError:
                    continue
                if value is not None:
                    user_field_value.value = value

        await self.user_repository.update(user)

        await self.on_after_update(user, request=request)

        return user

    async def change_password(
        self, password: str, user: User, *, request: Request | None = None
    ) -> User:
        user = await self.set_user_attributes(user, password=password)
        await self.user_repository.update(user)

        await self.on_after_update(user, request=request)

        return user

    async def on_after_register(self, user: User, *, request: Request | None = None):
        self.audit_logger(AuditLogMessage.USER_REGISTERED, subject_user_id=user.id)
        self.trigger_webhooks(UserCreated, user, schemas.user.UserRead)
        await self.user_roles.add_default_roles(user, run_in_worker=False)
        self.send_task(tasks.on_after_register, str(user.id))

    async def on_after_update(self, user: User, *, request: Request | None = None):
        self.audit_logger(AuditLogMessage.USER_UPDATED, subject_user_id=user.id)
        self.trigger_webhooks(UserUpdated, user, schemas.user.UserRead)

    async def on_after_request_verify_email(
        self,
        email_verification: EmailVerification,
        code: str,
        *,
        request: Request | None = None,
    ):
        self.audit_logger(
            AuditLogMessage.USER_EMAIL_VERIFY_REQUESTED,
            subject_user_id=email_verification.user_id,
            email=email_verification.email,
        )
        self.send_task(
            tasks.on_email_verification_requested, str(email_verification.id), code
        )

    async def on_after_forgot_password(
        self, user: User, token: str, *, request: Request | None = None
    ):
        self.audit_logger(
            AuditLogMessage.USER_FORGOT_PASSWORD_REQUESTED, subject_user_id=user.id
        )
        self.trigger_webhooks(UserForgotPasswordRequested, user, schemas.user.UserRead)

        assert request is not None
        reset_url = furl(user.tenant.url_for(request, "reset:reset"))
        reset_url.query.params["token"] = token
        self.send_task(tasks.on_after_forgot_password, str(user.id), reset_url.url)

    async def on_after_reset_password(
        self, user: User, *, request: Request | None = None
    ) -> None:
        self.audit_logger(AuditLogMessage.USER_PASSWORD_RESET, subject_user_id=user.id)
        self.trigger_webhooks(UserPasswordReset, user, schemas.user.UserRead)

    async def authenticate(
        self, email: str, password: str, tenant: UUID4
    ) -> User | None:
        try:
            user = await self.get_by_email(email, tenant)
        except UserDoesNotExistError:
            # Spend the same hashing time as for a known email to avoid enumeration
            self.password_helper.hash(password)
            return None

        verified, updated_password_hash = self.password_helper.verify_and_update(
            password, user.hashed_password
        )
        if not verified:
            return None

        if updated_password_hash is not None:
            user.hashed_password = updated_password_hash
            await self.user_repository.update(user)

        return user

    async def validate_password(
        self, password: str, user: schemas.user.UserCreate | User
    ) -> None:
        validation = PasswordValidation.validate(
            password,
            min_length=settings.password_min_length,
            min_score=settings.password_min_score,
        )
        if not validation.valid:
            raise InvalidPasswordError(validation.messages)

    async def set_user_attributes(
        self,
        user: User,
        *,
        email: str | None = None,
        password: str | None = None,
        **kwargs,
    ) -> User:
        if email is not None and email != user.email:
            await self._check_email_availability(email, user)
            user.email = email

        if password is not None:
            await self.validate_password(password, user)
            user.hashed_password = self.password_helper.hash(password)

        for key, value in kwargs.items():
            setattr(user, key, value)

        return user

    async def _check_email_availability(self, email: str, user: User) -> None:
        existing_user = await self.user_repository.get_by_email_and_tenant(
            email, user.tenant_id
        )
        if existing_user is not None and existing_user.id != user.id:
            raise UserAlreadyExistsError()

    def _add_user_field_value(
        self, user: User, user_field: UserField, fields: schemas.user.UF
    ) -> None:
        try:
            value = fields.get_value(user_field.slug)
        except AttributeError:
            value = user_field.get_default()
        if value is not None:
            user.user_field_values.append(
                UserFieldValue(user_field=user_field, value=value)
            )