# Guía de estudio resumida — warchitecture

> Para el examen práctico: hacer **cambios full-stack** (base de datos + backend + front) sobre la app.
> Versión recortada de la guía completa: comandos, reglas, base de datos, repositorios y un formulario modelo del front.

## Índice

1. [Ficha rápida de comandos](#1-ficha-rápida-de-comandos)
2. [Códigos de error](#2-códigos-de-error)
3. [Reglas no negociables](#3-reglas-no-negociables)
4. [Base de datos](#4-base-de-datos)
5. [Backend: repositorio](#5-backend-repositorio)
6. [Frontend: formulario modelo, service y hooks](#6-frontend-formulario-modelo-service-y-hooks)

---

## 1. Ficha rápida de comandos

**Levantar todo**

```bash
docker compose up -d                       # Postgres (contenedor warchitecture-db-1)
cd backend
uv sync                                    # deps del back (solo si cambiaron)
uv run alembic upgrade head                # migraciones
uv run python -m app.db.seed_dev           # datos de demo (no pisa lo editado)
uv run uvicorn app.main:app --reload --port 8000    # API → http://localhost:8000/docs
cd ../frontend
npm install                                # solo si cambió package.json
npm run dev                                # front → http://localhost:5173
```

> Usá `--reload` en uvicorn: sin él, el back sigue sirviendo el código viejo después de cada cambio.

**Cuentas de demo** (contraseña `warchitecture` en local):

| Cuenta | Estudio | Rol |
|---|---|---|
| ana@estudionorte.test | Estudio Norte | owner (ve todas las obras) |
| alba@estudionorte.test | Estudio Norte | architect, **lead** de Casa Rodríguez |
| carla@estudionorte.test | Estudio Norte | client de Casa Rodríguez |
| bruno@estudiosur.test | Estudio Sur | owner (sin obras) |
| soporte@warchitecture.test | — | support (plataforma) |

**Backend: verificar** (desde `backend/`)

```bash
uv run pytest                                   # toda la suite (~2 min)
uv run pytest tests/test_suppliers_api.py -q    # un archivo
uv run pytest -k "tax_id" -q                    # por nombre
uv run ruff check .                             # lint
uv run black .                                  # formatear (black --check . para solo mirar)
uv run alembic check                            # ¿modelos == migraciones?
uv run python -m scripts.generate_erd           # regenerar docs/der.md
uv run python -m scripts.generate_erd --check   # lo que corre el CI
```

**Migraciones**

```bash
uv run alembic revision --autogenerate -m "add supplier tax id"   # genera el esqueleto
uv run alembic upgrade head
uv run alembic downgrade -1            # deshacer la última
uv run alembic current                 # en qué revisión está la base
uv run alembic heads                   # el head del código
```

---

## 2. Códigos de error

| Código | Cuándo | Quién |
|---|---|---|
| 401 | Sin token o token inválido | `get_current_account` |
| 404 | El estudio no es tuyo, o la obra/recurso no existe, es ajeno, está dado de baja o no estás en la obra | `get_current_membership`, `get_project_permissions`, repositorios |
| 403 | Ves el recurso pero te falta el permiso para esa acción | `requires(...)` |
| 409 | La acción choca con el estado: nombre repetido, transición inválida | servicio → ruta |
| 422 | Body mal formado (Pydantic) o dato inválido que valida el servicio | Pydantic / servicio → ruta |

---

## 3. Reglas no negociables

La columna de la derecha dice qué te avisa si te salteás la regla. Donde dice **"nada"**, el error pasa los tests sin que te enteres: esas son las que más hay que tener presentes.

| Regla | Cómo se aplica | Qué lo vigila |
|---|---|---|
| **Multi-tenant**: toda tabla de negocio tiene `firm_id` y toda lectura filtra por él | Heredar `FirmScopedRepository` (`app/repositories/base.py`). Falla al importar si el modelo no tiene `firm_id` e `is_active` | `__init_subclass__` del repo, tests de aislamiento |
| **FK compuesta** `(x_id, firm_id)` hacia la tabla padre | `ForeignKeyConstraint(["project_id","firm_id"], ["project.id","project.firm_id"])`. El padre necesita `UniqueConstraint("id","firm_id")` | Nada automático para una tabla nueva: `test_schema_invariants.py` cubre las existentes. Revisalo vos |
| **Lo ajeno da 404, nunca 403** | Repos y guards devuelven 404 si no hay permisos en esa obra/estudio | `test_route_permissions.py` |
| **Permisos, nunca roles** | `requires("supplier.manage", "firm")`. Nunca `if role == "architect"`. En el front, `can("...")` | revisión de código |
| **Todo endpoint declara un permiso** | `dependencies=[Depends(requires(...))]` en cada ruta | `test_route_permissions.py` recorre **todas** las rutas automáticamente |
| **Baja lógica**: no hay `DELETE` | `is_active = False` vía `POST .../{id}/deactivate` (204) | `test_route_permissions.py` |
| **Reglas en el esquema**: estados, montos ≥ 0, formatos | `CheckConstraint(...)` en el modelo **y** en la migración | `alembic check` compara modelo y migración; que el `CHECK` haga lo que debe lo prueba **un test tuyo** (`pytest.raises(IntegrityError, ...)`) |
| **Plata = `Numeric(14,2)` / `Decimal`**, nunca `float` | En JSON viaja como string `"230.00"`; en el front se formatea con `formatMoney` | — |
| **`updated_at` lo mantiene un trigger** | Tabla nueva con `updated_at` → `CREATE TRIGGER trg_<tabla>_updated_at ... set_updated_at()` en la migración, a mano | **Nada:** el test solo revisa `firm`, y `alembic check` no ve triggers. Si te lo olvidás no falla nada; simplemente `updated_at` no cambia |
| **Esquema = Alembic** | Nunca `ALTER TABLE` a mano | `alembic check` en CI |
| **`docs/der.md` al día** | `uv run python -m scripts.generate_erd` después de tocar un modelo | `test_erd.py` y el CI |
| **El catálogo de permisos está fijado** | Permiso nuevo → migración de seed **y** actualizar `EXPECTED` en `tests/test_rbac_catalog_seed.py` | `test_rbac_catalog_seed.py` |
| **Formato** | `black` + `ruff` en back; `prettier` + `eslint` en front | pre-commit, CI |
| **Git** | Rama por cambio desde `dev`; Conventional Commits en inglés (`feat:`, `fix:`…); PR a `dev` con merge commit | — |
| **Idioma** | Código y comentarios en inglés; textos de UI y mensajes de error de la API en español | — |
| **Mobile-first** | Tabla desde `sm` (`visibleFrom="sm"`) y tarjetas debajo (`hiddenFrom="sm"`); que ande a 375px | revisión visual |

---

## 4. Base de datos

26 tablas. La fuente de verdad es `docs/der.md`, que se genera de los modelos.

**Convenciones de todas las tablas**
- `id BIGINT GENERATED ALWAYS AS IDENTITY`, así que el id **no se puede escribir**.
- `is_active BOOLEAN DEFAULT true`.
- `created_at` y `updated_at` como `timestamptz`.
- Montos en `numeric(14,2)`, cantidades en `numeric(14,3)` y monedas `varchar(3)` con `CHECK currency ~ '^[A-Z]{3}$'`.
- Los constraints siguen la convención de nombres de `app/db/base.py`: `ck_<tabla>_<nombre>`, `uq_<tabla>_<cols>`, `fk_<tabla>_<col>`, `ix_<tabla>_<cols>`.

### 4.1 Cómo guardar un texto genérico

Dos tipos, según el largo:

| Tipo | SQLAlchemy | Postgres | Cuándo |
|---|---|---|---|
| Texto corto con tope | `String(150)` | `varchar(150)` | Nombres, teléfonos, códigos, direcciones |
| Texto largo libre | `Text` | `text` | Notas, descripciones, observaciones |

En el front viaja como `string | null` y se carga con `<TextInput>` (corto) o `<Textarea autosize>` (largo).

---

## 5. Backend: repositorio

El repositorio hace **todas las lecturas** de una tabla. Hereda `FirmScopedRepository` (`app/repositories/base.py`), que siempre filtra por `firm_id` y `is_active`.

```python
class SupplierRepository(FirmScopedRepository[Supplier]):
    model = Supplier

    def get(self, supplier_id: int) -> Supplier | None:
        return self.db.scalars(self.select().where(Supplier.id == supplier_id)).first()
```

- Se instancia con el estudio: `SupplierRepository(db, firm_id=membership.firm_id)`.
- `self.select()` ya trae `WHERE firm_id = :firm AND is_active`: no hay que escribir esos filtros.
- Para incluir los dados de baja: `self.select(include_inactive=True)`.
- Si el modelo no tiene `firm_id` o `is_active`, la clase **falla al importar** (`TypeError ... scopes X, which has no firm_id`).
- Devolver `None` cuando no encuentra algo → la ruta responde 404 (así lo ajeno nunca da 403).

### 5.1 `scalars`, `scalar` o `execute`: cuál usar

La pregunta es **qué devuelve el `SELECT`**: objetos del modelo enteros, un solo valor, o filas con varias columnas.

| Método | Devuelve | Cuándo |
|---|---|---|
| `self.db.scalars(stmt)` | Los objetos del modelo (la **primera columna** de cada fila) | El `SELECT` trae una sola cosa por fila: `Supplier`. Es el caso normal con `self.select()` |
| `self.db.scalar(stmt)` | **Un solo valor** (primera columna de la primera fila), o `None` | Un número o un dato suelto: `count`, `sum`, `max`, "¿existe?" |
| `self.db.execute(stmt)` | Filas (`Row`) con **varias columnas**, que se desarman como tuplas | Un `join` que trae el modelo **más** columnas de otra tabla, o un `group by` con varios agregados |

**`scalars`: objetos del modelo.** Se termina con:
- `.first()`: el primero o `None`. Para "traer uno por id".
- `.all()`: la lista. Para "listar".
- `.one_or_none()`: uno o `None`, y **falla** si hay más de uno.

```python
def get(self, supplier_id: int) -> Supplier | None:
    return self.db.scalars(self.select().where(Supplier.id == supplier_id)).first()

def list_all(self) -> list[Supplier]:
    return list(self.db.scalars(self.select().order_by(Supplier.name)).all())
```

**`scalar`: un solo valor.** Ya devuelve el valor; no lleva `.first()` ni `.all()`.

```python
def count(self) -> int:
    return self.db.scalar(
        select(func.count()).select_from(Supplier).where(
            Supplier.firm_id == self.firm_id, Supplier.is_active
        )
    )

def total_points(self) -> int:
    return self.db.scalar(
        select(func.coalesce(func.sum(FirmPointsEntry.points), 0)).where(
            FirmPointsEntry.firm_id == self.firm_id
        )
    )
```

> Con `func.count()` o `func.sum()` **no** se usa `self.select()`, porque ese trae el modelo entero. Se arma `select(...)` a mano, y ahí **hay que filtrar `firm_id` y `is_active` vos**.

**`execute`: varias columnas por fila.** Cada fila se desarma como tupla, en el orden del `SELECT`. Se termina con `.all()`, `.first()` o `.one()`.

```python
def with_author(self, project_id: int) -> list[tuple[ProjectNote, str]]:
    rows = self.db.execute(
        self.select()                                   # ProjectNote, con firm_id + is_active
        .where(ProjectNote.project_id == project_id)
        .join(Account, Account.id == ProjectNote.author_account_id)
        .add_columns(Account.name)                      # 2da columna: el nombre del autor
    ).all()
    return [(note, author_name) for note, author_name in rows]
```

> ⚠️ Con un `SELECT` de varias columnas, `scalars` devuelve **solo la primera** y pierde el resto sin avisar. Y con `execute` sobre un modelo solo, cada fila es una tupla de un elemento (`row[0]`), no el objeto.

**Evitá `db.get(Supplier, id)`:** busca por clave primaria y **no filtra `firm_id` ni `is_active`**, así que trae proveedores de otro estudio o dados de baja. Dentro de un repositorio, siempre `self.select()`.

---

## 6. Frontend: formulario modelo, service y hooks

### 6.1 Service: las URLs viven solo acá

`features/<dominio>/xService.ts`: funciones `async` que llaman a la instancia `api` (axios con el Bearer ya puesto) y devuelven `data`.

```ts
import { api } from "../../lib/api";
import type { PaymentOut, PaymentWrite } from "./types";

function paymentsUrl(firmId: number, projectId: number) {
  return `/firms/${firmId}/projects/${projectId}/payments`;
}

export async function fetchPayments(firmId: number, projectId: number): Promise<PaymentOut[]> {
  const { data } = await api.get<PaymentOut[]>(paymentsUrl(firmId, projectId));
  return data;
}

export async function createPayment(
  firmId: number,
  projectId: number,
  payload: PaymentWrite,
): Promise<PaymentOut> {
  const { data } = await api.post<PaymentOut>(paymentsUrl(firmId, projectId), payload);
  return data;
}
```

### 6.2 Hooks (`useX.ts`): TanStack Query

- `useQuery` para leer; `useMutation` para escribir.
- Las claves cuelgan de `["firm", firmId, ...]`, así una invalidación refresca todo lo del estudio.
- Al guardar, la mutación **invalida** la query para que la pantalla se actualice.

```ts
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createPayment, fetchPayments } from "./paymentService";
import type { PaymentWrite } from "./types";

export const paymentKeys = {
  project: (firmId: number, projectId: number) =>
    ["firm", firmId, "projects", projectId, "payments"] as const,
};

export function usePayments(firmId: number, projectId: number) {
  return useQuery({
    queryKey: paymentKeys.project(firmId, projectId),
    queryFn: () => fetchPayments(firmId, projectId),
  });
}

export function useCreatePayment(firmId: number, projectId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: PaymentWrite) => createPayment(firmId, projectId, payload),
    // devolver la promesa deja la mutación "pending" hasta que terminó el refetch
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: paymentKeys.project(firmId, projectId) }),
  });
}
```

En el componente: `const { data, isLoading } = usePayments(firm.id, project.id);` y `const create = useCreatePayment(firm.id, project.id); await create.mutateAsync(payload);`.

### 6.3 Formulario modelo (sin validación)

Fecha, monto de dinero, entero (un id) y un select.

`types.ts`

```ts
export interface PaymentWrite {
  paid_on: string;          // "YYYY-MM-DD"
  amount: string;           // plata: viaja como string ("230.00")
  supplier_id: number;
  method: "cash" | "transfer" | "check";
}
```

`PaymentForm.tsx`

```tsx
import { Button, Group, NumberInput, Select, Stack } from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useForm } from "@mantine/form";
import { useCreatePayment } from "./usePayments";
import type { PaymentWrite } from "./types";

interface Values {
  paid_on: string | null;
  amount: number | string;
  supplier_id: number | string;
  method: string | null;
}

export function PaymentForm({ firmId, projectId }: { firmId: number; projectId: number }) {
  const create = useCreatePayment(firmId, projectId);
  const form = useForm<Values>({
    initialValues: { paid_on: null, amount: "", supplier_id: "", method: null },
  });

  const submit = async (values: Values) => {
    const payload: PaymentWrite = {
      paid_on: values.paid_on!,
      amount: String(values.amount),
      supplier_id: Number(values.supplier_id),
      method: values.method as PaymentWrite["method"],
    };
    await create.mutateAsync(payload);
    form.reset();
  };

  return (
    <form onSubmit={form.onSubmit(submit)}>
      <Stack>
        <DateInput label="Fecha" valueFormat="DD/MM/YYYY" {...form.getInputProps("paid_on")} />

        <NumberInput
          label="Monto"
          prefix="$ "
          decimalScale={2}
          fixedDecimalScale
          decimalSeparator=","
          thousandSeparator="."
          allowNegative={false}
          hideControls
          {...form.getInputProps("amount")}
        />

        <NumberInput
          label="Id del proveedor"
          allowDecimal={false}
          allowNegative={false}
          hideControls
          {...form.getInputProps("supplier_id")}
        />

        <Select
          label="Método"
          data={[
            { value: "cash", label: "Efectivo" },
            { value: "transfer", label: "Transferencia" },
            { value: "check", label: "Cheque" },
          ]}
          {...form.getInputProps("method")}
        />

        <Group justify="flex-end">
          <Button type="submit" loading={create.isPending}>Guardar</Button>
        </Group>
      </Stack>
    </form>
  );
}
```

- `DateInput` trabaja con strings `"YYYY-MM-DD"`; `valueFormat` es solo cómo se muestra.
- Un `NumberInput` vacío da `""`, por eso el tipo `number | string`.
- El `Select` devuelve el `value` (string) de la opción elegida, o `null`.
- Para un select de ids (p. ej. proveedores reales): `data={suppliers.map((s) => ({ value: s.id.toString(), label: s.name }))}` y `Number(values.x)` en el payload.

### 6.4 Usar el formulario en una pantalla de obra

`pages/ProjectPaymentsPage.tsx`: los ids salen del contexto del estudio y de la obra, y el formulario solo se dibuja con el permiso.

```tsx
import { Stack } from "@mantine/core";
import { PageHeader } from "../components/PageHeader";
import { useCurrentFirm } from "../features/firms/firmContext";
import { useCurrentProject } from "../features/projects/projectContext";
import { PaymentForm } from "../features/payments/PaymentForm";

export function ProjectPaymentsPage() {
  const { firm } = useCurrentFirm();
  const { project, can } = useCurrentProject();

  return (
    <Stack gap="md">
      <PageHeader order={4} title="Pagos" />
      {can("project.payment.manage") && <PaymentForm firmId={firm.id} projectId={project.id} />}
    </Stack>
  );
}
```

Para que se vea, la ruta va como hija de `projects/:projectId` en `App.tsx`: `<Route path="payments" element={<ProjectPaymentsPage />} />`.
