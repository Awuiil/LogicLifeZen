"""Dressing guide generation with LangChain."""
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.qweather import City, DailyWeather, DressingIndex, NowWeather

SYSTEM_PROMPT = """You are a thoughtful clothing advisor. Based on the user's weather data for today, write a practical dressing guide in Simplified Chinese.

Requirements:
- Start with one sentence summarizing how today feels (cold / cool / comfortable / hot, and whether there is rain, snow, strong wind, or strong UV).
- Give itemized advice: tops, bottoms, shoes, accessories (umbrella, hat, scarf, sunglasses, sunscreen, etc.).
- If the day-night temperature difference is large (>= 8°C), recommend layering.
- End with one extra tip for the elderly, children, or sensitive groups.
- Keep the total length within 250 Chinese characters, and do not invent weather information that is not in the data.
- Write the entire response in Simplified Chinese."""

USER_PROMPT = """Location: {location}
Date: {date}

Current weather: {now_text}, temperature {now_temp}°C, feels like {feels_like}°C, wind {wind_dir} level {wind_scale}, humidity {now_humidity}%
Today's forecast: day {text_day}, night {text_night}, high {temp_max}°C, low {temp_min}°C, precipitation {precip}mm, UV index {uv_index}
QWeather dressing index: {dressing_index}

Please write today's dressing guide."""


class DressingAdvisor:
    def __init__(self, base_url: str, api_key: str, model: str, max_tokens: int = 1024):
        llm = ChatOpenAI(
            base_url=base_url,
            api_key=api_key,
            model=model,
            max_tokens=max_tokens,
            temperature=0.7,
            timeout=60,
            max_retries=2,
        )
        prompt = ChatPromptTemplate.from_messages([("system", SYSTEM_PROMPT), ("human", USER_PROMPT)])
        self._chain = prompt | llm | StrOutputParser()

    async def generate(
        self,
        city: City,
        now: NowWeather,
        today: DailyWeather,
        index: DressingIndex | None,
    ) -> str:
        location = " ".join(dict.fromkeys(p for p in (city.adm1, city.adm2, city.name) if p))
        index_text = f"{index.category}. {index.text or ''}" if index else "none"
        return await self._chain.ainvoke(
            {
                "location": location,
                "date": today.fxDate,
                "now_text": now.text,
                "now_temp": now.temp,
                "feels_like": now.feelsLike,
                "wind_dir": now.windDir,
                "wind_scale": now.windScale,
                "now_humidity": now.humidity,
                "text_day": today.textDay,
                "text_night": today.textNight,
                "temp_max": today.tempMax,
                "temp_min": today.tempMin,
                "precip": today.precip,
                "uv_index": today.uvIndex,
                "dressing_index": index_text,
            }
        )
