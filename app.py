"""GFTC 영상 대본 생성기"""
import json
import os

import streamlit as st

from config import GFTC_DIR, PRODUCTS
from collectors.youtube_collector import load_videos
from analyzers.style_analyzer import load_jueonkyu_style, load_gftc_knowledge
from generators.topic_generator import suggest_topics
from generators.script_generator import generate_script

st.set_page_config(page_title="GFTC 대본 생성기", page_icon="🎬", layout="wide")

# === 차설식 스타일 CSS ===
st.markdown("""
<style>
/* ===== GmarketSans 폰트 ===== */
@font-face {
    font-family: 'GmarketSans';
    src: url('https://fastly.jsdelivr.net/gh/projectnoonnu/noonfonts_2001@1.1/GmarketSansMedium.woff') format('woff');
    font-weight: 400;
    font-style: normal;
}
@font-face {
    font-family: 'GmarketSans';
    src: url('https://fastly.jsdelivr.net/gh/projectnoonnu/noonfonts_2001@1.1/GmarketSansBold.woff') format('woff');
    font-weight: 700;
    font-style: normal;
}
@font-face {
    font-family: 'GmarketSans';
    src: url('https://fastly.jsdelivr.net/gh/projectnoonnu/noonfonts_2001@1.1/GmarketSansLight.woff') format('woff');
    font-weight: 300;
    font-style: normal;
}

.stApp, .stApp * {
    font-family: 'GmarketSans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    font-weight: 400 !important;
}

/* ===== 볼드 완전 제거 ===== */
.stApp strong, .stApp b,
.stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp p, .stApp span, .stApp label, .stApp div {
    font-weight: 400 !important;
}

/* ===== 타이틀 ===== */
.stApp h1 {
    color: #f0f0f0;
    letter-spacing: -0.5px;
}

/* ===== 서브헤더 ===== */
.stApp h2, .stApp h3 {
    color: #f0f0f0;
}

/* ===== Divider ===== */
.stApp hr {
    border: none;
    height: 1px;
    background: #2e2e2e;
    margin: 2rem 0;
}

/* ===== 레이아웃 ===== */
.stApp .block-container {
    padding-top: 3rem;
    max-width: 720px;
}

[data-testid="stTextArea"],
[data-testid="stRadio"] {
    margin-bottom: 1rem;
}

.stButton {
    margin-top: 0.5rem;
    margin-bottom: 1rem;
}

.stDownloadButton {
    margin-top: 0.5rem;
}

/* ===== 카드: Expander ===== */
[data-testid="stExpander"] {
    background: #1e1e1e;
    border: 1px solid #2e2e2e;
    border-radius: 12px;
    padding: 4px;
    margin-bottom: 12px;
    transition: border-color 0.2s;
}

[data-testid="stExpander"]:hover {
    border-color: rgba(34, 197, 94, 0.3);
}

/* ===== TextArea ===== */
[data-testid="stTextArea"] {
    background: #1e1e1e;
    border: 1px solid #2e2e2e;
    border-radius: 12px;
    padding: 12px 16px;
    transition: border-color 0.2s;
}

[data-testid="stTextArea"]:hover {
    border-color: rgba(34, 197, 94, 0.3);
}

[data-testid="stTextArea"] textarea {
    background: transparent !important;
    border: none !important;
    color: #e4e4e4 !important;
    box-shadow: none !important;
    font-family: 'GmarketSans', sans-serif !important;
}

[data-testid="stTextArea"] textarea:focus {
    border: none !important;
    box-shadow: none !important;
}

/* ===== TextInput ===== */
[data-testid="stTextInput"] input {
    background: #161616 !important;
    border: 1px solid #2e2e2e !important;
    border-radius: 8px !important;
    color: #e4e4e4 !important;
    transition: border-color 0.2s, box-shadow 0.2s;
}

[data-testid="stTextInput"] input:focus {
    border-color: #22c55e !important;
    box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.25) !important;
}

/* ===== Primary 버튼 ===== */
.stButton > button[kind="primary"],
button[data-testid="stBaseButton-primary"] {
    background: #22c55e !important;
    color: #121212 !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 400 !important;
    padding: 0.6rem 1.5rem !important;
    transition: all 0.2s !important;
    text-shadow: none !important;
}

button[data-testid="stBaseButton-primary"]:hover {
    background: #34d66b !important;
    box-shadow: 0 4px 20px rgba(34, 197, 94, 0.25) !important;
}

/* ===== Secondary 버튼 ===== */
.stButton > button[kind="secondary"],
button[data-testid="stBaseButton-secondary"],
.stDownloadButton > button {
    background: transparent !important;
    border: 1px solid #2e2e2e !important;
    border-radius: 8px !important;
    color: #888888 !important;
    transition: all 0.2s !important;
}

.stDownloadButton > button:hover,
button[data-testid="stBaseButton-secondary"]:hover {
    color: #e4e4e4 !important;
    border-color: #888888 !important;
}

/* ===== Radio 버튼 ===== */
[data-testid="stRadio"] {
    background: #1e1e1e;
    border: 1px solid #2e2e2e;
    border-radius: 12px;
    padding: 12px 16px;
    transition: border-color 0.2s;
}

[data-testid="stRadio"]:hover {
    border-color: rgba(34, 197, 94, 0.3);
}

/* ===== Alert 박스 ===== */
[data-testid="stAlert"] {
    background: #1e1e1e !important;
    border-radius: 8px !important;
    border-left: 3px solid #22c55e !important;
}

/* ===== Spinner ===== */
.stSpinner > div {
    border-top-color: #22c55e !important;
}

/* ===== 스크롤바 ===== */
::-webkit-scrollbar {
    width: 6px;
}
::-webkit-scrollbar-track {
    background: #121212;
}
::-webkit-scrollbar-thumb {
    background: #2e2e2e;
    border-radius: 3px;
}
::-webkit-scrollbar-thumb:hover {
    background: #444;
}

/* ===== 사이드바 숨기기 ===== */
[data-testid="stSidebar"] {
    display: none;
}

/* ===== 링크 ===== */
.stApp a {
    color: #22c55e !important;
    transition: color 0.2s;
}
.stApp a:hover {
    color: #34d66b !important;
}

/* ===== 헤더 ===== */
header[data-testid="stHeader"] {
    background: rgba(18, 18, 18, 0.9);
    backdrop-filter: blur(10px);
}

/* ===== File change / Deploy 숨기기 ===== */
[data-testid="stStatusWidget"] {
    display: none !important;
}
[data-testid="stMainMenu"],
.stDeployButton,
#MainMenu {
    display: none !important;
}
</style>
""", unsafe_allow_html=True)

