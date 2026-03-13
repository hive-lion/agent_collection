# 每日财经新闻 Skill

基于 [Agent Skills](https://agentskills.io/specification) 开放标准，收集中美市场每日财经新闻，生成结构化 Markdown 日报。Skill 置于 `.agents/skills/`，可在 Cursor、Claude Code、Gemini CLI 等兼容工具中直接使用。

## 覆盖范围

- **市场**：A 股、港股、美股
- **维度**：宏观政策 / 股市动态 / 外汇与汇率 / 大宗商品 / 行业热点

## 项目结构

```
.agents/skills/daily-finance-news/
    SKILL.md                  # Skill 核心定义（跨平台通用）
agent/
    finance_news_agent.py     # 多后端 Python Agent
.env.example                  # API Key 配置模板
requirements.txt
README.md
```

## 快速开始（Python Agent）

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入你要使用的后端对应的 Key（至少一个）
```

`.env` 示例（按需选择）：

```bash
# Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-...

# Google Gemini
GOOGLE_API_KEY=AIza...

# OpenAI
OPENAI_API_KEY=sk-...
```

### 3. 运行

```bash
# 使用 Anthropic Claude（默认）
python agent/finance_news_agent.py

# 使用 Gemini
python agent/finance_news_agent.py --provider gemini

# 使用 OpenAI
python agent/finance_news_agent.py --provider openai
```

日报会自动保存到 `output/` 目录。

### 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-p, --provider` | LLM 后端 | `anthropic` |
| `-m, --model` | 模型名称 | 各后端默认模型 |
| `-o, --output` | 输出目录 | `output` |
| `--stdout-only` | 仅输出到终端，不保存文件 | — |

### 环境变量

| 变量 | 说明 |
|------|------|
| `ANTHROPIC_API_KEY` | Anthropic Claude API Key |
| `GOOGLE_API_KEY` | Google Gemini API Key |
| `OPENAI_API_KEY` | OpenAI API Key |
| `FINANCE_NEWS_PROVIDER` | 默认 provider（anthropic / gemini / openai） |

## 在 Cursor / Claude Code / Gemini CLI 中使用 Skill

Skill 放在 `.agents/skills/` 下，符合跨平台约定。在上述工具中，可直接通过自然语言触发，例如：

- "帮我整理今天的财经新闻"
- "生成今日中美市场财经日报"

或显式调用：`/daily-finance-news`（如工具支持命令式调用）。

## 工作原理

1. 加载 `.agents/skills/daily-finance-news/SKILL.md` 作为 system prompt
2. 通过所选后端的原生搜索能力（Claude web_search、Gemini Google Search、OpenAI web_search）实时搜索当日财经新闻
3. LLM 根据 Skill 指令整理结果，生成结构化日报
4. 输出为 Markdown 文件，按日期命名（如 `finance-news-2026-03-13.md`）

## 依赖

- Python 3.10+
- `anthropic`：Anthropic Claude
- `google-genai`：Google Gemini
- `openai`：OpenAI（需支持 Responses API）
- `python-dotenv`：从 .env 加载配置
