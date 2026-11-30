import functools
from typing import TYPE_CHECKING

from sqlalchemy import select

from fief.crypto.password import password_helper
from fief.crypto.token import get_token_hash
from fief.db import AsyncEngine, AsyncSession
from fief.db.main import create_main_async_session_maker
from fief.dependencies.logger import get_audit_logger
from fief.dependencies.users import get_user_manager
from fief.models import (
    AdminAPIKey,
    Client,
    Permission,
    Role,
    Tenant,
    Theme,
    User,
)
from fief.repositories import (
    AdminAPIKeyRepository,
    ClientRepository,
    EmailTemplateRepository,
    EmailVerificationRepository,
    PermissionRepository,
    RoleRepository,
    TenantRepository,
    ThemeRepository,
    UserFieldRepository,
    UserPermissionRepository,
    UserRepository,
    UserRoleRepository,
)
from fief.schemas.user import UserCreateAdmin
from fief.services.admin import (
    ADMIN_PERMISSION_CODENAME,
    ADMIN_PERMISSION_NAME,
    ADMIN_ROLE_NAME,
)
from fief.services.email_template.initializer import EmailTemplateInitializer
from fief.services.user_manager import UserManager
from fief.services.user_roles import UserRolesService
from fief.services.webhooks.trigger import trigger_webhooks
from fief.tasks import send_task

if TYPE_CHECKING:
    from fief.settings import Settings


class InitializerError(Exception):
    pass


class DefaultTenantDoesNotExist(InitializerError):
    pass


class AdminAPIKeyAlreadyExists(InitializerError):
    pass


class UserDoesNotExist(InitializerError):
    pass


class Initializer:
    def __init__(self, engine: AsyncEngine, settings: "Settings") -> None:
        self.sessionmaker = create_main_async_session_maker(engine)
        self.settings = settings

    async def init_all(self) -> None:
        async with self.sessionmaker() as session:
            await self._init_default_tenant(session)
            await self._init_admin_role(session)
            await self._init_default_theme(session)
            await self._init_email_templates(session)

    async def create_admin(self, email: str, password: str | None = None) -> User:
        async with self.sessionmaker() as session:
            await self._init_admin_role(session)
            tenant = await self._get_default_tenant(session)
            user_manager, user_roles_service = await self._get_user_services(session)

            if password is None:
                password = password_helper.generate()

            user = await user_manager.create(
                UserCreateAdmin(
                    email=email,
                    password=password,
                    email_verified=True,
                    tenant_id=tenant.id,
                ),
                tenant.id,
            )
            await self._add_admin_role(session, user, user_roles_service)

            return user

    async def create_admin_api_key(self, token: str) -> AdminAPIKey:
        async with self.sessionmaker() as session:
            repository = AdminAPIKeyRepository(session)
            token_hash = get_token_hash(token)

            existing_api_key = await repository.get_one_or_none(
                select(AdminAPIKey).where(AdminAPIKey.token == token_hash)
            )
            if existing_api_key is not None:
                raise AdminAPIKeyAlreadyExists()

            api_key = AdminAPIKey(name="Environment variable key", token=token_hash)
            await repository.create(api_key)

            return api_key

    async def grant_admin_role(self, email: str) -> User:
        async with self.sessionmaker() as session:
            await self._init_admin_role(session)
            tenant = await self._get_default_tenant(session)
            _, user_roles_service = await self._get_user_services(session)

            user = await UserRepository(session).get_one_or_none(
                select(User).where(
                    User.email_lower == email.lower(), User.tenant_id == tenant.id
                )
            )
            if user is None:
                raise UserDoesNotExist()

            await self._add_admin_role(session, user, user_roles_service)

            return user

    async def _get_default_tenant(self, session: AsyncSession) -> Tenant:
        tenant = await TenantRepository(session).get_default()
        if tenant is None:
            raise DefaultTenantDoesNotExist()
        return tenant

    async def _get_user_services(
        self, session: AsyncSession
    ) -> tuple[UserManager, UserRolesService]:
        audit_logger = await get_audit_logger(None, None)
        trigger = functools.partial(trigger_webhooks, send_task=send_task)
        user_roles_service = UserRolesService(
            UserRoleRepository(session),
            UserPermissionRepository(session),
            RoleRepository(session),
            audit_logger,
            trigger,
            send_task,
        )
        user_manager = await get_user_manager(
            UserRepository(session),
            EmailVerificationRepository(session),
            await UserFieldRepository(session).all(),
            send_task,
            audit_logger,
            trigger,
            user_roles_service,
        )
        return user_manager, user_roles_service

    async def _add_admin_role(
        self,
        session: AsyncSession,
        user: User,
        user_roles_service: UserRolesService,
    ) -> None:
        role = await RoleRepository(session).get_one_or_none(
            select(Role).where(Role.name == ADMIN_ROLE_NAME)
        )
        if role is not None:
            await user_roles_service.add_role(user, role, run_in_worker=False)

    async def _init_default_tenant(self, session: AsyncSession) -> Tenant:
        repository = TenantRepository(session)
        tenant = await repository.get_default()
        if tenant is None:
            tenant = Tenant(
                name="Default",
                slug=await repository.get_available_slug("Default"),
                default=True,
            )
            await repository.create(tenant)

        await self._init_default_client(session, tenant)

        return tenant

    async def _init_default_client(
        self, session: AsyncSession, tenant: Tenant
    ) -> Client:
        repository = ClientRepository(session)
        redirect_uris = [
            f"{scheme}://{self.settings.fief_domain}{path}"
            for path in ("/admin/auth/callback", "/docs/oauth2-redirect")
            for scheme in ("http", "https")
        ]

        client = await repository.get_one_or_none(
            select(Client).where(Client.client_id == self.settings.fief_client_id)
        )
        if client is not None:
            client.redirect_uris = list(
                dict.fromkeys([*client.redirect_uris, *redirect_uris])
            )
            await repository.update(client)
            return client

        client = Client(
            name=f"{tenant.name}'s client",
            first_party=True,
            tenant=tenant,
            redirect_uris=redirect_uris,
        )
        client.client_id = self.settings.fief_client_id
        client.client_secret = self.settings.fief_client_secret
        if self.settings.fief_encryption_key:
            client.encrypt_jwk = self.settings.fief_encryption_key
        await repository.create(client)

        return client

    async def _init_admin_role(self, session: AsyncSession) -> None:
        permission_repository = PermissionRepository(session)
        existing_permission = await permission_repository.get_one_or_none(
            select(Permission).where(Permission.codename == ADMIN_PERMISSION_CODENAME)
        )
        if existing_permission is not None:
            return

        permission = Permission(
            name=ADMIN_PERMISSION_NAME, codename=ADMIN_PERMISSION_CODENAME
        )
        await permission_repository.create(permission)
        await RoleRepository(session).create(
            Role(name=ADMIN_ROLE_NAME, permissions=[permission], user_permissions=[])
        )

    async def _init_default_theme(self, session: AsyncSession) -> None:
        repository = ThemeRepository(session)
        if await repository.get_default() is None:
            await repository.create(Theme.build_default())

    async def _init_email_templates(self, session: AsyncSession) -> None:
        await EmailTemplateInitializer(
            EmailTemplateRepository(session)
        ).init_templates()