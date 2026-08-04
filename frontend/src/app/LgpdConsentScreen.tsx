import { useEffect, useState } from "react";
import { Shield, AlertCircle, CheckCircle, FileText } from "lucide-react";
import { toast } from "sonner";
import { apiClient, type LgpdPolitica } from "../services/api";

export default function LgpdConsentScreen({
  onAccepted,
  onLogout,
}: {
  onAccepted: () => void;
  onLogout: () => void;
}) {
  const [politica, setPolitica] = useState<LgpdPolitica | null>(null);
  const [checked, setChecked] = useState(false);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const data = await apiClient.getLgpdPolitica();
        if (active) setPolitica(data);
      } catch (err) {
        if (active) setError(err instanceof Error ? err.message : "Erro ao carregar política");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const handleAccept = async () => {
    if (!checked) {
      setError("Marque a caixa confirmando a leitura e o aceite da política.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      await apiClient.acceptLgpdConsentimento();
      toast.success("Consentimento LGPD registrado.");
      onAccepted();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível registrar o consentimento.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "var(--primary)" }}>
      <div className="w-full max-w-2xl bg-card rounded-xl border border-border shadow-2xl overflow-hidden">
        <div className="px-6 py-5 border-b border-border" style={{ background: "var(--primary)" }}>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: "#63AB71" }}>
              <Shield size={18} className="text-white" />
            </div>
            <div>
              <p className="text-white font-bold" style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}>
                Proteção de dados (LGPD)
              </p>
              <p className="text-white/70 text-xs">
                Aceite a política vigente para continuar · versão {politica?.versao ?? "…"}
              </p>
            </div>
          </div>
        </div>

        <div className="p-6 space-y-4">
          {loading ? (
            <p className="text-sm text-muted-foreground">Carregando política...</p>
          ) : (
            <>
              <div className="flex items-start gap-2">
                <FileText size={16} className="text-muted-foreground mt-0.5" />
                <div>
                  <p className="text-sm font-semibold text-foreground">{politica?.titulo}</p>
                  <p className="text-xs text-muted-foreground mt-1 whitespace-pre-wrap max-h-64 overflow-auto leading-relaxed">
                    {politica?.texto}
                  </p>
                </div>
              </div>

              <label className="flex items-start gap-2 text-xs text-foreground cursor-pointer">
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={(e) => setChecked(e.target.checked)}
                  className="mt-0.5"
                />
                <span>
                  Li e aceito a Política de Privacidade do NAPNE Digital (versão {politica?.versao}),
                  ciente do tratamento de dados pessoais e sensíveis para fins de inclusão educacional.
                </span>
              </label>
            </>
          )}

          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 flex items-start gap-2">
              <AlertCircle size={16} className="text-red-600 mt-0.5 flex-shrink-0" />
              <p className="text-xs text-red-700">{error}</p>
            </div>
          )}

          <button
            type="button"
            disabled={saving || loading}
            onClick={handleAccept}
            className="w-full py-2.5 rounded-lg text-sm font-semibold text-white transition-all flex items-center justify-center gap-2 disabled:opacity-70"
            style={{ background: "var(--accent)" }}
          >
            {saving ? "Registrando..." : (
              <>
                <CheckCircle size={16} /> Aceitar e continuar
              </>
            )}
          </button>

          <button
            type="button"
            onClick={onLogout}
            className="w-full py-2 text-xs text-muted-foreground hover:text-foreground transition-colors"
          >
            Sair e usar outra conta
          </button>
        </div>
      </div>
    </div>
  );
}
