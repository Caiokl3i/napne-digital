import { toast } from "sonner";
import type { EmailNotificationMeta } from "../services/api";

/** Feedback complementar após criar reunião/atendimento (SMTP ou modo console). */
export function notifyEmailToast(meta?: EmailNotificationMeta | null) {
  if (!meta) return;

  const count = meta.enviados ?? meta.destinatarios?.length ?? 0;

  switch (meta.status) {
    case "sent":
      toast.message(
        count > 1
          ? `Notificação por e-mail enviada para ${count} destinatários.`
          : "Notificação por e-mail enviada."
      );
      break;
    case "console":
      toast.message(
        "Aviso de e-mail gerado (modo console — configure SMTP_ENABLED para envio real)."
      );
      break;
    case "partial":
      toast.message("Notificação parcialmente enviada. Verifique o SMTP.");
      break;
    case "failed":
      toast.message("Não foi possível enviar o e-mail de notificação (agendamento mantido).");
      break;
    case "disabled":
    case "skipped":
    default:
      break;
  }
}
