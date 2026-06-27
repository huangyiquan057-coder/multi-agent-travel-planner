"""
Pexels 图片搜索工具 —— 使用 Pexels API 获取景点、酒店等实景图片。

参考文档: https://www.pexels.com/api/documentation/
"""

from __future__ import annotations

import hashlib
import os
import re
import requests
from typing import Optional
from loguru import logger

from dotenv import load_dotenv

load_dotenv()

PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")

# 图片缓存，避免重复请求
IMAGE_CACHE: dict[str, str] = {}

# 默认图片（当 API 调用失败时使用）
# 使用 Pexels 的公开占位图，避免 Unsplash 在特定网络环境下 404
DEFAULT_IMAGE = "https://images.pexels.com/photos/450441/pexels-photo-450441.jpeg?auto=compress&cs=tinysrgb&w=400"

# ━━━━━━━━━━━━━━━━━━ 中→英地标翻译映射 ━━━━━━━━━━━━━━━━━━
# Pexels 对英文搜索质量远好于中文，所以需要翻译
LANDMARK_TRANSLATIONS: dict[str, str] = {
    # 北京
    "故宫": "Forbidden City",
    "故宫博物院": "Forbidden City Beijing",
    "天安门": "Tiananmen Square",
    "天安门广场": "Tiananmen Square Beijing",
    "八达岭长城": "Great Wall of China",
    "长城": "Great Wall",
    "颐和园": "Summer Palace Beijing",
    "天坛": "Temple of Heaven Beijing",
    "天坛公园": "Temple of Heaven Beijing",
    "王府井": "Wangfujing Street Beijing",
    "王府井步行街": "Wangfujing Street Beijing",
    "王府井美食街": "Beijing food street",
    "北京烤鸭": "Peking Duck Beijing",
    "798": "798 Art District Beijing",
    "798艺术区": "798 Art District Beijing",
    "圆明园": "Old Summer Palace Beijing",
    "南锣鼓巷": "Nanluoguxiang Beijing",
    "鸟巢": "Birds Nest Stadium Beijing",
    "什刹海": "Shichahai Beijing",
    "前门大街": "Qianmen Street Beijing",
    "什刹海酒吧街": "Beijing bar street",
    # 上海
    "外滩": "The Bund Shanghai",
    "东方明珠": "Oriental Pearl Tower Shanghai",
    "豫园": "Yu Garden Shanghai",
    "南京路": "Nanjing Road Shanghai",
    "南京路步行街": "Nanjing Road Shanghai",
    "上海迪士尼": "Shanghai Disneyland",
    "田子坊": "Tianzifang Shanghai",
    "陆家嘴": "Lujiazui Shanghai skyline",
    "上海博物馆": "Shanghai Museum",
    "城隍庙": "City God Temple Shanghai",
    "城隍庙小吃": "Shanghai street food",
    "新天地": "Xintiandi Shanghai",
    "朱家角": "Zhujiajiao water town",
    "朱家角古镇": "Zhujiajiao water town Shanghai",
    "武康路": "Wukang Road Shanghai",
    "外滩夜景": "The Bund Shanghai night",
    # 成都
    "大熊猫": "Giant Panda Chengdu",
    "大熊猫繁育研究基地": "Giant Panda Chengdu",
    "锦里": "Jinli Street Chengdu",
    "锦里古街": "Jinli Ancient Street Chengdu",
    "宽窄巷子": "Kuanzhai Alley Chengdu",
    "都江堰": "Dujiangyan Irrigation System",
    "青城山": "Mount Qingcheng",
    "春熙路": "Chunxi Road Chengdu",
    "火锅": "Hotpot Chengdu",
    "火锅大餐": "Sichuan hotpot",
    "文殊院": "Wenshu Monastery Chengdu",
    "杜甫草堂": "Dufu Thatched Cottage Chengdu",
    "武侯祠": "Wuhou Shrine Chengdu",
    "人民公园": "Peoples Park Chengdu",
    "人民公园喝茶": "Chengdu tea house",
    "串串香": "Sichuan cuisine",
    "川菜": "Sichuan cuisine",
    "川菜体验": "Sichuan cuisine Chengdu",
    "太古里": "Taikoo Li Chengdu",
    "东郊记忆": "Chengdu Eastern Suburb Memory",
    # 西安
    "兵马俑": "Terracotta Warriors",
    "秦始皇兵马俑": "Terracotta Warriors Xian",
    "大雁塔": "Giant Wild Goose Pagoda Xian",
    "西安古城墙": "Xian City Wall",
    "回民街": "Muslim Quarter Xian",
    "华清宫": "Huaqing Palace Xian",
    "大唐不夜城": "Tang Paradise Xian",
    "陕西历史博物馆": "Shaanxi History Museum",
    "钟鼓楼": "Bell Tower Xian",
    "碑林": "Stele Forest Xian",
    "碑林博物馆": "Stele Forest Museum Xian",
    "永兴坊": "Yongxingfang Xian",
    "肉夹馍": "Chinese burger Xian",
    "肉夹馍羊肉泡馍": "Xian street food",
    "华山": "Mount Hua",
    "大明宫": "Daming Palace Xian",
    "大明宫国家遗址公园": "Daming Palace Xian",
    "赛格": "Xian shopping",
    "赛格国际购物中心": "Xian shopping center",
    # 杭州
    "西湖": "West Lake Hangzhou",
    "灵隐寺": "Lingyin Temple Hangzhou",
    "千岛湖": "Thousand Island Lake",
    "宋城": "Song Dynasty Town Hangzhou",
    "河坊街": "Hefang Street Hangzhou",
    "龙井": "Longjing tea plantation",
    "龙井茶园": "Longjing tea plantation Hangzhou",
    "龙井村": "Longjing tea village Hangzhou",
    "雷峰塔": "Leifeng Pagoda Hangzhou",
    "苏堤": "Su Causeway West Lake",
    "苏堤春晓": "Su Causeway West Lake Hangzhou",
    "杭州小笼包": "Hangzhou cuisine",
    "西溪湿地": "Xixi Wetland Hangzhou",
    "京杭大运河": "Grand Canal Hangzhou",
    "外婆家": "Hangzhou restaurant",
    "外婆家杭帮菜": "Hangzhou cuisine",
    "断桥残雪": "Broken Bridge West Lake",
    "九溪十八涧": "Nine Creeks Hangzhou",
    "钱塘江大桥": "Qiantang River Bridge",
    "知味观": "Hangzhou food",
    # 厦门
    "鼓浪屿": "Gulangyu Island Xiamen",
    "厦门大学": "Xiamen University",
    "南普陀寺": "Nanputuo Temple Xiamen",
    "曾厝垵": "Zengcuoan Village Xiamen",
    "环岛路": "Xiamen coastal road",
    "环岛路骑行": "Xiamen coastal cycling",
    "中山路": "Zhongshan Road Xiamen",
    "中山路步行街": "Zhongshan Road Xiamen",
    "胡里山炮台": "Hulishan Fortress Xiamen",
    "集美": "Jimei Xiamen",
    "集美学村": "Jimei School Village Xiamen",
    "集美村": "Jimei Village Xiamen",
    "日光岩": "Sunlight Rock Gulangyu",
    "菽庄花园": "Shuzhuang Garden Xiamen",
    "沙坡尾": "Shapowei Xiamen",
    "海鲜": "Seafood",
    "海鲜大排档": "Seafood Xiamen",
    "沙茶面": "Xiamen satay noodles",
    "沙茶面海蛎煎": "Xiamen street food",
    "海边日落": "Xiamen beach sunset",
    # 大理/丽江
    "大理": "Dali Yunnan",
    "洱海": "Erhai Lake Dali",
    "丽江": "Lijiang old town",
    "古城": "ancient town China",
    # 通用
    "夜市": "night market",
    "当地夜市": "night market street food",
    "美食": "food street",
    "当地市场": "local market",
    "博物馆": "museum",
    "当地博物馆": "museum exhibition",
    "老城区": "old town street",
    "老城区漫步": "old town walking street",
    "日落": "sunset scenery",
    "日落观景": "sunset viewpoint",
    "日落观景点": "sunset viewpoint landscape",
    "城市地标": "city landmark skyline",
    "特色午餐": "local cuisine restaurant",
    "手工艺": "handicraft workshop",
    "手工艺体验": "handicraft workshop",
    "文化演出": "cultural performance",
    "温泉": "hot spring spa",
    "温泉/SPA体验": "hot spring spa resort",
    "公园休闲": "park garden",
    "购物街": "shopping street",
    "购物街逛逛": "shopping district",
    "自由活动": "travel explore city",
}

