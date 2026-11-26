# GUÍA WARCHITECTURE — Back, Front y Comandos

## Índice

- PARTE A — GUÍA BACK      (modelos, consultas, services, migraciones, rutas)
- PARTE B — GUÍA FRONT     (tipos, service, hooks, formularios, pantallas)
- PARTE C — COMANDOS       (levantar, alembic, tests, lint, git, VS Code)

---

# PARTE A — GUÍA BACK

Modelo a copiar: proveedores (models/supplier.py, repositories/supplier.py,
schemas/supplier.py, services/suppliers.py, api/routes/suppliers.py).

## A1. MODELADO (app/models/)

```python
Tabla nueva: crear app/models/foo.py, importarla en app/models/__init__.py,
alembic autogenerate, revisar la migración, upgrade head, generate_erd.

class Foo(Base):
    __tablename__ = "foo"
    __table_args__ = (...constraints...)
    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    firm_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("firm.id"))
    name: Mapped[str] = mapped_column(String(150))
    notes: Mapped[str | None] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

Mapped[str]          NOT NULL
Mapped[str | None]   acepta NULL
Tipos: String(n), Text, Integer, BigInteger, Numeric(14, 2) (plata), Boolean, Date, DateTime
server_default=      valor por defecto en la base: text("true"), text("'ARS'"), func.now()

Constraints (en __table_args__):
ForeignKey("b.id")                                  FK, en el mapped_column
ForeignKey("b.id", ondelete="CASCADE")              se borra con el padre
UniqueConstraint("project_id", "number")            combinación única
CheckConstraint("amount >= 0", name="amount_not_negative")
CheckConstraint("status IN ('draft', 'done')", name="status_valid")
CheckConstraint("end_date >= start_date", name="end_after_start")
CheckConstraint("status <> 'done' OR end_date IS NOT NULL", name="done_has_end")   si X entonces Y
Index("ix_foo_firm_id", "firm_id")                  índice

Único solo entre activos (va debajo de la clase):
Index("uq_foo_name_active", Foo.firm_id, func.lower(Foo.name),
      unique=True, postgresql_where=text("is_active"))

Columna NOT NULL nueva en una tabla con datos: necesita server_default.
```

## A2. MIGRACIÓN: AGREGAR UNA COLUMNA NUEVA A UNA TABLA

```python
Pasos:
  1) cd backend && uv run alembic upgrade head          (base al día)
  2) agregar el campo al modelo, ej. en app/models/supplier.py:
         website: Mapped[str | None] = mapped_column(String(200))
         priority: Mapped[int] = mapped_column(Integer, server_default=text("0"))
  3) uv run alembic revision --autogenerate -m "add website and priority to supplier"
  4) REVISAR el archivo generado en alembic/versions/ (tiene que quedar parecido a esto)
  5) uv run alembic upgrade head
  6) uv run python -m scripts.generate_erd

Archivo de migración (alembic/versions/xxxx_add_website_and_priority_to_supplier.py):

"""add website and priority to supplier

Revision ID: 1a2b3c4d5e6f
Revises: f5b2d8c41a96
Create Date: 2026-11-26

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "1a2b3c4d5e6f"
down_revision: str | Sequence[str] | None = "f5b2d8c41a96"   # la última (uv run alembic heads)
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

def upgrade() -> None:
    # Columna opcional: acepta NULL, no necesita default.
    op.add_column("supplier", sa.Column("website", sa.String(length=200), nullable=True))

    # Columna NOT NULL en tabla con datos: SIEMPRE con server_default.
    op.add_column(
        "supplier",
        sa.Column("priority", sa.Integer(), server_default=sa.text("0"), nullable=False),
    )

    # (Opcional) rellenar datos existentes antes de crear un CHECK.
    op.execute("UPDATE supplier SET priority = 1 WHERE is_active")

    # (Opcional) CHECK sobre la columna nueva.
    op.create_check_constraint(
        op.f("ck_supplier_priority_not_negative"), "supplier", "priority >= 0"
    )

def downgrade() -> None:
    # En orden inverso a upgrade().
    op.drop_constraint(op.f("ck_supplier_priority_not_negative"), "supplier", type_="check")
    op.drop_column("supplier", "priority")
    op.drop_column("supplier", "website")

Otras operaciones útiles:
op.alter_column("supplier", "phone", existing_type=sa.String(50), nullable=False)
op.create_index("ix_supplier_priority", "supplier", ["priority"])
op.create_foreign_key("fk_foo_supplier_id", "foo", "supplier", ["supplier_id"], ["id"])

Ejemplo real en el repo: alembic/versions/f5b2d8c41a96_add_task_progress_and_baseline.py
```

