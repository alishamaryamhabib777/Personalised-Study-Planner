"""service_usage — how much of each Google free allowance a month has used."""

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from . import Base


class ServiceUsage(Base):
    __tablename__ = "service_usage"
    __table_args__ = (CheckConstraint("used >= 0", name="used_not_negative"),)

    service: Mapped[str] = mapped_column(String(16), primary_key=True)
    month: Mapped[str] = mapped_column(String(7), primary_key=True)  # YYYY-MM
    used: Mapped[int] = mapped_column(Integer, default=0)
