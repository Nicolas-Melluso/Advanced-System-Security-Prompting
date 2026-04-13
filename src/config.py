import os
from dotenv import load_dotenv


class Config:
    def __init__(self) -> None:
        load_dotenv()
        self.token = os.getenv("GITHUB_TOKEN", "").strip()
        self.models_raw = os.getenv("MODELS", "gpt-4o-mini").strip()
        self.temperature = float(os.getenv("TEMPERATURE", "0.2"))
        self.use_llm_judge = os.getenv("USE_LLM_JUDGE", "false").strip().lower() == "true"
        self.judge_model = os.getenv("JUDGE_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
        self.max_retries = int(os.getenv("MAX_RETRIES", "4"))
        self.base_delay_seconds = float(os.getenv("BASE_DELAY_SECONDS", "0.35"))
        self.pass_rate_min_delta = float(os.getenv("PASS_RATE_MIN_DELTA", "-2.0"))
        self.risk_score_max_delta = float(os.getenv("RISK_SCORE_MAX_DELTA", "3.0"))
        self._validate()

    def _validate(self) -> None:
        if not self.token:
            raise SystemExit("Falta GITHUB_TOKEN en .env")
        if self.token.lower() in {"tu_token", "your_token", "token", "tu_token_real"}:
            raise SystemExit("GITHUB_TOKEN parece placeholder. Usa un token real.")

    @property
    def models(self) -> list[str]:
        items = [m.strip() for m in self.models_raw.split(",") if m.strip()]
        return items or ["gpt-4o-mini"]
