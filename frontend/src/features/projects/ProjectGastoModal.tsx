import { useState } from "react";
import {
  Alert,
  Button,
  Group,
  Modal,
  NumberInput,
  Stack,
  TextInput,
} from "@mantine/core";
import { notifications } from "@mantine/notifications";
import { apiErrorMessage } from "../../lib/apiError";
import { useCurrentFirm } from "../firms/firmContext";
import { useCurrentProject } from "./projectContext";
import { useCreateGastoImprevisto } from "./useProjects";
import dayjs from "dayjs";
import { DateInput } from "@mantine/dates";

interface ProjectGastoModalProps {
  opened: boolean;
  onClose: () => void;
}

/** "Guardar versión": freezes the live budget, the one on the take-off where
 * the button is, under an optional label.
 *
 * One field, because one field is all HU-12 asks for — and because everything
 * else about a version is computed by the server. A form that let someone type
 * a total would be a form that let them type the wrong one. */
export function ProjectGastoModal({
  opened,
  onClose,
}: ProjectGastoModalProps) {
  const { firm } = useCurrentFirm();
  const { project } = useCurrentProject();
  const create = useCreateGastoImprevisto(firm.id);
  const [descripcion, setDescripcion] = useState("");
  const [fecha, setFecha] = useState(dayjs().format("YYYY-MM-DD"));
  const [importe, setImporte] = useState<number | string>("");
  const [submitError, setSubmitError] = useState<string | null>(null);

  const close = () => {
    setSubmitError(null);
    onClose();
  };

  const handleSave = async () => {
    setSubmitError(null);
    try {
      await create.mutateAsync({
        projectId: project.id,
        payload: {
          descripcion: descripcion,
          fecha: fecha,
          importe: Number(importe),
        }
      });
      notifications.show({
        title: `Gasto Imprevisto Registrado`,
        message: "Gasto Imprevisto",
        color: "obra",
      });
      close();
    } catch (error) {
      // The 409 to expect: the take-off's last line was removed while this
      // modal was open, and there is nothing left to freeze.
      setSubmitError(apiErrorMessage(error, "No pudimos guardar el gasto."));
    }
  };

  return (
    <Modal opened={opened} onClose={close} title="Registrar Gasto" centered>
      <Stack gap="md">
        {submitError && (
          <Alert color="red" variant="light" role="alert">
            {submitError}
          </Alert>
        )}

        <TextInput
          label="Descripcion"
          value={descripcion}
          onChange={(event) => setDescripcion(event.currentTarget.value)}
          maxLength={150}
        />
        <DateInput
          label="Fecha del Gasto"
          placeholder="DD/MM/AAAA"
          valueFormat="DD/MM/YYYY"
          value={fecha}
          onChange={(value) => setFecha(value ?? "")}
        />
        <NumberInput
          label="Importe"
          value={importe}
          onChange={(value) => setImporte(value)}
          min={0}
          decimalScale={2}
          decimalSeparator=","
          thousandSeparator="."
          allowNegative={false}
          inputMode="decimal"
        />
        <Group justify="flex-end" gap="sm">
          <Button variant="subtle" onClick={close} disabled={create.isPending}>
            Cancelar
          </Button>
          <Button onClick={handleSave} loading={create.isPending}>
            Guardar Gasto
          </Button>
        </Group>
      </Stack>
    </Modal>
  );
}
