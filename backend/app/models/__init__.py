"""Core tables.

PROVISIONAL: when Tahreem's branch lands, take their version of this file and
delete user.py. It exports the same names (Base, User) with the same columns.
"""

from .user import Base, User

__all__ = ["Base", "User"]
