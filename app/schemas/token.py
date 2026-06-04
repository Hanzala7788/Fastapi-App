"""Auth token schemas."""

from __future__ import annotations

import uuid

from pydantic import BaseModel


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    """Decoded JWT claims we care about."""

    sub: uuid.UUID
    iss: str | None = None
    role: str | None = None
