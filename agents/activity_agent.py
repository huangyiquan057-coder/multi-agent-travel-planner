"""
Activity Agent —— 活动/景点推荐 Agent。

职责: 推荐景点/餐厅/体验，生成每日行程安排。
使用 DeepSeek LLM 进行智能行程规划。
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta

from loguru import logger

from config.settings import settings
from models.schemas import Activity, ActivitySearchResult, DayPlan, TravelPlanState
from tools.activity_search import search_activities

from .base_agent import BaseAgent

MOCK_ACTIVITIES_DB: dict[str, list[dict]] = {
    "default": [
        {"name": "城市地标打卡", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "morning"},
        {"name": "当地市场探索", "category": "food", "duration_hours": 1.5, "price": 100, "rating": 8.0, "time_slot": "morning"},
        {"name": "博物馆参观", "category": "sightseeing", "duration_hours": 3.0, "price": 80, "rating": 8.8, "time_slot": "morning"},
        {"name": "特色午餐", "category": "food", "duration_hours": 1.5, "price": 150, "rating": 9.0, "time_slot": "afternoon"},
        {"name": "历史街区漫步", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 7.5, "time_slot": "afternoon"},
        {"name": "手工艺体验", "category": "experience", "duration_hours": 2.0, "price": 200, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "日落观景", "category": "sightseeing", "duration_hours": 1.0, "price": 50, "rating": 9.0, "time_slot": "evening"},
        {"name": "当地夜市美食", "category": "food", "duration_hours": 2.0, "price": 120, "rating": 8.5, "time_slot": "evening"},
        {"name": "文化演出", "category": "experience", "duration_hours": 2.0, "price": 300, "rating": 9.2, "time_slot": "evening"},
        {"name": "温泉/SPA体验", "category": "experience", "duration_hours": 2.0, "price": 350, "rating": 9.0, "time_slot": "afternoon"},
        {"name": "公园休闲", "category": "sightseeing", "duration_hours": 1.5, "price": 0, "rating": 7.0, "time_slot": "morning"},
        {"name": "购物街逛逛", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 7.5, "time_slot": "afternoon"},
    ],
    "北京": [
        {"name": "故宫博物院", "category": "sightseeing", "duration_hours": 3.0, "price": 60, "rating": 9.6, "time_slot": "morning"},
        {"name": "天安门广场", "category": "sightseeing", "duration_hours": 1.0, "price": 0, "rating": 9.0, "time_slot": "morning"},
        {"name": "八达岭长城", "category": "sightseeing", "duration_hours": 4.0, "price": 40, "rating": 9.5, "time_slot": "morning"},
        {"name": "颐和园", "category": "sightseeing", "duration_hours": 3.0, "price": 30, "rating": 9.3, "time_slot": "afternoon"},
        {"name": "天坛公园", "category": "sightseeing", "duration_hours": 2.0, "price": 15, "rating": 9.0, "time_slot": "afternoon"},
        {"name": "南锣鼓巷", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "王府井美食街", "category": "food", "duration_hours": 2.0, "price": 150, "rating": 8.0, "time_slot": "evening"},
        {"name": "前门大街", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "evening"},
        {"name": "什刹海酒吧街", "category": "experience", "duration_hours": 2.0, "price": 200, "rating": 8.0, "time_slot": "evening"},
        {"name": "北京烤鸭", "category": "food", "duration_hours": 1.5, "price": 200, "rating": 9.2, "time_slot": "afternoon"},
        {"name": "798艺术区", "category": "experience", "duration_hours": 3.0, "price": 0, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "圆明园", "category": "sightseeing", "duration_hours": 2.5, "price": 25, "rating": 8.8, "time_slot": "morning"},
    ],
    "上海": [
        {"name": "外滩", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 9.3, "time_slot": "evening"},
        {"name": "东方明珠", "category": "sightseeing", "duration_hours": 2.0, "price": 160, "rating": 8.8, "time_slot": "morning"},
        {"name": "豫园", "category": "sightseeing", "duration_hours": 2.0, "price": 40, "rating": 8.5, "time_slot": "morning"},
        {"name": "南京路步行街", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "上海迪士尼", "category": "experience", "duration_hours": 8.0, "price": 435, "rating": 9.2, "time_slot": "morning"},
        {"name": "田子坊", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.0, "time_slot": "afternoon"},
        {"name": "陆家嘴", "category": "sightseeing", "duration_hours": 1.5, "price": 0, "rating": 8.8, "time_slot": "evening"},
        {"name": "上海博物馆", "category": "sightseeing", "duration_hours": 2.5, "price": 0, "rating": 9.0, "time_slot": "morning"},
        {"name": "城隍庙小吃", "category": "food", "duration_hours": 1.5, "price": 100, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "新天地", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "evening"},
        {"name": "朱家角古镇", "category": "sightseeing", "duration_hours": 3.0, "price": 60, "rating": 8.3, "time_slot": "morning"},
        {"name": "武康路", "category": "sightseeing", "duration_hours": 1.5, "price": 0, "rating": 8.2, "time_slot": "afternoon"},
    ],
    "成都": [
        {"name": "大熊猫繁育研究基地", "category": "sightseeing", "duration_hours": 3.0, "price": 55, "rating": 9.5, "time_slot": "morning"},
        {"name": "锦里古街", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.8, "time_slot": "evening"},
        {"name": "宽窄巷子", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "都江堰", "category": "sightseeing", "duration_hours": 4.0, "price": 80, "rating": 9.0, "time_slot": "morning"},
        {"name": "青城山", "category": "sightseeing", "duration_hours": 4.0, "price": 80, "rating": 8.8, "time_slot": "morning"},
        {"name": "春熙路", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "火锅大餐", "category": "food", "duration_hours": 2.0, "price": 150, "rating": 9.5, "time_slot": "evening"},
        {"name": "文殊院", "category": "sightseeing", "duration_hours": 1.5, "price": 5, "rating": 8.5, "time_slot": "morning"},
        {"name": "杜甫草堂", "category": "sightseeing", "duration_hours": 2.0, "price": 50, "rating": 8.3, "time_slot": "afternoon"},
        {"name": "武侯祠", "category": "sightseeing", "duration_hours": 2.0, "price": 50, "rating": 8.5, "time_slot": "morning"},
        {"name": "人民公园喝茶", "category": "experience", "duration_hours": 2.0, "price": 30, "rating": 8.8, "time_slot": "afternoon"},
        {"name": "串串香", "category": "food", "duration_hours": 1.5, "price": 80, "rating": 9.0, "time_slot": "evening"},
    ],
    "西安": [
        {"name": "秦始皇兵马俑", "category": "sightseeing", "duration_hours": 3.5, "price": 120, "rating": 9.6, "time_slot": "morning"},
        {"name": "大雁塔", "category": "sightseeing", "duration_hours": 2.0, "price": 40, "rating": 8.8, "time_slot": "afternoon"},
        {"name": "西安古城墙", "category": "sightseeing", "duration_hours": 2.0, "price": 54, "rating": 9.0, "time_slot": "morning"},
        {"name": "回民街", "category": "food", "duration_hours": 2.0, "price": 100, "rating": 8.5, "time_slot": "evening"},
        {"name": "华清宫", "category": "sightseeing", "duration_hours": 3.0, "price": 120, "rating": 8.5, "time_slot": "morning"},
        {"name": "大唐不夜城", "category": "experience", "duration_hours": 2.5, "price": 0, "rating": 9.0, "time_slot": "evening"},
        {"name": "陕西历史博物馆", "category": "sightseeing", "duration_hours": 3.0, "price": 0, "rating": 9.3, "time_slot": "morning"},
        {"name": "钟鼓楼", "category": "sightseeing", "duration_hours": 1.0, "price": 35, "rating": 8.3, "time_slot": "afternoon"},
        {"name": "肉夹馍羊肉泡馍", "category": "food", "duration_hours": 1.0, "price": 50, "rating": 9.0, "time_slot": "afternoon"},
        {"name": "华山", "category": "sightseeing", "duration_hours": 6.0, "price": 160, "rating": 9.2, "time_slot": "morning"},
        {"name": "永兴坊", "category": "food", "duration_hours": 1.5, "price": 80, "rating": 8.2, "time_slot": "evening"},
        {"name": "碑林博物馆", "category": "sightseeing", "duration_hours": 2.0, "price": 65, "rating": 8.5, "time_slot": "afternoon"},
    ],
    "杭州": [
        {"name": "西湖", "category": "sightseeing", "duration_hours": 3.0, "price": 0, "rating": 9.5, "time_slot": "morning"},
        {"name": "灵隐寺", "category": "sightseeing", "duration_hours": 2.5, "price": 75, "rating": 9.0, "time_slot": "morning"},
        {"name": "千岛湖", "category": "sightseeing", "duration_hours": 5.0, "price": 150, "rating": 8.8, "time_slot": "morning"},
        {"name": "宋城", "category": "experience", "duration_hours": 4.0, "price": 300, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "河坊街", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.3, "time_slot": "evening"},
        {"name": "龙井茶园", "category": "experience", "duration_hours": 2.0, "price": 100, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "雷峰塔", "category": "sightseeing", "duration_hours": 1.5, "price": 40, "rating": 8.3, "time_slot": "afternoon"},
        {"name": "苏堤春晓", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 9.0, "time_slot": "morning"},
        {"name": "杭州小笼包", "category": "food", "duration_hours": 1.0, "price": 50, "rating": 8.8, "time_slot": "afternoon"},
        {"name": "西溪湿地", "category": "sightseeing", "duration_hours": 3.0, "price": 80, "rating": 8.5, "time_slot": "morning"},
        {"name": "京杭大运河", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 8.0, "time_slot": "evening"},
        {"name": "外婆家杭帮菜", "category": "food", "duration_hours": 1.5, "price": 100, "rating": 8.5, "time_slot": "evening"},
    ],
    "厦门": [
        {"name": "鼓浪屿", "category": "sightseeing", "duration_hours": 4.0, "price": 35, "rating": 9.2, "time_slot": "morning"},
        {"name": "厦门大学", "category": "sightseeing", "duration_hours": 2.0, "price": 0, "rating": 8.8, "time_slot": "afternoon"},
        {"name": "南普陀寺", "category": "sightseeing", "duration_hours": 1.5, "price": 0, "rating": 8.5, "time_slot": "morning"},
        {"name": "曾厝垵", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.0, "time_slot": "evening"},
        {"name": "环岛路骑行", "category": "experience", "duration_hours": 2.5, "price": 50, "rating": 9.0, "time_slot": "afternoon"},
        {"name": "中山路步行街", "category": "experience", "duration_hours": 2.0, "price": 0, "rating": 8.3, "time_slot": "evening"},
        {"name": "沙茶面海蛎煎", "category": "food", "duration_hours": 1.0, "price": 50, "rating": 8.5, "time_slot": "afternoon"},
        {"name": "胡里山炮台", "category": "sightseeing", "duration_hours": 1.5, "price": 25, "rating": 8.0, "time_slot": "morning"},
        {"name": "集美学村", "category": "sightseeing", "duration_hours": 2.5, "price": 30, "rating": 8.3, "time_slot": "afternoon"},
        {"name": "日光岩", "category": "sightseeing", "duration_hours": 1.5, "price": 50, "rating": 8.5, "time_slot": "morning"},
        {"name": "菽庄花园", "category": "sightseeing", "duration_hours": 1.5, "price": 30, "rating": 8.2, "time_slot": "afternoon"},
        {"name": "海边日落", "category": "sightseeing", "duration_hours": 1.0, "price": 0, "rating": 9.0, "time_slot": "evening"},
    ],
}


class ActivityAgent(BaseAgent):
    name = "ActivityAgent"

    async def execute(self, state: TravelPlanState) -> TravelPlanState:
        pref = state.preferences
        dest = state.selected_destination
        if pref is None or dest is None:
            raise ValueError("缺少偏好或目的地信息")

        days = self._get_travel_days(pref.start_date, pref.end_date)
        pool = self._get_activity_pool(dest.city)

        if settings.LLM_PROVIDER != "mock" and settings.LLM_API_KEY:
            try:
                day_plans, total_cost = await self._llm_plan(dest, pref, days, pool)
                logger.info(f"[{self.name}] LLM 生成 {len(day_plans)} 天行程, 活动总费用: ¥{total_cost:.0f}")
            except Exception as e:
                logger.warning(f"[{self.name}] LLM 行程规划失败，回退到规则模式: {e}")
                day_plans, total_cost = self._rule_based_plan(pref, days, pool)
        else:
            day_plans, total_cost = self._rule_based_plan(pref, days, pool)

        state.activity_result = ActivitySearchResult(
            day_plans=day_plans,
            total_activity_cost=total_cost,
        )
        return state

    async def _llm_plan(
        self, dest, pref, days: list[str], pool: list[dict]
    ) -> tuple[list[DayPlan], float]:
        activity_json = json.dumps([
            {
                "name": a["name"],
                "category": a["category"],
                "duration_hours": a["duration_hours"],
                "price": a["price"],
                "rating": a["rating"],
                "time_slot": a["time_slot"],
            }
            for a in pool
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

        system_prompt = """你是一位资深旅行规划师，擅长为用户安排合理、有趣的每日行程。
