from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import httpx
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from yafd_security.jwt import JWKSVerifier, KeyUnavailable

from backend.core.config import settings
from backend.infrastructure.database.session import AsyncSessionLocal
from backend.models.identity import IdentityProjectionState

verifier = JWKSVerifier(settings.AUTH_JWKS_URL, settings.AUTH_ISSUER, "yafd-notifications")
bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class RequestPrincipal:
    user_id: UUID


async def get_request_principal(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> RequestPrincipal:
    if credentials is None:
        raise HTTPException(401, "Missing access token", headers={"WWW-Authenticate": "Bearer"})
    try:
        claims = await verifier.verify(credentials.credentials)
        user_id = UUID(claims["sub"])
    except KeyUnavailable:
        raise HTTPException(503, "Identity keys temporarily unavailable") from None
    except (jwt.PyJWTError, ValueError, TypeError, KeyError):
        raise HTTPException(
            401, "Invalid access token", headers={"WWW-Authenticate": "Bearer"}
        ) from None
    if "notifications:own" not in claims["scope"].split():
        raise HTTPException(403, "Insufficient permissions")

    try:
        response = await request.app.state.auth_client.get(
            f"{settings.AUTH_API_URL.rstrip('/')}/auth/me",
            headers={"Authorization": f"Bearer {credentials.credentials}"},
        )
    except httpx.TimeoutException:
        raise HTTPException(503, "Identity service timed out") from None
    except httpx.TransportError:
        raise HTTPException(503, "Identity service unavailable") from None
    if response.status_code == 401:
        raise HTTPException(401, "Invalid access token", headers={"WWW-Authenticate": "Bearer"})
    if response.status_code != 200:
        raise HTTPException(503, "Identity service unavailable")
    try:
        authenticated_user_id = UUID(response.json()["id"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(503, "Invalid identity service response") from None
    if authenticated_user_id != user_id:
        raise HTTPException(401, "Invalid access token", headers={"WWW-Authenticate": "Bearer"})

    async with AsyncSessionLocal() as db:
        state = await db.get(IdentityProjectionState, user_id)
    if state and (state.disabled or state.deleted or state.version > claims["identity_version"]):
        raise HTTPException(401, "Identity changed; refresh required")
    return RequestPrincipal(user_id=user_id)


CurrentPrincipalDep = Annotated[RequestPrincipal, Depends(get_request_principal)]
