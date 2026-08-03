import { useEffect, useState } from "react";
import { User, Shield, AlertCircle } from "lucide-react";
import CoordenadorApp from "./coordenador";
import { apiClient } from "../services/api";
import { cargoToAppRole, type AppRole } from "../lib/auth";
import { Toaster } from "./components/ui/sonner";

export interface LoggedInUser {
  id: number;
  siape: string;
  name: string;
  email: string;
  cargo: string;
  role: AppRole;
}

function mapMeToUser(me: { id?: number; siape: string; nome: string; cargo: string; email: string }, id = 0): LoggedInUser {
  return {
    id: me.id ?? id,
    siape: me.siape,
    name: me.nome,
    email: me.email,
    cargo: me.cargo,
    role: cargoToAppRole(me.cargo),
  };
}

export default function App() {
  const [loggedInUser, setLoggedInUser] = useState<LoggedInUser | null>(null);
  const [bootstrapping, setBootstrapping] = useState(true);

  useEffect(() => {
    let active = true;

    const restoreSession = async () => {
      if (!apiClient.getToken()) {
        if (active) setBootstrapping(false);
        return;
      }

      try {
        const me = await apiClient.getMe();
        if (active) setLoggedInUser(mapMeToUser(me));
      } catch {
        apiClient.clearToken();
      } finally {
        if (active) setBootstrapping(false);
      }
    };

    restoreSession();

    return () => {
      active = false;
    };
  }, []);

  const handleLogout = () => {
    apiClient.clearToken();
    setLoggedInUser(null);
  };

  if (bootstrapping) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: "var(--primary)" }}>
        <p className="text-white text-sm">Carregando sessão...</p>
      </div>
    );
  }

  if (loggedInUser) {
    const mode = loggedInUser.role === "coordenador" ? "coordenador" : "acompanhante";
    return (
      <>
        <Toaster />
        <CoordenadorApp currentUser={loggedInUser} onLogout={handleLogout} mode={mode} />
      </>
    );
  }

  return (
    <>
      <Toaster />
      <LoginScreen onLoginSuccess={setLoggedInUser} />
    </>
  );
}

function LoginScreen({
  onLoginSuccess,
}: {
  onLoginSuccess: (user: LoggedInUser) => void;
}) {
  const [siape, setSiape] = useState("");
  const [pass, setPass] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!siape.trim() || !pass.trim()) {
      setError("Informe SIAPE e senha");
      return;
    }

    setLoading(true);

    try {
      const response = await apiClient.login({
        siape: siape.trim(),
        senha: pass.trim(),
      });

      if (response.success && response.data) {
        apiClient.setToken(response.data.access_token);
        const currentUser = await apiClient.getMe();
        onLoginSuccess({
          ...mapMeToUser(currentUser, response.data.usuario_id),
        });
        return;
      }
      setError(response.message || "SIAPE ou senha inválidos");
    } catch (err) {
      apiClient.clearToken();
      setError(err instanceof Error ? err.message : "SIAPE ou senha inválidos");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex" style={{ background: "var(--primary)" }}>
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-center p-12 relative overflow-hidden">
        <div
          className="absolute inset-0 opacity-10"
          style={{
            backgroundImage:
              "radial-gradient(circle at 20% 50%, #0E9A8C 0%, transparent 50%), radial-gradient(circle at 80% 20%, #fff 0%, transparent 40%)",
          }}
        />

        <div className="relative">
          <div className="flex items-center gap-3 mb-12">
            <div
              className="w-10 h-10 rounded-xl flex items-center justify-center"
              style={{ background: "#63AB71" }}
            >
              <Shield size={20} className="text-white" />
            </div>

            <div>
              <p
                className="text-white font-bold text-lg leading-tight"
                style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}
              >
                NAPNE Digital
              </p>
              <p className="text-white/60 text-xs">
                Instituto Federal de Mato Grosso do Sul
              </p>
            </div>
          </div>

          <h2
            className="text-white font-bold text-4xl leading-tight mb-4"
            style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}
          >
            Inclusão com
            <br />
            tecnologia e cuidado.
          </h2>

          <p className="text-white/60 text-sm leading-relaxed max-w-sm">
            Plataforma de gestão e acompanhamento de estudantes com necessidades
            educacionais específicas do Campus Três Lagoas.
          </p>
        </div>
      </div>

      <div
        className="flex-1 flex items-center justify-center p-6"
        style={{ background: "#E6FFE7" }}
      >
        <div className="w-full max-w-md">
          <p
            className="text-2xl font-bold text-foreground mb-1"
            style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}
          >
            Bem-vindo(a)
          </p>

          <p className="text-sm text-muted-foreground mb-6">
            Acesse o sistema com suas credenciais institucionais
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-sm font-medium text-foreground block mb-1.5">
                Matrícula SIAPE
              </label>

              <div className="relative">
                <User
                  size={15}
                  className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted-foreground"
                />

                <input
                  type="text"
                  value={siape}
                  onChange={(e) => setSiape(e.target.value)}
                  placeholder="Informe seu SIAPE"
                  className="w-full pl-10 pr-4 py-2.5 rounded-lg border border-border bg-input-background text-foreground text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:border-accent transition-all"
                />
              </div>
            </div>

            <div>
              <label className="text-sm font-medium text-foreground block mb-1.5">
                Senha
              </label>

              <div className="relative">
                <Shield
                  size={15}
                  className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted-foreground"
                />

                <input
                  type="password"
                  value={pass}
                  onChange={(e) => setPass(e.target.value)}
                  placeholder="Digite sua senha"
                  className="w-full pl-10 pr-4 py-2.5 rounded-lg border border-border bg-input-background text-foreground text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:border-accent transition-all"
                />
              </div>
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-red-50 border border-red-200 flex items-start gap-2">
                <AlertCircle size={16} className="text-red-600 mt-0.5 flex-shrink-0" />
                <p className="text-xs text-red-700">{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 rounded-lg text-sm font-semibold text-white transition-all flex items-center justify-center gap-2 disabled:opacity-70"
              style={{ background: "var(--primary)" }}
            >
              {loading ? "Autenticando..." : "Entrar no sistema"}
            </button>
          </form>

          <p className="text-xs text-muted-foreground mt-6 text-center">
            Desenvolvimento: SIAPE <span className="font-mono">1234567</span> · senha <span className="font-mono">mudar123</span>
          </p>
        </div>
      </div>
    </div>
  );
}
