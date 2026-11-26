import { api } from "../../lib/api";
import type {
  GenerateItem,
  GenerateOrdersOut,
  OrderStatus,
  PurchaseOrderOut,
  PurchaseOrderSummary,
  ReceiptIn,
} from "./types";

/** Every call the purchase order screens make (ADR-011 section 8).
 *
 * Two prefixes, as in the backend: generating and listing live under the
 * work; reading and editing one order live under the firm, which is what lets
 * an architect who is not on the work's team manage it. */

function firmOrdersUrl(firmId: number): string {
  return `/firms/${firmId}/purchase-orders`;
}

function projectOrdersUrl(firmId: number, projectId: number): string {
  return `/firms/${firmId}/projects/${projectId}/purchase-orders`;
}

/** Drafts for these materials of the work, one per supplier: the one chosen
 * for each, or the cheapest where none was. */
export async function generateOrders(
  firmId: number,
  projectId: number,
  items: GenerateItem[],
): Promise<GenerateOrdersOut> {
  const { data } = await api.post<GenerateOrdersOut>(
    `${projectOrdersUrl(firmId, projectId)}/generate`,
    { items },
  );
  return data;
}

/** The work's orders, newest first, optionally of one status. */
export async function fetchProjectOrders(
  firmId: number,
  projectId: number,
  status?: OrderStatus,
  anticipo:{
    importeP?: number | undefined; 
    fechaP?:string | undefined;
    numeroComprobanteP?: number | undefined;
  }={},
): Promise<PurchaseOrderSummary[]> {
  const { data } = await api.get<PurchaseOrderSummary[]>(
    projectOrdersUrl(firmId, projectId),
    { params: status ? { order_status: status } : undefined},
  );
  return data;
}

/** Every order of the firm, newest first. The firm listing filters them on
 * the client: a studio's orders are few, and the filters' options come from
 * the same list. */
export async function fetchFirmOrders(
  firmId: number,
): Promise<PurchaseOrderSummary[]> {
  const { data } = await api.get<PurchaseOrderSummary[]>(firmOrdersUrl(firmId));
  return data;
}

/** One order with its lines. A 404 covers another firm's and a discarded draft. */
export async function fetchOrder(
  firmId: number,
  orderId: number,
): Promise<PurchaseOrderOut> {
  const { data } = await api.get<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}`,
  );
  return data;
}

export async function addLine(
  firmId: number,
  orderId: number,
  payload: { resource_id: number; quantity: string },
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/lines`,
    payload,
  );
  return data;
}

export async function updateLine(
  firmId: number,
  orderId: number,
  lineId: number,
  quantity: string,
): Promise<PurchaseOrderOut> {
  const { data } = await api.patch<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/lines/${lineId}`,
    { quantity },
  );
  return data;
}

/** Moves the line to the work's draft for that supplier. Answers with the
 * draft it landed in, which is usually another order. */
export async function changeLineSupplier(
  firmId: number,
  orderId: number,
  lineId: number,
  supplierId: number,
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/lines/${lineId}/supplier`,
    { supplier_id: supplierId },
  );
  return data;
}



/** Takes a line out of a draft. A POST and not a DELETE: nothing is erased. */
export async function deactivateLine(
  firmId: number,
  orderId: number,
  lineId: number,
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/lines/${lineId}/deactivate`,
  );
  return data;
}

/** Discards a draft. 204 with no body. */
export async function discardOrder(
  firmId: number,
  orderId: number,
): Promise<void> {
  await api.post(`${firmOrdersUrl(firmId)}/${orderId}/discard`);
}

/** Sends a draft to its supplier: from here on it is not edited. 409 if it is
 * not a draft or has no lines. */
export async function issueOrder(
  firmId: number,
  orderId: number,
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/issue`,
  );
  return data;
}

/** Cancels a draft or an issued order, for good. 409 from any other state. */
export async function cancelOrder(
  firmId: number,
  orderId: number,
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/cancel`,
  );
  return data;
}

export async function registerAnticipo(
  firmId: number,
  orderId: number,
  payload: ReceiptIn,
  monto: number,
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/anticipo`,
    payload,{params:monto},
  );
  return data;
}

/** Registers what arrived of an order on a day, and what was paid for it
 * (HU-22). Answers with the order entire, because the delivery may have moved
 * its status. 409 over the quantity ordered, or from a state that takes none. */
export async function registerReceipt(
  firmId: number,
  orderId: number,
  payload: ReceiptIn,
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/receipts`,
    payload,
  );
  return data;
}

/** Cancels the order's last delivery, the one correction a receipt allows
 * (ADR-011 section 3). A POST and not a DELETE: nothing is erased. */
export async function deactivateReceipt(
  firmId: number,
  orderId: number,
  receiptId: number,
): Promise<PurchaseOrderOut> {
  const { data } = await api.post<PurchaseOrderOut>(
    `${firmOrdersUrl(firmId)}/${orderId}/receipts/${receiptId}/deactivate`,
  );
  return data;
}
