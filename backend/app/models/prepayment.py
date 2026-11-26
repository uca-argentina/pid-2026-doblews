"""A firm's suppliers, and the price list each one gives it (ADR-010).

Suppliers belong to the firm: a price is an agreement between that firm and that
supplier, so no other firm sees it. What a supplier prices is *not* theirs: it is
a material of the platform's catalogue (ADR-003), which is what makes one
corralón's list comparable with another's — both quote the same "Ladrillo común".

None of this feeds the budget. The take-off, HU-11 and HU-12 keep computing with
resource.reference_price; these two tables only feed the comparison of HU-18.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Integer,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PrePayment(Base):
    

    __tablename__ = "pre_payment"
    __table_args__ = (
        ForeignKeyConstraint(["project_id", "firm_id"], ["project.id", "project.firm_id"]),
        ForeignKeyConstraint(["supplier_id", "firm_id"], ["supplier.id", "supplier.firm_id"]),
        # Target of supplier_price's composite FK: it is what proves a price row
        # hangs off a supplier that really belongs to that firm (modelo-datos 3.8).
        UniqueConstraint("id", "firm_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)

    # The tenant. Present in every query that reads this table (ADR-002 8).
    firm_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("firm.id"))
    project_id: Mapped[int] = mapped_column(BigInteger)
    supplier_id: Mapped[int] = mapped_column(BigInteger)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 3))
    # All optional: a supplier is usable the moment it has a name.
    date :Mapped[datetime] = mapped_column(DateTime(timezone=True))
    target_number: Mapped[int] = mapped_column(Integer)

    # updated_at is kept by a database trigger, not the ORM (modelo-datos 3.11).
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
