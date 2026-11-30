import urllib.parse

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import RedirectResponse
from pydantic import AnyUrl

from fief.apps.auth.forms.auth import ConsentForm, LoginForm
from fief.apps.auth.forms.verify_email import VerifyEmailForm
from fief.dependencies.auth import (
    BaseContext,
    check_unsupported_request_parameter,
    get_authorize_acr,
    get_authorize_client,
    get_authorize_code_challenge,
    get_authorize_prompt,
    get_authorize_redirect_uri,
    get_authorize_response_mode,
    get_authorize_response_type,
    get_authorize_scope,
    get_authorize_screen,
    get_base_context,
    get_consent_prompt,
    get_login_session,
    get_needs_consent,
    get_nonce,
    get_optional_login_session,
    has_valid_session_token,
)
from fief.dependencies.authentication_flow import get_authentication_flow
from fief.dependencies.login_hint import LoginHint, get_login_hint
from fief.dependencies.oauth_provider import get_oauth_providers
from fief.dependencies.repositories import get_repository
from fief.dependencies.session_token import (
    get_session_token,
    get_session_token_or_login,
    get_user_from_session_token_or_login,
    get_verified_email_user_from_session_token_or_verify,
)
from fief.dependencies.tenant import get_current_tenant
from fief.dependencies.users import get_user_manager
from fief.exceptions import LogoutException
from fief.forms import FormHelper
from fief.locale import gettext_lazy as _
from fief.models import Client, LoginSession, OAuthProvider, SessionToken, Tenant, User
from fief.repositories import SessionTokenRepository
from fief.schemas.auth import LogoutError
from fief.services.acr import ACR
from fief.services.authentication_flow import AuthenticationFlow
from fief.services.user_manager import (
    InvalidEmailVerificationCodeError,
    UserManager,
)
from fief.settings import settings

router = APIRouter()


@router.get(
    "/authorize",
    name="auth:authorize",
    dependencies=[Depends(check_unsupported_request_parameter)],
)
async def authorize(
    request: Request,
    response_type: str = Depends(get_authorize_response_type),
    client: Client = Depends(get_authorize_client),
    redirect_uri: str = Depends(get_authorize_redirect_uri),
    response_mode: str = Depends(get_authorize_response_mode),
    scope: list[str] = Depends(get_authorize_scope),
    prompt: str | None = Depends(get_authorize_prompt),
    screen: str = Depends(get_authorize_screen),
    code_challenge_tuple: tuple[str, str] | None = Depends(
        get_authorize_code_challenge
    ),
    nonce: str | None = Depends(get_nonce),
    state: str | None = Query(None),
    login_hint: str | None = Query(None),
    requested_acr: ACR = Depends(get_authorize_acr),
    lang: str | None = Query(None),
    authentication_flow: AuthenticationFlow = Depends(get_authentication_flow),
    has_valid_session_token: bool = Depends(has_valid_session_token),
):
    tenant = client.tenant

    if (
        has_valid_session_token
        and prompt != "login"
        and requested_acr <= ACR.LEVEL_ZERO
    ):
        acr = ACR.LEVEL_ZERO
        route_name = "auth:consent"
    else:
        acr = ACR.LEVEL_ONE
        route_name = "register:register" if screen == "register" else "auth:login"

    response = RedirectResponse(tenant.url_path_for(request, route_name), 302)

    response = await authentication_flow.create_login_session(
        response,
        response_type=response_type,
        response_mode=response_mode,
        redirect_uri=redirect_uri,
        scope=scope,
        state=state,
        nonce=nonce,
        acr=acr,
        code_challenge_tuple=code_challenge_tuple,
        client=client,
    )

    if login_hint is not None:
        response.set_cookie(
            settings.login_hint_cookie_name,
            urllib.parse.quote(login_hint),
            max_age=settings.login_hint_cookie_lifetime_seconds,
            domain=settings.login_hint_cookie_domain,
            secure=settings.login_hint_cookie_secure,
            httponly=True,
        )

    if lang is not None:
        response.set_cookie(
            settings.user_locale_cookie_name,
            lang,
            max_age=settings.user_locale_lifetime_seconds,
            domain=settings.session_cookie_domain,
            secure=settings.session_cookie_secure,
            httponly=True,
        )

    return response


@router.api_route(
    "/login",
    methods=["GET", "POST"],
    dependencies=[Depends(get_optional_login_session)],
    name="auth:login",
)
async def login(
    request: Request,
    user_manager: UserManager = Depends(get_user_manager),
    authentication_flow: AuthenticationFlow = Depends(get_authentication_flow),
    session_token: SessionToken | None = Depends(get_session_token),
    oauth_providers: list[OAuthProvider] = Depends(get_oauth_providers),
    login_hint: LoginHint | None = Depends(get_login_hint),
    tenant: Tenant = Depends(get_current_tenant),
    context: BaseContext = Depends(get_base_context),
):
    form_helper = FormHelper(
        LoginForm,
        "auth/login.html",
        request=request,
        data={"email": login_hint} if isinstance(login_hint, str) else None,
        context={
            **context,
            "oauth_providers": oauth_providers,
            "oauth_provider_login_hint": (
                login_hint if isinstance(login_hint, OAuthProvider) else None
            ),
        },
    )

    if await form_helper.is_submitted_and_valid():
        form = await form_helper.get_form()
        email = form.email.data
        password = form.password.data

        user = await user_manager.authenticate(email, password, tenant.id)
        if user is None or not user.is_active:
            return await form_helper.get_error_response(
                _("Invalid email or password"), "bad_credentials"
            )

        response = RedirectResponse(
            tenant.url_path_for(request, "auth:verify_email_request"), 302
        )
        response = await authentication_flow.rotate_session_token(
            response, user.id, session_token=session_token
        )
        response = await authentication_flow.set_login_hint(
            response, str(user.email)
        )
        return response

    return await form_helper.get_response()


