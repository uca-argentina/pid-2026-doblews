import { Alert, Loader, Stack, Text, Title } from "@mantine/core";
import { OrdersList } from "./OrdersList";
import { useProjectOrders } from "./usePurchaseOrders";
import { useState } from "react";

interface ProjectOrdersListProps {
  firmId: number;
  projectId: number;
}

/** The work's orders under its comparison, in every state and newest first
 * (HU-21). Each leads to its own page, where it is edited, issued or
 * cancelled. */
export function ProjectOrdersList({
  firmId,
  projectId,
}: ProjectOrdersListProps) {
  const [importe,setImporte] = useState<number | string >("")
  const [fecha,setFecha] = useState<string>("")
  const [numeroComprobante,setNumeroComprobante] = useState<number | string>("")

  const {
    data: orders,
    isLoading,
    isError,
  } = useProjectOrders(firmId, projectId,undefined,{importeP: Number(importe) ?? undefined,fechaP: fecha ?? undefined, numeroComprobanteP: Number(numeroComprobante) ?? undefined });

  return (
    <Stack gap="sm">
      <Title order={5}>Órdenes de compra de la obra</Title>

      {isLoading && <Loader size="sm" />}

      {isError && (
        <Alert color="red" variant="light">
          No pudimos cargar las órdenes. Probá de nuevo en un momento.
        </Alert>
      )}

      {orders && orders.length === 0 && (
        <Text size="sm" c="dimmed">
          La obra todavía no tiene órdenes. Elegí materiales en la tabla de
          arriba y tocá "Generar órdenes": se arma un borrador por proveedor.
        </Text>
      )}

      {orders && orders.length > 0 && (
        <OrdersList firmId={firmId} orders={orders} />
      )}
    </Stack>
  );
}
