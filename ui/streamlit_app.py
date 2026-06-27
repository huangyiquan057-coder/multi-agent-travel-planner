"""
Streamlit 前端 —— 交互式行程规划界面。

运行方式:
  cd python
  streamlit run ui/streamlit_app.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from models.schemas import TravelPlanState, TravelStyle, UserPreferences
from orchestrator.pipeline import TravelPlanningPipeline

DEFAULT_IMAGE = "https://images.pexels.com/photos/450441/pexels-photo-450441.jpeg?auto=compress&cs=tinysrgb&w=400"

st.set_page_config(page_title="智能旅游行程规划", page_icon="✈️", layout="wide")

st.title("✈️ 多Agent智能旅游行程规划系统")
st.markdown("**6个AI Agent协作** | Pipeline + 并行搜索 + 预算循环")

st.divider()

col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("📝 旅行偏好")
    budget = st.number_input("总预算（¥）", min_value=1000, max_value=500000, value=10000, step=1000)
    departure = st.text_input("出发城市", value="北京")
    start_date = st.date_input("出发日期")
    end_date = st.date_input("返回日期")
    style = st.selectbox("旅行风格", ["comfort", "budget", "luxury", "adventure", "cultural", "relaxation"],
                         format_func=lambda x: {"comfort": "舒适", "budget": "经济", "luxury": "豪华",
                                                "adventure": "探险", "cultural": "文化", "relaxation": "休闲"}[x])
    travelers = st.number_input("出行人数", min_value=1, max_value=10, value=1)
    interests = st.multiselect("兴趣标签", ["美食", "历史", "艺术", "自然", "购物", "摄影", "运动"])
    notes = st.text_area("额外备注", placeholder="例: 不吃辣、需要无障碍设施...")

    plan_btn = st.button("🚀 开始规划", type="primary", use_container_width=True)

with col2:
    if plan_btn:
        with st.spinner("6个Agent正在协作规划您的行程..."):
            prefs = UserPreferences(
                budget=float(budget),
                travel_style=TravelStyle(style),
                departure_city=departure,
                start_date=start_date.strftime("%Y-%m-%d"),
                end_date=end_date.strftime("%Y-%m-%d"),
                num_travelers=travelers,
                interests=interests,
                notes=notes,
            )
            pipeline = TravelPlanningPipeline()
            state: TravelPlanState = asyncio.run(pipeline.run(prefs))

        st.success("行程规划完成!")

        if state.selected_destination:
            d = state.selected_destination
            st.subheader(f"🌍 目的地: {d.city}, {d.country}")
            st.write(d.description)
            st.write(f"**亮点:** {', '.join(d.highlights)}")

        tab1, tab2, tab3, tab4 = st.tabs(["✈️ 航班", "🏨 酒店", "📅 行程", "💰 预算"])

        with tab1:
            if state.flight_result:
                fr = state.flight_result
                if fr.recommended_outbound:
                    o = fr.recommended_outbound
                    st.metric("去程推荐", f"{o.airline} {o.flight_no}", f"¥{o.price:.0f}")
                if fr.recommended_return:
                    r = fr.recommended_return
                    st.metric("返程推荐", f"{r.airline} {r.flight_no}", f"¥{r.price:.0f}")
                st.write(f"**航班总费用:** ¥{fr.total_flight_cost:.0f}")

        with tab2:
            if state.hotel_result and state.hotel_result.recommended:
                h = state.hotel_result.recommended
                st.metric("推荐酒店", h.name, f"⭐{h.star_rating}")
                st.write(f"¥{h.price_per_night:.0f}/晚 × {state.hotel_result.total_nights} 晚")
                st.write(f"**设施:** {', '.join(h.amenities)}")
                st.write(f"**酒店总费用:** ¥{state.hotel_result.total_hotel_cost:.0f}")

        with tab3:
            if state.activity_result:
                for day in state.activity_result.day_plans:
                    st.markdown(f"### 📅 {day.date} (日花费: ¥{day.day_cost:.0f})")
                    st.markdown("---")

                    # 用卡片形式展示每个活动
                    for i, act in enumerate(day.activities):
                        # 获取景点图片（从活动数据中获取，由 Pexels API 动态生成）
                        img_url = getattr(act, 'image_url', '') or DEFAULT_IMAGE

                        # 时间段图标和颜色
                        slot_icons = {"morning": "🌅 上午", "afternoon": "☀️ 下午", "evening": "🌙 晚上"}
                        slot_label = slot_icons.get(act.time_slot, act.time_slot)

                        # 类别图标
                        cat_icons = {"sightseeing": "🏛️", "food": "🍜", "experience": "🎯"}
                        cat_icon = cat_icons.get(act.category, "📍")

                        # 价格显示
                        price_str = f"¥{act.price:.0f}" if act.price > 0 else "免费"

                        # 用列布局展示图片和活动详情
                        act_col1, act_col2 = st.columns([1, 3])

                        with act_col1:
                            st.image(img_url, width=150, caption=cat_icon + " " + act.name[:10])

                        with act_col2:
                            st.markdown(f"**{slot_label}** {cat_icon} **{act.name}**")
                            st.markdown(f"⏱️ 时长: {act.duration_hours}h | 💰 价格: {price_str} | ⭐ 评分: {act.rating}")
                            if act.description:
                                st.markdown(f"📝 {act.description}")

                        st.write("")  # 间距

        with tab4:
            if state.budget_breakdown:
                bb = state.budget_breakdown

                # 预算饼图
                st.subheader("📊 预算分布")
                fig = go.Figure(data=[go.Pie(
                    labels=['航班', '酒店', '活动'],
                    values=[bb.flight_cost, bb.hotel_cost, bb.activity_cost],
                    hole=0.4,  # 环形图
                    marker=dict(colors=['#FF6B6B', '#4ECDC4', '#45B7D1']),
                    textinfo='label+percent+value',
                    texttemplate='%{label}<br>¥%{value:.0f} (%{percent})',
                )])
                fig.update_layout(
                    showlegend=True,
                    height=300,
                    margin=dict(t=20, b=20, l=20, r=20),
                )
                st.plotly_chart(fig, use_container_width=True)

                st.divider()

                # 预算进度条
                st.subheader("💰 预算使用情况")
                budget_used = bb.total_cost
                budget_total = bb.budget
                budget_remaining = bb.remaining

                # 进度条显示
                progress_ratio = min(budget_used / budget_total, 1.0)
                st.progress(progress_ratio)

                # 数字详情
                c1, c2, c3 = st.columns(3)
                c1.metric("已使用", f"¥{budget_used:.0f}")
                c2.metric("总预算", f"¥{budget_total:.0f}")
                c3.metric(
                    "剩余",
                    f"¥{budget_remaining:.0f}",
                    delta=f"{(budget_remaining/budget_total*100):.1f}% 未使用" if budget_remaining > 0 else f"超预算 ¥{abs(budget_remaining):.0f}",
                    delta_color="normal" if budget_remaining > 0 else "inverse"
                )

                if state.adjustment_round > 0:
                    st.info(f"🔄 经过 {state.adjustment_round} 轮预算调整")

        if state.error_messages:
            for msg in state.error_messages:
                st.warning(msg)
    else:
        st.info("👈 请在左侧填写旅行偏好，然后点击「开始规划」")

        st.subheader("🏗️ 系统架构")
        st.markdown("""
        ```
        用户输入 → Preference Agent → Destination Agent
        → [Flight + Hotel + Activity (并行)]
        → Budget Agent (预算校验)
        ↓ (超预算则循环调整)
        输出最终行程
        ```
        """)

        st.subheader("🤖 6个Agent")
        agents_info = {
            "Preference Agent": "收集用户偏好（预算/风格/时间）",
            "Destination Agent": "推荐目的地（季节/签证/安全/性价比）",
            "Flight Agent": "搜索航班、比价、推荐最优组合",
            "Hotel Agent": "搜索酒店，匹配偏好",
            "Activity Agent": "推荐景点/餐厅，生成每日行程",
            "Budget Agent": "预算追踪，超预算自动调整",
        }
        for name, desc in agents_info.items():
            st.write(f"- **{name}**: {desc}")