@router.get("/verify-request", name="auth:verify_email_request")
async def verify_email_request(
    request: Request,
    login_session: LoginSession | None = Depends(get_optional_login_session),
    user: User = Depends(get_user_from_session_token_or_login),
    user_manager: UserManager = Depends(get_user_manager),
    tenant: Tenant = Depends(get_current_tenant),
):
    if user.email_verified:
        route_name = (
            "auth:consent" if login_session is not None else "auth.dashboard:profile"
        )
        return RedirectResponse(tenant.url_path_for(request, route_name), 302)

    await user_manager.request_verify_email(user, user.email)

    return RedirectResponse(tenant.url_path_for(request, "auth:verify_email"), 302)


@router.api_route("/verify", methods=["GET", "POST"], name="auth:verify_email")
async def verify_email(
    request: Request,
    login_session: LoginSession | None = Depends(get_optional_login_session),
    user: User = Depends(get_user_from_session_token_or_login),
    user_manager: UserManager = Depends(get_user_manager),
    tenant: Tenant = Depends(get_current_tenant),
    context: BaseContext = Depends(get_base_context),
):
    form_helper = FormHelper(
        VerifyEmailForm,
        "auth/verify_email.html",
        request=request,
        context={
            **context,
            "code_length": settings.email_verification_code_length,
        },
    )

    if await form_helper.is_submitted_and_valid():
        form = await form_helper.get_form()
        code = form.code.data

        try:
            await user_manager.verify_email(user, code, request=request)
        except InvalidEmailVerificationCodeError:
            return await form_helper.get_error_response(
                _(
                    "The verification code is invalid. Please check that you have "
                    "entered it correctly. If the code was copied and pasted, ensure "
                    "it has not expired. If it has been more than one hour, please "
                    "request a new verification code."
                ),
                "invalid_code",
            )

        route_name = (
            "auth:consent" if login_session is not None else "auth.dashboard:profile"
        )
        return RedirectResponse(tenant.url_path_for(request, route_name), 302)

    return await form_helper.get_response()


@router.api_route(
    "/consent",
    methods=["GET", "POST"],
    name="auth:consent",
    dependencies=[Depends(get_verified_email_user_from_session_token_or_verify)],
)
async def consent(
    request: Request,
    login_session: LoginSession = Depends(get_login_session),
    session_token: SessionToken = Depends(get_session_token_or_login),
    prompt: str | None = Depends(get_consent_prompt),
    needs_consent: bool = Depends(get_needs_consent),
    tenant: Tenant = Depends(get_current_tenant),
    authentication_flow: AuthenticationFlow = Depends(get_authentication_flow),
    context: BaseContext = Depends(get_base_context),
):
    client = login_session.client

    form_helper = FormHelper(
        ConsentForm,
        "auth/consent.html",
        request=request,
        context={
            **context,
            "client": client,
            "scopes": login_session.scope,
        },
    )
    form = await form_helper.get_form()

    if not needs_consent and prompt != "consent":
        response = await authentication_flow.get_authorization_code_success_redirect(
            login_session=login_session,
            authenticated_at=session_token.created_at,
            user=session_token.user,
            client=client,
            tenant=tenant,
        )
        await authentication_flow.delete_login_session(response, login_session)
        return response

    if await form_helper.is_submitted_and_valid():
        if form.allow.data:
            await authentication_flow.create_or_update_grant(
                session_token.user_id, client, login_session.scope
            )
            response = (
                await authentication_flow.get_authorization_code_success_redirect(
                    login_session=login_session,
                    authenticated_at=session_token.created_at,
                    user=session_token.user,
                    client=client,
                    tenant=tenant,
                )
            )
        else:
            response = AuthenticationFlow.get_authorization_code_error_redirect(
                login_session.redirect_uri,
                login_session.response_mode,
                "access_denied",
                error_description=_("The user denied access to their data."),
                state=login_session.state,
            )

        await authentication_flow.delete_login_session(response, login_session)
        return response

    return await form_helper.get_response()


@router.get("/logout", name="auth:logout")
async def logout(
    redirect_uri: AnyUrl | None = Query(None),
    session_token: SessionToken | None = Depends(get_session_token),
    session_token_repository: SessionTokenRepository = Depends(
        get_repository(SessionTokenRepository)
    ),
    tenant: Tenant = Depends(get_current_tenant),
):
    if redirect_uri is None:
        raise LogoutException(
            LogoutError.get_invalid_request(_("redirect_uri is missing")),
            tenant,
        )

    if session_token is not None:
        await session_token_repository.delete(session_token)

    response = RedirectResponse(str(redirect_uri), 302)
    response.delete_cookie(
        settings.session_cookie_name,
        domain=settings.session_cookie_domain,
        secure=settings.session_cookie_secure,
        httponly=True,
    )
    return response