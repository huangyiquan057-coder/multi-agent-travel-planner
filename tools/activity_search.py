"""
活动搜索工具 —— 模拟 Google Maps Places API / 大众点评 API。

在生产环境中，这里会对接 Google Places API / TripAdvisor API 等。
Mock 模式下返回各城市的景点、餐厅、体验活动数据，并使用 Pexels API 获取实景图片。
"""

from __future__ import annotations

import random

from models.schemas import Activity
from tools.pexels_image_search import search_image


CITY_ACTIVITIES: dict[str, list[dict]] = {
    "东京": [
        {"name": "浅草寺", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
        {"name": "筑地市场海鲜早餐", "cat": "food", "price": 200, "hours": 1.5, "slot": "morning"},
        {"name": "明治神宫", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "morning"},
        {"name": "涩谷十字路口", "cat": "sightseeing", "price": 0, "hours": 0.5, "slot": "afternoon"},
        {"name": "teamLab数字艺术馆", "cat": "experience", "price": 250, "hours": 2.5, "slot": "afternoon"},
        {"name": "东京塔", "cat": "sightseeing", "price": 80, "hours": 1.5, "slot": "afternoon"},
        {"name": "新宿歌舞伎町", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "居酒屋体验", "cat": "food", "price": 300, "hours": 2.0, "slot": "evening"},
        {"name": "秋叶原动漫街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "和服体验", "cat": "experience", "price": 400, "hours": 3.0, "slot": "morning"},
    ],
    "曼谷": [
        {"name": "大皇宫", "cat": "sightseeing", "price": 35, "hours": 2.5, "slot": "morning"},
        {"name": "卧佛寺", "cat": "sightseeing", "price": 15, "hours": 1.5, "slot": "morning"},
        {"name": "水上市场", "cat": "experience", "price": 80, "hours": 3.0, "slot": "morning"},
        {"name": "暹罗广场购物", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "泰式按摩", "cat": "experience", "price": 120, "hours": 2.0, "slot": "afternoon"},
        {"name": "考山路小吃", "cat": "food", "price": 60, "hours": 2.0, "slot": "evening"},
        {"name": "湄南河夜游", "cat": "experience", "price": 200, "hours": 2.0, "slot": "evening"},
        {"name": "路边摊美食之旅", "cat": "food", "price": 100, "hours": 2.0, "slot": "evening"},
    ],
    "巴黎": [
        {"name": "埃菲尔铁塔", "cat": "sightseeing", "price": 120, "hours": 2.5, "slot": "morning"},
        {"name": "卢浮宫", "cat": "sightseeing", "price": 150, "hours": 4.0, "slot": "morning"},
        {"name": "巴黎圣母院", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "afternoon"},
        {"name": "塞纳河游船", "cat": "experience", "price": 180, "hours": 1.5, "slot": "afternoon"},
        {"name": "香榭丽舍大街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "法式餐厅", "cat": "food", "price": 400, "hours": 2.0, "slot": "evening"},
        {"name": "蒙马特高地", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
        {"name": "凡尔赛宫", "cat": "sightseeing", "price": 180, "hours": 5.0, "slot": "afternoon"},
    ],
    "清迈": [
        {"name": "双龙寺", "cat": "sightseeing", "price": 15, "hours": 2.0, "slot": "morning"},
        {"name": "大象自然公园", "cat": "experience", "price": 300, "hours": 4.0, "slot": "morning"},
        {"name": "周日夜市", "cat": "food", "price": 80, "hours": 3.0, "slot": "evening"},
        {"name": "泰式料理课程", "cat": "experience", "price": 200, "hours": 3.0, "slot": "afternoon"},
        {"name": "清迈古城", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "丛林飞跃", "cat": "experience", "price": 250, "hours": 3.0, "slot": "morning"},
        {"name": "帕辛寺", "cat": "sightseeing", "price": 10, "hours": 1.5, "slot": "morning"},
        {"name": "夜间动物园", "cat": "experience", "price": 120, "hours": 3.0, "slot": "evening"},
    ],
    "首尔": [
        {"name": "景福宫", "cat": "sightseeing", "price": 30, "hours": 2.0, "slot": "morning"},
        {"name": "南山塔", "cat": "sightseeing", "price": 80, "hours": 2.0, "slot": "afternoon"},
        {"name": "明洞购物", "cat": "experience", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "韩式烤肉", "cat": "food", "price": 250, "hours": 2.0, "slot": "evening"},
        {"name": "清溪川", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "evening"},
        {"name": "韩服体验", "cat": "experience", "price": 200, "hours": 2.0, "slot": "morning"},
        {"name": "弘大自由市场", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "东大门", "cat": "experience", "price": 0, "hours": 3.0, "slot": "evening"},
    ],
    "大阪": [
        {"name": "大阪城公园", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
        {"name": "道顿堀", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "环球影城", "cat": "experience", "price": 600, "hours": 8.0, "slot": "morning"},
        {"name": "心斋桥", "cat": "experience", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "京都一日游", "cat": "experience", "price": 300, "hours": 10.0, "slot": "morning"},
        {"name": "章鱼烧", "cat": "food", "price": 80, "hours": 1.0, "slot": "evening"},
        {"name": "梅田蓝天大厦", "cat": "sightseeing", "price": 100, "hours": 1.5, "slot": "evening"},
        {"name": "通天阁", "cat": "sightseeing", "price": 50, "hours": 1.0, "slot": "afternoon"},
    ],
    "北京": [
        {"name": "故宫博物院", "cat": "sightseeing", "price": 60, "hours": 4.0, "slot": "morning"},
        {"name": "天安门广场", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "morning"},
        {"name": "八达岭长城", "cat": "sightseeing", "price": 40, "hours": 4.0, "slot": "morning"},
        {"name": "颐和园", "cat": "sightseeing", "price": 30, "hours": 3.0, "slot": "afternoon"},
        {"name": "天坛公园", "cat": "sightseeing", "price": 15, "hours": 2.0, "slot": "afternoon"},
        {"name": "王府井步行街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "北京烤鸭", "cat": "food", "price": 200, "hours": 1.5, "slot": "evening"},
        {"name": "798艺术区", "cat": "experience", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "圆明园", "cat": "sightseeing", "price": 25, "hours": 2.5, "slot": "morning"},
        {"name": "南锣鼓巷", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "鸟巢", "cat": "sightseeing", "price": 50, "hours": 1.5, "slot": "afternoon"},
        {"name": "什刹海", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "evening"},
    ],
    "上海": [
        {"name": "外滩", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "evening"},
        {"name": "东方明珠", "cat": "sightseeing", "price": 100, "hours": 2.0, "slot": "afternoon"},
        {"name": "豫园", "cat": "sightseeing", "price": 40, "hours": 1.5, "slot": "morning"},
        {"name": "上海迪士尼", "cat": "experience", "price": 600, "hours": 8.0, "slot": "morning"},
        {"name": "南京路步行街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "城隍庙", "cat": "sightseeing", "price": 10, "hours": 1.5, "slot": "morning"},
        {"name": "外滩夜景", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "田子坊", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "陆家嘴", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "上海博物馆", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "morning"},
        {"name": "新天地", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "上海科技馆", "cat": "sightseeing", "price": 45, "hours": 4.0, "slot": "morning"},
    ],
    "成都": [
        {"name": "大熊猫繁育研究基地", "cat": "sightseeing", "price": 55, "hours": 3.0, "slot": "morning"},
        {"name": "锦里古街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "宽窄巷子", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "都江堰", "cat": "sightseeing", "price": 80, "hours": 3.0, "slot": "morning"},
        {"name": "青城山", "cat": "sightseeing", "price": 80, "hours": 5.0, "slot": "morning"},
        {"name": "武侯祠", "cat": "sightseeing", "price": 50, "hours": 2.0, "slot": "afternoon"},
        {"name": "春熙路", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "川菜体验", "cat": "food", "price": 150, "hours": 2.0, "slot": "evening"},
        {"name": "杜甫草堂", "cat": "sightseeing", "price": 50, "hours": 2.0, "slot": "morning"},
        {"name": "东郊记忆", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "太古里", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "人民公园", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
    ],
    "西安": [
        {"name": "秦始皇兵马俑", "cat": "sightseeing", "price": 120, "hours": 3.5, "slot": "morning"},
        {"name": "大雁塔", "cat": "sightseeing", "price": 30, "hours": 1.5, "slot": "afternoon"},
        {"name": "西安古城墙", "cat": "sightseeing", "price": 54, "hours": 2.0, "slot": "morning"},
        {"name": "大唐不夜城", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "华清宫", "cat": "sightseeing", "price": 120, "hours": 3.0, "slot": "morning"},
        {"name": "回民街", "cat": "food", "price": 80, "hours": 2.0, "slot": "evening"},
        {"name": "陕西历史博物馆", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "afternoon"},
        {"name": "钟鼓楼", "cat": "sightseeing", "price": 50, "hours": 1.5, "slot": "morning"},
        {"name": "碑林博物馆", "cat": "sightseeing", "price": 65, "hours": 2.0, "slot": "afternoon"},
        {"name": "永兴坊", "cat": "food", "price": 60, "hours": 1.5, "slot": "evening"},
        {"name": "大明宫国家遗址公园", "cat": "sightseeing", "price": 60, "hours": 2.5, "slot": "morning"},
        {"name": "赛格国际购物中心", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
    ],
    "杭州": [
        {"name": "西湖", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "morning"},
        {"name": "灵隐寺", "cat": "sightseeing", "price": 75, "hours": 2.5, "slot": "morning"},
        {"name": "千岛湖", "cat": "experience", "price": 150, "hours": 5.0, "slot": "morning"},
        {"name": "雷峰塔", "cat": "sightseeing", "price": 40, "hours": 1.5, "slot": "afternoon"},
        {"name": "西溪湿地", "cat": "sightseeing", "price": 80, "hours": 3.0, "slot": "morning"},
        {"name": "河坊街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "龙井村", "cat": "experience", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "断桥残雪", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "morning"},
        {"name": "宋城", "cat": "experience", "price": 300, "hours": 4.0, "slot": "afternoon"},
        {"name": "九溪十八涧", "cat": "sightseeing", "price": 0, "hours": 3.0, "slot": "morning"},
        {"name": "钱塘江大桥", "cat": "sightseeing", "price": 0, "hours": 1.0, "slot": "afternoon"},
        {"name": "知味观", "cat": "food", "price": 100, "hours": 1.5, "slot": "evening"},
    ],
    "厦门": [
        {"name": "鼓浪屿", "cat": "sightseeing", "price": 35, "hours": 4.0, "slot": "morning"},
        {"name": "厦门大学", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "南普陀寺", "cat": "sightseeing", "price": 0, "hours": 1.5, "slot": "morning"},
        {"name": "环岛路", "cat": "experience", "price": 0, "hours": 3.0, "slot": "afternoon"},
        {"name": "曾厝垵", "cat": "food", "price": 80, "hours": 2.0, "slot": "evening"},
        {"name": "胡里山炮台", "cat": "sightseeing", "price": 25, "hours": 2.0, "slot": "morning"},
        {"name": "中山路步行街", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "集美村", "cat": "sightseeing", "price": 0, "hours": 2.5, "slot": "afternoon"},
        {"name": "日光岩", "cat": "sightseeing", "price": 50, "hours": 2.0, "slot": "morning"},
        {"name": "沙坡尾", "cat": "experience", "price": 0, "hours": 2.0, "slot": "evening"},
        {"name": "菽庄花园", "cat": "sightseeing", "price": 30, "hours": 1.5, "slot": "afternoon"},
        {"name": "海鲜大排档", "cat": "food", "price": 150, "hours": 2.0, "slot": "evening"},
    ],
    "default": [
        {"name": "城市地标", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "morning"},
        {"name": "当地博物馆", "cat": "sightseeing", "price": 80, "hours": 2.5, "slot": "morning"},
        {"name": "特色午餐", "cat": "food", "price": 150, "hours": 1.5, "slot": "afternoon"},
        {"name": "老城区漫步", "cat": "sightseeing", "price": 0, "hours": 2.0, "slot": "afternoon"},
        {"name": "日落观景点", "cat": "sightseeing", "price": 50, "hours": 1.0, "slot": "evening"},
        {"name": "当地夜市", "cat": "food", "price": 100, "hours": 2.0, "slot": "evening"},
    ],
}


def search_activities(city: str, interests: list[str] | None = None) -> list[Activity]:
    """搜索目的地活动（Mock 实现，使用 Pexels API 获取实景图片）。"""
    templates = CITY_ACTIVITIES.get(city, CITY_ACTIVITIES["default"])
    interests = interests or []

    results: list[Activity] = []
    for tmpl in templates:
        bonus = sum(1 for tag in interests if tag.lower() in tmpl["name"].lower())
        rating = round(random.uniform(7.5, 9.5) + bonus * 0.3, 1)

        image_url = search_image(f"{city} {tmpl['name']}")

        results.append(Activity(
            name=tmpl["name"],
            category=tmpl["cat"],
            location=city,
            duration_hours=tmpl["hours"],
            price=float(tmpl["price"]),
            rating=min(rating, 10.0),
            description=f"{city} - {tmpl['name']}",
            time_slot=tmpl["slot"],
            image_url=image_url,
        ))

    return results
