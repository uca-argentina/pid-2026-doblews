#ExtraPaymentOut,ExtraPaymentWrite


"""What the API says about a work and about who it is being built for (HU-3)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, StringConstraints, Field

from app.schemas.task import WorkProgressOut

Quantity = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]

class ExtraPaymentWrite(BaseModel):
    description: str
    issued_date: date
    amount: Decimal



class ExtraPaymentOut(BaseModel):
    id:int
    description: str
    issued_date: date
    amount: Decimal
