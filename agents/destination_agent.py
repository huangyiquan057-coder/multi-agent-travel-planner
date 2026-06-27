"""
Destination Agent —— 目的地推荐 Agent。

职责: 根据用户偏好推荐目的地，考虑季节、签证、安全性、性价比。
使用 DeepSeek LLM 进行智能推荐，支持自然语言理解。
"""

from __future__ import annotations

import json
from datetime import datetime

from loguru import logger

from config.settings import settings
from models.schemas import (
    Destination,
    DestinationRecommendation,
    PlanningState,
    TravelPlanState,
)

from .base_agent import BaseAgent

MOCK_DESTINATIONS: list[dict] = [
    {
        "city": "东京",
        "country": "日本",
        "description": "传统与现代的完美融合，美食天堂",
        "best_season": "spring,autumn",
        "visa_required": True,
        "safety_score": 9.5,
        "cost_level": "high",
        "highlights": ["浅草寺", "涩谷十字路口", "筑地市场", "东京塔"],
    },
    {
        "city": "曼谷",
        "country": "泰国",
        "description": "热带风情，物美价廉的旅游胜地",
        "best_season": "winter",
        "visa_required": False,
        "safety_score": 7.5,
        "cost_level": "low",
        "highlights": ["大皇宫", "卧佛寺", "考山路", "暹罗广场"],
    },
    {
        "city": "巴黎",
        "country": "法国",
        "description": "浪漫之都，艺术与美食的殿堂",
        "best_season": "spring,summer",
        "visa_required": True,
        "safety_score": 8.0,
        "cost_level": "high",
        "highlights": ["埃菲尔铁塔", "卢浮宫", "香榭丽舍大街", "蒙马特高地"],
    },
    {
        "city": "清迈",
        "country": "泰国",
        "description": "宁静的兰纳古城，适合文化与休闲",
        "best_season": "winter",
        "visa_required": False,
        "safety_score": 8.5,
        "cost_level": "low",
        "highlights": ["双龙寺", "古城", "夜间动物园", "周末夜市"],
    },
    {
        "city": "首尔",
        "country": "韩国",
        "description": "潮流时尚与历史文化交汇",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.0,
        "cost_level": "medium",
        "highlights": ["景福宫", "明洞", "北村韩屋村", "南山塔"],
    },
    {
        "city": "大阪",
        "country": "日本",
        "description": "日本的厨房，环球影城所在地",
        "best_season": "spring,autumn",
        "visa_required": True,
        "safety_score": 9.5,
        "cost_level": "medium",
        "highlights": ["大阪城", "道顿堀", "环球影城", "黑门市场"],
    },
    {
        "city": "北京",
        "country": "中国",
        "description": "千年古都，历史文化与现代都市的完美结合",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.5,
        "cost_level": "medium",
        "highlights": ["故宫", "长城", "颐和园", "天坛"],
    },
    {
        "city": "上海",
        "country": "中国",
        "description": "国际大都市，东方明珠与弄堂风情交融",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.5,
        "cost_level": "high",
        "highlights": ["外滩", "东方明珠", "豫园", "迪士尼"],
    },
    {
        "city": "成都",
        "country": "中国",
        "description": "天府之国，美食与慢生活的代名词",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.0,
        "cost_level": "low",
        "highlights": ["大熊猫基地", "锦里古街", "宽窄巷子", "都江堰"],
    },
    {
        "city": "西安",
        "country": "中国",
        "description": "十三朝古都，中华文明的发源地",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.0,
        "cost_level": "low",
        "highlights": ["兵马俑", "大雁塔", "古城墙", "回民街"],
    },
    {
        "city": "杭州",
        "country": "中国",
        "description": "人间天堂，西湖美景与江南水乡",
        "best_season": "spring,summer",
        "visa_required": False,
        "safety_score": 9.5,
        "cost_level": "medium",
        "highlights": ["西湖", "灵隐寺", "千岛湖", "宋城"],
    },
    {
        "city": "厦门",
        "country": "中国",
        "description": "海上花园，文艺清新的海滨城市",
        "best_season": "spring,autumn",
        "visa_required": False,
        "safety_score": 9.0,
        "cost_level": "medium",
        "highlights": ["鼓浪屿", "厦门大学", "南普陀寺", "曾厝垵"],
    },
]


