from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import (
    CurrentAccount,
    CurrentMembership,
    DbSession,
    FirmPermissions,
    ProjectPermissions,
    requires,
    requires_any,
)

from app.schemas.extra_payment import (
    ExtraPaymentOut,
    ExtraPaymentWrite,

)
from app.services.authz import VIEW_ALL, project_permissions
from app.services.extra_payment import create_extra_payment

router = APIRouter(prefix="/firms/{firm_id}/projects", tags=["projects"])

PROJECT_NOT_FOUND = "Obra no encontrada"



@router.post(
    "/{project_id}/extra_payment",
    response_model=ExtraPaymentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(requires("purchase_order.manage", "firm"))],
)
def create( 
    payload: ExtraPaymentWrite,
    membership: CurrentMembership,
    db: DbSession,
    project_id:int
) -> ExtraPaymentOut:
    
    extra_payment = create_extra_payment(
        db,
        membership.firm_id,
        project_id = project_id,
        issued_date=payload.issued_date,
        description = payload.description,        
        amount = payload.amount,
    )
    db.commit()

    return ExtraPaymentOut(
        id=extra_payment.id,
        description=extra_payment.description,
        issued_date= extra_payment.issued_date,
        amount=extra_payment.amount,
    )