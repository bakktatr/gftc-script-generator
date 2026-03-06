"""네이버 블로그 게시글 수집기"""
from __future__ import annotations

import json
import os
import re
import time
from typing import Optional

import requests
from bs4 import BeautifulSoup


def get_blog_post_list(blog_id: str, page_size: int = 30, max_pages: int = 50, progress_callback=None) -> list[dict]:
    """네이버 블로그의 게시글 목록을 수집합니다.

    Args:
        blog_id: 네이버 블로그 ID
        page_size: 페이지당 게시글 수
        max_pages: 최대 페이지 수
        progress_callback: 진행률 콜백 함수

    Returns:
        게시글 정보 리스트
    """
    posts = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    for page in range(1, max_pages + 1):
        url = f"https://blog.naver.com/PostTitleListAsync.naver?blogId={blog_id}&viewdate=&currentPage={page}&categoryNo=0&parentCategoryNo=0&countPerPage={page_size}"

        try:
            resp = requests.get(url, headers=headers, timeout=10)
            resp.raise_for_status()

            # 네이버 API는 비표준 JSON(잘못된 이스케이프)을 반환할 수 있음
            raw_text = resp.text
            fixed_text = re.sub(r'(?<!\\)\\(?!["\\/bfnrtu])', r'\\\\', raw_text)
            data = json.loads(fixed_text)

            post_list = data.get("postList", [])
            if not post_list:
                break

            for post in post_list:
                from urllib.parse import unquote
                title = unquote(post.get("title", "")).replace("+", " ")
                posts.append({
                    "log_no": post.get("logNo", ""),
                    "title": title,
                    "date": post.get("addDate", ""),
                    "category": unquote(post.get("categoryName", "")).replace("+", " "),
                    "url": f"https://blog.naver.com/{blog_id}/{post.get('logNo', '')}",
                })

            if progress_callback:
                progress_callback(page, max_pages, f"페이지 {page} 수집 완료 ({len(posts)}개 게시글)")

            # 더 이상 게시글이 없으면 중단
            if len(post_list) < page_size:
                break

            time.sleep(0.3)

        except Exception as e:
            if progress_callback:
                progress_callback(page, max_pages, f"페이지 {page} 수집 실패: {str(e)}")
            break

    return posts


def get_blog_post_content(blog_id: str, log_no: str) -> Optional[str]:
    """개별 블로그 게시글의 본문을 수집합니다.

    Args:
        blog_id: 네이버 블로그 ID
        log_no: 게시글 번호

    Returns:
        본문 텍스트 (실패 시 None)
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    # 네이버 블로그 모바일 뷰는 본문을 더 쉽게 추출 가능
    url = f"https://m.blog.naver.com/{blog_id}/{log_no}"

    try:
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        # 본문 영역 찾기
        content_area = (
            soup.find("div", class_="se-main-container")
            or soup.find("div", id="postViewArea")
            or soup.find("div", class_="post_ct")
            or soup.find("div", class_="se_component_wrap")
        )

        if content_area:
            # HTML 태그 제거하고 텍스트만 추출
            text = content_area.get_text(separator="\n", strip=True)
            # 연속 줄바꿈 정리
            text = re.sub(r"\n{3,}", "\n\n", text)
            return text.strip()

        return None

    except Exception:
        return None


def collect_blog_data(
    blog_id: str,
    save_dir: str,
    max_posts: Optional[int] = None,
    progress_callback=None,
) -> dict:
    """블로그 게시글을 수집하여 저장합니다.

    Args:
        blog_id: 네이버 블로그 ID
        save_dir: 데이터 저장 디렉토리
        max_posts: 최대 수집 게시글 수 (None이면 전체)
        progress_callback: 진행률 콜백 함수

    Returns:
        수집 결과 요약 딕셔너리
    """
    os.makedirs(save_dir, exist_ok=True)

    # 1. 게시글 목록 수집
    if progress_callback:
        progress_callback(0, 1, "게시글 목록을 수집하고 있습니다...")

    posts = get_blog_post_list(blog_id, progress_callback=progress_callback)

    if max_posts:
        posts = posts[:max_posts]

    # 2. 각 게시글 본문 수집
    total = len(posts)
    success_count = 0
    fail_count = 0

    for i, post in enumerate(posts):
        if progress_callback:
            progress_callback(i + 1, total, f"[본문 수집] {post['title'][:30]}...")

        content = get_blog_post_content(blog_id, post["log_no"])
        if content:
            post["content"] = content
            success_count += 1
        else:
            post["content"] = ""
            fail_count += 1

        time.sleep(0.3)

    # 저장
    posts_path = os.path.join(save_dir, "posts.json")
    with open(posts_path, "w", encoding="utf-8") as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)

    result = {
        "total_posts": total,
        "content_collected": success_count,
        "content_failed": fail_count,
    }

    summary_path = os.path.join(save_dir, "collection_summary.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return result


def load_blog_posts(save_dir: str) -> list[dict]:
    """저장된 블로그 게시글을 불러옵니다."""
    posts_path = os.path.join(save_dir, "posts.json")
    if not os.path.exists(posts_path):
        return []
    with open(posts_path, "r", encoding="utf-8") as f:
        return json.load(f)
