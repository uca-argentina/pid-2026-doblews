
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import BigInteger, Boolean, DateTime, Identity, ForeignKey, func, text, Text, Date, Numeric, CheckConstraint, ForeignKeyConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ExtraPayment(Base):
    __tablename__ = "extra_payment"
    __table_args__ = (
            # v0 is not a version, and the service counts from 1.
            CheckConstraint("amount > 0", name="amount_positive"),
            ForeignKeyConstraint(["project_id", "firm_id"], 
                                 ["project.id", "project.firm_id"]),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    issued_date: Mapped[date | None] = mapped_column(Date)
    description: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    firm_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("firm.id"))
    project_id: Mapped[int] = mapped_column(BigInteger)
    # Suspension by platform support (HU-7): a suspended firm lets nobody in,
    # and nothing is deleted.
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))

    # updated_at is kept by a database trigger, not the ORM (modelo-datos 3.11).
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
