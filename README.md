# Financial Variance Agent

A small autonomous agent that monitors budget-vs-actual financial data and
generates a **prioritized, actionable report** without step-by-step human
instruction — you give it the data, it decides what matters and what to do
about it.

## The agent pattern

Most "AI + Excel" workflows are really just a chatbot answering one question
at a time. An **agent** is different: you give it a goal, and it decides on
its own how to get there.

This project implements the three-step loop that defines an agent:

| Step | What it does |
|---|---|
| **Perceive** | Loads and structures the raw budget-vs-actual data |
| **Decide** | Applies materiality thresholds, classifies severity and root-cause type, and prioritizes findings by dollar impact |
| **Act** | Generates a structured report with specific, context-aware recommendations for each finding |

No part of this requires a human to manually flag which line items to look
at, decide what "material" means row by row, or write the recommendation —
the agent does all of that on its own, following rules encoded once.

## Example output

Given a CSV of budget vs. actual by cost center and month, the agent:

1. Flags every line item whose variance exceeds a materiality threshold (10% by default)
2. Classifies each as **CAPEX / OPEX / Revenue**, **over-execution / under-execution**, and **High / Medium severity**
3. Sorts findings so the highest-impact issues appear first
4. Writes a **different recommendation depending on the type of finding** — a CAPEX overrun gets a different next step than a revenue shortfall

```
[1] CAPEX-Infraestructura  (2026-06)  -  Severidad: Alta
    Presupuesto: 850,000   Real: 1,120,000   Variacion: +270,000 (+31.8%)  [Sobre-ejecucion]
    Recomendacion: Revisar alcance y cronograma del proyecto de CAPEX; validar si
    el sobrecosto es puntual (una sola vez) o recurrente antes de ajustar el
    forecast del resto del anio.
```

## Why this matters for FP&A / Control de Gestión roles

This is a direct, functional example of what "AI agents applied to finance"
looks like in practice — not a theoretical concept, but a working script that
could sit on top of a real budget file (Excel export, SAP extract, Power BI
dataset) and produce a first-pass variance report automatically, freeing an
analyst's time for judgment calls rather than data wrangling.

## Extending this with an LLM

The `decide()` step here uses deterministic rules (thresholds, category
lookups) so the project runs standalone with no API key required. In a
production setting, the same **perceive → decide → act** structure would
stay intact — only the final `act()` step would hand the structured findings
to an LLM (e.g., the Anthropic API) to generate a more natural, narrative
write-up, or to answer follow-up questions about a specific finding.

## Usage

```bash
pip install pandas
python variance_agent.py
```

Edit `data/budget_vs_actual.csv` to point at your own budget-vs-actual data
(same column structure: `centro_costo, categoria, mes, presupuesto, real`).

## Author

Eduardo Arévalo Calonge — [Financial Modeling Portfolio](https://sites.google.com/view/valuation-models-portfolio-opt/página-principal)
