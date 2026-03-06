"""YouTube 채널 영상 목록 및 자막 수집기"""
from __future__ import annotations

import json
import os
import time
import random
from typing import Optional

import requests
import scrapetube
from youtube_transcript_api import YouTubeTranscriptApi


# 쿠키 파일 경로 (Netscape/Mozilla 형식)
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COOKIES_PATH = os.path.join(_BASE_DIR, "cookies.txt")


def _create_api_client() -> YouTubeTranscriptApi:
    """쿠키가 있으면 쿠키 기반, 없으면 기본 클라이언트 생성."""
    if os.path.exists(COOKIES_PATH):
        # 쿠키 파일이 있으면 requests.Session에 쿠키 로드
        session = requests.Session()
        try:
            from http.cookiejar import MozillaCookieJar
            cj = MozillaCookieJar(COOKIES_PATH)
            cj.load(ignore_discard=True, ignore_expires=True)
            session.cookies = cj
            return YouTubeTranscriptApi(http_client=session)
        except Exception:
            pass
    return YouTubeTranscriptApi()


def get_channel_videos(channel_id: Optional[str] = None, channel_handle: Optional[str] = None, limit: Optional[int] = None) -> list[dict]:
    """채널의 모든 영상 목록을 수집합니다.

    Args:
        channel_id: YouTube 채널 ID (UCxxxx 형식)
        channel_handle: YouTube 채널 핸들 (@xxx 형식, @ 제외)
        limit: 수집할 최대 영상 수 (None이면 전체)

    Returns:
        영상 정보 딕셔너리 리스트
    """
    kwargs = {}
    if channel_id:
        kwargs["channel_id"] = channel_id
    elif channel_handle:
        kwargs["channel_url"] = f"https://youtube.com/@{channel_handle}"
    else:
        raise ValueError("channel_id 또는 channel_handle 중 하나를 제공해야 합니다.")

    if limit:
        kwargs["limit"] = limit

    videos = []
    for video in scrapetube.get_channel(**kwargs):
        video_id = video.get("videoId", "")
        title = video.get("title", {}).get("runs", [{}])[0].get("text", "")
        view_count_text = video.get("viewCountText", {}).get("simpleText", "0회")
        published_text = video.get("publishedTimeText", {}).get("simpleText", "")
        length_text = video.get("lengthText", {}).get("simpleText", "")

        videos.append({
            "video_id": video_id,
            "title": title,
            "view_count_text": view_count_text,
            "published_text": published_text,
            "length_text": length_text,
            "url": f"https://youtube.com/watch?v={video_id}",
        })

    return videos


def get_transcript(video_id: str, languages: list[str] = None, max_retries: int = 3) -> Optional[str]:
    """영상의 자막을 가져옵니다 (youtube-transcript-api v1.x).

    Args:
        video_id: YouTube 영상 ID
        languages: 우선 언어 목록 (기본: 한국어 > 영어)
        max_retries: 최대 재시도 횟수

    Returns:
        자막 텍스트 (없으면 None)
    """
    if languages is None:
        languages = ["ko", "en"]

    ytt_api = _create_api_client()

    for attempt in range(max_retries):
        try:
            transcript = ytt_api.fetch(video_id, languages=languages)
            text = " ".join(snippet.text for snippet in transcript)
            return text
        except Exception as e:
            error_name = type(e).__name__
            if "IpBlocked" in error_name or "RequestBlocked" in error_name:
                # IP 차단 시 대기 후 재시도
                wait_time = (attempt + 1) * 10 + random.uniform(1, 5)
                time.sleep(wait_time)
                continue
            elif "NoTranscript" in error_name or "TranscriptsDisabled" in error_name:
                # 자막이 없는 영상 - 재시도 불필요
                return None
            else:
                if attempt < max_retries - 1:
                    time.sleep(3)
                    continue
                return None
    return None


def collect_channel_data(
    channel_key: str,
    channel_id: Optional[str] = None,
    channel_handle: Optional[str] = None,
    save_dir: str = "",
    limit: Optional[int] = None,
    progress_callback=None,
) -> dict:
    """채널의 영상 목록과 자막을 수집하여 저장합니다.

    Args:
        channel_key: 채널 식별키 (jueonkyu, gftc 등)
        channel_id: YouTube 채널 ID
        channel_handle: YouTube 채널 핸들
        save_dir: 데이터 저장 디렉토리
        limit: 수집할 최대 영상 수
        progress_callback: 진행률 콜백 함수 (current, total, message)

    Returns:
        수집 결과 요약 딕셔너리
    """
    os.makedirs(save_dir, exist_ok=True)
    transcripts_dir = os.path.join(save_dir, "transcripts")
    os.makedirs(transcripts_dir, exist_ok=True)

    # 1. 영상 목록 수집
    if progress_callback:
        progress_callback(0, 1, "영상 목록을 수집하고 있습니다...")

    videos = get_channel_videos(
        channel_id=channel_id,
        channel_handle=channel_handle,
        limit=limit,
    )

    # 영상 목록 저장
    videos_path = os.path.join(save_dir, "videos.json")
    with open(videos_path, "w", encoding="utf-8") as f:
        json.dump(videos, f, ensure_ascii=False, indent=2)

    # 2. 자막 수집
    total = len(videos)
    success_count = 0
    fail_count = 0
    skipped_count = 0

    for i, video in enumerate(videos):
        video_id = video["video_id"]
        transcript_path = os.path.join(transcripts_dir, f"{video_id}.txt")

        # 이미 수집된 자막은 건너뛰기
        if os.path.exists(transcript_path):
            skipped_count += 1
            if progress_callback:
                progress_callback(i + 1, total, f"[건너뛰기] {video['title'][:30]}...")
            continue

        if progress_callback:
            progress_callback(i + 1, total, f"[자막 수집] {video['title'][:30]}...")

        transcript = get_transcript(video_id)
        if transcript:
            with open(transcript_path, "w", encoding="utf-8") as f:
                f.write(transcript)
            success_count += 1
        else:
            fail_count += 1

        # API 속도 제한 방지 (IP 차단 방지를 위해 2~4초 랜덤 딜레이)
        time.sleep(2 + random.uniform(0, 2))

    result = {
        "channel_key": channel_key,
        "total_videos": total,
        "transcripts_collected": success_count,
        "transcripts_failed": fail_count,
        "transcripts_skipped": skipped_count,
    }

    # 결과 요약 저장
    summary_path = os.path.join(save_dir, "collection_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


def load_videos(save_dir: str) -> list[dict]:
    """저장된 영상 목록을 불러옵니다."""
    videos_path = os.path.join(save_dir, "videos.json")
    if not os.path.exists(videos_path):
        return []
    with open(videos_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_transcript(save_dir: str, video_id: str) -> Optional[str]:
    """저장된 자막을 불러옵니다."""
    transcript_path = os.path.join(save_dir, "transcripts", f"{video_id}.txt")
    if not os.path.exists(transcript_path):
        return None
    with open(transcript_path, "r", encoding="utf-8") as f:
        return f.read()


def load_all_transcripts(save_dir: str) -> list[dict]:
    """모든 저장된 자막을 영상 정보와 함께 불러옵니다."""
    videos = load_videos(save_dir)
    results = []
    for video in videos:
        transcript = load_transcript(save_dir, video["video_id"])
        if transcript:
            results.append({
                "video_id": video["video_id"],
                "title": video["title"],
                "transcript": transcript,
            })
    return results
