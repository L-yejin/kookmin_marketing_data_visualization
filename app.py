"""
핀테크 마케팅 퍼포먼스 대시보드
"측정 → 진단 → 결정" 프레임의 마케팅 의사결정용 대시보드
Streamlit + Plotly
"""
import re
from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
from plotly.subplots import make_subplots

# ──────────────────────────────────────────────────────────────────────────
# 기본 설정 & 테마 (11주차 대시보드 톤: 연보라·인디고 라이트)
# ──────────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="핀테크 마케팅 대시보드", page_icon="📊",
                   layout="wide", initial_sidebar_state="collapsed")

PALETTE = {"구글": "#4285F4", "페이스북": "#1877F2", "네이버검색": "#03C75A"}
ACCENT = "#6B74C8"
ACCENT_BAR = "#6366F1"
ACCENT_SOFT = "#AAB7F5"
GOOD = "#10B981"
BAD = "#EF4444"
WARN = "#F59E0B"
NEUTRAL = "#C9CEEA"
HEADING = "#2E3670"
SEQ_SCALE = [[0.0, "#E2E6F5"], [0.5, "#9AA4E0"], [1.0, "#6B74C8"]]
FUNNEL = ['광고노출', '광고클릭', '앱설치', '앱실행', '회원가입',
          '계좌개설', '첫거래', '반복사용', '자동이체설정', '추천완료']
POST_CLICK = FUNNEL[1:]
METRICS = ['광고노출', '광고클릭', '광고비'] + FUNNEL[2:]
CH_ORDER = ["구글", "페이스북", "네이버검색"]

pio.templates.default = "plotly_white"


def style_fig(fig, h=None):
    fig.update_layout(
        font=dict(color=HEADING, family="sans serif"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=10, r=10, t=40, b=10),
    )
    if h:
        fig.update_layout(height=h)
    return fig


