"""GFTC Script Generator 설정"""
import os
from dotenv import load_dotenv

# .env 파일을 config.py와 같은 디렉토리에서 찾도록 명시적 경로 지정
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(_BASE_DIR, ".env"), override=True)

# API 설정
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
OPUS_MODEL = "claude-opus-4-6"
SONNET_MODEL = "claude-sonnet-4-6"

# 채널 정보
CHANNELS = {
    "jueonkyu": {
        "name": "주언규",
        "channel_id": "UCo3Qy41yS1ATrHm_-iIe3Mw",
        "url": "https://youtube.com/channel/UCo3Qy41yS1ATrHm_-iIe3Mw",
    },
    "gftc": {
        "name": "글로벌트레이더협회",
        "channel_id": None,  # scrapetube에서 handle로 검색
        "handle": "gftc_official",
        "url": "https://youtube.com/@gftc_official",
    },
}

# 블로그 정보
BLOG_URL = "https://blog.naver.com/turtle5373"
BLOG_ID = "turtle5373"

# 상품 정보 (웹 UI에서 수정 가능)
PRODUCTS = {
    "lead_magnet": {
        "name": "무료 투자 교재",
        "landing_url": "https://link-sell.com/landing",
        "description": "투자 초보자를 위한 무료 교재 제공",
    },
    "seminar": {
        "name": "GFTC 세미나",
        "landing_url": "https://link-sell.com/landing-v2",
        "description": "글로벌트레이더협회 투자 세미나",
    },
}

# 데이터 경로
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
JUEONKYU_DIR = os.path.join(DATA_DIR, "jueonkyu")
GFTC_DIR = os.path.join(DATA_DIR, "gftc")
BLOG_DIR = os.path.join(DATA_DIR, "blog")
ANALYSIS_DIR = os.path.join(DATA_DIR, "analysis")
