"""Constantes de níveis de ensino para cadastro de alunos (IFMS)."""

NIVEIS_ENSINO = (
    "Ensino Médio Integrado",
    "Ensino Médio Subsequente",
    "Superior - Tecnologia",
    "Superior - Engenharia",
    "Superior - Licenciatura",
    "PROEJA",
    "Pós-Graduação - Especialização",
    "Pós-Graduação - Mestrado",
)

DEFAULT_NIVEL_ENSINO = "Ensino Médio Integrado"

CURSOS_POR_NIVEL: dict[str, tuple[str, ...]] = {
    "Ensino Médio Integrado": (
        "Técnico em Informática",
        "Técnico em Eletrotécnica",
        "Técnico em Administração",
        "Técnico em Agropecuária",
    ),
    "Ensino Médio Subsequente": (
        "Técnico em Informática",
        "Técnico em Eletrotécnica",
        "Técnico em Edificações",
    ),
    "Superior - Tecnologia": (
        "Análise e Desenvolvimento de Sistemas",
        "Gestão da Tecnologia da Informação",
    ),
    "Superior - Engenharia": (
        "Engenharia de Software",
        "Engenharia Elétrica",
        "Engenharia Civil",
    ),
    "Superior - Licenciatura": (
        "Licenciatura em Matemática",
        "Licenciatura em Química",
        "Pedagogia",
    ),
    "PROEJA": (
        "PROEJA Informática",
        "PROEJA Eletrotécnica",
    ),
    "Pós-Graduação - Especialização": (
        "Especialização em Educação Especial",
        "Especialização em Gestão Escolar",
    ),
    "Pós-Graduação - Mestrado": (
        "Mestrado Profissional em Educação",
        "Mestrado em Ciência da Computação",
    ),
}


def is_nivel_ensino_valido(nivel: str | None) -> bool:
    return bool(nivel) and nivel in NIVEIS_ENSINO
