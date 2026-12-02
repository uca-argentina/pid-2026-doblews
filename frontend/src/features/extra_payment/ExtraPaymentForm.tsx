import { Button, Group, NumberInput, Select, Stack, Textarea } from "@mantine/core";
import { DateInput } from "@mantine/dates";
import { useForm } from "@mantine/form";
import { useCreateExtraPayment } from "./useExtraPayment";
import type { ExtraPaymentWrite } from "./types";

interface Values {
  issued_date: string | null;
  amount: number | string;
  description: string | null;
}

export function ExtraPaymentForm({ firmId, projectId }: { firmId: number; projectId: number }) {
  const create = useCreateExtraPayment(firmId, projectId);
  const form = useForm<Values>({
    initialValues: { description: "", amount: "", issued_date: ""},
  });

  const submit = async (values: Values) => {
    const payload: ExtraPaymentWrite = {
      description: values.description!,
      amount: String(values.amount),
      issued_date: values.issued_date,
    };
    await create.mutateAsync(payload);
    form.reset();
  };

  return (
    <form onSubmit={form.onSubmit(submit)}>
      <Stack>
        <DateInput label="Fecha" valueFormat="DD/MM/YYYY" {...form.getInputProps("issued_date")} />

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
        <Textarea
          label="Descripción"
          placeholder="Motivo del gasto imprevisto"
          {...form.getInputProps("description")}
        />
        <Group justify="flex-end">
          <Button type="submit" loading={create.isPending}>Guardar</Button>
        </Group>
      </Stack>
    </form>
  );
}
