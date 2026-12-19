"""基于 LangChain 的穿衣指南生成。"""
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from app.qweather import City, DailyWeather, DressingIndex, NowWeather

SYSTEM_PROMPT = """你是一位贴心的穿衣顾问。根据用户提供的当日天气数据，给出实用的中文穿衣指南。

要求：
- 先用一句话概括今天的体感（冷/凉/舒适/热，以及是否有雨雪、大风、强紫外线）。
- 分条给出建议：上装、下装、鞋子、配饰（伞、帽子、围巾、墨镜、防晒等）。
- 如果早晚温差大（≥8℃），提醒分层穿搭。
- 最后给一条针对老人、儿童或敏感人群的额外提醒。
- 总长度控制在 250 字以内，不要编造数据中没有的天气信息。"""

USER_PROMPT = """地点：{location}
日期：{date}

实时天气：{now_text}，气温 {now_temp}℃，体感 {feels_like}℃，{wind_dir} {wind_scale} 级，湿度 {now_humidity}%
全天预报：白天{text_day}，夜间{text_night}，最高 {temp_max}℃，最低 {temp_min}℃，降水量 {precip}mm，紫外线指数 {uv_index}
和风天气穿衣指数：{dressing_index}

请给出今天的穿衣指南。"""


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
        index_text = f"{index.category}。{index.text or ''}" if index else "无"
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
