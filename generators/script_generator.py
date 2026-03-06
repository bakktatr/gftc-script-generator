"""대본 생성기 - API 또는 CLI 사용 (Sonnet)"""
from __future__ import annotations

import json
import os
import subprocess

from config import ANTHROPIC_API_KEY, SONNET_MODEL, PRODUCTS
from prompts.script_prompts import (
    SCRIPT_GENERATION_SYSTEM,
    SCRIPT_GENERATION_PROMPT,
    PULLING_CONTENT_EXTRA,
    KEYCONTENT_EXTRA,
)


def _call_claude_cli(system: str, prompt: str, model: str = "sonnet") -> str:
    """Claude CLI를 통해 응답을 받습니다 (Claude Max 구독자용)."""
    try:
        env = os.environ.copy()
        env.pop("CLAUDECODE", None)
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
            timeout=600,
            env=env,
        )
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return "대본 생성 시간 초과. 다시 시도해주세요."
    except FileNotFoundError:
        return "claude CLI를 찾을 수 없습니다. Claude Code를 설치해주세요."


def _call_anthropic_api(system: str, prompt: str, model: str = None) -> str:
    """Anthropic API를 통해 응답을 받습니다."""
    import anthropic
    if model is None:
        model = SONNET_MODEL

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=model,
        max_tokens=8000,
        system=system,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def _call_llm(system: str, prompt: str, model: str = "sonnet") -> str:
    """API 키가 있으면 API, 없으면 CLI를 사용합니다."""
    if ANTHROPIC_API_KEY:
        try:
            return _call_anthropic_api(system, prompt, f"claude-{model}-4-6")
        except Exception:
            pass
    return _call_claude_cli(system, prompt, model)


def generate_script(
    selected_topic: dict,
    jueonkyu_style: dict,
    gftc_knowledge: dict,
    content_type: str = "풀링",
    products_info: dict = None,
) -> str:
    """주언규 스타일의 YouTube 대본을 생성합니다."""
    if products_info is None:
        products_info = PRODUCTS

    products_text = ""
    for key, product in products_info.items():
        products_text += f"- {product['name']}: {product['description']}\n  랜딩페이지: {product['landing_url']}\n"

    system = SCRIPT_GENERATION_SYSTEM.format(
        gftc_knowledge=json.dumps(gftc_knowledge, ensure_ascii=False, indent=2),
        jueonkyu_style=json.dumps(jueonkyu_style, ensure_ascii=False, indent=2),
        products_info=products_text,
    )

    if content_type == "키":
        system += KEYCONTENT_EXTRA
    else:
        system += PULLING_CONTENT_EXTRA

    topic_text = json.dumps(selected_topic, ensure_ascii=False, indent=2)
    prompt = SCRIPT_GENERATION_PROMPT.format(
        selected_topic=topic_text,
        content_type=content_type,
    )

    return _call_llm(system, prompt, "sonnet")