st.title("GFTC 대본 생성기")

st.markdown("<br>", unsafe_allow_html=True)

# === 사전 조건 확인 (조용히) ===
jueonkyu_style = load_jueonkyu_style()
gftc_knowledge = load_gftc_knowledge()

if not jueonkyu_style or not gftc_knowledge:
    st.error("⚠️ 스타일 분석 데이터가 없습니다. 관리자에게 문의하세요.")
    st.stop()

# === Step 1: 주제 추천 ===
st.markdown('<p style="font-size:1.3rem; font-weight:400; color:#e0e0e0; margin-top:2rem; margin-bottom:1rem;"><span style="color:#22c55e; margin-right:8px;">01</span> 유형 & 퍼널 설정</p>', unsafe_allow_html=True)

content_type_filter = st.radio(
    "콘텐츠 유형",
    ["전체 (풀링 + 키)", "풀링 콘텐츠 (유입용)", "키 콘텐츠 (수익화)"],
    horizontal=True,
)

cta_selection = st.radio(
    "CTA 선택",
    ["무료 기초이론 PDF", "오프라인 세미나"],
    horizontal=True,
)

# 선택된 CTA에 따라 상품 정보 필터링
if cta_selection == "무료 기초이론 PDF":
    selected_products = {
        "lead_magnet": {
            "name": "무료 기초이론 PDF",
            "landing_url": "https://link-sell.com/landing",
            "description": "투자 초보자를 위한 무료 기초이론 PDF 제공",
        }
    }
else:
    selected_products = {
        "seminar": {
            "name": "GFTC 오프라인 세미나",
            "landing_url": "https://link-sell.com/landing-v2",
            "description": "글로벌트레이더협회 오프라인 투자 세미나",
        }
    }

user_input = st.text_area(
    "추가 요청사항 (선택)",
    placeholder="예: 최근 비트코인 반감기 관련 주제, 해외선물 초보자 대상, 직장인 투자 관련 등",
    height=240,
)

# 기존 영상 제목 로드
existing_videos = load_videos(GFTC_DIR)
existing_titles = [v["title"] for v in existing_videos]

if st.button("주제 3개 추천받기", type="primary", key="suggest"):
    with st.spinner("주제를 추천하고 있습니다... (1~2분 소요)"):
        topics = suggest_topics(
            gftc_knowledge=gftc_knowledge,
            existing_titles=existing_titles,
            user_input=user_input,
            products_info=selected_products,
        )

    st.session_state["topics"] = topics

