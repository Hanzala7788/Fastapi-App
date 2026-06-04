"""ORM models.

Importing every model here ensures they are registered on ``Base.metadata`` so that
Alembic autogenerate can see them.
"""

from app.models.user import User

__all__ = ["User"]