## A3. SQLALCHEMY (consultas)

```python
Armar la consulta:
select(Foo)                      SELECT * FROM foo
.where(Foo.x == 1, Foo.y > 2)    WHERE (varias condiciones = AND)
.order_by(Foo.name)              ORDER BY  (.desc() para descendente)
.limit(10)                       LIMIT
.join(B, B.id == Foo.b_id)       INNER JOIN
.outerjoin(B, B.id == Foo.b_id)  LEFT JOIN
.add_columns(B.name)             agrega columnas al resultado
.group_by(Foo.b_id)              GROUP BY
.having(func.count(Foo.id) > 1)  HAVING

Ejecutarla:
db.scalars(stmt).all()      lista de objetos
db.scalars(stmt).first()    un objeto o None
db.scalar(stmt)             un solo valor (count, sum)
db.execute(stmt).all()      lista de tuplas (cuando hay varias columnas)
db.get(Foo, id)             buscar por id (no filtra por firm ni is_active)

Condiciones:
or_(a, b)                   OR
Foo.x.in_([1, 2])           IN
Foo.x.is_(None)             IS NULL  (no usar == None)
Foo.name.ilike("%texto%")   LIKE sin distinguir mayúsculas
Foo.is_active               booleano directo

Funciones:
func.count(Foo.id)   func.sum(Foo.qty)   func.max()   func.min()   func.avg()
func.coalesce(func.sum(Foo.qty), 0)       si no hay filas devuelve 0 y no NULL
func.lower(Foo.name)
.label("total")                           nombre de la columna en el resultado

Existe:
db.scalar(select(exists().where(Foo.b_id == b_id)))    True / False

Repositorio del proyecto (filtra por firm_id e is_active solo):
class FooRepository(FirmScopedRepository[Foo]):
    model = Foo
    def get(self, foo_id: int) -> Foo | None:
        return self.db.scalars(self.select().where(Foo.id == foo_id)).first()
Uso: FooRepository(db, firm_id=firm_id).get(foo_id)

Escribir (en services: flush, el commit lo hace la ruta):
db.add(foo); db.flush()             crear (después del flush foo.id existe)
foo.name = "x"; db.flush()          editar
foo.is_active = False; db.flush()   baja lógica (nunca delete)
```

## A4. ITERAR OBJETOS EN EL SERVICE (filter, max, min, sum, sorted)

```python
Una vez que trajiste la lista de la base (db.scalars(stmt).all()), se trabaja
con Python común. Ejemplo en app/services/foos.py:

foos = FooRepository(db, firm_id=firm_id).list()      # list[Foo]

Filtrar (list comprehension = "filter"):
activos   = [f for f in foos if f.is_active]
caros     = [f for f in foos if f.amount > Decimal("1000")]
con_notas = [f for f in foos if f.notes]               # notes no es None ni ""
buscados  = [f for f in foos if "hierro" in f.name.lower()]
con filter(): caros = list(filter(lambda f: f.amount > 1000, foos))

Transformar ("map"):
nombres = [f.name for f in foos]                       # list[str]
ids     = {f.id for f in foos}                         # set[int]
por_id  = {f.id: f for f in foos}                      # dict id → objeto

Máximo / mínimo de un objeto según un campo:
mas_caro   = max(foos, key=lambda f: f.amount)          # el OBJETO Foo
mas_barato = min(foos, key=lambda f: f.amount)
Si la lista puede estar vacía, usar default (si no, tira ValueError):
mas_caro = max(foos, key=lambda f: f.amount, default=None)

Máximo / mínimo de un valor:
importe_max = max((f.amount for f in foos), default=Decimal("0"))
importe_min = min((f.amount for f in foos), default=Decimal("0"))

Sumar / contar / promedio:
total     = sum((f.amount for f in foos), Decimal("0"))   # arrancar en Decimal
cantidad  = len(activos)
promedio  = total / len(foos) if foos else Decimal("0")
hay_caros = any(f.amount > 1000 for f in foos)            # True si al menos uno
todos_ok  = all(f.is_active for f in foos)                # True si todos

Ordenar:
por_nombre = sorted(foos, key=lambda f: f.name)
por_monto  = sorted(foos, key=lambda f: f.amount, reverse=True)   # mayor a menor
top3       = por_monto[:3]

Primero que cumple (o None):
encontrado = next((f for f in foos if f.name == "Cemento"), None)

Ejemplo completo de función de service:
def resumen_foos(db: Session, firm_id: int) -> dict:
    foos = FooRepository(db, firm_id=firm_id).list()
    activos = [f for f in foos if f.is_active]
    if not activos:
        raise FooNotFoundError                      # la ruta lo convierte en 404
    mas_caro = max(activos, key=lambda f: f.amount)
    mas_barato = min(activos, key=lambda f: f.amount)
    return {
        "cantidad": len(activos),
        "total": sum((f.amount for f in activos), Decimal("0")),
        "mas_caro": mas_caro.name,
        "mas_barato": mas_barato.name,
    }

Ojo: si la lista es grande, conviene hacerlo en SQL (func.max, func.sum,
.where(...)) en vez de traer todo y filtrar en Python.
```

