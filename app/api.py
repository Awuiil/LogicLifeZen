import asyncio
import logging
import sys
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Query, Request
from pydantic import BaseModel

from app.advisor import DressingAdvisor
from app.config import get_settings
from app.qweather import (
    City,
    CityNotFoundError,
    DailyWeather,
    DressingIndex,
    JWTSigner,
    NowWeather,
    QWeatherClient,
    QWeatherError,
)

logger = logging.getLogger(__name__)


class WeatherInfo(BaseModel):
    now: NowWeather
    today: DailyWeather
    dressing_index: DressingIndex | None = None


class WeatherGuideResponse(BaseModel):
    location: City
    weather: WeatherInfo
    guide: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    signer = JWTSigner(settings.qweather_project_id, settings.qweather_key_id, settings.qweather_private_key)
    app.state.qweather = QWeatherClient(settings.qweather_api_host, signer)
    app.state.advisor = DressingAdvisor(
        settings.llm_base_url, settings.llm_api_key, settings.llm_model, settings.llm_max_tokens
    )
    try:
        yield
    finally:
        await app.state.qweather.aclose()


def create_app() -> FastAPI:
    app = FastAPI(title="LogicLifeZen Weather & Dressing Guide", lifespan=lifespan)

    @app.get("/")
    async def root():
        return {"message": "service is running"}

    @app.get("/weather", response_model=WeatherGuideResponse)
    async def weather_guide(
        request: Request,
        location: str = Query(..., min_length=1, max_length=50, description="Place name in Chinese or English, e.g. Beijing, Hangzhou, Tokyo"),
    ):
        qw: QWeatherClient = request.app.state.qweather
        advisor: DressingAdvisor = request.app.state.advisor

        try:
            city = await qw.lookup_city(location.strip())
            now, today, index = await asyncio.gather(
                qw.now(city.id), qw.today(city.id), qw.dressing_index(city.id)
            )
        except CityNotFoundError:
            raise HTTPException(status_code=404, detail=f"Location not found: {location}")
        except QWeatherError as e:
            logger.exception("QWeather request failed")
            raise HTTPException(status_code=502, detail=str(e))

        try:
            guide = await advisor.generate(city, now, today, index)
        except Exception as e:
            logger.exception("Dressing guide generation failed")
            raise HTTPException(status_code=502, detail=f"Failed to generate dressing guide: {e}")

        return WeatherGuideResponse(
            location=city,
            weather=WeatherInfo(now=now, today=today, dressing_index=index),
            guide=guide,
        )

    return app


def check_config() -> None:
    """Validate config before startup and exit on error, so the uvicorn reload process does not hang."""
    try:
        settings = get_settings()
        JWTSigner(settings.qweather_project_id, settings.qweather_key_id, settings.qweather_private_key)
    except Exception as e:
        print(f"\n[Config error] {e}\n", file=sys.stderr)
        sys.exit(1)


def run():
    check_config()
    uvicorn.run("app.api:create_app", factory=True, host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    run()
