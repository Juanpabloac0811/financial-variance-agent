"""
Financial Variance Agent
========================

A simple autonomous agent that monitors budget-vs-actual financial data
and generates a prioritized action report without step-by-step human
instruction.

Agent pattern:
    PERCEIVE -> load and structure the financial data
    DECIDE    -> apply materiality/threshold rules to flag and prioritize
                 issues, classifying root cause type
    ACT       -> generate a structured, human-readable report with
                 recommended next steps

This is intentionally built without an LLM call so it runs standalone
with zero external dependencies beyond pandas. In a production setting,
the ACT step could hand the flagged items to an LLM (e.g. Claude via the
Anthropic API) to generate natural-language narrative commentary on top
of the structured findings below -- the agent's "decide" logic would stay
the same; only the final write-up would be delegated to the LLM.

Author: Eduardo Arevalo Calonge
"""

import pandas as pd
from dataclasses import dataclass
from typing import List


# ---------------------------------------------------------------------------
# Configuration: what counts as material, and how severity maps to action
# ---------------------------------------------------------------------------

MATERIALITY_THRESHOLD_PCT = 10.0   # variances below this are ignored
HIGH_SEVERITY_PCT = 25.0           # variances above this are "high" severity


@dataclass
class Finding:
    centro_costo: str
    categoria: str
    mes: str
    presupuesto: float
    real: float
    variacion_abs: float
    variacion_pct: float
    severidad: str
    tipo: str  # "sobre-ejecucion" or "sub-ejecucion"
    recomendacion: str


def perceive(csv_path: str) -> pd.DataFrame:
    """Load and lightly validate the raw budget-vs-actual data."""
    df = pd.read_csv(csv_path)
    required_cols = {"centro_costo", "categoria", "mes", "presupuesto", "real"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    df["variacion_abs"] = df["real"] - df["presupuesto"]
    df["variacion_pct"] = (df["variacion_abs"] / df["presupuesto"]) * 100
    return df


def _classify(row) -> tuple[str, str]:
    """Decide severity and root-cause type for a single row."""
    pct = abs(row["variacion_pct"])
    severidad = "Alta" if pct >= HIGH_SEVERITY_PCT else "Media"
    tipo = "Sobre-ejecucion" if row["variacion_abs"] > 0 else "Sub-ejecucion"
    return severidad, tipo


def _recommend(row, severidad: str, tipo: str) -> str:
    """Generate a rule-based recommendation for a flagged finding."""
    if row["categoria"] == "Inversion" and tipo == "Sobre-ejecucion":
        return (
            "Revisar alcance y cronograma del proyecto de CAPEX; validar si "
            "el sobrecosto es puntual (una sola vez) o recurrente antes de "
            "ajustar el forecast del resto del anio."
        )
    if row["categoria"] == "Gasto Operativo" and tipo == "Sobre-ejecucion":
        return (
            "Solicitar sustento del area responsable; evaluar si el gasto "
            "genero un retorno medible o si corresponde a una desviacion "
            "de control que debe corregirse el siguiente mes."
        )
    if row["categoria"] == "Ingreso" and tipo == "Sub-ejecucion":
        return (
            "Escalar a Comercial para entender el driver de la caida "
            "(volumen, precio o mix) y su impacto en el forecast de "
            "cierre de anio."
        )
    if row["categoria"] == "Ingreso" and tipo == "Sobre-ejecucion":
        return (
            "Validar si el ingreso adicional es sostenible; considerar "
            "actualizar el forecast al alza si el driver es estructural."
        )
    return "Monitorear en el proximo cierre; sin accion inmediata requerida."


def decide(df: pd.DataFrame) -> List[Finding]:
    """Apply materiality rules and produce a prioritized list of findings."""
    findings: List[Finding] = []
    material = df[df["variacion_pct"].abs() >= MATERIALITY_THRESHOLD_PCT]

    for _, row in material.iterrows():
        severidad, tipo = _classify(row)
        recomendacion = _recommend(row, severidad, tipo)
        findings.append(
            Finding(
                centro_costo=row["centro_costo"],
                categoria=row["categoria"],
                mes=row["mes"],
                presupuesto=row["presupuesto"],
                real=row["real"],
                variacion_abs=row["variacion_abs"],
                variacion_pct=row["variacion_pct"],
                severidad=severidad,
                tipo=tipo,
                recomendacion=recomendacion,
            )
        )

    # Prioritize: high severity first, then by absolute dollar impact
    findings.sort(key=lambda f: (f.severidad != "Alta", -abs(f.variacion_abs)))
    return findings


def act(findings: List[Finding]) -> str:
    """Render the findings as a structured, human-readable report."""
    if not findings:
        return "No se identificaron desviaciones materiales en el periodo analizado."

    lines = []
    lines.append("=" * 78)
    lines.append("REPORTE AUTOMATICO DE DESVIACIONES PRESUPUESTALES")
    lines.append(f"Umbral de materialidad: {MATERIALITY_THRESHOLD_PCT}%  |  "
                  f"Hallazgos: {len(findings)}")
    lines.append("=" * 78)

    for i, f in enumerate(findings, start=1):
        lines.append("")
        lines.append(f"[{i}] {f.centro_costo}  ({f.mes})  -  Severidad: {f.severidad}")
        lines.append(
            f"    Presupuesto: {f.presupuesto:,.0f}   Real: {f.real:,.0f}   "
            f"Variacion: {f.variacion_abs:+,.0f} ({f.variacion_pct:+.1f}%)  "
            f"[{f.tipo}]"
        )
        lines.append(f"    Recomendacion: {f.recomendacion}")

    lines.append("")
    lines.append("=" * 78)
    n_alta = sum(1 for f in findings if f.severidad == "Alta")
    lines.append(
        f"Resumen: {n_alta} hallazgo(s) de severidad ALTA requieren "
        f"atencion prioritaria antes del proximo cierre."
    )
    return "\n".join(lines)


def run(csv_path: str) -> str:
    """End-to-end agent run: perceive -> decide -> act."""
    df = perceive(csv_path)
    findings = decide(df)
    return act(findings)


if __name__ == "__main__":
    report = run("data/budget_vs_actual.csv")
    print(report)