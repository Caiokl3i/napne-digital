/** Catálogo de níveis de ensino alinhado ao backend (IFMS). */

export const NIVEIS_ENSINO = [
  "Ensino Médio Integrado",
  "Ensino Médio Subsequente",
  "Superior - Tecnologia",
  "Superior - Engenharia",
  "Superior - Licenciatura",
  "PROEJA",
  "Pós-Graduação - Especialização",
  "Pós-Graduação - Mestrado",
] as const;

export type NivelEnsino = (typeof NIVEIS_ENSINO)[number];

export const DEFAULT_NIVEL_ENSINO: NivelEnsino = "Ensino Médio Integrado";

export const CURSOS_POR_NIVEL: Record<NivelEnsino, readonly string[]> = {
  "Ensino Médio Integrado": [
    "Técnico em Informática",
    "Técnico em Eletrotécnica",
    "Técnico em Administração",
    "Técnico em Agropecuária",
  ],
  "Ensino Médio Subsequente": [
    "Técnico em Informática",
    "Técnico em Eletrotécnica",
    "Técnico em Edificações",
  ],
  "Superior - Tecnologia": [
    "Análise e Desenvolvimento de Sistemas",
    "Gestão da Tecnologia da Informação",
  ],
  "Superior - Engenharia": [
    "Engenharia de Software",
    "Engenharia Elétrica",
    "Engenharia Civil",
  ],
  "Superior - Licenciatura": [
    "Licenciatura em Matemática",
    "Licenciatura em Química",
    "Pedagogia",
  ],
  PROEJA: ["PROEJA Informática", "PROEJA Eletrotécnica"],
  "Pós-Graduação - Especialização": [
    "Especialização em Educação Especial",
    "Especialização em Gestão Escolar",
  ],
  "Pós-Graduação - Mestrado": [
    "Mestrado Profissional em Educação",
    "Mestrado em Ciência da Computação",
  ],
};

export const periodosPorNivel = (nivel: string): string[] => {
  if (nivel.startsWith("Pós-Graduação")) {
    return ["1º Semestre", "2º Semestre", "3º Semestre", "4º Semestre"];
  }
  if (nivel.startsWith("Superior")) {
    return Array.from({ length: 10 }, (_, i) => `${i + 1}º Semestre`);
  }
  if (nivel === "PROEJA" || nivel.startsWith("Ensino Médio")) {
    return Array.from({ length: 6 }, (_, i) => `${i + 1}º Semestre`);
  }
  return Array.from({ length: 6 }, (_, i) => `${i + 1}º Semestre`);
};

export const cursosDoNivel = (nivel: string): string[] => {
  const cursos = CURSOS_POR_NIVEL[nivel as NivelEnsino];
  return cursos ? [...cursos] : [];
};

export const inferNivelFromCurso = (curso: string): NivelEnsino => {
  for (const nivel of NIVEIS_ENSINO) {
    if (CURSOS_POR_NIVEL[nivel].includes(curso)) {
      return nivel;
    }
  }
  return DEFAULT_NIVEL_ENSINO;
};
