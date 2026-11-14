from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status


@dataclass(frozen=True, slots=True)
class RequestPrincipal:
    user_id: UUID


async def get_request_principal(
    x_user_id: Annotated[
        str | None,
        Header(alias="X-User-Id"),
    ] = None,
) -> RequestPrincipal:
    if x_user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authenticated principal",
        )

    try:
        user_id = UUID(x_user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authenticated principal",
        ) from None

    return RequestPrincipal(user_id=user_id)


CurrentPrincipalDep = Annotated[
    RequestPrincipal,
    Depends(get_request_principal),
]