# 城市英文名映射
CITY_EN_NAMES: dict[str, str] = {
    "北京": "Beijing",
    "上海": "Shanghai",
    "成都": "Chengdu",
    "西安": "Xian",
    "杭州": "Hangzhou",
    "厦门": "Xiamen",
    "东京": "Tokyo",
    "大阪": "Osaka",
    "曼谷": "Bangkok",
    "巴黎": "Paris",
    "清迈": "Chiang Mai",
    "首尔": "Seoul",
}


def _translate_keyword(keyword: str) -> str:
    """将中文关键词翻译为英文，Pexels 英文搜索质量远好于中文。"""
    # 先尝试整体匹配
    if keyword in LANDMARK_TRANSLATIONS:
        return LANDMARK_TRANSLATIONS[keyword]

    # 用正则按最长匹配优先替换（避免 798/798艺术区 这种子串重复替换）
    keys = sorted(LANDMARK_TRANSLATIONS.keys(), key=len, reverse=True)
    pattern = '|'.join(re.escape(k) for k in keys)

    def _replace(m: re.Match) -> str:
        return LANDMARK_TRANSLATIONS[m.group(0)]

    result = re.sub(pattern, _replace, keyword)

    # 去掉残留的中文字符
    result = re.sub(r'[一-鿿]+', '', result).strip()

    # 如果全部被去掉了，回退到城市名
    if not result:
        for cn_city, en_city in CITY_EN_NAMES.items():
            if cn_city in keyword:
                result = f"{en_city} travel"
                break
        if not result:
            result = "travel destination"

    return result