请根据候选活动和用户偏好，为每一天安排上午、下午、晚上三个时段的活动。

规划原则:
1. 每天安排 2-3 个活动，早中晚各一个
2. 活动要多样化，不要每天都一样
3. 考虑体力，上午景点、下午体验、晚上休闲
4. 预算内选择最合适的活动
5. 优先选择高评分活动
6. 只输出 JSON 格式，不要有其他文字"""

        user_prompt = f"""目的地: {dest.city}, {dest.country}
旅行天数: {len(days)} 天
旅行风格: {style_name}
出行人数: {pref.num_travelers}人
活动总预算: ¥{pref.budget * 0.25:.0f}（约占总预算25%）
兴趣标签: {', '.join(pref.interests) if pref.interests else '无'}
额外备注: {pref.notes if pref.notes else '无'}

候选活动列表:
{activity_json}

请为 {len(days)} 天每天安排活动，输出 JSON 格式:
{{
    "days": [
        {{
            "day_index": 0,
            "activities": [
                {{"name": "活动名1", "time_slot": "morning"}},
                {{"name": "活动名2", "time_slot": "afternoon"}},
                {{"name": "活动名3", "time_slot": "evening"}}
            ]
        }}
    ]
}}"""

        response = await self.call_llm(user_prompt, system_prompt)
        result = self._parse_json_response(response)

        activity_map = {a["name"]: a for a in pool}
        day_plans: list[DayPlan] = []
        total_cost = 0.0

        for i, day_data in enumerate(result.get("days", [])):
            date_str = days[i] if i < len(days) else days[-1]
            activities: list[Activity] = []

            for act_data in day_data.get("activities", []):
                name = act_data["name"]
                slot = act_data.get("time_slot", "")
                if name in activity_map:
                    a = activity_map[name]
                    activities.append(Activity(
                        name=a["name"],
                        category=a["category"],
                        location=dest.city,
                        duration_hours=a["duration_hours"],
                        price=float(a["price"]),
                        rating=a["rating"],
                        description=f"{date_str} - {a['name']}",
                        time_slot=slot or a["time_slot"],
                        image_url=a.get("image_url", ""),
                    ))

            if not activities:
                activities = [
                    Activity(name="自由活动", category="sightseeing", location=dest.city,
                             duration_hours=2.0, price=0.0, rating=8.0,
                             description=f"{date_str} - 自由活动", time_slot="morning",
                             image_url="")
                ]

            day_cost = sum(a.price for a in activities) * pref.num_travelers
            day_plans.append(DayPlan(date=date_str, activities=activities, day_cost=day_cost))
            total_cost += day_cost

        return day_plans, total_cost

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

    def _rule_based_plan(
        self, pref, days: list[str], pool: list[dict]
    ) -> tuple[list[DayPlan], float]:
        daily_budget = (pref.budget * 0.25) / max(len(days), 1) / pref.num_travelers
        day_plans: list[DayPlan] = []
        total_cost = 0.0

        for date_str in days:
            plan = self._plan_one_day(date_str, pool, daily_budget, pref.interests, pref.num_travelers)
            total_cost += plan.day_cost
            day_plans.append(plan)

        return day_plans, total_cost

    @staticmethod
    def _get_travel_days(start: str, end: str) -> list[str]:
        try:
            d1 = datetime.strptime(start, "%Y-%m-%d")
            d2 = datetime.strptime(end, "%Y-%m-%d")
            days_count = max((d2 - d1).days, 1)
            return [(d1 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days_count)]
        except (ValueError, TypeError):
            return ["2026-01-01", "2026-01-02", "2026-01-03"]

    @staticmethod
    def _get_activity_pool(city: str) -> list[dict]:
        """获取城市活动池，使用 search_activities 获取带图片的活动数据。"""
        activities = search_activities(city)
        return [
            {
                "name": a.name,
                "category": a.category,
                "location": a.location,
                "duration_hours": a.duration_hours,
                "price": a.price,
                "rating": a.rating,
                "time_slot": a.time_slot,
                "image_url": a.image_url,
            }
            for a in activities
        ]

    @staticmethod
    def _plan_one_day(date: str, pool: list[dict], daily_budget: float, interests: list[str], travelers: int) -> DayPlan:
        slots = ["morning", "afternoon", "evening"]
        activities: list[Activity] = []

        for slot in slots:
            candidates = [a for a in pool if a["time_slot"] == slot]
            if not candidates:
                continue

            for c in candidates:
                bonus = sum(2 for tag in interests if tag in c["name"] or tag in c["category"])
                c["_score"] = c["rating"] + bonus + random.uniform(0, 1)

            candidates.sort(key=lambda x: x["_score"], reverse=True)
            best = candidates[0]
            activities.append(Activity(
                name=best["name"],
                category=best["category"],
                location=best.get("location", ""),
                duration_hours=best["duration_hours"],
                price=float(best["price"]),
                rating=best["rating"],
                description=f"{date} {slot} - {best['name']}",
                time_slot=slot,
                image_url=best.get("image_url", ""),
            ))

        day_cost = sum(a.price for a in activities) * travelers
        return DayPlan(date=date, activities=activities, day_cost=day_cost)
