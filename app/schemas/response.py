"""Standard API response envelope.

Every successful JSON response is wrapped as::

    {
      "data": <payload>,
      "meta": {
        "request_id": "<uuid>",
        "pagination": { ... }   # only on list endpoints
      }
    }

This mirrors the error envelope produced in ``app.core.exceptions`` so clients see a
single, predictable shape for both success and failure.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class PageMeta(BaseModel):
    """Pagination metadata for list responses."""

    page: int
    page_size: int
    total_items: int
    total_pages: int
    has_next: bool
    has_previous: bool


class Meta(BaseModel):
    request_id: str | None = None
    pagination: PageMeta | None = None


class ResponseEnvelope[T](BaseModel):
    data: T
    meta: Meta = Field(default_factory=Meta)