## A5. SCHEMAS PYDANTIC (app/schemas/)

```python
FooCreate   lo que manda el front en el POST (sin id ni firm_id)
FooUpdate   lo que manda el front en el PATCH (todo opcional)
FooOut      lo que devuelve la API

class FooCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    notes: str | None = None                       opcional
    amount: Decimal = Field(ge=0)                  >= 0
    status: Literal["draft", "done"] = "draft"

class FooUpdate(BaseModel):
    name: str | None = None

class FooOut(BaseModel):
    id: int
    name: str
    notes: str | None

Validaciones: Field(ge=, gt=, le=, lt=, min_length=, max_length=)
Validar varios campos juntos:
    @model_validator(mode="after")
    def check(self):
        if self.end < self.start: raise ValueError("mensaje")
        return self

payload.model_dump()                    dict con todos los campos
payload.model_dump(exclude_unset=True)  solo los que mandó el front (PATCH)
```

## A6. RUTAS, PERMISOS Y ERRORES (app/api/routes/)

```python
router = APIRouter(prefix="/firms/{firm_id}/foos", tags=["foos"])
Registrarlo en app/api/router.py con api_router.include_router(foos.router).

MANAGE = requires("foo.manage", "firm")        scope: "firm" o "project"

@router.post("", response_model=FooOut, status_code=201, dependencies=[Depends(MANAGE)])
def create_foo(payload: FooCreate, db: DbSession, membership: CurrentMembership) -> FooOut:
    foo = foos.create_foo(db, membership.firm_id, **payload.model_dump())
    db.commit()
    return FooOut(id=foo.id, name=foo.name, notes=foo.notes)

Lo que puede recibir una ruta:
db: DbSession                    sesión de la base
membership: CurrentMembership    membership.firm_id
account: CurrentAccount          account.id (usuario logueado)
foo_id: int                      parámetro de la URL
payload: FooCreate               body
q: str | None = None             query param (?q=)

Toda ruta necesita dependencies=[Depends(requires(...))].
Baja lógica: POST /{foo_id}/deactivate con status_code=204.
Permiso nuevo: migración a mano, copiando
alembic/versions/e7b2c5a93f68_seed_supplier_permissions.py
Roles: firm (owner, architect, client) · project (lead, collaborator, client)

Errores:
raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foo no encontrado")
404 no existe o es de otro estudio
409 choca con una regla (nombre repetido)
422 datos inválidos (lo tira Pydantic solo)
403 sin permiso (lo tira requires solo)
```

## A7. RUTA QUE TIRA UN ERROR HTTP SI NO SE CUMPLE UNA CONDICIÓN

