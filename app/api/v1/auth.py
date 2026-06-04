"""Local authentication: registration and OAuth2 password-flow login."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import RequestIdDep, SettingsDep
from app.core.exceptions import AuthenticationError
from app.core.security import create_access_token
from app.db.session import SessionDep
from app.schemas.response import Meta, ResponseEnvelope
from app.schemas.token import Token
from app.schemas.user import UserCreate, UserRead
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=ResponseEnvelope[UserRead],
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: UserCreate, session: SessionDep, request_id: RequestIdDep
) -> ResponseEnvelope[UserRead]:
    user = await user_service.create_user(session, data)
    return ResponseEnvelope[UserRead](
        data=UserRead.model_validate(user), meta=Meta(request_id=request_id)
    )


# NOTE: the token response is deliberately NOT enveloped — it follows the OAuth2
# spec (RFC 6749) so standard clients and the Swagger "Authorize" flow keep working.
@router.post("/login", response_model=Token)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: SessionDep,
    settings: SettingsDep,
) -> Token:
    user = await user_service.authenticate(session, form_data.username, form_data.password)
    if user is None:
        raise AuthenticationError("Incorrect email or password")
    access_token = create_access_token(
        subject=user.id, settings=settings, extra_claims={"role": user.role.value}
    )
    return Token(access_token=access_token)
