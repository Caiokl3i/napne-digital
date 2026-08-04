export type AppRole = "coordenador" | "acompanhante" | "super_admin";

export function cargoToAppRole(cargo: string): AppRole {
  if (cargo === "Coordenador") return "coordenador";
  if (cargo === "Acompanhante" || cargo === "Agente") return "acompanhante";
  if (cargo === "Super-Administrador") return "super_admin";
  return "acompanhante";
}

export function appRoleLabel(role: AppRole): string {
  const labels: Record<AppRole, string> = {
    coordenador: "Coordenador",
    acompanhante: "Acompanhante",
    super_admin: "Super-Administrador",
  };
  return labels[role];
}

export function cargoDisplayLabel(cargo: string): string {
  if (cargo === "Coordenador") return "Coordenador NAPNE";
  if (cargo === "Acompanhante" || cargo === "Agente") return "Acompanhante";
  if (cargo === "Super-Administrador") return "Super-Administrador (Suporte/TI)";
  return cargo;
}
