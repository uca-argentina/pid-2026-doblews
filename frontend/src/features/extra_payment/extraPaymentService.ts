import { api } from "../../lib/api";
import type { ExtraPaymentWrite, ExtraPaymentOut } from "./types";

function extraPaymentsUrl(firmId: number, projectId: number) {
  return `/firms/${firmId}/projects/${projectId}/extra_payment`;
}


export async function createExtraPayment(
  firmId: number,
  projectId: number,
  payload: ExtraPaymentWrite,
): Promise<ExtraPaymentOut> {
  const { data } = await api.post<ExtraPaymentOut>(extraPaymentsUrl(firmId, projectId), payload);
  return data;
}
