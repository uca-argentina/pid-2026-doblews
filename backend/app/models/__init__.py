"""Model registry: importing this package registers every table on Base.metadata.

Alembic imports it so autogenerate and `alembic check` compare the database against
the whole schema; without it they see an empty one and propose dropping every table.
"""

from app.models.account import Account
from app.models.budget_version import (
    BudgetVersion,
    BudgetVersionItem,
    BudgetVersionLine,
)
from app.models.catalog import Recipe, RecipeResource, Resource
from app.models.firm import Firm
from app.models.loyalty import FirmPointsEntry
from app.models.membership import FirmMember, PlatformMember
from app.models.project import Project, ProjectMember
from app.models.project_recipe import ProjectRecipe
from app.models.extra_payment import ExtraPayment
from app.models.project_task import ProjectTask, ProjectTaskDependency
from app.models.purchase_order import (
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderReceipt,
    PurchaseOrderReceiptLine,
)
from app.models.role import Permission, Role, RolePermission
from app.models.supplier import Supplier, SupplierPrice
from app.models.unit_of_measure import UnitOfMeasure

# Listed so the imports above read as the deliberate registry they are, rather
# than as unused imports waiting for someone to tidy them away.
__all__ = [
    "Account",
    "BudgetVersion",
    "BudgetVersionItem",
    "BudgetVersionLine",
    "Firm",
    "FirmPointsEntry",
    "FirmMember",
    "Permission",
    "PlatformMember",
    "Project",
    "ProjectMember",
    "ProjectRecipe",
    "ProjectTask",
    "ProjectTaskDependency",
    "PurchaseOrder",
    "PurchaseOrderLine",
    "PurchaseOrderReceipt",
    "PurchaseOrderReceiptLine",
    "Recipe",
    "RecipeResource",
    "Resource",
    "Role",
    "RolePermission",
    "Supplier",
    "SupplierPrice",
    "UnitOfMeasure",
    "ExtraPayment"
]
