#!/usr/bin/env python3
"""
每日财经新闻 Agent（多后端）

加载 .agents/skills/daily-finance-news/SKILL.md 作为 system prompt，
通过 --provider 切换 Claude / Gemini / OpenAI 任一后端，生成当日中美财经日报。
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

# 支持从 .env 加载
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

SKILL_PATH = (
    Path(__file__).resolve().parent.parent
    / ".agents"
    / "skills"
    / "daily-finance-news"
    / "SKILL.md"
)

# 各后端默认模型
DEFAULT_MODELS = {
    "anthropic": "claude-sonnet-4-20250514",
    "gemini": "gemini-2.0-flash-001",
    "openai": "gpt-4o",
}

# 各后端 API Key 环境变量（gemini 支持 GOOGLE_API_KEY 或 GEMINI_API_KEY）
API_KEY_ENV = {
    "anthropic": "ANTHROPIC_API_KEY",
    "gemini": "GOOGLE_API_KEY",
    "openai": "OPENAI_API_KEY",
}
GEMINI_KEY_ALT = "GEMINI_API_KEY"


def load_skill(path: Path) -> str:
    """加载 SKILL.md 全文（含 frontmatter 和正文），作为 system prompt。"""
    if not path.exists():
        print(f"错误：找不到 SKILL.md -> {path}", file=sys.stderr)
        sys.exit(1)
    return path.read_text(encoding="utf-8")


def run_anthropic(skill_prompt: str, user_message: str, model: str) -> str:
    """使用 Anthropic Claude + web_search 工具。"""
    import anthropic

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=model,
        max_tokens=16000,
        system=skill_prompt,
        tools=[{"type": "web_search_20250305"}],
        messages=[{"role": "user", "content": user_message}],
    )

    result_parts: list[str] = []
    for block in response.content:
        if block.type == "text":
            result_parts.append(block.text)

    while response.stop_reason == "tool_use":
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": ""}
                )

        response = client.messages.create(
            model=model,
            max_tokens=16000,
            system=skill_prompt,
            tools=[{"type": "web_search_20250305"}],
            messages=[
                {"role": "user", "content": user_message},
                {"role": "assistant", "content": response.content},
                {"role": "user", "content": tool_results},
            ],
        )
        for block in response.content:
            if block.type == "text":
                result_parts.append(block.text)

    return "\n".join(result_parts)


def run_gemini(skill_prompt: str, user_message: str, model: str) -> str:
    """使用 Google Gemini + Google Search grounding。"""
    from google import genai
    from google.genai import types

    client = genai.Client()
    grounding_tool = types.Tool(google_search=types.GoogleSearch())
    config = types.GenerateContentConfig(tools=[grounding_tool])

    full_prompt = (
        f"{skill_prompt}\n\n---\n\n用户请求：\n{user_message}"
    )
    response = client.models.generate_content(
        model=model,
        contents=full_prompt,
        config=config,
    )
    return response.text or ""


def run_openai(skill_prompt: str, user_message: str, model: str) -> str:
    """使用 OpenAI Responses API + web_search 工具。"""
    from openai import OpenAI

    client = OpenAI()
    response = client.responses.create(
        model=model,
        input=user_message,
        instructions=skill_prompt,
        tools=[{"type": "web_search"}],
    )

    result_parts: list[str] = []
    for item in (response.output or []):
        if hasattr(item, "content") and item.content:
            for part in item.content:
                if hasattr(part, "text") and part.text:
                    result_parts.append(part.text)
    return "\n".join(result_parts) if result_parts else str(response)


def run_agent(
    provider: str,
    model: str | None,
    output_dir: str | None,
) -> str:
    """根据 provider 调用对应后端，生成日报。"""
    skill_prompt = load_skill(SKILL_PATH)
    today = datetime.now().strftime("%Y-%m-%d")
    chosen_model = model or DEFAULT_MODELS.get(provider, "")

    user_message = (
        f"今天是 {today}。请按照 Skill 指令，搜索并生成今日的每日财经日报。\n"
        "请覆盖所有分类维度（宏观政策、股市动态、外汇与汇率、大宗商品、行业热点），"
        "并尽量填写市场概览表格中的实际数据。"
    )

    api_key = os.environ.get(API_KEY_ENV[provider])
    if provider == "gemini" and not api_key:
        api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print(
            f"错误：未设置 {API_KEY_ENV[provider]}，请在 .env 或环境变量中配置。",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"正在生成 {today} 财经日报，使用 {provider} / {chosen_model} ...")
    print("（搜索中，可能需要 1-2 分钟）\n")

    if provider == "anthropic":
        report = run_anthropic(skill_prompt, user_message, chosen_model)
    elif provider == "gemini":
        report = run_gemini(skill_prompt, user_message, chosen_model)
    elif provider == "openai":
        report = run_openai(skill_prompt, user_message, chosen_model)
    else:
        print(f"错误：不支持的 provider '{provider}'，可选: anthropic, gemini, openai")
        sys.exit(1)

    if output_dir:
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        filename = out_path / f"finance-news-{today}.md"
        filename.write_text(report, encoding="utf-8")
        print(f"日报已保存至: {filename}")

    return report


def main():
    parser = argparse.ArgumentParser(
        description="每日财经新闻 Agent — 多后端（Claude/Gemini/OpenAI）生成中美财经日报"
    )
    parser.add_argument(
        "-p",
        "--provider",
        default=os.environ.get("FINANCE_NEWS_PROVIDER", "anthropic"),
        choices=["anthropic", "gemini", "openai"],
        help="LLM 后端 (默认: anthropic，可通过 FINANCE_NEWS_PROVIDER 或 .env 覆盖)",
    )
    parser.add_argument(
        "-m",
        "--model",
        default=None,
        help="模型名称（不指定时使用各后端默认模型）",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="output",
        help="输出目录 (默认: output)",
    )
    parser.add_argument(
        "--stdout-only",
        action="store_true",
        help="仅输出到标准输出，不保存文件",
    )
    args = parser.parse_args()

    output_dir = None if args.stdout_only else args.output
    report = run_agent(
        provider=args.provider,
        model=args.model,
        output_dir=output_dir,
    )
    print("\n" + report)


if __name__ == "__main__":
    main()
