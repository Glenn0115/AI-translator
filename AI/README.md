# Localization Agent Demo

一个面向面试和作品集展示的 AI 产品 Demo，用来演示：

- Agent workflow: `Analyze -> Translate -> Review -> Evaluate`
- Prompt 控制：场景、语气、长度、术语
- 可扩展性：13 种语言、CLI + Streamlit UI、批量接口预留

## 架构

```text
输入层（中文文案 + 上下文 + 场景）
        ↓
Prompt 构造器（规则、术语、长度约束）
        ↓
LLM 调用（OpenAI / 兼容 Chat Completions API）
        ↓
后处理（长度检测、术语命中、格式化）
        ↓
输出（13 语种 JSON + Workflow Trace）
```

## 目录

```text
translator/
  app.py        # Streamlit Demo
  agent.py      # Agent workflow
  prompts.py    # Prompt builder
  schemas.py    # Structured outputs
  config.py     # 语言、场景、术语配置
  ss.py         # CLI 入口
```

## 运行方式

1. 安装依赖

```bash
pip install -r requirements.txt
```

2. 配置环境变量

```bash
copy .env.example .env
```

在 `.env` 中填写 API 配置。

OpenAI 示例：

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1
```

DeepSeek 示例（基于官方 OpenAI 兼容接口）：

```env
DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

3. 启动 Web Demo

```bash
streamlit run translator/app.py
```

4. 或运行 CLI

```bash
python -m translator.ss "登录" --context "登录页主按钮"
```

```bash
python -m translator.ss "保存失败" \
  --context "用户编辑资料后点击保存，接口失败时的 Toast" \
  --scene "错误" \
  --model deepseek-chat \
  --base-url https://api.deepseek.com \
  --glossary-file glossary.json \
  --output localization-output.json
```

## MVP 覆盖点

- 输入中文文案 + 上下文
- 输出 13 种语言
- 规则控制：场景、语气、长度、术语
- 风格预设：产品默认、专业可信、轻松鼓励、正式明确
- 质量评估：语义准确率、用户理解度、一致性指标
- 多语言适配建议：长度风险、RTL 语言、术语命中率
- Agent workflow：先分析，再翻译，再审校，再评估
- 演示友好：UI 结果表、JSON 导出、workflow trace

## 后续可扩展

- 批量 JSON 导入导出
- 术语库后台管理
- 质量评分与自动重试
- 多轮交互式本地化 Agent

## 兼容 API

项目当前支持两类接法：

- OpenAI 官方 API
- OpenAI 兼容 API（例如 DeepSeek 官方文档中的 `https://api.deepseek.com`）

为了兼容 DeepSeek，本项目使用 `chat.completions` + JSON Output 的方式来获取结构化结果，而不是依赖 OpenAI 专属的 `responses.parse()`。

本地化任务更推荐使用 `deepseek-chat` 这类非推理模型；DeepSeek 官方文档说明 `deepseek-reasoner` 不支持 `temperature` 等参数。

## DeepSeek 验证命令

配置 `.env` 后，可用以下命令验证真实模型调用。建议优先使用 `.env` 保存 API Key，避免把真实 key 留在终端历史记录中。

```powershell
python -m translator.ss "登录" --context "登录页主按钮，点击后进入账号体系。" --scene "按钮" --model deepseek-chat --base-url https://api.deepseek.com
```

本地临时验证时也可以使用 PowerShell 环境变量，但不建议把真实 API Key 写入长期保留的命令历史。

期望输出：

- `input.model` 为 `deepseek-chat`
- `translations` 包含全部 13 个语言代码
- `evaluation.metrics` 包含语义准确率、用户理解度和一致性指标
- `evaluation.adaptation_notes` 返回长度、RTL 或术语一致性建议