st.markdown("""
<style>
.stApp { background-color: #EFF1FB; }
section[data-testid="stSidebar"] { background-color: #E2E6F5; }
h1, h2, h3, h4 { color: #2E3670 !important; }
[data-testid="stMetric"] {
    background: #FFFFFF; border: 1px solid #D4D8F0; border-radius: 12px;
    padding: 14px 16px; box-shadow: 0 1px 3px rgba(46,54,112,0.06);
}
[data-testid="stMetricLabel"] { color: #5058A0 !important; font-weight: 700 !important; }
[data-testid="stMetricValue"] { color: #1E2340 !important; font-weight: 800 !important; }
[data-testid="stTabs"] [role="tab"] { font-weight: 600; color: #5058A0; padding: 8px 16px; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {
    color: #6B74C8; border-bottom: 3px solid #6B74C8;
}
[data-testid="stExpander"] { border: 1px solid #D4D8F0; border-radius: 10px; background:#FFFFFF; }
.stAlert { border-radius: 10px; }
table.ins-table { width:100%; border-collapse:collapse; background:#FFFFFF;
    border:1px solid #D4D8F0; border-radius:10px; overflow:hidden; font-size:0.92rem; }
table.ins-table thead th { background:#E2E6F5; color:#2E3670; text-align:left;
    padding:10px 14px; font-weight:700; }
table.ins-table td { padding:10px 14px; border-top:1px solid #EAECF7;
    color:#1E2340; vertical-align:top; line-height:1.5; }
table.ins-table td.cat { white-space:nowrap; font-weight:700; color:#6B74C8; width:130px; }
table.ins-table tbody tr:hover { background:#F5F6FD; }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────
# 데이터 & 헬퍼
# ──────────────────────────────────────────────────────────────────────────
DATA_PATH = Path(__file__).parent / "data" / "fintech.csv.gz"


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_PATH, compression="gzip", parse_dates=["date"])
    df["month"] = df["date"].dt.month
    df["dow"] = df["date"].dt.dayofweek
    return df


def won(x):
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "-"
    if x >= 1e8:
        return f"{x/1e8:,.1f}억"
    if x >= 1e4:
        return f"{x/1e4:,.0f}만"
    return f"{x:,.0f}"


def agg(d, by):
    """차원별 합계 + 파생지표(CTR/CPC/CPA/전환율) 계산."""
    g = d.groupby(by, observed=True)[METRICS].sum()
    g["CTR"] = g["광고클릭"] / g["광고노출"] * 100
    g["CPC"] = g["광고비"] / g["광고클릭"]
    g["CPM"] = g["광고비"] / g["광고노출"] * 1000
    g["클릭→가입"] = g["회원가입"] / g["광고클릭"] * 100
    g["가입→첫거래"] = g["첫거래"] / g["회원가입"] * 100
    g["첫거래→반복"] = g["반복사용"] / g["첫거래"] * 100
    g["CPA_가입"] = g["광고비"] / g["회원가입"]
    g["CPA_첫거래"] = g["광고비"] / g["첫거래"]
    g["CPA_반복"] = g["광고비"] / g["반복사용"]
    g["자동이체율"] = g["자동이체설정"] / g["반복사용"] * 100
    return g.replace([np.inf, -np.inf], np.nan)


df = load_data()

# ──────────────────────────────────────────────────────────────────────────
# 헤더
# ──────────────────────────────────────────────────────────────────────────
st.title("📊 핀테크 대시보드")
st.caption("2025년 · 109,500건 광고 데이터 · 채널 3 × 목표 2 × 타겟팅 2 × 소재 4 · 캠페인 75개  |  "
           "측정 → 진단 → 결정")

# ── 전역 필터 (인라인 토글) ──
dmin, dmax = df["date"].min().date(), df["date"].max().date()
with st.expander("🔎 필터", expanded=False):
    fc = st.columns([1.4, 1, 1, 1])
    with fc[0]:
        date_range = st.date_input("기간", (dmin, dmax), min_value=dmin, max_value=dmax)
        cre = st.multiselect("소재 포맷", sorted(df["creative_format"].unique()),
                             default=sorted(df["creative_format"].unique()))
    with fc[1]:
        ch = st.multiselect("채널", sorted(df["channel"].unique()),
                            default=sorted(df["channel"].unique()))
    with fc[2]:
        obj = st.multiselect("캠페인 목표", sorted(df["campaign_objective"].unique()),
                             default=sorted(df["campaign_objective"].unique()))
    with fc[3]:
        tgt = st.multiselect("타겟팅", sorted(df["ad_group"].unique()),
                             default=sorted(df["ad_group"].unique()))

if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    d0, d1 = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    d0, d1 = pd.Timestamp(dmin), pd.Timestamp(dmax)
mask = (df["date"].between(d0, d1) & df["channel"].isin(ch) &
        df["campaign_objective"].isin(obj) & df["ad_group"].isin(tgt) &
        df["creative_format"].isin(cre))
fdf = df[mask]
st.caption(f"선택 **{len(fdf):,} / {len(df):,}**행　·　채널 {len(ch)} · 목표 {len(obj)} · "
           f"타겟 {len(tgt)} · 소재 {len(cre)}　—　필터는 '인사이트 10선'을 제외한 모든 탭에 적용")

tabs = st.tabs(["💡 인사이트 10선", "📊 종합 성과", "📉 퍼널 분석", "🎯 세그먼트 효율",
                "📅 시즌 & 리텐션", "🧮 예산 시뮬레이터"])


# ══════════════════════════════════════════════════════════════════════════
# 탭 1: 종합 성과 (Executive Summary)
# ══════════════════════════════════════════════════════════════════════════
def render_overview(d):
    s = d[METRICS].sum()
    avg_cpa = s["광고비"] / s["첫거래"] if s["첫거래"] else np.nan

    # 전월 대비(MoM) — 필터 구간 내 마지막 2개월 비교
    mo = d.groupby(d["date"].dt.to_period("M"))[METRICS].sum()
    mo["CPA"] = mo["광고비"] / mo["첫거래"]
    if len(mo) >= 2:
        cur, prev = mo.iloc[-1], mo.iloc[-2]
        d_first = (cur["첫거래"] / prev["첫거래"] - 1) * 100 if prev["첫거래"] else None
        d_cpa = (cur["CPA"] / prev["CPA"] - 1) * 100 if prev["CPA"] else None
        d_cost = (cur["광고비"] / prev["광고비"] - 1) * 100 if prev["광고비"] else None
    else:
        d_first = d_cpa = d_cost = None

    st.markdown("##### 핵심 지표 (KPI) · 전월 대비")
    c = st.columns(5)
    c[0].metric("총 광고비", won(s["광고비"]) + "원",
                f"{d_cost:+.1f}%" if d_cost is not None else None)
    c[1].metric("총 첫거래", won(s["첫거래"]) + "건",
                f"{d_first:+.1f}%" if d_first is not None else None)
    c[2].metric("첫거래 CPA", f"{avg_cpa:,.0f}원",
                f"{d_cpa:+.1f}%" if d_cpa is not None else None,
                delta_color="inverse")
    c[3].metric("CTR", f"{s['광고클릭']/s['광고노출']*100:.2f}%" if s['광고노출'] else "-")
    c[4].metric("회원가입", won(s["회원가입"]) + "명")
    st.caption("CPA는 낮을수록 좋아 증감 색상을 반전 표시합니다. MoM은 선택 구간의 마지막 두 달 비교.")

    # 최적 조합 추천
    bc = agg(d, ["channel", "ad_group", "campaign_objective", "creative_format"])
    bc = bc[bc["첫거래"] > 0]
    if not bc.empty and pd.notna(avg_cpa):
        best, bestv = bc["CPA_첫거래"].idxmin(), bc["CPA_첫거래"].min()
        worst, worstv = bc["CPA_첫거래"].idxmax(), bc["CPA_첫거래"].max()
        col = st.columns(2)
        col[0].success(f"🏆 **최적 조합** · CPA {bestv:,.0f}원 (평균의 {bestv/avg_cpa*100:.0f}%)\n\n"
                       f"{best[0]} × {best[1]} × {best[2]}(목표) × {best[3]}")
        col[1].error(f"⚠️ **최저효율 조합** · CPA {worstv:,.0f}원 (평균의 {worstv/avg_cpa*100:.0f}%)\n\n"
                     f"{worst[0]} × {worst[1]} × {worst[2]}(목표) × {worst[3]}")

    st.divider()
    # 효율 사분면 (전환율 ↔ CPA, 버블=광고비)
    st.markdown("##### 🎯 캠페인 효율 사분면")
    st.caption("X=클릭→가입 전환율(높을수록 ▶ 좋음), Y=첫거래 CPA(낮을수록 ▲ 좋음, 축 반전). "
               "버블 크기=광고비. **오른쪽 위 = 고효율·저비용**.")
    cc = agg(d, ["channel", "campaign_id"]).reset_index()
    cc = cc[(cc["첫거래"] > 0) & (cc["회원가입"] > 0)]
    if not cc.empty:
        mx, my = cc["클릭→가입"].median(), cc["CPA_첫거래"].median()
        fig = px.scatter(cc, x="클릭→가입", y="CPA_첫거래", size="광고비", color="channel",
                         color_discrete_map=PALETTE, hover_name="campaign_id",
                         size_max=40, labels={"클릭→가입": "클릭→가입 전환율(%)",
                                              "CPA_첫거래": "첫거래 CPA(원)"})
        fig.add_vline(x=mx, line_dash="dot", line_color=NEUTRAL)
        fig.add_hline(y=my, line_dash="dot", line_color=NEUTRAL)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(style_fig(fig, 460), width="stretch")

    st.download_button("⬇️ 선택 데이터 CSV 다운로드",
                       d.to_csv(index=False).encode("utf-8-sig"),
                       "fintech_filtered.csv", "text/csv")


# ══════════════════════════════════════════════════════════════════════════
# 탭 2: 퍼널 진단
# ══════════════════════════════════════════════════════════════════════════
def render_funnel(d):
    s = d[METRICS].sum()
    imp, clk = s["광고노출"], s["광고클릭"]
    left, right = st.columns([1, 1])

    with left:
        st.markdown("##### 전환 퍼널 (클릭 이후)")
        ctr = clk / imp * 100 if imp else 0
        st.caption(f"**획득 단계(별도):** 광고노출 {won(imp)}회 → 광고클릭 (CTR {ctr:.2f}%) · "
                   "노출은 불특정 다수라 성격이 달라 분리합니다.")
        vals = [s[x] for x in POST_CLICK]
        fig = go.Figure(go.Funnel(y=POST_CLICK, x=vals, textposition="inside",
                                  textinfo="value+percent initial",
                                  marker={"color": ACCENT}))
        st.plotly_chart(style_fig(fig, 430), width="stretch")

    with right:
        st.markdown("##### 클릭 이후 단계별 전환율 — 최대 이탈 구간")
        st.caption("관심을 보인(클릭한) 고객이 **그 다음 어디서 이탈하는지**가 핵심. "
                   "노출→클릭(CTR)은 위 '획득 단계'로 분리해 제외했습니다.")
        pc = POST_CLICK
        conv = [s[pc[i]] / s[pc[i-1]] * 100 if s[pc[i-1]] else 0 for i in range(1, len(pc))]
        step = [f"{pc[i-1]}→{pc[i]}" for i in range(1, len(pc))]
        worst = int(np.argmin(conv))
        colors = [BAD if i == worst else ACCENT_BAR for i in range(len(conv))]
        fig = go.Figure(go.Bar(x=step, y=conv, marker_color=colors,
                               text=[f"{v:.1f}%" for v in conv], textposition="outside"))
        fig.update_layout(yaxis_title="단계 전환율(%)", xaxis_tickangle=-30)
        st.plotly_chart(style_fig(fig, 430), width="stretch")
        st.caption(f"🔴 클릭 이후 최대 이탈: **{step[worst]}** ({conv[worst]:.1f}%) — 개선 우선순위 1순위")

    st.divider()
    st.markdown("##### 세그먼트별 퍼널 비교 (광고클릭=100% 기준 누적 전환)")
    dim = st.selectbox("비교 기준", ["channel", "ad_group", "campaign_objective", "creative_format"],
                       format_func=lambda x: {"channel": "채널", "ad_group": "타겟팅",
                                              "campaign_objective": "캠페인 목표",
                                              "creative_format": "소재 포맷"}[x])
    g = d.groupby(dim, observed=True)[POST_CLICK].sum()
    rel = g.div(g["광고클릭"], axis=0) * 100
    rel = rel.reset_index().melt(id_vars=dim, var_name="단계", value_name="누적전환율")
    rel["단계"] = pd.Categorical(rel["단계"], categories=POST_CLICK, ordered=True)
    cmap = PALETTE if dim == "channel" else None
    fig = px.line(rel.sort_values("단계"), x="단계", y="누적전환율", color=dim, markers=True,
                  color_discrete_map=cmap)
    fig.update_layout(yaxis_title="광고클릭 대비 누적 전환율(%)", xaxis_title="")
    st.plotly_chart(style_fig(fig, 420), width="stretch")
    st.caption("선이 위에 있을수록 동일 클릭에서 더 많이 살아남는 = 퍼널 효율이 좋은 세그먼트.")

    st.divider()
    st.markdown("##### 퍼널 단계별 CPA — 가입·첫거래·반복")
    g = agg(d, "channel").reindex([c for c in CH_ORDER if c in agg(d, "channel").index]).reset_index()
    cpa = g.melt(id_vars="channel", value_vars=["CPA_가입", "CPA_첫거래", "CPA_반복"],
                 var_name="단계", value_name="CPA")
    cpa["단계"] = cpa["단계"].map({"CPA_가입": "회원가입", "CPA_첫거래": "첫거래", "CPA_반복": "반복사용"})
    fig = px.bar(cpa, x="단계", y="CPA", color="channel", barmode="group",
                 color_discrete_map=PALETTE, text=cpa["CPA"].map(lambda v: f"{v:,.0f}"))
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis_title="CPA(원)", xaxis_title="")
    st.plotly_chart(style_fig(fig, 340), width="stretch")
    st.caption("퍼널 아래로 갈수록(가입→첫거래→반복) 1명당 비용이 급증. 채널 간 격차도 함께 벌어진다.")


# ══════════════════════════════════════════════════════════════════════════
# 탭 4: 세그먼트 효율 (채널·타겟·소재·목표·캠페인)
# ══════════════════════════════════════════════════════════════════════════
def render_segments(d):
    st.markdown("##### 📡 채널별 성과 비교")
    g = agg(d, "channel")
    g = g.reindex([c for c in CH_ORDER if c in g.index]).reset_index()
    cols = st.columns(3)
    for col, (m, title) in zip(cols, [("CPA_첫거래", "첫거래 CPA(원)"),
                                      ("CTR", "CTR(%)"), ("클릭→가입", "클릭→가입 전환(%)")]):
        with col:
            fig = px.bar(g, x="channel", y=m, color="channel", color_discrete_map=PALETTE,
                         text=g[m].map(lambda v: f"{v:,.0f}" if v > 100 else f"{v:.1f}"))
            fig.update_traces(textposition="outside")
            fig.update_layout(showlegend=False, yaxis_title=title, xaxis_title="")
            st.plotly_chart(style_fig(fig, 290), width="stretch")

    st.markdown("##### 채널 × 단계 전환율 — 격차는 '클릭→설치'에서만 발생")
    pairs = [("광고클릭", "앱설치"), ("앱설치", "앱실행"), ("앱실행", "회원가입"),
             ("회원가입", "계좌개설"), ("계좌개설", "첫거래"), ("첫거래", "반복사용")]
    gc = d.groupby("channel", observed=True)[METRICS].sum()
    chs = [c for c in CH_ORDER if c in gc.index]
    hm = pd.DataFrame({f"{a}→{b}": [gc.loc[c, b] / gc.loc[c, a] * 100 if gc.loc[c, a] else np.nan
                                    for c in chs] for a, b in pairs}, index=chs)
    fig = px.imshow(hm, text_auto=".0f", color_continuous_scale="Blues", aspect="auto",
                    labels=dict(color="전환율%"))
    fig.update_layout(xaxis_title="", yaxis_title="", xaxis_tickangle=-15)
    st.plotly_chart(style_fig(fig, 260), width="stretch")
    st.caption("첫 열(클릭→설치)만 채널별 색이 다르고 나머지 열은 동일 = 채널 품질은 '설치 전환'이 전부 결정.")

    st.divider()
    c1, c2, c3 = st.columns([1, 1.1, 1])
    with c1:
        st.markdown("##### 👥 타겟 (리타겟 vs 논타겟)")
        tg = agg(d, "ad_group")
        rows = {"클릭→가입": tg["클릭→가입"], "가입→첫거래": tg["가입→첫거래"], "첫거래→반복": tg["첫거래→반복"]}
        rdf = pd.DataFrame(rows).T.reset_index().melt(id_vars="index", var_name="타겟팅", value_name="전환율")
        rdf.columns = ["단계", "타겟팅", "전환율"]
        fig = px.bar(rdf, x="단계", y="전환율", color="타겟팅", barmode="group",
                     text=rdf["전환율"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"리타겟": ACCENT, "논타겟": NEUTRAL})
        fig.update_traces(textposition="outside")
        fig.update_layout(yaxis_title="전환율(%)", xaxis_title="", xaxis_tickangle=-20,
                          legend=dict(orientation="h", y=1.15))
        st.plotly_chart(style_fig(fig, 320), width="stretch")
    with c2:
        st.markdown("##### 🔥 소재×채널 CPA 히트맵")
        h = agg(d, ["creative_format", "channel"])["CPA_첫거래"].reset_index()
        pv = h.pivot(index="creative_format", columns="channel", values="CPA_첫거래")
        pv = pv.reindex(columns=[c for c in CH_ORDER if c in pv.columns])
        fig = px.imshow(pv, text_auto=",.0f", color_continuous_scale="Blues_r", aspect="auto",
                        labels=dict(color="CPA(원)"))
        fig.update_layout(xaxis_title="", yaxis_title="")
        st.plotly_chart(style_fig(fig, 320), width="stretch")
    with c3:
        st.markdown("##### 🎯 목표별 전환")
        go_ = agg(d, "campaign_objective")
        go_["계좌/가입"] = go_["계좌개설"] / go_["회원가입"] * 100
        gg = go_.reset_index().melt(id_vars="campaign_objective", value_vars=["클릭→가입", "계좌/가입"],
                                    var_name="지표", value_name="값")
        fig = px.bar(gg, x="지표", y="값", color="campaign_objective", barmode="group",
                     text=gg["값"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"계좌개설": GOOD, "회원가입": WARN},
                     labels={"campaign_objective": "목표"})
        fig.update_traces(textposition="outside")
        fig.update_layout(yaxis_title="(%)", xaxis_title="", legend=dict(orientation="h", y=1.15))
        st.plotly_chart(style_fig(fig, 320), width="stretch")
    st.caption("타겟: 하단 전환은 격차 소멸 · 히트맵: 진할수록 비효율 · 목표=계좌개설 시 계좌전환 급증.")

    st.divider()
    st.markdown("##### 🏆 캠페인 랭킹 (신호등 = 첫거래 CPA 기준)")
    seg = st.radio("목표 세그먼트", ["전체", "회원가입", "계좌개설"], horizontal=True)
    dd = d if seg == "전체" else d[d["campaign_objective"] == seg]
    c = agg(dd, ["campaign_id", "channel", "campaign_objective"]).reset_index()
    c = c[c["첫거래"] > 0].sort_values("CPA_첫거래")
    if not c.empty:
        q1, q2 = c["CPA_첫거래"].quantile([0.33, 0.66])
        c["신호"] = c["CPA_첫거래"].apply(lambda v: "🟢 양호" if v <= q1 else
                                        ("🟡 관찰" if v <= q2 else "🔴 개선"))
        n = st.slider("표시 캠페인 수", 5, min(50, len(c)), min(15, len(c)))
        view = pd.concat([c.head((n + 1) // 2), c.tail(n // 2)]).drop_duplicates("campaign_id")
        show = view[["신호", "campaign_id", "channel", "campaign_objective",
                     "광고비", "첫거래", "CPA_첫거래", "클릭→가입"]].copy()
        show.columns = ["신호", "캠페인", "채널", "목표", "광고비", "첫거래", "첫거래CPA", "클릭→가입%"]
        st.dataframe(show, width="stretch", hide_index=True, column_config={
            "광고비": st.column_config.NumberColumn(format="%,d"),
            "첫거래": st.column_config.NumberColumn(format="%,d"),
            "첫거래CPA": st.column_config.NumberColumn(format="%,d 원"),
            "클릭→가입%": st.column_config.NumberColumn(format="%.1f%%"),
        })
        st.caption(f"🟢 양호 = CPA 하위 33%(≤{q1:,.0f}원) · 🟡 관찰 · 🔴 개선 = 상위 33%(>{q2:,.0f}원). "
                   "상·하위를 함께 보여 예산 이동 후보를 식별합니다.")


# ══════════════════════════════════════════════════════════════════════════
# 탭 5: 시즌·트렌드
# ══════════════════════════════════════════════════════════════════════════
def render_season(d):
    st.markdown("##### 🏦 시즌 경쟁 분석 — 광고비 ↑ 가 CPM(매체 경쟁) ↑ 로 이어지는가")
    st.caption("핀테크는 명절·연말에 금융사들이 일제히 광고를 늘려 경쟁이 치열해집니다(경매식 → CPM 상승). "
               "광고비(막대)와 CPM·CPA·CTR(선)을 함께 봐 CPA 상승의 원인을 진단합니다.")
    m = d.groupby("month")[METRICS].sum()
    m["CPM"] = m["광고비"] / m["광고노출"] * 1000
    m["CPC"] = m["광고비"] / m["광고클릭"]
    m["CTR"] = m["광고클릭"] / m["광고노출"] * 100
    m["CPA"] = m["광고비"] / m["첫거래"]
    m["MoM"] = m["첫거래"].pct_change() * 100
    m = m.reset_index()

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=m["month"], y=m["광고비"], name="광고비", marker_color=ACCENT_SOFT,
                         opacity=0.6), secondary_y=False)
    for col, color in [("CPM", ACCENT_BAR), ("CPA", BAD), ("CPC", WARN)]:
        fig.add_trace(go.Scatter(x=m["month"], y=m[col], name=col, mode="lines+markers",
                                 line=dict(color=color, width=2.5)), secondary_y=True)
    # 전환점(급변월) 포착: |MoM| 큰 달에 마커
    spikes = m[m["MoM"].abs() >= 15]
    for _, r in spikes.iterrows():
        fig.add_annotation(x=r["month"], y=r["CPA"], yref="y2", text=f"{r['MoM']:+.0f}%",
                           showarrow=True, arrowhead=2, arrowcolor=HEADING,
                           font=dict(size=10, color=HEADING), ay=-25)
    fig.update_xaxes(title_text="월", dtick=1)
    fig.update_yaxes(title_text="광고비(원)", secondary_y=False, showgrid=False)
    fig.update_yaxes(title_text="CPM · CPC · CPA(원)", secondary_y=True)
    fig.update_layout(legend=dict(orientation="h", y=1.12))
    st.plotly_chart(style_fig(fig, 400), width="stretch")
    st.caption("CPM·CPC·CPA가 광고비와 함께 3·9·12월에 솟구침(화살표=첫거래 MoM 급변 '전환점'). "
               "CTR은 매달 ~1.0%로 일정 → **CPA 상승의 원인은 전환 악화가 아니라 경쟁(CPM)**.")

    st.divider()
    st.markdown("##### 📅 월별 첫거래 & 전월 대비(MoM)")
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=m["month"], y=m["첫거래"], name="첫거래(건)", marker_color=ACCENT_SOFT,
                         text=m["MoM"].map(lambda v: f"{v:+.0f}%" if pd.notna(v) else ""),
                         textposition="outside"), secondary_y=False)
    fig.add_trace(go.Scatter(x=m["month"], y=m["CPA"], name="첫거래 CPA(원)",
                             mode="lines+markers", line=dict(color=BAD, width=3)),
                  secondary_y=True)
    fig.update_xaxes(title_text="월", dtick=1)
    fig.update_yaxes(title_text="첫거래(건)", secondary_y=False)
    fig.update_yaxes(title_text="첫거래 CPA(원)", secondary_y=True)
    st.plotly_chart(style_fig(fig, 400), width="stretch")
    st.caption("막대 위 숫자=전월 대비 첫거래 증감(MoM). 성수기(3·9·12월)엔 거래·CPA가 함께 오름.")

    st.divider()
    left, right = st.columns([1.4, 1])
    with left:
        st.markdown("##### 기간별 추세")
        cc = st.columns(2)
        metric_pick = cc[0].selectbox("지표", ["첫거래", "광고비", "회원가입", "반복사용", "광고클릭"])
        gran = cc[1].radio("단위", ["일", "주", "월"], horizontal=True, index=2)
        rule = {"일": "D", "주": "W", "월": "ME"}[gran]
        ts = (d.set_index("date").groupby([pd.Grouper(freq=rule), "channel"], observed=True)[metric_pick]
              .sum().reset_index())
        fig = px.line(ts, x="date", y=metric_pick, color="channel",
                      color_discrete_map=PALETTE, markers=(gran == "월"))
        fig.update_layout(xaxis_title="")
        st.plotly_chart(style_fig(fig, 360), width="stretch")
    with right:
        st.markdown("##### 요일별 효율")
        dow = d.groupby("dow")[METRICS].sum()
        dow["CPA"] = dow["광고비"] / dow["첫거래"]
        names = ["월", "화", "수", "목", "금", "토", "일"]
        dow.index = [names[i] for i in dow.index]
        fig = px.bar(dow.reset_index(), x="index", y="CPA",
                     text=dow.reset_index()["CPA"].map(lambda v: f"{v:,.0f}"),
                     color_discrete_sequence=[ACCENT_BAR])
        fig.update_traces(textposition="outside")
        fig.update_layout(yaxis_title="첫거래 CPA(원)", xaxis_title="")
        st.plotly_chart(style_fig(fig, 360), width="stretch")
        st.caption("요일 효율은 거의 평탄(주말 소폭 우위).")

    st.divider()
    st.markdown("##### 🔁 획득 후 리텐션 (첫거래 → 반복 → 자동이체 → 추천)")
    st.caption("개인 추적이 불가한 일별 집계 데이터라, '첫거래 월 코호트'의 단계별 유지율 **근사치**입니다.")
    ret = ["반복사용", "자동이체설정", "추천완료"]
    rl, rr = st.columns([1, 1.25])
    with rl:
        tot = d[["첫거래"] + ret].sum()
        cur = pd.DataFrame({"단계": ["첫거래"] + ret,
                            "유지율": [100.0] + [tot[s] / tot["첫거래"] * 100 if tot["첫거래"] else 0
                                              for s in ret]})
        fig = px.area(cur, x="단계", y="유지율", markers=True)
        fig.update_traces(line=dict(color=ACCENT, width=3), fillcolor="rgba(107,116,200,0.18)",
                          text=cur["유지율"].map(lambda v: f"{v:.1f}%"), textposition="top center")
        fig.update_layout(yaxis_title="첫거래 대비 유지율(%)", xaxis_title="")
        st.plotly_chart(style_fig(fig, 330), width="stretch")
        st.caption("첫거래 100명 중 반복 64명 → 자동이체 14명 → 추천 7명으로 좁혀진다.")
    with rr:
        coh = d.groupby("month")[["첫거래"] + ret].sum()
        for s in ret:
            coh[s] = coh[s] / coh["첫거래"] * 100
        hm = coh[ret].T
        hm.columns = [f"{m}월" for m in hm.columns]
        fig = px.imshow(hm, text_auto=".0f", color_continuous_scale="Blues", aspect="auto",
                        labels=dict(color="유지율%", x="첫거래 월", y="단계"))
        fig.update_layout(xaxis_title="", yaxis_title="")
        st.plotly_chart(style_fig(fig, 330), width="stretch")
        st.caption("월별 유지율이 거의 균일 = 리텐션은 시즌·획득시점과 무관.")

    st.markdown("##### 🎯 목표별 리텐션 — '의도'가 충성도를 좌우 (인사이트 ②)")
    gr = agg(d, "campaign_objective")
    gr["추천율"] = gr["추천완료"] / gr["반복사용"] * 100
    rr2 = gr.reset_index().melt(id_vars="campaign_objective",
                                value_vars=["첫거래→반복", "자동이체율", "추천율"],
                                var_name="지표", value_name="값")
    rr2["지표"] = rr2["지표"].replace({"첫거래→반복": "반복사용", "자동이체율": "자동이체", "추천율": "추천"})
    fig = px.bar(rr2, x="지표", y="값", color="campaign_objective", barmode="group",
                 text=rr2["값"].map(lambda v: f"{v:.0f}%"),
                 color_discrete_map={"계좌개설": GOOD, "회원가입": WARN}, labels={"campaign_objective": "목표"})
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis_title="유지율(%)", xaxis_title="", legend=dict(orientation="h", y=1.15))
    st.plotly_chart(style_fig(fig, 320), width="stretch")
    st.caption("계좌개설 목표 유저가 회원가입 목표보다 반복·자동이체·추천 모두 약 1.5배 = 양질 고객.")


# ══════════════════════════════════════════════════════════════════════════
# 탭 6: 예산 시뮬레이터 (포화 반영 비선형 + 최적 배분)
# ══════════════════════════════════════════════════════════════════════════
def render_simulator(d):
    st.markdown("##### 🧮 예산 시뮬레이터 — 포화(체감수익) 반영")
    st.caption("일별 (광고비, 첫거래)에서 채널별 **수익 체감 곡선**(첫거래 = k·예산^α, α<1이면 포화)을 추정해, "
               "동일 총예산을 어떻게 나눌 때 첫거래가 최대가 되는지 계산합니다.")
    chans = [c for c in CH_ORDER if c in d["channel"].unique()]
    if len(chans) < 2:
        st.info("시뮬레이션에는 2개 이상 채널이 필요합니다. 필터를 확인하세요.")
        return
    days = d["date"].nunique()
    daily = d.groupby(["date", "channel"], observed=True)[["광고비", "첫거래"]].sum().reset_index()
    params = {}
    for ch_ in chans:
        sub = daily[(daily["channel"] == ch_) & (daily["광고비"] > 0) & (daily["첫거래"] > 0)]
        if len(sub) < 5:
            st.info("일별 데이터가 부족해 곡선을 추정할 수 없습니다. 기간을 넓혀 주세요.")
            return
        al, b = np.polyfit(np.log(sub["광고비"]), np.log(sub["첫거래"]), 1)
        params[ch_] = (np.exp(b), al)  # (k, alpha)

    cur_spend = (d.groupby("channel")["광고비"].sum().reindex(chans) / days)  # 일평균 예산
    T = cur_spend.sum()

    def pred(spend_map):  # 기간 전체 예측 첫거래
        return days * sum(params[c][0] * max(spend_map[c], 0) ** params[c][1] for c in chans)

    base_first = pred(cur_spend.to_dict())

    # 최적 배분 그리드 탐색 (동일 총예산 T 유지)
    grid = np.arange(0, 1.0001, 0.02)
    best = (-1, None)
    if len(chans) == 3:
        for a in grid:
            for b2 in grid:
                c3 = 1 - a - b2
                if c3 < -1e-9:
                    continue
                fr = dict(zip(chans, [a, b2, max(c3, 0)]))
                v = pred({c: T * fr[c] for c in chans})
                if v > best[0]:
                    best = (v, fr)
    else:
        for a in grid:
            fr = dict(zip(chans, [a, 1 - a]))
            v = pred({c: T * fr[c] for c in chans})
            if v > best[0]:
                best = (v, fr)
    opt_first, opt_fr = best
    uplift = (opt_first / base_first - 1) * 100 if base_first else 0

    a_txt = " · ".join(f"{c} α={params[c][1]:.2f}" for c in chans)
    st.caption(f"추정 체감지수: {a_txt}　(α가 낮을수록 빨리 포화 → 예산 집중 시 효율 급감)")

    c = st.columns(3)
    c[0].metric("현재 배분 예측 첫거래", f"{base_first:,.0f}건")
    c[1].metric("최적 배분 예측 첫거래", f"{opt_first:,.0f}건", f"{uplift:+.1f}%")
    c[2].metric("총예산", won(d["광고비"].sum()) + "원", "동일 유지")

    comp = pd.DataFrame({
        "채널": chans * 2,
        "구분": ["현재 배분"] * len(chans) + ["최적 배분"] * len(chans),
        "예산비중": [cur_spend[c] / T * 100 for c in chans] + [opt_fr[c] * 100 for c in chans],
    })
    fig = px.bar(comp, x="채널", y="예산비중", color="구분", barmode="group",
                 text=comp["예산비중"].map(lambda v: f"{v:.0f}%"),
                 color_discrete_map={"현재 배분": NEUTRAL, "최적 배분": GOOD})
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis_title="예산 비중(%)", xaxis_title="")
    st.plotly_chart(style_fig(fig, 360), width="stretch")

    st.divider()
    with st.expander("✋ 직접 조절해 보기 (수동 시뮬레이션)"):
        st.caption("각 채널의 예산 비중을 직접 정하면, 추정 곡선으로 예측 첫거래를 계산합니다.")
        sl = {}
        cols = st.columns(len(chans))
        for col, ch_ in zip(cols, chans):
            sl[ch_] = col.slider(f"{ch_} 비중(%)", 0, 100, int(round(cur_spend[ch_] / T * 100)), 5)
        tot_w = sum(sl.values()) or 1
        man_spend = {c: T * sl[c] / tot_w for c in chans}  # 비중 정규화
        man_first = pred(man_spend)
        st.metric("수동 배분 예측 첫거래", f"{man_first:,.0f}건",
                  f"{(man_first/base_first-1)*100:+.1f}% vs 현재")

    st.warning("⚠️ 추정 곡선 기반 예측입니다. 곡선은 관측된 일별 예산 범위 안에서만 신뢰할 수 있으며, "
               "극단적 재배분은 오차가 커집니다(인사이트 ⑧ 포화 참고).")


# ══════════════════════════════════════════════════════════════════════════
# 탭 6: 인사이트 10선 (전체 데이터 기준)
# ══════════════════════════════════════════════════════════════════════════
CIRCLE = {1: "①", 2: "②", 3: "③", 4: "④", 5: "⑤", 6: "⑥", 7: "⑦", 8: "⑧", 9: "⑨", 10: "⑩"}
# 중요도(예산 임팩트·전략성·근거 강도) 순으로 정렬
FINDINGS = [
    (1, "채널 효율", "첫거래 CPA 구글 2,281원 ≪ 페북 3,637원 ≪ 네이버 8,330원 — 채널 간 **3.7배 격차**, 예산 재배분 1순위 레버"),
    (2, "의도(목표)가 고객 품질 결정", "캠페인 목표=계좌개설이면 **즉시 전환**(계좌/가입 99 % vs 60 %)도, **장기 리텐션**(반복 72 %↔48 %·자동이체 24 %↔16 %, 약 1.5배)도 우월 — '왜(의도) 왔나'가 고객 품질을 좌우"),
    (3, "채널 클릭 품질(설치)", "네이버 CTR 11.1 %로 최고(구글의 18배)지만 **클릭→설치 48 %로 최저**(구글 61 %)='CTR 함정' · 설치 이후 모든 단계는 3채널 ±0.1 %p로 동일 → **채널 격차는 '설치 전환' 한 곳뿐**"),
    (4, "시즌 경쟁(CPM)", "3·9·12월(봄·추석 전·연말) 광고비 ▲28–47 % → **CPM 동반 상승**(9월 +33 %·12월 +47 %) · CTR은 1.0 %로 일정 → **CPA 상승은 전환 악화 아닌 매체 경쟁(CPM) 탓**(CPM↔CPA 상관 1.00)"),
    (5, "퍼널 병목", "획득은 CTR 1.03 %(노출→클릭, 불특정 다수) · **클릭 이후 최대 이탈은 반복→자동이체 21.9 %** — 관심 고객이 가장 많이 빠지는 지점, 노출 100만 건당 첫거래 1,592명"),
    (6, "캠페인 편차", "75개 캠페인 첫거래 CPA 1,745원 – 12,074원 — 최대 **6.9배 격차**(구글_계좌개설 vs 네이버_회원가입), 하위 끄고 상위 집중"),
    (7, "예산 한계효율", "일 광고비↔CPA 상관 0.87 — 고지출일 CPA 4,328원 vs 저지출일 3,227원(▲34 %), 증액 시 효율 체감(saturation)"),
    (8, "소재 포맷", "첫거래 CPA 영상 2,858원 < 이미지 3,143원 ≪ 브랜드키워드 7,565원 < 일반키워드 9,833원 — 영상 최대 3.4배 효율(전 채널 공통)"),
    (9, "리타겟팅", "리타겟 클릭→가입 43.5 % vs 논타겟 33.5 %, CPA ▼23 % — 단 가입→첫거래·첫거래→반복은 양 그룹 동일, **상단 퍼널 한정 효과**"),
    (10, "리텐션은 획득과 무관", "자동이체율 21.9 %·추천율 11.0 % — 채널·소재·타겟 편차 0 → 충성도는 '어떻게 데려왔나'로는 못 삼(단, '왜 왔나(의도)'는 다름 → ②)"),
]
EXPLAIN = {
    1: ("같은 1명의 첫 거래 고객을 데려오는 비용이 채널마다 크게 다릅니다. 구글이 2,281원, 네이버가 8,330원으로 3.7배 차이 — 가장 큰 돈이 걸린 레버입니다.",
        "성과가 같다면 네이버 예산을 줄이고 구글로 옮기는 것이 1순위입니다(시뮬레이터 탭에서 효과 확인)."),
    2: ("광고 시스템에 '계좌개설'을 목표로 알려주면 가입자의 99 %가 계좌까지 열고(목표가 '회원가입'이면 60 %), 게다가 이렇게 들어온 고객은 단골·자동이체·추천 확률도 1.5배 높습니다. 즉 '왜(어떤 의도로)' 왔는지가 즉시 전환과 장기 충성도를 모두 좌우합니다.",
        "단순 '가입 수' 늘리기보다 계좌개설 의도가 강한 고객을 겨냥하고, 캠페인 목표를 최종 목적(계좌개설)에 맞춰 설정하세요. 가장 전략적인 레버입니다."),
    3: ("네이버는 클릭은 폭발적(CTR 11 %)이지만 그 클릭이 '앱 설치'로 잘 이어지지 않습니다(48 % vs 구글 61 %). 흥미로운 건 일단 설치한 뒤 행동은 어느 채널이든 똑같다는 것 — 채널 품질 차이는 '클릭→설치' 한 단계에서 전부 결정됩니다. '클릭 수'만 보면 좋아 보이는 착시(CTR 함정)입니다.",
        "채널은 최종 CPA가 아니라 '클릭→설치' 전환율 하나로 평가하세요. 네이버는 이 단계가 약하니 키워드·랜딩 최적화로 설치 전환을 올리거나 예산을 줄이세요."),
    4: ("금융사들이 추석·연말 같은 시즌에 일제히 광고를 늘립니다. 경매식 광고라 경쟁이 붙으면 노출 단가(CPM)가 뛰고, 그게 그대로 1인당 비용(CPA) 상승으로 이어집니다. 우리 전환율(CTR)이 나빠진 게 아니라 '광고 자릿값'이 비싸진 것입니다.",
        "시즌 CPM 상승은 불가피 → 시즌엔 효율 방어(입찰 상한·핵심 타겟 집중), 비수기(1·7월의 낮은 CPM)에 물량을 미리 확보하세요."),
    5: ("노출→클릭(CTR)은 불특정 다수가 대상이라 성격이 다릅니다. 정작 중요한 건 '클릭한 관심 고객'이 그 다음 어디서 빠지냐인데, 단골(반복사용)이 자동이체로 넘어가는 단계(21.9%)가 가장 약합니다.",
        "획득(CTR)과 전환(클릭 이후)을 분리해서 보고, 클릭 이후 최대 이탈인 '자동이체' 단계에 넛지(혜택·UX)를 집중하세요."),
    6: ("75개 캠페인 중 가장 효율적인 것과 비효율적인 것의 1인당 비용 차이가 약 7배에 달합니다.",
        "하위 캠페인 예산을 끄고 상위 캠페인에 몰아주는 것만으로 성과가 크게 개선됩니다."),
    7: ("하루에 돈을 많이 쓴 날일수록 1명당 비용이 비싸집니다(상관 0.87). 쓸수록 효율이 떨어지는 '포화' 현상.",
        "무작정 증액보다, 효율이 꺾이기 시작하는 일일 예산 구간을 찾아 운영하세요(시뮬레이터 탭 참고)."),
    8: ("같은 첫거래 1명을 만드는 데 영상 소재가 가장 싸고(2,858원), 키워드 소재가 가장 비쌉니다(9,833원). 이 우위는 모든 채널에서 동일합니다.",
        "영상·이미지 소재 비중을 늘리고, 비싼 키워드 소재는 효율을 재점검하세요."),
    9: ("리타겟(이미 우리를 아는 사람 재공략)은 클릭·가입까지는 더 잘 데려옵니다. 하지만 일단 가입한 뒤의 행동(첫거래·반복)은 두 그룹이 똑같습니다.",
        "리타겟은 '획득' 효율화 수단으로 쓰되, 충성도 개선까지 기대하진 마세요."),
    10: ("가입 후 자동이체·추천 비율은 어느 채널·소재·타겟으로 데려왔든 똑같습니다(편차 0). 충성도는 '어떻게 데려왔나'로는 살 수 없습니다. 단, '왜 왔나(의도)'는 다릅니다(→ ②).",
         "획득 채널·소재로 충성도를 기대하지 말고, ②처럼 '의도가 강한 고객'을 겨냥하고 충성도는 제품 경험으로 풀어야 합니다."),
}
FIND = {n: (cat, txt) for n, cat, txt in FINDINGS}


def render_insights(A):
    def insight(n):
        cat, txt = FIND[n]
        st.markdown(f"#### {CIRCLE[n]} {cat}")
        st.success(f"**발견된 인사이트** &nbsp; {txt}")
        easy, action = EXPLAIN[n]
        st.markdown(f"📖 **쉽게 말하면** &nbsp; {easy}")
        st.markdown(f"✅ **액션** &nbsp; {action}")

    st.info("이 탭은 **전체 데이터(필터 무관)** 기준의 스토리텔링입니다.")
    st.markdown("### 📋 발견된 인사이트 10선")
    def md_b(t):  # 마크다운 **볼드** → HTML <b>
        return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    rows_html = "".join(f"<tr><td class='cat'>{CIRCLE[n]}&nbsp;{cat}</td>"
                        f"<td class='ins'>{md_b(txt)}</td></tr>" for n, cat, txt in FINDINGS)
    st.markdown("<table class='ins-table'><thead><tr><th>카테고리</th><th>발견된 인사이트</th>"
                f"</tr></thead><tbody>{rows_html}</tbody></table>", unsafe_allow_html=True)
    st.divider()

    # ① 채널 효율
    insight(1)
    g = agg(A, "channel").reindex(CH_ORDER).reset_index()
    fig = px.bar(g, x="channel", y="CPA_첫거래", color="channel", color_discrete_map=PALETTE,
                 text=g["CPA_첫거래"].map(lambda v: f"{v:,.0f}원"))
    fig.update_traces(textposition="outside")
    fig.update_layout(showlegend=False, yaxis_title="첫거래 CPA(원)", xaxis_title="")
    st.plotly_chart(style_fig(fig, 360), width="stretch")
    st.caption("첫거래 1명당 비용이 구글 2,281원 vs 네이버 8,330원 — 3.7배 격차.")
    st.divider()

    # ② 의도(목표)가 고객 품질 결정  [구 ⑤+⑫ 병합]
    insight(2)
    cobj = st.columns(2)
    with cobj[0]:
        st.markdown("**즉시 전환** — 목표=계좌개설이면 계좌전환 99%")
        go_ = agg(A, "campaign_objective")
        go_["회원가입율"] = go_["회원가입"] / go_["광고클릭"] * 100
        go_["계좌개설율"] = go_["계좌개설"] / go_["광고클릭"] * 100
        go_["계좌/가입"] = go_["계좌개설"] / go_["회원가입"] * 100
        mdf = go_.reset_index().melt(id_vars="campaign_objective",
                                     value_vars=["회원가입율", "계좌개설율", "계좌/가입"],
                                     var_name="지표", value_name="값")
        fig = px.bar(mdf, x="지표", y="값", color="campaign_objective", barmode="group",
                     text=mdf["값"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"계좌개설": GOOD, "회원가입": WARN},
                     labels={"campaign_objective": "목표"})
        fig.update_traces(textposition="outside")
        fig.update_layout(yaxis_title="(%)", xaxis_title="", legend=dict(orientation="h", y=1.18))
        st.plotly_chart(style_fig(fig, 340), width="stretch")
    with cobj[1]:
        st.markdown("**장기 리텐션** — 계좌개설 목표 유저가 1.5배")
        go_r = agg(A, "campaign_objective")
        go_r["추천율"] = go_r["추천완료"] / go_r["반복사용"] * 100
        rr = go_r.reset_index().melt(id_vars="campaign_objective",
                                     value_vars=["첫거래→반복", "자동이체율", "추천율"],
                                     var_name="지표", value_name="값")
        rr["지표"] = rr["지표"].replace({"첫거래→반복": "반복", "자동이체율": "자동이체", "추천율": "추천"})
        fig = px.bar(rr, x="지표", y="값", color="campaign_objective", barmode="group",
                     text=rr["값"].map(lambda v: f"{v:.0f}%"),
                     color_discrete_map={"계좌개설": GOOD, "회원가입": WARN}, labels={"campaign_objective": "목표"})
        fig.update_traces(textposition="outside")
        fig.update_layout(yaxis_title="유지율(%)", xaxis_title="", legend=dict(orientation="h", y=1.18))
        st.plotly_chart(style_fig(fig, 340), width="stretch")
    st.caption("계좌개설 목표(초록)는 즉시 전환(99%)도, 장기 리텐션(반복·자동이체·추천 1.5배)도 모두 우월 = '양질 고객'.")
    st.divider()

    # ③ 채널 클릭 품질(설치)  [구 ③+⑪ 병합]
    insight(3)
    cq = st.columns(2)
    with cq[0]:
        st.markdown("**CTR 함정** — 클릭 많아도 전환 안 됨")
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(x=g["channel"], y=g["CTR"], name="CTR(%)", marker_color=ACCENT_SOFT,
                             text=g["CTR"].map(lambda v: f"{v:.1f}%"), textposition="outside"),
                      secondary_y=False)
        fig.add_trace(go.Scatter(x=g["channel"], y=g["클릭→가입"], name="클릭→가입(%)",
                                 mode="lines+markers+text", text=g["클릭→가입"].map(lambda v: f"{v:.0f}%"),
                                 textposition="top center", line=dict(color=BAD, width=3)),
                      secondary_y=True)
        fig.update_yaxes(title_text="CTR(%)", secondary_y=False)
        fig.update_yaxes(title_text="클릭→가입(%)", secondary_y=True)
        fig.update_layout(legend=dict(orientation="h", y=1.18))
        st.plotly_chart(style_fig(fig, 340), width="stretch")
    with cq[1]:
        st.markdown("**격차는 '클릭→설치' 한 곳뿐** — 이후 동일")
        pairs = [("광고클릭", "앱설치"), ("앱설치", "앱실행"), ("앱실행", "회원가입"),
                 ("회원가입", "계좌개설"), ("계좌개설", "첫거래"), ("첫거래", "반복사용")]
        gc = A.groupby("channel")[METRICS].sum()
        rows = [{"channel": ch_, "단계": f"{a}→{b}", "전환율": gc.loc[ch_, b] / gc.loc[ch_, a] * 100}
                for ch_ in CH_ORDER for a, b in pairs]
        sdf = pd.DataFrame(rows)
        sdf["단계"] = pd.Categorical(sdf["단계"], [f"{a}→{b}" for a, b in pairs], ordered=True)
        fig = px.line(sdf.sort_values("단계"), x="단계", y="전환율", color="channel", markers=True,
                      color_discrete_map=PALETTE)
        fig.update_layout(yaxis_title="단계 전환율(%)", xaxis_title="", xaxis_tickangle=-25,
                          legend=dict(orientation="h", y=1.18))
        st.plotly_chart(style_fig(fig, 340), width="stretch")
    st.caption("네이버는 CTR(막대)은 최고지만 클릭→가입(선)은 최저 → 그 원인이 첫 단계(클릭→설치)에서만 선이 벌어지고 "
               "이후 3채널이 완전히 겹치는 데서 드러난다.")
    st.divider()

    # ④ 시즌 경쟁(CPM)
    insight(4)
    m = A.groupby("month")[METRICS].sum()
    m["CPM"] = m["광고비"] / m["광고노출"] * 1000
    m["CTR"] = m["광고클릭"] / m["광고노출"] * 100
    m["CPA"] = m["광고비"] / m["첫거래"]
    idx = pd.DataFrame({"월": m.index})
    for col, lab in [("광고비", "광고비"), ("CPM", "CPM"), ("CPA", "첫거래 CPA"), ("CTR", "CTR")]:
        idx[lab] = (m[col] / m[col].mean() * 100).values
    mi = idx.melt(id_vars="월", var_name="지표", value_name="지수")
    fig = px.line(mi, x="월", y="지수", color="지표", markers=True,
                  color_discrete_map={"광고비": ACCENT_SOFT, "CPM": ACCENT_BAR,
                                      "첫거래 CPA": BAD, "CTR": GOOD})
    fig.add_hline(y=100, line_dash="dot", line_color=NEUTRAL)
    for mm in [3, 9, 12]:
        fig.add_vrect(x0=mm - 0.4, x1=mm + 0.4, fillcolor=WARN, opacity=0.08, line_width=0)
    fig.update_xaxes(dtick=1, title_text="월")
    fig.update_layout(yaxis_title="연평균=100 지수")
    st.plotly_chart(style_fig(fig, 400), width="stretch")
    st.caption("광고비·CPM·CPA는 3·9·12월(노란 띠)에 함께 치솟지만 **CTR(초록)은 100에서 거의 평탄** "
               "= 시즌 CPA 상승의 원인은 전환이 아니라 경쟁(CPM)임을 보여준다.")
    st.divider()

    # ⑤ 퍼널 병목
    insight(5)
    s = A[FUNNEL].sum()
    conv = [s[FUNNEL[i]] / s[FUNNEL[i-1]] * 100 for i in range(1, len(FUNNEL))]
    step = [f"{FUNNEL[i-1]}→{FUNNEL[i]}" for i in range(1, len(FUNNEL))]
    stage = ["획득(CTR)"] + ["클릭 이후 전환"] * (len(step) - 1)
    cdf = pd.DataFrame({"단계": step, "전환율": conv, "구분": stage})
    fig = px.bar(cdf, x="단계", y="전환율", text=cdf["전환율"].map(lambda v: f"{v:.1f}%"),
                 color="구분", color_discrete_map={"획득(CTR)": NEUTRAL, "클릭 이후 전환": ACCENT_BAR})
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis_title="단계 전환율(%)", xaxis_title="", xaxis_tickangle=-30,
                      legend=dict(orientation="h", y=1.12))
    st.plotly_chart(style_fig(fig, 360), width="stretch")
    st.caption("회색=획득(노출→클릭, 불특정 다수) · 보라=클릭 이후 전환. 클릭 이후 중 반복→자동이체가 최저.")
    st.divider()

    # ⑥ 캠페인 편차
    insight(6)
    c = agg(A, "campaign_id").reset_index().sort_values("CPA_첫거래")
    topbot = pd.concat([c.head(8), c.tail(8)])
    topbot["구분"] = ["최고효율 TOP8"] * 8 + ["최저효율 BOTTOM8"] * 8
    fig = px.bar(topbot, x="CPA_첫거래", y="campaign_id", orientation="h", color="구분",
                 color_discrete_map={"최고효율 TOP8": GOOD, "최저효율 BOTTOM8": BAD},
                 labels={"campaign_id": "", "CPA_첫거래": "첫거래 CPA(원)"})
    fig.update_layout(yaxis={"categoryorder": "total descending"})
    st.plotly_chart(style_fig(fig, 460), width="stretch")
    st.caption("최고 1,745원 vs 최저 12,074원 = 6.9배. 하위 캠페인 예산을 상위로 옮기는 것이 즉효.")
    st.divider()

    # ⑦ 예산 한계효율
    insight(7)
    day = A.groupby("date")[METRICS].sum()
    day["CPA"] = day["광고비"] / day["첫거래"]
    corr = day["광고비"].corr(day["CPA"])
    xx, yy = day["광고비"].values, day["CPA"].values
    slope, intercept = np.polyfit(xx, yy, 1)
    xl = np.array([xx.min(), xx.max()])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xx, y=yy, mode="markers", name="일별",
                             marker=dict(color=ACCENT, opacity=0.5)))
    fig.add_trace(go.Scatter(x=xl, y=slope * xl + intercept, mode="lines", name="추세선",
                             line=dict(color=BAD, width=3)))
    fig.update_layout(title=f"상관계수 r = {corr:.2f}", xaxis_title="일 광고비(원)",
                      yaxis_title="일 첫거래 CPA(원)")
    st.plotly_chart(style_fig(fig, 380), width="stretch")
    st.caption("우상향 = 많이 쓴 날일수록 1명당 비용↑(포화). 시뮬레이터 탭에서 최적 지출을 탐색.")
    st.divider()

    # ⑧ 소재 포맷
    insight(8)
    g6 = agg(A, "creative_format").reset_index().sort_values("CPA_첫거래")
    fig = px.bar(g6, x="creative_format", y="CPA_첫거래", color="CTR",
                 text=g6["CPA_첫거래"].map(lambda v: f"{v:,.0f}원"),
                 color_continuous_scale=SEQ_SCALE, labels={"creative_format": "소재"})
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis_title="첫거래 CPA(원)", xaxis_title="", coloraxis_colorbar_title="CTR%")
    st.plotly_chart(style_fig(fig, 360), width="stretch")
    st.caption("색=CTR. 키워드 소재는 CTR이 높아도 첫거래 CPA가 2–3배 비싸다.")
    st.divider()

    # ⑨ 리타겟팅
    insight(9)
    g2 = agg(A, "ad_group")
    rows = {"클릭→가입": g2["클릭→가입"], "가입→첫거래": g2["가입→첫거래"], "첫거래→반복": g2["첫거래→반복"]}
    rdf = pd.DataFrame(rows).T.reset_index().melt(id_vars="index", var_name="타겟팅", value_name="전환율")
    rdf.columns = ["단계", "타겟팅", "전환율"]
    fig = px.bar(rdf, x="단계", y="전환율", color="타겟팅", barmode="group",
                 text=rdf["전환율"].map(lambda v: f"{v:.1f}%"),
                 color_discrete_map={"리타겟": ACCENT, "논타겟": NEUTRAL})
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis_title="전환율(%)", xaxis_title="")
    st.plotly_chart(style_fig(fig, 360), width="stretch")
    st.caption("클릭→가입만 리타겟 우위, 하단 두 단계는 격차 사라짐 = 가입 후 행동은 타겟팅과 무관.")
    st.divider()

    # ⑩ 리텐션은 획득과 무관
    insight(10)
    g10 = agg(A, "channel")
    g10["추천율"] = g10["추천완료"] / g10["반복사용"] * 100
    ldf = g10.reset_index().melt(id_vars="channel", value_vars=["자동이체율", "추천율"],
                                 var_name="지표", value_name="비율")
    fig = px.bar(ldf, x="지표", y="비율", color="channel", barmode="group",
                 color_discrete_map=PALETTE, text=ldf["비율"].map(lambda v: f"{v:.1f}%"))
    fig.update_traces(textposition="outside")
    fig.update_layout(yaxis_title="반복사용자 대비 비율(%)", xaxis_title="")
    st.plotly_chart(style_fig(fig, 360), width="stretch")
    st.caption("세 채널 막대 높이가 거의 동일 = 충성도는 채널·소재로 사지 못한다(단, '의도'는 다름 → ②).")
    st.divider()

    st.markdown("### 🎯 종합 제언")
    st.markdown(
        "- **예산 재배분(①):** 네이버 검색 비중↓ → 구글·리타겟·영상으로 이동 (최적 조합 CPA 2,052원)\n"
        "- **'의도'가 강한 고객 겨냥(②):** 계좌개설 목표는 즉시 전환(99%)도, 장기 리텐션(1.5배)도 우월한 '양질 고객'\n"
        "- **'설치 전환'에 집중(③):** 채널 격차는 클릭→설치 한 단계뿐 → 이 지표만 관리하면 채널 최적화 끝\n"
        "- **시즌 효율 방어(④):** 성수기 CPA 상승은 경쟁(CPM) 탓 → 입찰 상한·핵심 타겟 집중, 비수기 물량 확보\n"
        "- **역할 분리(⑩):** 충성도는 획득 채널·소재로는 못 삼 → 의도 타겟팅(마케팅) + 제품 경험(제품팀)"
    )


# ──────────────────────────────────────────────────────────────────────────
# 탭 렌더링
# ──────────────────────────────────────────────────────────────────────────
def guarded(fn, d):
    if d.empty:
        st.warning("선택된 데이터가 없습니다. 필터를 조정하세요.")
    else:
        fn(d)


with tabs[0]:
    render_insights(df)
with tabs[1]:
    guarded(render_overview, fdf)
with tabs[2]:
    guarded(render_funnel, fdf)
with tabs[3]:
    guarded(render_segments, fdf)
with tabs[4]:
    guarded(render_season, fdf)
with tabs[5]:
    guarded(render_simulator, fdf)

st.caption("Made with Streamlit · Plotly | 핀테크 마케팅 데이터 시각화 기말 프로젝트")
