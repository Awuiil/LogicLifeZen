# LogicLifeZen

Today's weather + dressing guide service: given a place name, it fetches the weather from QWeather and uses LangChain with an OpenAI-compatible LLM to write a dressing guide in Chinese.

Reply to the user in Simplified Chinese.

## Stack and constraints

- Python 3.12 + FastAPI; dependencies managed with **uv** (commit both `pyproject.toml` and `uv.lock`).
- QWeather uses **JWT auth** (Ed25519), not an API key.
- The LLM is `langchain-openai`'s `ChatOpenAI`, reaching an OpenAI-compatible API via `LLM_BASE_URL` (currently DeepSeek). Do not switch to the Anthropic / Claude SDK.
- Code, comments, and docs are in English; the generated guide and QWeather weather text stay in Chinese.

## Layout

```
app/api.py        FastAPI, GET /weather, check_config(), run()
app/qweather.py   QWeather client + JWTSigner
app/advisor.py    LangChain chain: prompt | ChatOpenAI | StrOutputParser
app/config.py     loads .env
start.bat         Windows one-click start
k8s/base          Deployment + Service; overlays/local (Docker Desktop, NodePort 30080), overlays/cloud (2 replicas, image replaced by deploy.sh)
k8s-local.bat     Windows local K8s deploy (args: logs / down)
deploy.sh         IMAGE=registry/image:tag [REGISTRY_USER=user] ./deploy.sh [--build]
```

API: `GET /weather?location=<place>`. 200 returns location/weather/guide; unknown place 404; QWeather or LLM failure 502; missing parameter 422.

## Config and security

- All config lives in `.env` only (copied from `.env.example`). Do not add a second config file.
- `.env.example` must contain placeholders only: no real keys, project IDs, credential IDs, or API hosts.
- Never print the full `LLM_API_KEY` or private key. The key file `ed25519-private.pem` is git-ignored.
- K8s: config is not baked into the image. deploy.sh creates Secrets `weather-agent-env`, `weather-agent-qweather-key`, and `weather-agent-registry` from `.env`, the private key, and registry credentials.

## Run and test

- Start: `start.bat` or `uv run app`, at http://127.0.0.1:8000/docs .
- Test Chinese place names with httpx, not curl (Git Bash encodes Chinese as GBK):
  `.venv/Scripts/python -c "import httpx; print(httpx.get('http://127.0.0.1:8000/weather', params={'location':'杭州'}, timeout=90).json())"`
- Restart the service manually after code changes; uvicorn hot reload is unreliable on Windows.
- Only stop process trees you started yourself; the user may also have a start.bat window open.

## Known pitfalls

- QWeather requires the dedicated API Host from the console; the public `devapi.qweather.com` returns 403. On 401, check the project ID, credential ID, and that the public key matches the private key.
- QWeather returns HTTP 400 `No Such Location` for unknown places, mapped to 404. Place names are fuzzy-matched.
- If any concurrent sub-request fails, the whole request returns 502.
- `*.bat` must be CRLF + UTF-8; `*.sh` and Dockerfile use LF (see `.gitattributes`). Keep the executable bit on `deploy.sh`.

## Git

Develop on `develop`; `main` only receives merges. Commit message format: `feat: <description>`.
