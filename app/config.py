import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    # 和风天气控制台 -> 设置 中查看的专属 API Host，例如 abc1234xyz.re.qweatherapi.com
    qweather_api_host: str
    # JWT 认证：项目 ID (sub)、凭据 ID (kid)、Ed25519 私钥 PEM
    qweather_project_id: str
    qweather_key_id: str
    qweather_private_key: str
    # OpenAI 兼容接口
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_max_tokens: int


def _require(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(f"缺少环境变量: {name}（参见 .env.example）")
    return val


def _load_private_key() -> str:
    path = os.getenv("QWEATHER_PRIVATE_KEY_PATH", "").strip()
    if path:
        p = Path(path)
        if not p.is_file():
            raise RuntimeError(
                f"找不到和风天气私钥文件: {p.resolve()}\n"
                "  生成方法: openssl genpkey -algorithm ED25519 -out ed25519-private.pem\n"
                "            openssl pkey -pubout -in ed25519-private.pem > ed25519-public.pem\n"
                "  然后把 ed25519-public.pem 上传到和风天气控制台"
            )
        return p.read_text(encoding="utf-8")
    key = os.getenv("QWEATHER_PRIVATE_KEY", "").strip()
    if not key:
        raise RuntimeError("需设置 QWEATHER_PRIVATE_KEY_PATH 或 QWEATHER_PRIVATE_KEY（参见 .env.example）")
    # 允许在 .env 中用 \n 写成单行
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
