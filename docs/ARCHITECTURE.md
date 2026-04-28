<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document Rebuild - 架构设计文档</title>
    <style>
        :root {
            --bg: #f8fafc;
            --card-bg: #ffffff;
            --text: #1e293b;
            --text-secondary: #64748b;
            --primary: #3b82f6;
            --primary-light: #dbeafe;
            --success: #10b981;
            --success-light: #d1fae5;
            --warning: #f59e0b;
            --warning-light: #fef3c7;
            --border: #e2e8f0;
            --code-bg: #f1f5f9;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.7;
            color: var(--text);
            background: var(--bg);
            margin: 0;
            padding: 40px 20px;
        }
        .container {
            max-width: 1000px;
            margin: 0 auto;
        }
        h1 {
            font-size: 2.5em;
            margin-bottom: 0.5em;
            color: var(--text);
        }
        h2 {
            font-size: 1.8em;
            margin-top: 2em;
            padding-bottom: 0.5em;
            border-bottom: 2px solid var(--border);
        }
        h3 {
            font-size: 1.3em;
            margin-top: 1.5em;
            color: var(--text);
        }
        .subtitle {
            font-size: 1.2em;
            color: var(--text-secondary);
            margin-bottom: 2em;
        }
        .card {
            background: var(--card-bg);
            border-radius: 12px;
            padding: 24px;
            margin: 20px 0;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        .diagram {
            background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
            border-radius: 12px;
            padding: 30px;
            margin: 24px 0;
            overflow-x: auto;
            color: #e2e8f0;
            white-space: pre-wrap;
            font-family: 'Fira Code', 'Consolas', 'Courier New', monospace;
            line-height: 1.6;
        }
        .diagram-title {
            color: #94a3b8;
            font-size: 12px;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 20px;
        }
        .flow {
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            flex-wrap: wrap;
            white-space: normal;
            font-family: inherit;
        }
        .node {
            background: var(--primary);
            color: white;
            padding: 12px 20px;
            border-radius: 8px;
            font-weight: 500;
            text-align: center;
            min-width: 120px;
        }
        .node-secondary {
            background: #475569;
        }
        .node-success {
            background: var(--success);
        }
        .node-warning {
            background: var(--warning);
        }
        .node-end {
            background: linear-gradient(135deg, #10b981, #059669);
        }
        .arrow {
            color: #64748b;
            font-size: 20px;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin: 20px 0;
        }
        .module {
            background: var(--card-bg);
            border-radius: 12px;
            padding: 20px;
            border: 1px solid var(--border);
        }
        .module-title {
            font-size: 1.1em;
            font-weight: 600;
            color: var(--primary);
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        .module-icon {
            width: 32px;
            height: 32px;
            background: var(--primary-light);
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .module-desc {
            color: var(--text-secondary);
            font-size: 0.95em;
        }
        .features {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 12px;
        }
        .feature {
            background: var(--success-light);
            color: #065f46;
            padding: 8px 12px;
            border-radius: 6px;
            font-size: 0.9em;
        }
        .tech-list {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin: 12px 0;
        }
        .tech-tag {
            background: var(--code-bg);
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.85em;
            color: var(--text-secondary);
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 16px 0;
        }
        th, td {
            text-align: left;
            padding: 12px;
            border-bottom: 1px solid var(--border);
        }
        th {
            background: var(--code-bg);
            font-weight: 600;
        }
        code {
            background: var(--code-bg);
            padding: 2px 6px;
            border-radius: 4px;
            font-family: 'Fira Code', monospace;
            font-size: 0.9em;
        }
        .toc {
            background: var(--card-bg);
            border-radius: 12px;
            padding: 24px;
            margin: 24px 0;
            border: 1px solid var(--border);
        }
        .toc-title {
            font-weight: 600;
            margin-bottom: 12px;
        }
        .toc a {
            color: var(--primary);
            text-decoration: none;
            display: block;
            padding: 6px 0;
        }
        .toc a:hover {
            text-decoration: underline;
        }
        .version {
            display: inline-block;
            background: var(--primary-light);
            color: var(--primary);
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.9em;
            font-weight: 500;
        }
    </style>
</head>
<body>
<div class="container">

# Document Rebuild 架构设计文档
<span class="version">v1.0</span>

<p class="subtitle">基于 AI 的 PDF/Office 文档智能重构与格式转换系统</p>

---

## 目录

- [系统概览](#系统概览)
- [系统架构图](#系统架构图)
- [核心模块](#核心模块)
- [处理流程](#处理流程)
- [技术栈](#技术栈)
- [配置说明](#配置说明)

---

## 系统概览

Document Rebuild 是一个智能文档转换工具，利用 AI 大模型将 PDF、Word、Excel、PPT 等格式的文档转换为高质量的 HTML 页面，同时支持：

- 📊 **保留原文档结构** - 表格、列表、标题层级
- 🖼 **智能提取图片** - 自动识别并嵌入相关图片
- 🎨 **样式进化学习** - 根据内容类型自适应样式
- ✏️ **人工修正** - 内置 HTML 编辑器支持手动调整
- 🔄 **多轮迭代优化** - 自动评估并持续改进质量

---

## 系统架构图

### 整体架构

<div class="diagram">
<div class="diagram-title">System Architecture Overview</div>
<div class="flow">
    <div class="node">📄 上传文档</div>
    <span class="arrow">→</span>
    <div class="node node-secondary">🔍 文档解析</div>
    <span class="arrow">→</span>
    <div class="node node-warning">🤖 AI 生成</div>
    <span class="arrow">→</span>
    <div class="node node-secondary">📊 质量评估</div>
    <span class="arrow">→</span>
    <div class="node node-success">🔄 迭代优化</div>
    <span class="arrow">→</span>
    <div class="node node-end">✅ 输出 HTML</div>
</div>
</div>

### 详细模块关系

<div class="diagram">
<div class="diagram-title">Module Relationship Diagram</div>

```
┌─────────────────────────────────────────────────────────────────┐
│                         Web Layer (web/)                         │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐│
│  │   index.html │  │   app.js   │  │   API Endpoints         ││
│  │  (Frontend)  │  │  (UI Logic)│  │  /api/upload            ││
│  │              │  │            │  │  /api/start             ││
│  │  • Upload UI │  │  • WebSocket│  │  /api/save-edited-html ││
│  │  • Preview   │  │  • Status   │  │  ...                    ││
│  │  • Editor    │  │  • Progress │  │                         ││
│  └─────────────┘  └─────────────┘  └─────────────────────────┘│
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Agent Layer (agent/)                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │    core.py   │    │html_builder.py│   │ comparator.py    │  │
│  │  (Orchestra- │◄──►│ (HTML Gene-  │◄──►│ (Quality Evalu-  │  │
│  │   tion)      │    │   ration)     │    │   ation)         │  │
│  │              │    │              │    │                  │  │
│  │  • State     │    │  • Chunked   │    │  • Text Similarity│  │
│  │  • Workflow  │    │  • LLM Call  │    │  • Structure     │  │
│  │  • Iteration │    │  • Caching   │    │  • Style Score   │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
│          │                   │                    │              │
│          ▼                   ▼                    ▼              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │universal_    │    │llm_adapter  │    │performance_     │  │
│  │parser.py     │    │   .py       │    │optimizer.py     │  │
│  │              │    │              │    │                  │  │
│  │  • PDF Parse │    │  • DeepSeek │    │  • Chunk Cache   │  │
│  │  • Office    │    │  • Ollama   │    │  • Parallel Exec │  │
│  │  • Extract   │    │  • Vision   │    │  • Early Stop    │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
│                                                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │skill_manager │    │tool_registry │    │multi_model.py    │  │
│  │   .py       │    │   .py       │    │                  │  │
│  │              │    │              │    │  • Hybrid Mode   │  │
│  │  • Evolution │    │  • PDF Tools │    │  • Vision Assess │  │
│  │  • Memory    │    │  • Office    │    │                  │  │
│  │  • Skills DB │    │  • Format    │    │                  │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

</div>

---

## 核心模块

<div class="grid">

<div class="module">
<div class="module-title">
    <span class="module-icon">🎯</span>
    core.py - 核心调度器
</div>
<p class="module-desc">系统的中央调度器，负责管理整个处理流程的状态机、迭代控制和任务协调。</p>
<div class="features">
    <span class="feature">状态机管理</span>
    <span class="feature">迭代控制</span>
    <span class="feature">任务协调</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">🏗️</span>
    html_builder.py - HTML 构建器
</div>
<p class="module-desc">负责将解析后的文档内容转换为 HTML，包含分块处理、并行生成和缓存机制。</p>
<div class="features">
    <span class="feature">分块处理</span>
    <span class="feature">并行生成</span>
    <span class="feature">智能缓存</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">📊</span>
    comparator.py - 质量评估器
</div>
<p class="module-desc">评估生成结果与原文档的相似度，从文本、结构、样式三个维度打分。</p>
<div class="features">
    <span class="feature">文本相似度</span>
    <span class="feature">结构分析</span>
    <span class="feature">样式评估</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">📖</span>
    universal_parser.py - 通用解析器
</div>
<p class="module-desc">支持 PDF、Word、Excel、PPT 等多种文档格式的解析，提取文本、表格和图片。</p>
<div class="features">
    <span class="feature">多格式支持</span>
    <span class="feature">表格提取</span>
    <span class="feature">图片提取</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">🧠</span>
    skill_manager.py - 技能管理器
</div>
<p class="module-desc">管理文档类型的专属技能，支持技能进化和记忆功能，持续优化生成质量。</p>
<div class="features">
    <span class="feature">技能进化</span>
    <span class="feature">记忆存储</span>
    <span class="feature">类型适配</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">⚡</span>
    performance_optimizer.py - 性能优化器
</div>
<p class="module-desc">提供缓存、并行处理、早停等优化功能，提升系统整体性能。</p>
<div class="features">
    <span class="feature">结果缓存</span>
    <span class="feature">并行处理</span>
    <span class="feature">早停机制</span>
</div>
</div>

</div>

---

## 处理流程

### 主处理流程

<div class="diagram">
<div class="diagram-title">Main Processing Flow</div>

```
                    ┌─────────────┐
                    │   1. 上传   │
                    │   文档上传   │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │   2. 解析   │
                    │  提取文本/  │
                    │  表格/图片  │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  3. 首轮   │
                    │   生成     │
                    │  HTML页面  │
                    └──────┬──────┘
                           │
                           ▼
                 ┌─────────┴─────────┐
                 │                   │
                 ▼                   ▼
          ┌───────────┐       ┌───────────┐
          │  4. 评估   │       │  收敛检查  │
          │  质量打分  │──────►│  分数>=0.92│
          └─────┬─────┘       └───────────┘
                │                   │
                │     ┌─────────────┤
                │     │             │
                │     ▼             ▼
                │  ┌─────────┐  ┌─────────┐
                │  │   结束   │  │  继续   │
                │  └─────────┘  └────┬────┘
                │                   │
                │                   ▼
                │            ┌─────────────┐
                └───────────►│  5. 反馈   │
                             │  改进建议   │
                             └──────┬──────┘
                                    │
                                    ▼
                             ┌─────────────┐
                             │  6. 优化   │
                             │  HTML生成  │
                             └──────┬──────┘
                                    │
                                    └────► 返回第4步
```

</div>

### 并行处理流程

<div class="diagram">
<div class="diagram-title">Parallel Chunk Processing</div>

```
┌──────────────────────────────────────────────────────────────┐
│                    HTML Builder (并行处理)                    │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│   原始文档 ──► 分块 ──► ┌─────┐ ┌─────┐ ┌─────┐          │
│                        │Chunk│ │Chunk│ │Chunk│          │
│                        │  1  │ │  2  │ │  3  │          │
│                        └──┬──┘ └──┬──┘ └──┬──┘          │
│                           │        │        │               │
│                           ▼        ▼        ▼               │
│                        ┌─────────────────────────┐          │
│                        │   LLM API (并行调用)    │          │
│                        └───────────┬─────────────┘          │
│                                    │                         │
│         ┌──────────────────────────┼──────────────────────┐ │
│         │                          │                       │ │
│         ▼                          ▼                       ▼ │
│   ┌──────────┐            ┌──────────┐            ┌──────────┐
│   │  HTML 1  │            │  HTML 2  │            │  HTML 3  │
│   │  +缓存   │            │  +缓存   │            │  +缓存   │
│   └────┬─────┘            └────┬─────┘            └────┬─────┘
│        │                       │                       │
│        └───────────────────────┼───────────────────────┘
│                                │
│                                ▼
│                        ┌──────────────┐
│                        │   组装合并    │
│                        │   输出完整    │
│                        │   HTML       │
│                        └──────────────┘
└──────────────────────────────────────────────────────────────┘
```

</div>

---

## 技术栈

<div class="tech-list">
    <span class="tech-tag">🐍 Python 3.10+</span>
    <span class="tech-tag">🌐 FastAPI</span>
    <span class="tech-tag">⚡ Uvicorn</span>
    <span class="tech-tag">🤖 DeepSeek API</span>
    <span class="tech-tag">📦 PyMuPDF</span>
    <span class="tech-tag">📄 python-docx</span>
    <span class="tech-tag">📊 openpyxl</span>
    <span class="tech-tag">🖼 Pillow</span>
    <span class="tech-tag">📝 Pydantic</span>
    <span class="tech-tag">📜 Tortoise-ORM</span>
    <span class="tech-tag">🧠 Ollama (可选)</span>
</div>

---

## 配置说明

### 配置文件结构

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `llm.provider` | LLM 提供商 (api/ollama) | api |
| `llm.api.api_key` | DeepSeek API 密钥 | - |
| `llm.api.model` | 模型名称 | deepseek-chat |
| `llm.api.max_tokens` | 最大输出 Token | 4096 |
| `agent.max_iterations` | 最大迭代次数 | 3 |
| `agent.convergence_threshold` | 收敛阈值 | 0.92 |
| `agent.page_chunk_size` | 分块大小 | 3 |
| `document.extract_images` | 是否提取图片 | true |
| `document.extract_tables` | 是否提取表格 | true |
| `web.port` | Web 服务端口 | 8767 |

### 环境变量

| 变量名 | 说明 |
|--------|------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥（可替代配置文件） |
| `DASHSCOPE_API_KEY` | 阿里云视觉 API 密钥 |

---

## 文件目录结构

```
document-rebuild/
├── agent/                    # 核心代理模块
│   ├── core.py              # 主调度器
│   ├── html_builder.py      # HTML 构建器
│   ├── comparator.py        # 质量评估
│   ├── universal_parser.py   # 文档解析
│   ├── skill_manager.py     # 技能管理
│   ├── llm_adapter.py       # LLM 适配器
│   └── performance_optimizer.py  # 性能优化
│
├── web/                      # Web 服务
│   ├── app.py               # FastAPI 应用
│   └── static/             # 前端资源
│       ├── index.html       # 主页面
│       ├── app.js           # 前端逻辑
│       └── style.css        # 样式
│
├── skills/                   # 技能存储
│   └── core/                # 核心技能
│
├── output/                   # 输出目录
│   └── uploads/             # 上传文件
│
├── config.yaml              # 配置文件
├── main.py                  # 入口文件
└── requirements.txt         # 依赖列表
```

---

<div class="card">
<strong>📝 许可证</strong><br>
本项目基于 MIT 许可证开源，详细内容见 <code>LICENSE</code> 文件。
</div>

</div>
</body>
</html>