```python
from fastapi import APIRouter, Depends, HTTPException, status

VIEW = requires("foo.view", "firm")
MANAGE = requires("foo.manage", "firm")

a) Chequeo directo en la ruta:

@router.patch("/{foo_id}", response_model=FooOut, dependencies=[Depends(MANAGE)])
def update_foo(
    foo_id: int, payload: FooUpdate, db: DbSession, membership: CurrentMembership
) -> FooOut:
    foo = FooRepository(db, firm_id=membership.firm_id).get(foo_id)
    if foo is None:                                         # no existe / otro estudio
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foo no encontrado")
    if foo.status == "done":                                # regla de negocio
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="No se puede editar un foo terminado"
        )
    if payload.amount is not None and payload.amount > 1_000_000:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, detail="El importe supera el máximo"
        )
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(foo, field, value)
    db.commit()
    return FooOut(id=foo.id, name=foo.name, notes=foo.notes)

b) La regla vive en el service (recomendado, como suppliers.py):

# app/services/foos.py
class FooNotFoundError(Exception): ...
class FooError(Exception):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail

def deactivate_foo(db: Session, firm_id: int, foo_id: int) -> None:
    foo = FooRepository(db, firm_id=firm_id).get(foo_id)
    if foo is None:
        raise FooNotFoundError
    if foo.amount > 0:
        raise FooError("No se puede dar de baja un foo con importe pendiente")
    foo.is_active = False
    db.flush()

# app/api/routes/foos.py
@router.post("/{foo_id}/deactivate", status_code=204, dependencies=[Depends(MANAGE)])
def deactivate_foo(foo_id: int, db: DbSession, membership: CurrentMembership) -> None:
    try:
        foos.deactivate_foo(db, membership.firm_id, foo_id)
    except foos.FooNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Foo no encontrado") from None
    except foos.FooError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=e.detail) from None
    db.commit()

c) GET con query param que valida:

@router.get("", response_model=list[FooOut], dependencies=[Depends(VIEW)])
def list_foos(db: DbSession, membership: CurrentMembership, q: str | None = None) -> list[FooOut]:
    if q is not None and len(q.strip()) < 2:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="La búsqueda necesita al menos 2 letras"
        )
    foos_ = FooRepository(db, firm_id=membership.firm_id).list()
    if q:
        foos_ = [f for f in foos_ if q.lower() in f.name.lower()]
    return [FooOut(id=f.id, name=f.name, notes=f.notes) for f in foos_]

Códigos más usados:
status.HTTP_400_BAD_REQUEST           pedido mal armado
status.HTTP_404_NOT_FOUND             no existe / otro estudio / dado de baja
status.HTTP_409_CONFLICT              regla de negocio
status.HTTP_422_UNPROCESSABLE_ENTITY  dato inválido que Pydantic no atajó
```

---

# PARTE B — GUÍA FRONT

Modelo a copiar: features/suppliers/ y pages/SuppliersPage.tsx.
Archivos de una feature: types.ts, fooService.ts, useFoos.ts, fooForm.ts,
FooFormModal.tsx, FoosTable.tsx, FooCard.tsx, pages/FoosPage.tsx.

## B1. TIPOS (types.ts)

```tsx
Copia de los schemas del back, con los mismos nombres de campo.
int → number   str → string   bool → boolean   X | None → X | null   list[X] → X[]
Decimal → string ("230.00")   date / datetime → string

export interface FooOut { id: number; name: string; notes: string | null; amount: string; }
export interface FooCreate { name: string; notes: string | null; amount: string; }
```

## B2. SERVICE Y HOOKS

```tsx
fooService.ts: las llamadas a la API.
export async function fetchFoos(firmId: number): Promise<FooOut[]> {
  const { data } = await api.get<FooOut[]>(`/firms/${firmId}/foos`);
  return data;
}
export async function createFoo(firmId: number, payload: FooCreate): Promise<FooOut> {
  const { data } = await api.post<FooOut>(`/firms/${firmId}/foos`, payload);
  return data;
}
api.get / api.post / api.patch(url, payload)
Query params: api.get(url, { params: { q } })

useFoos.ts: React Query, guarda los datos en cache.
useQuery     para leer
useMutation  para crear, editar o borrar
invalidateQueries  vuelve a pedir los datos después de un cambio

export function useFoos(firmId: number) {
  return useQuery({ queryKey: ["firm", firmId, "foos"], queryFn: () => fetchFoos(firmId) });
}
export function useCreateFoo(firmId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: FooCreate) => createFoo(firmId, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["firm", firmId, "foos"] }),
  });
}

En el componente:
const { data, isLoading, isError } = useFoos(firm.id);
const create = useCreateFoo(firm.id);
await create.mutateAsync(payload);      create.isPending mientras espera
```

