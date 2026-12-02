"""What the API says about a work and about who it is being built for (HU-3)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, StringConstraints,Field

from app.schemas.task import WorkProgressOut

# The same limits the columns carry, so an over-long name is a 422 naming the
# field rather than a DataError surfacing as a 500.
ProjectName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Address = Annotated[str, StringConstraints(strip_whitespace=True, max_length=255)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=50)]

Quantity = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]
class ProjectClientOut(BaseModel):
    """The client of a work, as the listing and the detail render them.

    Nested rather than flattened into client_id/client_name, because there is
    either a client or there is not, and one optional object says that once.
    """

    account_id: int
    name: str


class ProjectSummary(BaseModel):
    """One row of the project listing.

    Exactly what HU-3 asks the listing to show — "nombre, dirección, fecha
    estimada de inicio y cliente" — and not the description, which is a
    paragraph and belongs on the detail screen.
    """

    id: int
    name: str
    address: str | None
    estimated_start_date: date | None
    client: ProjectClientOut | None


class ProjectOut(ProjectSummary):
    """One work in full. What a write answers with."""

    description: str | None


class ProjectDetail(ProjectOut):
    """The work as its own screen reads it, plus what the caller may do to it.

    permissions is for painting only — whether to offer "Editar" and "Dar de
    baja" — exactly like FirmDetail.permissions in schemas/firm.py. The backend
    resolves them again on every request, so a stale copy in the browser can
    hide a button but never open a door.

    It is here and not on ProjectSummary because the listing has no project_id
    in its path to resolve project-scope permissions against, and not on
    ProjectOut because a write answers before there is anything to paint. The
    one consequence for the UI: the actions of a work live on its own screen,
    never as a menu on a row of the listing.

    An empty list is a real answer, and the reason this field exists. The owner
    of the firm holds project.view_all, so they see every work of their firm
    and hold nothing on the ones they are not part of (ADR-002 section 7).
    """

    # Sorted, so the payload does not reshuffle between requests.
    permissions: list[str]


class ProjectWrite(BaseModel):
    """The add and edit form: the whole editable state of a work.

    One schema for both, because HU-3 has one form and it sends every field
    every time. That is also why the edit is a PUT and not a PATCH: with the
    full body there is no difference between "I left this out" and "I cleared
    it", and null means empty in both directions — including for the client,
    which HU-3 says may stay empty.

    Nothing here is the tenant. firm_id comes from the URL, already checked
    against the caller's roster row, and a body that tried to name another firm
    would simply not be read.
    """

    name: ProjectName
    description: str | None = None
    address: Address | None = None
    # A calendar date, not an instant: "it starts on October 15th" has no time
    # and no timezone (modelo-datos 3.6).
    estimated_start_date: date | None = None
    # An account id and not an email: the picker is fed by this firm's roster
    # (HU-3), so the frontend already holds the id of everyone it may offer.
    client_account_id: int | None = None


class LatestVersionOut(BaseModel):
    """The last budget the studio saved for a work: which, when, and how much."""

    id: int
    version_number: int
    created_at: datetime
    total: Decimal
    currency: str


class ProjectOverviewOut(BaseModel):
    """One work as "Mis obras" shows it (HU-26, ADR-013 section 3).

    The progress and the dates are the planning's own answer, the same numbers
    the Avance tab and the dashboard show. progress is null until the work has
    tasks and a fixed planning to measure them against; the planned end comes
    as soon as there are tasks and a start date.

    latest_version is null when the work has no saved budget, and also when the
    caller may not read its versions: neither project.budget_version.view on
    the work nor project.view_all on the firm.
    """

    id: int
    name: str
    address: str | None
    client: ProjectClientOut | None
    has_tasks: bool
    project_start_date: date | None
    planned_end_date: date | None
    baseline_end_date: date | None
    progress: WorkProgressOut | None
    latest_version: LatestVersionOut | None

 
class ProjectPaidWrite(BaseModel):
    amount: Quantity
    description:Description
    paid_date:date 

class ProjectPaidOut(BaseModel):
    id:int
    project_id: int
    firm_id: int
    amount: Quantity
    description:Description
    paid_date:date 