# 주제 표시
if "topics" in st.session_state:
    topics = st.session_state["topics"]

    # 에러 체크
    if topics and "raw_response" in topics[0]:
        st.markdown(topics[0]["raw_response"])
    else:
        st.divider()
        st.markdown('<p style="font-size:1.3rem; font-weight:400; color:#e0e0e0; margin-top:2rem; margin-bottom:1rem;"><span style="color:#22c55e; margin-right:8px;">02</span> 주제 선택</p>', unsafe_allow_html=True)

        for i, topic in enumerate(topics):
            content_type = topic.get("content_type", "풀링")
            badge = "🟢 풀링" if content_type == "풀링" else "🔴 키"

            with st.expander(
                f"주제 {i+1} [{badge}] {topic.get('title_ideas', [''])[0]}",
                expanded=True,
            ):
                # 제목 아이디어
                st.markdown("📌 제목 아이디어:")
                for title in topic.get("title_ideas", []):
                    st.markdown(f"- {title}")

                # 썸네일 컨셉
                st.markdown(f"🖼️ 썸네일 컨셉: {topic.get('thumbnail_concept', '')}")

                # 타겟 감정
                st.markdown(f"🎯 타겟 감정: {topic.get('target_emotion', '')}")

                # 방향 설명
                st.markdown(f"📝 방향: {topic.get('brief_description', '')}")

                # 퍼널 역할
                st.markdown(f"🔄 퍼널 역할: {topic.get('sales_funnel_role', '')}")

                # 선택 버튼
                if st.button(f"이 주제로 대본 생성", key=f"select_{i}"):
                    st.session_state["selected_topic"] = topic
                    st.session_state["selected_content_type"] = content_type
                    st.session_state["selected_cta_products"] = selected_products

# === Step 3: 대본 생성 ===
if "selected_topic" in st.session_state:
    st.divider()
    st.markdown('<p style="font-size:1.3rem; font-weight:400; color:#e0e0e0; margin-top:2rem; margin-bottom:1rem;"><span style="color:#22c55e; margin-right:8px;">03</span> 대본 생성</p>', unsafe_allow_html=True)

    topic = st.session_state["selected_topic"]
    content_type = st.session_state.get("selected_content_type", "풀링")

    st.info(f"선택된 주제: {topic.get('title_ideas', [''])[0]} [{content_type}]")

    if st.button("대본 생성 시작", type="primary", key="generate"):
        with st.spinner("대본을 생성하고 있습니다... (2~4분 소요)"):
            # 저장된 CTA 상품 정보 사용
            cta_products = st.session_state.get("selected_cta_products", selected_products)
            script = generate_script(
                selected_topic=topic,
                jueonkyu_style=jueonkyu_style,
                gftc_knowledge=gftc_knowledge,
                content_type=content_type,
                products_info=cta_products,
            )

        st.session_state["generated_script"] = script

    # 생성된 대본 표시
    if "generated_script" in st.session_state:
        st.divider()
        st.markdown('<p style="font-size:1.3rem; font-weight:400; color:#e0e0e0; margin-top:2rem; margin-bottom:1rem;"><span style="color:#22c55e; margin-right:8px;">📄</span> 생성된 대본</p>', unsafe_allow_html=True)

        script = st.session_state["generated_script"]

        # 글자 수 체크
        script_len = len(script)
        if script_len < 2500:
            st.warning(f"⚠️ 대본이 너무 짧습니다 ({script_len}자). 3,200~4,000자가 권장됩니다. '대본 생성 시작'을 다시 눌러주세요.")
        else:
            st.success(f"✅ 대본 길이: {script_len}자")

        # 전체 대본 표시
        st.markdown(script)

        st.divider()

        # 다운로드 버튼
        col_dl1, col_dl2 = st.columns(2)
        with col_dl1:
            st.download_button(
                label="📥 대본 다운로드 (TXT)",
                data=script,
                file_name=f"gftc_script_{topic.get('title_ideas', ['script'])[0][:20]}.txt",
                mime="text/plain",
            )
        with col_dl2:
            st.download_button(
                label="📥 대본 다운로드 (MD)",
                data=script,
                file_name=f"gftc_script_{topic.get('title_ideas', ['script'])[0][:20]}.md",
                mime="text/markdown",
            )

        # 새 주제 / 새 대본
        if st.button("🔄 다른 주제로 새 대본 생성"):
            del st.session_state["selected_topic"]
            del st.session_state["generated_script"]
            if "selected_content_type" in st.session_state:
                del st.session_state["selected_content_type"]
            if "selected_cta_products" in st.session_state:
                del st.session_state["selected_cta_products"]
            st.rerun()