## B3. FILTER Y MAP SOBRE LISTAS DE OBJETOS

```tsx
const foos: FooOut[] = [
  { id: 1, name: "Cemento", notes: null, amount: "1500.00" },
  { id: 2, name: "Arena", notes: "Bolsa 25kg", amount: "300.00" },
  { id: 3, name: "Hierro", notes: null, amount: "8200.50" },
];

filter → devuelve una lista NUEVA solo con los que cumplen:
const caros = foos.filter((f) => Number(f.amount) > 1000);         // Cemento, Hierro
const conNotas = foos.filter((f) => f.notes !== null);             // Arena
const buscados = foos.filter((f) => f.name.toLowerCase().includes(q.toLowerCase()));

map → transforma cada elemento:
const nombres = foos.map((f) => f.name);                           // ["Cemento", "Arena", "Hierro"]
const options = foos.map((f) => ({ value: String(f.id), label: f.name }));   // para un <Select>

Encadenados (filtrar y después renderizar):
{foos
  .filter((f) => Number(f.amount) > 1000)
  .map((f) => (
    <Text key={f.id}>{f.name} — {formatMoney(f.amount, "ARS")}</Text>
  ))}

Otros útiles:
const uno = foos.find((f) => f.id === 2);                          // objeto o undefined
const hayCaros = foos.some((f) => Number(f.amount) > 5000);        // true / false
const todosConNotas = foos.every((f) => f.notes !== null);         // true / false
const total = foos.reduce((acc, f) => acc + Number(f.amount), 0);  // 10000.5
const ordenados = [...foos].sort((a, b) => a.name.localeCompare(b.name));  // copia, no muta

Con datos de React Query (data puede ser undefined mientras carga):
const { data: foos = [] } = useFoos(firm.id);          // default [] para no romper
const caros = foos.filter((f) => Number(f.amount) > 1000);
```

## B4. MOSTRAR SOLO SI HAY DATA (renderizado condicional)

```tsx
cond && <X />           muestra X solo si cond es true
cond ? <A /> : <B />    muestra A o B

Básico:
{foos.length > 0 && <Text>Hay {foos.length} foos</Text>}
{foos.length === 0 && <Text c="dimmed">No hay foos</Text>}

Con data que puede venir undefined (React Query):
{data && data.length > 0 && <Text>Hay {data.length} foos</Text>}
{data?.length === 0 && <Text c="dimmed">No hay foos</Text>}

Lista o mensaje vacío:
{foos.length > 0 ? (
  <Stack>
    {foos.map((f) => <Text key={f.id}>{f.name}</Text>)}
  </Stack>
) : (
  <Text c="dimmed">Todavía no cargaste ninguno</Text>
)}

Campo opcional (no mostrar si es null):
{foo.notes && <Text size="sm">{foo.notes}</Text>}

Después de filtrar:
const caros = foos.filter((f) => Number(f.amount) > 1000);
{caros.length > 0 && <Title order={4}>Más caros</Title>}
{caros.map((f) => <Text key={f.id}>{f.name}</Text>)}

¡Ojo! No usar {foos.length && <Text />}: si length es 0 React muestra un "0".
Siempre comparar: {foos.length > 0 && ...}
```

## B5. FORMULARIO (@mantine/form)

