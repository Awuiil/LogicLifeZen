import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    # Dedicated API Host from QWeather Console -> Settings, e.g. abc1234xyz.re.qweatherapi.com
    qweather_api_host: str
    # JWT auth: project ID (sub), credential ID (kid), Ed25519 private key PEM
    qweather_project_id: str
    qweather_key_id: str
    qweather_private_key: str
    # OpenAI-compatible API
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_max_tokens: int


def _require(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(f"Missing environment variable: {name} (see .env.example)")
    return val


def _load_private_key() -> str:
    path = os.getenv("QWEATHER_PRIVATE_KEY_PATH", "").strip()
    if path:
        p = Path(path)
        if not p.is_file():
            raise RuntimeError(
                f"QWeather private key file not found: {p.resolve()}\n"
                "  Generate it with: openssl genpkey -algorithm ED25519 -out ed25519-private.pem\n"
                "                    openssl pkey -pubout -in ed25519-private.pem > ed25519-public.pem\n"
                "  then upload ed25519-public.pem to the QWeather console"
            )
        return p.read_text(encoding="utf-8")
    key = os.getenv("QWEATHER_PRIVATE_KEY", "").strip()
    if not key:
        raise RuntimeError("Set QWEATHER_PRIVATE_KEY_PATH or QWEATHER_PRIVATE_KEY (see .env.example)")
    # Allow writing the key on one line in .env using \n
    return key.replace("\\n", "\n")


def get_settings() -> Settings:
    host = _require("QWEATHER_API_HOST").removeprefix("https://").removeprefix("http://").rstrip("/")
    return Settings(
        qweather_api_host=host,
        qweather_project_id=_require("QWEATHER_PROJECT_ID"),
        qweather_key_id=_require("QWEATHER_KEY_ID"),
        qweather_private_key=_load_private_key(),
        llm_base_url=_require("LLM_BASE_URL"),
        llm_api_key=_require("LLM_API_KEY"),
        llm_model=_require("LLM_MODEL"),
        llm_max_tokens=int(os.getenv("LLM_MAX_TOKENS", "1024")),
    )
