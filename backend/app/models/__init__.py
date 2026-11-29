"""Import every model here so Flask-Migrate sees them."""

from .user import User

__all__ = ["User"]
