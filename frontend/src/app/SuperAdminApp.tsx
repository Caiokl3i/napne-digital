import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  HelpCircle,
  LogOut,
  Shield,
  UserCircle2,
  Users,
} from "lucide-react";
import { toast } from "sonner";
import type { LoggedInUser } from "./App";
import HelpScreen from "./HelpScreen";
import { apiClient, type Usuario } from "../services/api";
import { cargoDisplayLabel } from "../lib/auth";

type Screen = "coordenacao" | "profile" | "help";

export default function SuperAdminApp({
  currentUser,
  onLogout,
}: {
  currentUser: LoggedInUser;
  onLogout: () => void;
}) {
  const [activeNav, setActiveNav] = useState<Screen>("coordenacao");

  const titles: Record<Screen, string> = {
    coordenacao: "Coordenação NAPNE",
    profile: "Meu Perfil",
    help: "Ajuda / FAQ",
  };

  return (
    <div className="min-h-screen flex bg-[#f3f7f4]">
      <aside className="w-64 flex-shrink-0 border-r border-border bg-[var(--primary)] text-white flex flex-col">
        <div className="px-5 py-6 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div
              className="w-10 h-10 rounded-xl flex items-center justify-center"
              style={{ background: "#63AB71" }}
            >
              <Shield size={18} className="text-white" />
            </div>
            <div>
              <p className="font-bold text-sm leading-tight" style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}>
                NAPNE Digital
              </p>
              <p className="text-white/60 text-[11px]">Suporte / TI</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {(
            [
              { id: "coordenacao" as const, label: "Coordenação NAPNE", icon: Users },
              { id: "profile" as const, label: "Meu Perfil", icon: UserCircle2 },
              { id: "help" as const, label: "Ajuda", icon: HelpCircle },
            ] as const
          ).map(({ id, label, icon: Icon }) => {
            const active = activeNav === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => setActiveNav(id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm transition-colors ${
                  active ? "bg-white/15 text-white font-semibold" : "text-white/75 hover:bg-white/10 hover:text-white"
                }`}
              >
                <Icon size={16} />
                {label}
              </button>
            );
          })}
        </nav>

        <div className="px-4 py-4 border-t border-white/10 space-y-3">
          <div>
            <p className="text-xs text-white/50">Logado como</p>
            <p className="text-sm font-medium truncate">{currentUser.name}</p>
            <p className="text-[11px] text-white/60">{cargoDisplayLabel(currentUser.cargo)}</p>
          </div>
          <button
            type="button"
            onClick={onLogout}
            className="w-full flex items-center justify-center gap-2 py-2 rounded-lg text-sm bg-white/10 hover:bg-white/15 transition-colors"
          >
            <LogOut size={14} /> Sair
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 border-b border-border bg-white px-6 flex items-center">
          <h1 className="text-sm font-bold text-foreground" style={{ fontFamily: "Plus Jakarta Sans, sans-serif" }}>
            {titles[activeNav]}
          </h1>
        </header>
        <main className="flex-1 overflow-auto p-6">
          {activeNav === "coordenacao" && <CoordenacaoScreen />}
          {activeNav === "profile" && <SuperAdminProfileScreen />}
          {activeNav === "help" && <HelpScreen mode="super_admin" />}
        </main>
      </div>
    </div>
  );
}

function CoordenacaoScreen() {
  const [coordenadores, setCoordenadores] = useState<Usuario[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const [nome, setNome] = useState("");
  const [email, setEmail] = useState("");
  const [siape, setSiape] = useState("");
  const [cpf, setCpf] = useState("");
  const [senha, setSenha] = useState("");
  const [desativarAtual, setDesativarAtual] = useState(true);
  const [formMessage, setFormMessage] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const list = await apiClient.getCoordenadores({ apenas_ativos: false });
      setCoordenadores(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao carregar coordenadores");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const ativo = coordenadores.find((c) => c.status === "Ativo" || c.ativo);

  const handleTransfer = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormMessage("");
    const siapeDigits = siape.replace(/\D/g, "");
    const cpfDigits = cpf.replace(/\D/g, "");

    if (!nome.trim() || nome.trim().length < 3) {
      setFormMessage("Informe o nome completo (mín. 3 caracteres).");
      return;
    }
    if (!email.trim()) {
      setFormMessage("Informe o e-mail institucional.");
      return;
    }
    if (siapeDigits.length !== 7) {
      setFormMessage("O SIAPE do coordenador deve ter 7 dígitos.");
      return;
    }
    if (cpfDigits && (cpfDigits.length !== 11 || /^(\d)\1+$/.test(cpfDigits))) {
      setFormMessage("CPF inválido.");
      return;
    }
    if (senha.trim() && senha.trim().length < 8) {
      setFormMessage("Senha temporária com mínimo 8 caracteres (ou deixe em branco).");
      return;
    }

    try {
      setSaving(true);
      const result = await apiClient.transferCoordenador({
        nome: nome.trim(),
        email: email.trim(),
        siape: siapeDigits,
        ...(cpfDigits ? { cpf: cpfDigits } : {}),
        ...(senha.trim() ? { senha: senha.trim() } : {}),
        desativar_atual: desativarAtual,
      });
      await load();
      setNome("");
      setEmail("");
      setSiape("");
      setCpf("");
      setSenha("");
      const temp = result.coordenador.senha_temporaria;
      if (temp) {
        toast.success(`Coordenador definido. Senha temporária: ${temp}`);
      } else {
        toast.success("Coordenador do NAPNE atualizado com sucesso.");
      }
    } catch (err) {
      setFormMessage(err instanceof Error ? err.message : "Falha na transferência");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-4xl space-y-6">
      <div className="rounded-xl border border-border bg-white p-5">
        <p className="text-sm font-semibold text-foreground">Coordenador ativo</p>
        <p className="text-xs text-muted-foreground mt-1">
          Este perfil gerencia a equipe pedagógica. O Super-Administrador não realiza operações do dia a dia
          (alunos, atendimentos, reuniões).
        </p>
        {loading ? (
          <p className="text-sm text-muted-foreground mt-4">Carregando...</p>
        ) : error ? (
          <div className="mt-4 p-3 rounded-lg bg-red-50 border border-red-200 flex gap-2 text-xs text-red-700">
            <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
            {error}
          </div>
        ) : ativo ? (
          <div className="mt-4 flex flex-wrap gap-4 text-sm">
            <div>
              <p className="text-xs text-muted-foreground">Nome</p>
              <p className="font-medium">{ativo.nome}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">SIAPE</p>
              <p className="font-mono">{ativo.siape || "—"}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">E-mail</p>
              <p>{ativo.email}</p>
            </div>
          </div>
        ) : (
          <p className="mt-4 text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
            Nenhum coordenador ativo. Cadastre o coordenador do NAPNE abaixo.
          </p>
        )}

        {coordenadores.filter((c) => c.status === "Inativo" || c.ativo === false).length > 0 && (
          <div className="mt-5 pt-4 border-t border-border">
            <p className="text-xs font-medium text-muted-foreground mb-2">Histórico (inativos)</p>
            <ul className="space-y-1.5">
              {coordenadores
                .filter((c) => c.status === "Inativo" || c.ativo === false)
                .map((c) => (
                  <li key={c.id} className="text-xs text-muted-foreground">
                    {c.nome} · SIAPE {c.siape || "—"} · {c.email}
                  </li>
                ))}
            </ul>
          </div>
        )}
      </div>

      <form onSubmit={handleTransfer} className="rounded-xl border border-border bg-white p-5 space-y-4">
        <div>
          <p className="text-sm font-semibold text-foreground">
            {ativo ? "Substituir coordenador" : "Cadastrar coordenador"}
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            O coordenador atual será desativado (recomendado) e o novo receberá senha temporária no 1º acesso.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 gap-3">
          <div className="sm:col-span-2">
            <label className="text-xs font-medium text-foreground block mb-1">Nome completo</label>
            <input
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-foreground block mb-1">E-mail institucional</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-foreground block mb-1">SIAPE</label>
            <input
              value={siape}
              onChange={(e) => setSiape(e.target.value)}
              maxLength={7}
              placeholder="7 dígitos"
              className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm font-mono focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-foreground block mb-1">CPF (opcional)</label>
            <input
              value={cpf}
              onChange={(e) => setCpf(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-foreground block mb-1">Senha temporária (opcional)</label>
            <input
              type="password"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              placeholder="Deixe vazio para gerar"
              className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm focus:outline-none focus:ring-2 focus:ring-ring"
            />
          </div>
        </div>

        <label className="flex items-start gap-2 text-xs text-foreground cursor-pointer">
          <input
            type="checkbox"
            checked={desativarAtual}
            onChange={(e) => setDesativarAtual(e.target.checked)}
            className="mt-0.5"
          />
          <span>
            Desativar o coordenador ativo atual antes de cadastrar o novo (recomendado para manter um único
            coordenador).
          </span>
        </label>

        {formMessage && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 flex gap-2 text-xs text-red-700">
            <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
            {formMessage}
          </div>
        )}

        <button
          type="submit"
          disabled={saving}
          className="px-4 py-2.5 rounded-lg text-sm font-semibold text-white disabled:opacity-70"
          style={{ background: "var(--accent)" }}
        >
          {saving ? "Salvando..." : ativo ? "Transferir coordenação" : "Cadastrar coordenador"}
        </button>
      </form>
    </div>
  );
}

function SuperAdminProfileScreen() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [siape, setSiape] = useState("");
  const [cargo, setCargo] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState<"success" | "error">("error");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const me = await apiClient.getMe();
        if (!active) return;
        setName(me.nome);
        setEmail(me.email);
        setSiape(me.siape || "");
        setCargo(me.cargo);
      } catch (err) {
        if (active) setMessage(err instanceof Error ? err.message : "Erro ao carregar perfil");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage("");
    if (!name.trim() || name.trim().length < 3) {
      setMessageType("error");
      setMessage("Nome inválido.");
      return;
    }
    const wantsPassword = Boolean(currentPassword || newPassword || confirmPassword);
    if (wantsPassword) {
      if (!currentPassword || newPassword.length < 8 || !/[A-Za-z]/.test(newPassword) || !/\d/.test(newPassword)) {
        setMessageType("error");
        setMessage("Nova senha: mín. 8 caracteres com letras e números; informe a senha atual.");
        return;
      }
      if (newPassword !== confirmPassword) {
        setMessageType("error");
        setMessage("Confirmação da nova senha não confere.");
        return;
      }
    }

    try {
      setSaving(true);
      const updated = await apiClient.updateMe({
        nome: name.trim(),
        email: email.trim(),
        ...(wantsPassword
          ? { senha_atual: currentPassword, nova_senha: newPassword }
          : {}),
      });
      setName(updated.nome);
      setEmail(updated.email);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setMessageType("success");
      setMessage("Perfil atualizado.");
      toast.success("Perfil atualizado.");
    } catch (err) {
      setMessageType("error");
      setMessage(err instanceof Error ? err.message : "Erro ao salvar");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <p className="text-sm text-muted-foreground">Carregando perfil...</p>;
  }

  return (
    <form onSubmit={handleSave} className="max-w-lg rounded-xl border border-border bg-white p-5 space-y-4">
      <div>
        <p className="text-xs text-muted-foreground">Cargo</p>
        <p className="text-sm font-medium">{cargoDisplayLabel(cargo)}</p>
      </div>
      <div>
        <p className="text-xs text-muted-foreground">SIAPE</p>
        <p className="text-sm font-mono">{siape || "—"}</p>
      </div>
      <div>
        <label className="text-xs font-medium block mb-1">Nome</label>
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm"
        />
      </div>
      <div>
        <label className="text-xs font-medium block mb-1">E-mail</label>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm"
        />
      </div>
      <div className="pt-2 border-t border-border space-y-3">
        <p className="text-xs font-semibold text-foreground">Alterar senha</p>
        <input
          type="password"
          placeholder="Senha atual"
          value={currentPassword}
          onChange={(e) => setCurrentPassword(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm"
        />
        <input
          type="password"
          placeholder="Nova senha"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm"
        />
        <input
          type="password"
          placeholder="Confirmar nova senha"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          className="w-full px-3 py-2 rounded-lg border border-border bg-input-background text-sm"
        />
      </div>
      {message && (
        <p className={`text-xs ${messageType === "success" ? "text-emerald-700" : "text-red-700"}`}>{message}</p>
      )}
      <button
        type="submit"
        disabled={saving}
        className="px-4 py-2 rounded-lg text-sm font-semibold text-white disabled:opacity-70"
        style={{ background: "var(--primary)" }}
      >
        {saving ? "Salvando..." : "Salvar alterações"}
      </button>
    </form>
  );
}
