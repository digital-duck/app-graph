from typing import Any

from fastapi import APIRouter, Depends, Request
from jwcrypto import jwk

from fief import models
from fief.dependencies.tenant import get_current_tenant
from fief.schemas.well_known import OpenIDProviderMetadata
from fief.services.acr import ACR
from fief.services.response_type import ALLOWED_RESPONSE_TYPES
from fief.settings import settings

router = APIRouter()


@router.get("/openid-configuration", name="well_known:openid_configuration")
async def get_openid_configuration(
    request: Request,
    tenant: models.Tenant = Depends(get_current_tenant),
) -> dict[str, Any]:
    params: dict[str, str] = {}
    if not tenant.default:
        params["tenant_slug"] = tenant.slug

    def _url_for(name: str) -> str:
        url_path = request.scope["router"].url_path_for(name, **params)
        url = url_path.make_absolute_url(request.base_url)
        forwarded_host = request.headers.get("X-Forwarded-Host")
        if forwarded_host:
            url = url.replace(netloc=forwarded_host)
        return str(url)

    configuration = OpenIDProviderMetadata(
        issuer=tenant.get_host(),
        authorization_endpoint=_url_for("auth:authorize"),
        token_endpoint=_url_for("auth:token"),
        userinfo_endpoint=_url_for("user:userinfo"),
        jwks_uri=_url_for("well_known:jwks"),
        registration_endpoint=_url_for("register:register"),
        scopes_supported=["openid", "offline_access"],
        response_types_supported=ALLOWED_RESPONSE_TYPES,
        response_modes_supported=["query", "fragment"],
        grant_types_supported=["authorization_code", "refresh_token"],
        subject_types_supported=["public"],
        id_token_signing_alg_values_supported=["RS256"],
        id_token_encryption_alg_values_supported=["RSA-OAEP-256"],
        id_token_encryption_enc_values_supported=["A256CBC-HS512"],
        userinfo_signing_alg_values_supported=["none"],
        acr_values_supported=list(ACR),
        token_endpoint_auth_methods_supported=[
            "client_secret_basic",
            "client_secret_post",
        ],
        claims_supported=["email", "email_verified", "is_active", "tenant_id", "fields"],
        request_parameter_supported=False,
        code_challenge_methods_supported=["plain", "S256"],
        service_documentation=settings.fief_documentation_url,
    )
    return configuration.model_dump(exclude_unset=True)


@router.get("/jwks.json", name="well_known:jwks")
async def get_jwks(
    tenant: models.Tenant = Depends(get_current_tenant),
) -> dict[str, Any]:
    keyset = jwk.JWKSet(keys=tenant.get_sign_jwk())
    return keyset.export(private_keys=False, as_dict=True)