def search_image(keyword: str, width: int = 400, height: int = 300) -> str:
    """
    搜索景点图片。中文关键词会自动翻译为英文以提升搜索质量。

    Args:
        keyword: 搜索关键词（如"故宫", "西湖"）
        width: 图片宽度
        height: 图片高度

    Returns:
        图片 URL，如果搜索失败返回默认图片
    """
    # 翻译关键词
    en_keyword = _translate_keyword(keyword)

    # 优先从缓存获取（基于翻译后的关键词 + 尺寸）
    cache_key = f"{en_keyword}_{width}_{height}"
    if cache_key in IMAGE_CACHE:
        logger.debug(f"从缓存获取图片: {keyword} -> {en_keyword}")
        return IMAGE_CACHE[cache_key]

    # 如果没有 API Key，直接返回默认图片
    if not PEXELS_API_KEY:
        logger.warning("PEXELS_API_KEY 未配置，使用默认图片")
        return DEFAULT_IMAGE

    try:
        url = "https://api.pexels.com/v1/search"
        headers = {"Authorization": PEXELS_API_KEY}

        # 使用 hash 为每个关键词生成稳定的 page 偏移（0-4 页内轮换，增加多样性）
        keyword_hash = int(hashlib.md5(en_keyword.encode()).hexdigest()[:8], 16)
        page = (keyword_hash % 5) + 1  # page 1-5

        params = {
            "query": en_keyword,
            "per_page": 1,
            "page": page,
            "orientation": "landscape",
        }

        response = requests.get(url, headers=headers, params=params, timeout=10)
        response.raise_for_status()

        data = response.json()
        if data.get("photos") and len(data["photos"]) > 0:
            photo = data["photos"][0]
            # 获取指定尺寸的图片 URL（优先 medium，其次 large）
            img_url = photo.get("src", {}).get("medium", photo.get("src", {}).get("large", DEFAULT_IMAGE))

            # 去掉 Pexels CDN 自带的 w/h 参数，避免重复
            img_url = re.sub(r'[&?]w=\d+', '', img_url)
            img_url = re.sub(r'[&?]h=\d+', '', img_url)

            # 添加我们需要的尺寸参数
            sep = "&" if "?" in img_url else "?"
            img_url = f"{img_url}{sep}w={width}&h={height}"

            IMAGE_CACHE[cache_key] = img_url
            logger.info(f"成功获取图片: {keyword} -> {en_keyword} -> {img_url}")
            return img_url
        else:
            logger.warning(f"未找到图片: {en_keyword} (原文: {keyword})")
            return DEFAULT_IMAGE

    except requests.exceptions.RequestException as e:
        logger.error(f"Pexels API 请求失败: {en_keyword} - {str(e)}")
        return DEFAULT_IMAGE
    except Exception as e:
        logger.error(f"图片搜索异常: {en_keyword} - {str(e)}")
        return DEFAULT_IMAGE


def search_images(keywords: list[str], width: int = 400, height: int = 300) -> dict[str, str]:
    """
    批量搜索图片。

    Args:
        keywords: 关键词列表
        width: 图片宽度
        height: 图片高度

    Returns:
        关键词到图片 URL 的映射
    """
    results = {}
    for keyword in keywords:
        results[keyword] = search_image(keyword, width, height)
    return results