class DestinationAgent(BaseAgent):
    name = "DestinationAgent"

    async def execute(self, state: TravelPlanState) -> TravelPlanState:
        pref = state.preferences
        if pref is None:
            raise ValueError("缺少用户偏好")

        dests = [Destination(**d) for d in MOCK_DESTINATIONS]

        if settings.LLM_PROVIDER != "mock" and settings.LLM_API_KEY:
            try:
                top3, selected, reasoning = await self._llm_recommend(dests, pref)
                logger.info(f"[{self.name}] LLM 推荐目的地: {selected.city}, {selected.country}")
            except Exception as e:
                logger.warning(f"[{self.name}] LLM 推荐失败，回退到规则打分: {e}")
                top3, selected, reasoning = self._rule_based_recommend(dests, pref)
        else:
            top3, selected, reasoning = self._rule_based_recommend(dests, pref)

        state.destination_rec = DestinationRecommendation(
            destinations=top3,
            selected=selected,
            reasoning=reasoning,
        )
        state.state = PlanningState.SEARCHING_PARALLEL
        return state

    async def _llm_recommend(
        self, dests: list[Destination], pref
    ) -> tuple[list[Destination], Destination, str]:
        dest_list_json = json.dumps([
            {
                "city": d.city,
                "country": d.country,
                "description": d.description,
                "cost_level": d.cost_level,
                "safety_score": d.safety_score,
                "visa_required": d.visa_required,
                "highlights": d.highlights,
            }
            for d in dests
        ], ensure_ascii=False)

        style_names = {
            "budget": "经济",
            "comfort": "舒适",
            "luxury": "豪华",
            "adventure": "探险",
            "cultural": "文化",
            "relaxation": "休闲",
        }
        style_name = style_names.get(pref.travel_style.value, pref.travel_style.value)

        user_profile = f"""
出发城市: {pref.departure_city}
预算: ¥{pref.budget}
旅行风格: {style_name}
出行人数: {pref.num_travelers}人
出发日期: {pref.start_date}
返回日期: {pref.end_date}
兴趣标签: {', '.join(pref.interests) if pref.interests else '无'}
额外备注: {pref.notes if pref.notes else '无'}
"""

        system_prompt = """你是一位资深旅行顾问，擅长根据用户偏好推荐最合适的旅游目的地。
请从候选目的地中选择最匹配的，并给出推荐理由。

要求:
1. 综合考虑预算、季节、旅行风格、兴趣爱好等因素
2. 推荐 TOP 3 目的地
3. 给出详细的推荐理由，说明为什么这个目的地适合用户
4. 只输出 JSON 格式，不要有其他文字"""

        user_prompt = f"""候选目的地列表:
{dest_list_json}

用户偏好:
{user_profile}

请从候选目的地中推荐 TOP 3，并选择一个最佳目的地。
输出 JSON 格式:
{{
    "top3": ["城市名1", "城市名2", "城市名3"],
    "selected": "最佳城市名",
    "reasoning": "详细推荐理由，100字以内"
}}"""

        response = await self.call_llm(user_prompt, system_prompt)

        try:
            result = self._parse_json_response(response)
            selected_city = result["selected"]
            top3_cities = result["top3"]
            reasoning = result["reasoning"]
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"[{self.name}] LLM 响应解析失败: {e}")
            raise

        city_map = {d.city: d for d in dests}
        top3 = []
        for city in top3_cities:
            if city in city_map:
                top3.append(city_map[city])
        if not top3:
            top3 = dests[:3]

        if selected_city in city_map:
            selected = city_map[selected_city]
        else:
            selected = top3[0]

        return top3, selected, reasoning

    @staticmethod
    def _parse_json_response(text: str) -> dict:
        text = text.strip()
        if "```json" in text:
            start = text.find("```json") + 7
            end = text.find("```", start)
            if end != -1:
                text = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            if end != -1:
                text = text[start:end].strip()
        return json.loads(text)

    def _rule_based_recommend(
        self, dests: list[Destination], pref
    ) -> tuple[list[Destination], Destination, str]:
        scored = []
        for dest in dests:
            score = self._score_destination(dest, pref.budget, pref.travel_style.value, pref.start_date)
            scored.append((score, dest))

        scored.sort(key=lambda x: x[0], reverse=True)
        top3 = [d for _, d in scored[:3]]
        selected = top3[0]
        reasoning = f"根据您 ¥{pref.budget} 的预算和 {pref.travel_style.value} 风格，推荐 {selected.city}"
        return top3, selected, reasoning

    @staticmethod
    def _score_destination(dest: Destination, budget: float, style: str, start_date: str) -> float:
        score = 0.0

        cost_budget_map = {"low": 8000, "medium": 15000, "high": 25000}
        est_cost = cost_budget_map.get(dest.cost_level, 15000)
        if budget >= est_cost:
            score += 30
        elif budget >= est_cost * 0.7:
            score += 15

        score += dest.safety_score * 3

        try:
            month = datetime.strptime(start_date, "%Y-%m-%d").month
        except (ValueError, TypeError):
            month = 6

        season_map = {12: "winter", 1: "winter", 2: "winter",
                      3: "spring", 4: "spring", 5: "spring",
                      6: "summer", 7: "summer", 8: "summer",
                      9: "autumn", 10: "autumn", 11: "autumn"}
        current_season = season_map.get(month, "summer")
        if current_season in dest.best_season:
            score += 20

        style_cost_pref = {"budget": "low", "comfort": "medium", "luxury": "high",
                           "adventure": "low", "cultural": "medium", "relaxation": "medium"}
        if style_cost_pref.get(style) == dest.cost_level:
            score += 15

        if not dest.visa_required:
            score += 10

        return score
