"""주제 추천기 - API 또는 CLI 사용"""
from __future__ import annotations

import json
import os
import subprocess

from config import ANTHROPIC_API_KEY, OPUS_MODEL, PRODUCTS
from prompts.topic_prompts import TOPIC_SUGGESTION_SYSTEM, TOPIC_SUGGESTION_PROMPT


def _call_claude_cli(system: str, prompt: str, model: str = "opus") -> str:
    """Claude CLI를 통해 응답을 받습니다 (Claude Max 구독자용)."""
    try:
        env = os.environ.copy()
        env.pop("CLAUDECODE", None)  # 중첩 세션 제한 우회
        env.pop("ANTHROPIC_API_KEY", None)  # Max 구독 사용하도록 API 키 제거

        result = subprocess.run(
            [
                "claude", "-p",
                "--model", f"claude-{model}-4-6",
                "--system-prompt", system,
            ],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=300,
            env=env,
        )
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return '{"error": "CLI 응답 시간 초과"}'
    except FileNotFoundError:
        return '{"error": "claude CLI를 찾을 수 없습니다. Claude Code를 설치해주세요."}'


def _call_anthropic_api(system: str, prompt: str, model: str = None) -> str:
    """Anthropic API를 통해 응답을 받습니다."""
    import anthropic
    if model is None:
        model = OPUS_MODEL

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=model,
        max_tokens=4000,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def _call_llm(system: str, prompt: str, model: str = "opus") -> str:
    """API 키가 있으면 API, 없으면 CLI를 사용합니다."""
    if ANTHROPIC_API_KEY:
        try:
            return _call_anthropic_api(system, prompt, f"claude-{model}-4-6")
        except Exception:
            pass
    return _call_claude_cli(system, prompt, model)


def suggest_topics(
    gftc_knowledge: dict,
    existing_titles: list[str],
    user_input: str = "",
    products_info: dict = None,
) -> list[dict]:
    """3개의 영상 주제를 추천합니다."""
    if products_info is None:
        products_info = PRODUCTS

    titles_text = "\n".join(f"- {t}" for t in existing_titles[:50])
    if not titles_text:
        titles_text = "(기존 영상 없음)"

    products_text = ""
    for key, product in products_info.items():
        products_text += f"- {product['name']}: {product['description']}\n  랜딩페이지: {product['landing_url']}\n"

    prompt = TOPIC_SUGGESTION_PROMPT.format(
        gftc_knowledge=json.dumps(gftc_knowledge, ensure_ascii=False, indent=2),
        existing_titles=titles_text,
        products_info=products_text,
        user_input=user_input if user_input else "(특별한 요청 없음)",
    )

    result_text = _call_llm(TOPIC_SUGGESTION_SYSTEM, prompt, "sonnet")

    try:
        if "```json" in result_text:
            json_str = result_text.split("```json")[1].split("```")[0].strip()
        elif "```" in result_text:
            json_str = result_text.split("```")[1].split("```")[0].strip()
        else:
            json_str = result_text
        topics = json.loads(json_str)
    except (json.JSONDecodeError, IndexError):
        topics = [{"raw_response": result_text}]

    return topics
