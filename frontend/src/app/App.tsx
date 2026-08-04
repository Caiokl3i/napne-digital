import { useEffect, useState } from "react";
import { User, Shield, AlertCircle, Lock, CheckCircle } from "lucide-react";
import { toast } from "sonner";
import CoordenadorApp from "./coordenador";
import SuperAdminApp from "./SuperAdminApp";
import LgpdConsentScreen from "./LgpdConsentScreen";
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
  mustChangePassword?: boolean;
  mustAcceptLgpd?: boolean;
  cpf?: string | null;
}

function isStrongPassword(password: string) {
  return password.length >= 8 && /[A-Za-z]/.test(password) && /\d/.test(password);
}

function mapMeToUser(
  me: {
    id?: number;
    siape?: string | null;
    cpf?: string | null;
    nome: string;
    cargo: string;
    email: string;
    primeiro_acesso?: boolean;
    lgpd_precisa_aceitar?: boolean;
  },
  id = 0
): LoggedInUser {
  return {
    id: me.id ?? id,
    siape: me.siape ?? "",
    cpf: me.cpf ?? null,
    name: me.nome,
    email: me.email,
    cargo: me.cargo,
    role: cargoToAppRole(me.cargo),
    mustChangePassword: Boolean(me.primeiro_acesso),
    mustAcceptLgpd: Boolean(me.lgpd_precisa_aceitar),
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

  const handlePasswordChanged = (user: LoggedInUser) => {
    setLoggedInUser({ ...user, mustChangePassword: false });
  };

  const handleLgpdAccepted = () => {
    setLoggedInUser((current) => (current ? { ...current, mustAcceptLgpd: false } : current));
  };

  if (bootstrapping) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: "var(--primary)" }}>
        <p className="text-white text-sm">Carregando sessão...</p>
      </div>
    );
  }

  if (loggedInUser?.mustChangePassword) {
    return (
      <>
        <Toaster />
        <FirstAccessPasswordScreen
          user={loggedInUser}
          onCompleted={handlePasswordChanged}
          onLogout={handleLogout}
        />
      </>
    );
  }

  if (loggedInUser?.mustAcceptLgpd) {
    return (
      <>
        <Toaster />
        <LgpdConsentScreen onAccepted={handleLgpdAccepted} onLogout={handleLogout} />
      </>
    );
  }

  if (loggedInUser) {
    if (loggedInUser.role === "super_admin") {
      return (
        <>
          <Toaster />
          <SuperAdminApp currentUser={loggedInUser} onLogout={handleLogout} />
        </>
      );
    }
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

function FirstAccessPasswordScreen({
  user,
  onCompleted,
  onLogout,
}: {
  user: LoggedInUser;
  onCompleted: (user: LoggedInUser) => void;
  onLogout: () => void;
}) {
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!currentPassword || !newPassword || !confirmPassword) {
      setError("Preencha todos os campos.");
      return;
    }
    if (!isStrongPassword(newPassword)) {
      setError("A nova senha deve ter no mínimo 8 caracteres, com letras e números.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("A confirmação da nova senha não confere.");
      return;
    }
    if (newPassword === currentPassword) {
      setError("A nova senha deve ser diferente da senha temporária.");
      return;
    }

    setLoading(true);
    try {
      const updated = await apiClient.updateMe({
        senha_atual: currentPassword,
        nova_senha: newPassword,
      });
      toast.success("Senha redefinida com sucesso.");
      onCompleted(mapMeToUser(updated, user.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Não foi possível redefinir a senha.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-6" style={{ background: "var(--primary)" }}>
      <div className="w-full max-w-md bg-card rounded-xl border border-border shadow-2xl overflow-hidden">
        <div className="px-6 py-5 border-b border-border" style={{ background: "var(--primary)" }}>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: "#63AB71" }}>
              <Lock size={18} className="text-white" />
            </div>
            <div>
              <p className="text-white font-bold" style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}>
                Primeiro acesso
              </p>
              <p className="text-white/70 text-xs">Redefina sua senha para continuar</p>
            </div>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="p-6 space-y-4">
          <div className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-2.5 text-xs text-amber-800">
            Olá, <strong>{user.name}</strong>. Por segurança, a senha temporária precisa ser trocada
            antes de acessar o sistema.
          </div>

          <div>
            <label className="text-sm font-medium text-foreground block mb-1.5">Senha temporária atual</label>
            <input
              type="password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              autoComplete="current-password"
              className="w-full px-3 py-2.5 rounded-lg border border-border bg-input-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-foreground block mb-1.5">Nova senha</label>
            <input
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              autoComplete="new-password"
              placeholder="Mín. 8 caracteres, letras e números"
              className="w-full px-3 py-2.5 rounded-lg border border-border bg-input-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div>
            <label className="text-sm font-medium text-foreground block mb-1.5">Confirmar nova senha</label>
            <input
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              autoComplete="new-password"
              className="w-full px-3 py-2.5 rounded-lg border border-border bg-input-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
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
            style={{ background: "var(--accent)" }}
          >
            {loading ? "Salvando..." : (
              <>
                <CheckCircle size={16} /> Definir senha e entrar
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
        </form>
      </div>
    </div>
  );
}

function LoginScreen({
  onLoginSuccess,
}: {
  onLoginSuccess: (user: LoggedInUser) => void;
}) {
  const [identifier, setIdentifier] = useState("");
  const [pass, setPass] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!identifier.trim() || !pass.trim()) {
      setError("Informe SIAPE, e-mail ou CPF, e a senha");
      return;
    }

    setLoading(true);

    try {
      const response = await apiClient.login({
        identificador: identifier.trim(),
        senha: pass.trim(),
      });

      if (response.success && response.data) {
        apiClient.setToken(response.data.access_token);
        const currentUser = await apiClient.getMe();
        onLoginSuccess({
          ...mapMeToUser(currentUser, response.data.usuario_id),
          mustChangePassword:
            Boolean(currentUser.primeiro_acesso) || Boolean(response.data.primeiro_acesso),
          mustAcceptLgpd:
            Boolean(currentUser.lgpd_precisa_aceitar) ||
            Boolean((response.data as { lgpd_precisa_aceitar?: boolean }).lgpd_precisa_aceitar),
        });
        return;
      }
      setError(response.message || "Identificador ou senha inválidos");
    } catch (err) {
      apiClient.clearToken();
      setError(err instanceof Error ? err.message : "Identificador ou senha inválidos");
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
            Entre com SIAPE, e-mail institucional ou CPF
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="text-sm font-medium text-foreground block mb-1.5">
                SIAPE, e-mail ou CPF
              </label>

              <div className="relative">
                <User
                  size={15}
                  className="absolute left-3.5 top-1/2 -translate-y-1/2 text-muted-foreground"
                />

                <input
                  type="text"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="Ex: 1234567, email@ifms.edu.br ou CPF"
                  autoComplete="username"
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

          {import.meta.env.DEV && (
          <p className="text-xs text-muted-foreground mt-6 text-center">
            Dev · Coord: SIAPE <span className="font-mono">1234567</span> · Super-Admin:{" "}
            <span className="font-mono">9999999</span> · senha <span className="font-mono">mudar123</span>
          </p>
          )}
        </div>
      </div>
    </div>
  );
}
