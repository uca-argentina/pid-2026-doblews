from datetime import date
from decimal import Decimal
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, status
from collections.abc import Iterator
from contextlib import contextmanager
from app.models.extra_payment import ExtraPayment
from app.services.tasks import unassign_open_tasks



EXTRA_PAYMENT_POSITIVE = "El monto debe ser positivo"
DESCRIPTION_EMPTY = "La descripcion no debe estar vacia"
class ExtraPaymentError(Exception):

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail



def create_extra_payment(
    db: Session,
    firm_id: int,
    *,
    project_id: int | None = None,
    issued_date: date | None = None,
    description: str,
    amount: Decimal,
) -> ExtraPayment:
    if amount<= 0:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=EXTRA_PAYMENT_POSITIVE) from None
    if not description:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=DESCRIPTION_EMPTY) from None
    extra_payment = ExtraPayment(
        project_id =project_id,
        firm_id=firm_id,
        description=description,
        issued_date=issued_date,
        amount = amount,
    )
    db.add(extra_payment)    
    db.flush()
    return extra_payment

