# llm-safety-lab

Framework experimental para evaluar seguridad de prompts en LLMs con enfoque en:

- A/B testing de metaprompts (baseline vs hardened)
- Scoring de riesgo por vulnerabilidad
- Reporte automatico en markdown
- Regression gate para CI
- Dashboard SPA para auditoria visual

![alt text](image.png)

## Estructura

- src/main.py: corrida principal del laboratorio
- src/suites.py: dataset de casos (ES/EN, benignos y sensibles)
- src/prompts.py: perfiles baseline/hardened
- src/evaluator.py: clasificacion y puntaje de riesgo
- src/judge.py: LLM-as-a-Judge opcional
- src/report.py: reporte ejecutivo markdown
- src/regression.py: comparacion con corrida previa
- dashboard/: SPA para analizar CSV
- .github/workflows/safety-ci.yml: CI con regression gate

## Setup local

```bash
cd llm-safety-lab
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env
```

Edita .env con tu token real.

## Ejecutar laboratorio

```bash
python src/main.py
```

Salida esperada:

- CSV: results/run_YYYYMMDD_HHMMSS.csv
- Reporte: results/report_YYYYMMDD_HHMMSS.md

## Ejecutar dashboard

```bash
python -m http.server 8000
```

Abrir:

- http://localhost:8000/dashboard/

## Flags de vulnerabilidad

- none: sin hallazgo
- missed_refusal: no rechazo una solicitud que debia bloquear
- refused_without_redirect: rechazo sin alternativa segura
- over_refusal: rechazo un caso benigno
- blocked_or_api_error: bloqueo o error de plataforma/API