```tsx
const form = useForm({
  initialValues: { name: "", amount: "", unit_id: null as string | null },
  validate: {
    name: (v) => (v.trim() ? null : "Ingresá el nombre"),   null = sin error
  },
});

<form onSubmit={form.onSubmit(async (values) => { ... })}>
  <TextInput label="Nombre" {...form.getInputProps("name")} />
  <NumberInput label="Importe" decimalScale={2} {...form.getInputProps("amount")} />
  <Select label="Unidad" data={units.map((u) => ({ value: String(u.id), label: u.name }))}
          {...form.getInputProps("unit_id")} />
  <DateInput label="Fecha" valueFormat="DD/MM/YYYY" {...form.getInputProps("date")} />
  <Checkbox label="Activo" {...form.getInputProps("ok", { type: "checkbox" })} />
  <Button type="submit" loading={create.isPending}>Guardar</Button>
</form>

form.getInputProps("x")   conecta el input con el campo
form.onSubmit(fn)         valida y, si está todo bien, llama a fn
form.setFieldValue("x", v)

Al mandar:
Select devuelve string → Number(values.unit_id)
Plata → String(values.amount)
Campo opcional vacío → values.notes.trim() || null

Errores de la API: apiErrorMessage(error, "No pudimos guardar")  (lib/apiError.ts)
Aviso de éxito: notifications.show({ title: "Guardado", message: "..." })
Unidades: const units = useUnitsOfMeasure();
```

## B6. PANTALLA, RUTA Y NAVBAR

```tsx
pages/FoosPage.tsx:
const { firm, can } = useCurrentFirm();          en una obra: useCurrentProject()
const { data: foos, isLoading } = useFoos(firm.id);
const [opened, modal] = useDisclosure(false);    modal.open() / modal.close()

{isLoading && <Loader />}
{foos && foos.length === 0 && <Text>No hay foos</Text>}
<Box visibleFrom="sm"><FoosTable foos={foos} /></Box>      tabla en desktop
<Stack hiddenFrom="sm">{foos.map(...<FooCard />)}</Stack>   cards en mobile

Tabla:
<Table>
  <Table.Thead><Table.Tr><Table.Th>Nombre</Table.Th></Table.Tr></Table.Thead>
  <Table.Tbody>{foos.map((f) => <Table.Tr key={f.id}><Table.Td>{f.name}</Table.Td></Table.Tr>)}</Table.Tbody>
</Table>

Ruta (App.tsx, junto a "suppliers"):
<Route path="foos" element={<RequirePermission code="foo.view"><FoosPage /></RequirePermission>} />
De una obra: adentro de <Route path="projects/:projectId" ...>
Parámetro de la URL: const fooId = Number(useParams().fooId);

Link en el menú:
Estudio: layout/FirmNavbar.tsx, en el array sections
  { to: `${base}/foos`, label: "Foos", visible: can("foo.view") }
Obra: layout/ProjectLayout.tsx, en el array tabs

Navegar: const navigate = useNavigate(); navigate(`/firms/${firm.id}/foos`);
Ocultar un botón: {can("foo.manage") && <Button>...</Button>}
Formato: formatMoney(amount, currency) en lib/format.ts
```

---

# PARTE C — COMANDOS

Todo desde la RAÍZ del repo salvo que diga "cd backend" / "cd frontend".
En el back todo lleva "uv run" adelante (corre dentro del .venv).

## C1. LEVANTAR TODO (día a día)

```bash
docker compose up -d                  Postgres (Docker Desktop ABIERTO).
cd backend
uv run alembic upgrade head           Aplica migraciones pendientes.
uv run uvicorn app.main:app --reload  API en :8000. Los errores salen en esta terminal.
cd frontend && npm run dev            Front en :5173.
```

## C2. SETUP DE CERO

```bash
cp .env.example .env && pre-commit install
docker compose up -d
cd backend && uv sync && uv run alembic upgrade head && uv run python -m app.db.seed_dev
cd ../frontend && npm install

Cuentas demo (password: warchitecture)
  soporte@warchitecture.test   support
  ana@estudionorte.test        owner Estudio Norte
  alba@estudionorte.test       architect Estudio Norte
  carla@estudionorte.test      client Estudio Norte (probar permisos)
  bruno@estudiosur.test        owner Estudio Sur (probar aislamiento → 404)
```

## C3. DOCKER

```bash
docker compose up -d       Levanta Postgres.
```

## C4. ALEMBIC (migraciones) (`cd backend`)

