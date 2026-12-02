import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createExtraPayment } from "./extraPaymentService";
import type { ExtraPaymentWrite } from "./types";

export const paymentKeys = {
  project: (firmId: number, projectId: number) =>
    ["firm", firmId, "projects", projectId, "extra_payment"] as const,
};



export function useCreateExtraPayment(firmId: number, projectId: number) { //useCreateExtraPayment
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ExtraPaymentWrite) => createExtraPayment(firmId, projectId, payload),
    // devolver la promesa deja la mutación "pending" hasta que terminó el refetch
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: paymentKeys.project(firmId, projectId) }),
  });
}
