"""和风天气 (QWeather) API 客户端。

文档: https://dev.qweather.com/docs/api/
"""
import time
from typing import Any

import httpx
import jwt
from pydantic import BaseModel


class QWeatherError(Exception):
    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.code = code


class CityNotFoundError(QWeatherError):
    pass


class City(BaseModel):
    id: str
    name: str
    adm1: str = ""  # 省
    adm2: str = ""  # 市
    country: str = ""
    tz: str = ""


class NowWeather(BaseModel):
    obsTime: str
    temp: str
    feelsLike: str
    text: str
    windDir: str
    windScale: str
    humidity: str
    precip: str
    vis: str | None = None


class DailyWeather(BaseModel):
    fxDate: str
    tempMax: str
    tempMin: str
    textDay: str
    textNight: str
    windDirDay: str
    windScaleDay: str
    humidity: str
    precip: str
    uvIndex: str
    sunrise: str | None = None
    sunset: str | None = None


class DressingIndex(BaseModel):
    date: str
    name: str
    category: str
    text: str | None = None


class JWTSigner:
    """生成并缓存和风天气 JWT (EdDSA/Ed25519)。

    文档: https://dev.qweather.com/docs/configuration/authentication/
    """

    TTL = 900  # 有效期 15 分钟（上限 24 小时）
    REFRESH_MARGIN = 60  # 过期前 60 秒刷新

    def __init__(self, project_id: str, key_id: str, private_key_pem: str):
        self._project_id = project_id
        self._key_id = key_id
        self._private_key = private_key_pem
        self._token: str | None = None
        self._exp = 0
        # 启动时就签一次，私钥格式有误能尽早暴露
        self.token()

    def token(self) -> str:
        now = int(time.time())
        if self._token is None or now >= self._exp - self.REFRESH_MARGIN:
            iat = now - 30  # 官方建议提前 30 秒，防止时钟误差
            self._exp = iat + self.TTL
            self._token = jwt.encode(
                {"sub": self._project_id, "iat": iat, "exp": self._exp},
                self._private_key,
                algorithm="EdDSA",
                headers={"kid": self._key_id},
            )
        return self._token


class QWeatherClient:
    def __init__(self, api_host: str, signer: JWTSigner, timeout: float = 10.0):
        self._signer = signer
        self._client = httpx.AsyncClient(base_url=f"https://{api_host}", timeout=timeout)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        try:
            resp = await self._client.get(
                path,
                params={"lang": "zh", **params},
                headers={"Authorization": f"Bearer {self._signer.token()}"},
            )
        except httpx.HTTPError as e:
            # 部分异常（如 ConnectTimeout）的 str 为空，带上类型名便于排查
            raise QWeatherError(f"请求和风天气失败: {type(e).__name__} {e}".rstrip()) from e

        try:
            data = resp.json()
        except ValueError as e:
            raise QWeatherError(f"和风天气返回非 JSON 响应 (HTTP {resp.status_code})") from e

        # 新版错误格式: HTTP 4xx/5xx + {"error": {...}}
        if resp.status_code >= 400 or "error" in data:
            err = data.get("error") or {}
            title = err.get("title") or err.get("detail") or str(data)
            # 地点不存在：新版接口返回 HTTP 400/404 + "No Such Location"
            if resp.status_code == 404 or "no such location" in title.lower():
                raise CityNotFoundError(title, code=str(resp.status_code))
            raise QWeatherError(
                f"和风天气错误 (HTTP {resp.status_code}): {title}",
                code=str(resp.status_code),
            )
        # 旧版状态码格式: {"code": "200", ...}
        code = data.get("code")
        if code != "200":
            if code == "404":
                raise CityNotFoundError("未找到该地点", code=code)
            raise QWeatherError(f"和风天气返回错误码 {code}", code=code)
        return data

    async def lookup_city(self, name: str) -> City:
        data = await self._get("/geo/v2/city/lookup", {"location": name, "number": 1})
        locations = data.get("location") or []
        if not locations:
            raise CityNotFoundError(f"未找到地点: {name}", code="404")
        return City.model_validate(locations[0])

    async def now(self, location_id: str) -> NowWeather:
        data = await self._get("/v7/weather/now", {"location": location_id})
        return NowWeather.model_validate(data["now"])

    async def today(self, location_id: str) -> DailyWeather:
        data = await self._get("/v7/weather/3d", {"location": location_id})
        return DailyWeather.model_validate(data["daily"][0])

    async def dressing_index(self, location_id: str) -> DressingIndex | None:
        """和风天气自带的穿衣指数 (type=3)，作为 LLM 的参考输入。"""
        data = await self._get("/v7/indices/1d", {"location": location_id, "type": 3})
        daily = data.get("daily") or []
        return DressingIndex.model_validate(daily[0]) if daily else None