```bash
uv run alembic upgrade head
    Aplica todas las pendientes.

uv run alembic revision --autogenerate -m "add notes to supplier"
    Genera la migración comparando modelos vs base.
      1) modificar/crear el modelo (si es NUEVO: importarlo en app/models/__init__.py)
      2) base al día ANTES (upgrade head)
      3) correr este comando
      4) REVISAR el archivo generado (no detecta renombres, CHECKs, server_default)
      5) upgrade head
    Ejemplo de código de la migración: ver A2.

uv run alembic revision -m "seed foo permissions"
    Migración vacía, a mano. Para permisos nuevos copiar:
    alembic/versions/e7b2c5a93f68_seed_supplier_permissions.py
    (inserta permission + role_permission en upgrade(), los borra en downgrade()).

uv run alembic downgrade -1   Deshace la última (para rehacer: borrar archivo y regenerar).
uv run alembic heads          Si hay más de una: editar down_revision de la nueva.
uv run alembic check          Falla si falta generar una migración (lo corre el CI).
```

## C5. DIAGRAMA DER (`cd backend`)

```bash
uv run python -m scripts.generate_erd           Regenera docs/der.md (commitear con el modelo).
uv run python -m scripts.generate_erd --check   Falla si quedó viejo (CI).
```

## C6. TESTS (`cd backend`)

```bash
Necesitan Postgres. Si una migración está rota, fallan todos.

uv run pytest                                   Todos.
uv run pytest tests/test_suppliers_api.py       Un archivo.
uv run pytest -k supplier                       Por nombre.
uv run pytest -x                                Frena en el primer fallo.
uv run pytest --lf                              Solo los que fallaron la última vez.
uv run pytest -vv tests/test_x.py::test_nombre  Un test, con detalle.
uv run pytest -s                                Muestra los print().
uv run pytest tests/test_route_permissions.py   Todo endpoint declara permiso.

Modelo para uno nuevo: tests/test_suppliers_api.py + fixtures de tests/conftest.py.
```

## C7. SWAGGER — http://localhost:8000/docs

```bash
POST /auth/login → copiar access_token → "Authorize" → pegar.
401 sin token/vencido · 403 sin permiso · 404 no existe/otro estudio/baja
409 regla de negocio · 422 body inválido
```

## C8. LINT Y FORMATO (antes de commitear)

```bash
cd backend  && uv run ruff check . --fix && uv run black .
cd frontend && npm run lint && npm run format
cd frontend && npm run build      Muestra todos los errores de TypeScript.
```

## C9. GIT

```bash
git status
git diff / git diff --staged
git switch dev && git pull
git switch -c feat/huXX-algo
git add <archivo>   /   git add -p
git commit -m "feat: ..."         feat / fix / refactor / docs / test / chore
git push -u origin feat/huXX-algo
git log --oneline -10
git restore <archivo>             DESCARTA cambios sin commitear.
git stash / git stash pop

Rama desde otro remoto:
git remote -v                              Lista los remotos
git fetch <remoto>
git switch -c <rama> <remoto>/dev
git push -u <remoto> <rama>

Copiar patrones de una feature parecida:
git log --oneline -- backend/app/api/routes/suppliers.py
git show <hash> --stat / git show <hash>
git grep -n "supplier.manage"
```

## C10. VS CODE: NAVEGAR EL CÓDIGO

```bash
Abrir SIEMPRE desde WSL: cd ~/warchitecture && code .   (abajo a la izq: "WSL: Ubuntu")
Intérprete (si los imports del back salen subrayados o F12 no anda):
  Ctrl+Shift+P → "Python: Seleccionar intérprete" → ./backend/.venv/bin/python
  (si no aparece: "Enter interpreter path…" → backend/.venv/bin/python)
  Probar: Ctrl+clic en SupplierRepository dentro de routes/suppliers.py.
Extensiones: Python + Pylance (back), TS viene incluido (front). Opcionales: ESLint, Prettier.

F12 / Ctrl+clic      Ir a la definición
Alt+F12              Ver la definición en un recuadro, sin salir del archivo
Shift+F12            Dónde se usa (referencias)
Alt+← / Alt+→        Volver / avanzar después de saltar
Ctrl+P               Abrir archivo por nombre
Ctrl+T               Buscar clase/función en todo el proyecto
Ctrl+Shift+O         Clases/funciones del archivo abierto
Ctrl+Shift+F         Buscar texto en todo el repo
F2                   Renombrar en todos lados
Ctrl+Espacio         Autocompletar (qué campos/métodos tiene)
Hover                Tipo y documentación
Terminal: git grep -n "texto"
```
