"""주언규 스타일 분석 및 GFTC 도메인 지식 추출"""
from __future__ import annotations

import json
import os
from typing import Optional

import anthropic

from config import ANTHROPIC_API_KEY, OPUS_MODEL, ANALYSIS_DIR
from prompts.analysis_prompts import (
    JUEONKYU_STYLE_ANALYSIS_SYSTEM,
    JUEONKYU_STYLE_ANALYSIS_PROMPT,
    GFTC_KNOWLEDGE_ANALYSIS_SYSTEM,
    GFTC_KNOWLEDGE_ANALYSIS_PROMPT,
)


def _get_client():
    return anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


def _truncate_transcripts(transcripts: list[dict], max_chars: int = 150000) -> str:
    """자막 텍스트를 최대 길이에 맞게 축약합니다."""
    result = []
    current_chars = 0

    for t in transcripts:
        entry = f"\n### 영상 제목: {t['title']}\n{t['transcript']}\n"
        if current_chars + len(entry) > max_chars:
            remaining = max_chars - current_chars
            if remaining > 200:
                result.append(entry[:remaining] + "...(생략)")
            break
        result.append(entry)
        current_chars += len(entry)

    return "\n".join(result)


def analyze_jueonkyu_style(
    transcripts: list[dict],
    progress_callback=None,
) -> dict:
    """주언규 영상 자막을 분석하여 스타일 가이드를 생성합니다.

    Args:
        transcripts: [{"title": str, "transcript": str}, ...]
        progress_callback: 진행률 콜백

    Returns:
        스타일 분석 결과 딕셔너리
    """
    if progress_callback:
        progress_callback(0, 1, "주언규 스타일을 분석하고 있습니다... (수 분 소요)")

    client = _get_client()
    transcripts_text = _truncate_transcripts(transcripts)

    prompt = JUEONKYU_STYLE_ANALYSIS_PROMPT.format(transcripts=transcripts_text)

    response = client.messages.create(
        model=OPUS_MODEL,
        max_tokens=8000,
        system=JUEONKYU_STYLE_ANALYSIS_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )

    result_text = response.content[0].text

    # JSON 파싱 시도
    try:
        # JSON 블록 추출
        if "```json" in result_text:
            json_str = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            json_str = result_text.split("```")[1].split("```")[0].strip()
        else:
            json_str = result_text

        result = json.loads(json_str)
    except (json.JSONDecodeError, IndexError):
        # JSON 파싱 실패 시 텍스트 그대로 저장
        result = {"raw_analysis": result_text}

    # 저장
    os.makedirs(ANALYSIS_DIR, exist_ok=True)
    save_path = os.path.join(ANALYSIS_DIR, "jueonkyu_style.json")
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    if progress_callback:
        progress_callback(1, 1, "주언규 스타일 분석 완료!")

    return result


def analyze_gftc_knowledge(
    youtube_transcripts: list[dict],
    blog_posts: list[dict],
    progress_callback=None,
) -> dict:
    """GFTC 콘텐츠에서 도메인 지식을 추출합니다.

    Args:
        youtube_transcripts: [{"title": str, "transcript": str}, ...]
        blog_posts: [{"title": str, "content": str}, ...]
        progress_callback: 진행률 콜백

    Returns:
        도메인 지식 딕셔너리
    """
    if progress_callback:
        progress_callback(0, 1, "GFTC 도메인 지식을 추출하고 있습니다... (수 분 소요)")

    client = _get_client()

    yt_text = _truncate_transcripts(youtube_transcripts, max_chars=80000)

    blog_text_parts = []
    current = 0
    for post in blog_posts:
        if not post.get("content"):
            continue
        entry = f"\n### 블로그 제목: {post['title']}\n{post['content']}\n"
        if current + len(entry) > 80000:
            break
        blog_text_parts.append(entry)
        current += len(entry)
    blog_text = "\n".join(blog_text_parts)

    prompt = GFTC_KNOWLEDGE_ANALYSIS_PROMPT.format(
        youtube_transcripts=yt_text,
        blog_posts=blog_text,
    )

    response = client.messages.create(
        model=OPUS_MODEL,
        max_tokens=8000,
        system=GFTC_KNOWLEDGE_ANALYSIS_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )

    result_text = response.content[0].text

    try:
        if "```json" in result_text:
            json_str = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            json_str = result_text.split("```")[1].split("```")[0].strip()
        else:
            json_str = result_text
        result = json.loads(json_str)
    except (json.JSONDecodeError, IndexError):
        result = {"raw_analysis": result_text}

    os.makedirs(ANALYSIS_DIR, exist_ok=True)
    save_path = os.path.join(ANALYSIS_DIR, "gftc_knowledge.json")
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    if progress_callback:
        progress_callback(1, 1, "GFTC 도메인 지식 추출 완료!")

    return result


def load_jueonkyu_style() -> Optional[dict]:
    """저장된 주언규 스타일 분석 결과를 불러옵니다."""
    path = os.path.join(ANALYSIS_DIR, "jueonkyu_style.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_gftc_knowledge() -> Optional[dict]:
    """저장된 GFTC 도메인 지식을 불러옵니다."""
    path = os.path.join(ANALYSIS_DIR, "gftc_knowledge.json")
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
