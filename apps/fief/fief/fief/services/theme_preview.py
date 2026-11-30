from fastapi import Request

from fief.apps.auth.forms.auth import LoginForm
from fief.apps.auth.forms.profile import get_profile_form_class
from fief.apps.auth.forms.register import get_register_form_class
from fief.apps.auth.forms.reset import ForgotPasswordForm, ResetPasswordForm
from fief.dependencies.user_field import (
    get_registration_user_fields,
    get_update_user_fields,
)
from fief.models import Tenant, Theme, User
from fief.repositories import OAuthProviderRepository, UserFieldRepository
from fief.templates import templates


class ThemePreview:
    def __init__(
        self,
        oauth_provider_repository: OAuthProviderRepository,
        user_field_repository: UserFieldRepository,
    ) -> None:
        self.oauth_provider_repository = oauth_provider_repository
        self.user_field_repository = user_field_repository

    async def preview(
        self,
        page: str,
        theme: Theme,
        *,
        tenant: Tenant,
        user: User,
        request: Request,
    ) -> str:
        previews = {
            "login": self.preview_login,
            "register": self.preview_register,
            "forgot_password": self.preview_forgot_password,
            "reset_password": self.preview_reset_password,
            "profile": self.preview_profile,
        }
        return await previews[page](theme, tenant=tenant, user=user, request=request)

    async def preview_login(
        self, theme: Theme, *, tenant: Tenant, user: User, request: Request
    ) -> str:
        form = LoginForm(meta={"request": request, "csrf": False})
        oauth_providers = await self.oauth_provider_repository.all()
        return templates.get_template("auth/login.html").render(
            {
                "request": request,
                "form": form,
                "tenant": tenant,
                "theme": theme,
                "oauth_providers": oauth_providers,
            }
        )

    async def preview_register(
        self, theme: Theme, *, tenant: Tenant, user: User, request: Request
    ) -> str:
        registration_user_fields = await get_registration_user_fields(
            await self.user_field_repository.all()
        )
        register_form_class = await get_register_form_class(
            registration_user_fields, None
        )
        form = register_form_class(meta={"request": request, "csrf": False})
        oauth_providers = await self.oauth_provider_repository.all()
        return templates.get_template("auth/register.html").render(
            {
                "request": request,
                "form": form,
                "tenant": tenant,
                "theme": theme,
                "finalize": False,
                "oauth_providers": oauth_providers,
            }
        )

    async def preview_forgot_password(
        self, theme: Theme, *, tenant: Tenant, user: User, request: Request
    ) -> str:
        form = ForgotPasswordForm(meta={"request": request, "csrf": False})
        return templates.get_template("auth/forgot_password.html").render(
            {"request": request, "form": form, "tenant": tenant, "theme": theme}
        )

    async def preview_reset_password(
        self, theme: Theme, *, tenant: Tenant, user: User, request: Request
    ) -> str:
        form = ResetPasswordForm(meta={"request": request, "csrf": False})
        return templates.get_template("auth/reset_password.html").render(
            {"request": request, "form": form, "tenant": tenant, "theme": theme}
        )

    async def preview_profile(
        self, theme: Theme, *, tenant: Tenant, user: User, request: Request
    ) -> str:
        update_user_fields = await get_update_user_fields(
            await self.user_field_repository.all()
        )
        profile_form_class = await get_profile_form_class(update_user_fields)
        form = profile_form_class(meta={"request": request, "csrf": False})
        return templates.get_template("auth/dashboard/index.html").render(
            {
                "request": request,
                "form": form,
                "tenant": tenant,
                "theme": theme,
                "user": user,
                "current_route": "auth.dashboard:profile",
            }
        )