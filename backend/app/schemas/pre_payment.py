"""What the API says and accepts about purchase orders (ADR-011)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from app.schemas.catalog import UnitRef

# The scale of the take-off (NUMERIC(14,3)), like HU-18's quantity.
Quantity = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=3)]
# An amount off an invoice: zero is a real answer (a delivery charged to the
# next one), a negative one is not.



# class NamedRef(BaseModel):
#     id: int
#     name: str


class PrePaymentIn(BaseModel):

    quantity: Quantity
    date: datetime
    target_number:int

class PrePaymentOut(BaseModel):
    quantity: Quantity
    date: datetime
    target_number:int



class PendingSalary(BaseModel):
    pending:Quantity

