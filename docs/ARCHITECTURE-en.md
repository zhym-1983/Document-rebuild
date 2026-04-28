<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document Rebuild - Architecture Documentation</title>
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
        h1 { font-size: 2.5em; margin-bottom: 0.5em; }
        h2 { font-size: 1.8em; margin-top: 2em; padding-bottom: 0.5em; border-bottom: 2px solid var(--border); }
        h3 { font-size: 1.3em; margin-top: 1.5em; }
        .subtitle { font-size: 1.2em; color: var(--text-secondary); margin-bottom: 2em; }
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
        .node-secondary { background: #475569; }
        .node-success { background: var(--success); }
        .node-warning { background: var(--warning); }
        .node-end { background: linear-gradient(135deg, #10b981, #059669); }
        .arrow { color: #64748b; font-size: 20px; }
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
        .module-desc { color: var(--text-secondary); font-size: 0.95em; }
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
        th { background: var(--code-bg); font-weight: 600; }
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
        .toc a { color: var(--primary); text-decoration: none; display: block; padding: 6px 0; }
        .toc a:hover { text-decoration: underline; }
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

# Document Rebuild - Architecture Documentation
<span class="version">v1.0</span>

<p class="subtitle">AI-Powered Intelligent Document Format Conversion System</p>

---

## Table of Contents

- [Overview](#overview)
- [System Architecture](#system-architecture)
- [Core Modules](#core-modules)
- [Processing Flow](#processing-flow)
- [Tech Stack](#tech-stack)
- [Configuration](#configuration)

---

## Overview

Document Rebuild is an intelligent document conversion tool that uses Large Language Models to convert PDF, Word, Excel, PPT and other document formats into high-quality HTML pages.

### Key Features

| Feature | Description |
|---------|-------------|
| 📄 **Multi-format Support** | PDF, Word, Excel, PowerPoint |
| 🖼 **Smart Image Processing** | Auto extract, position, embed images |
| 📊 **Table Conversion** | Preserve original table structure and styles |
| 🌐 **Multi-language** | Chinese, English, Japanese, Korean, etc. |
| 🔄 **Iterative Optimization** | Auto evaluate quality, multiple rounds of improvement |
| ✏️ **Manual Correction** | Built-in editor for manual adjustments |
| 🎓 **Skill Learning** | Intelligent memory of document type characteristics |

---

## System Architecture

### Overall Architecture

<div class="diagram">
<div class="diagram-title">System Architecture Overview</div>
<div class="flow">
    <div class="node">📄 Upload</div>
    <span class="arrow">→</span>
    <div class="node node-secondary">🔍 Parse</div>
    <span class="arrow">→</span>
    <div class="node node-warning">🤖 AI Generate</div>
    <span class="arrow">→</span>
    <div class="node node-secondary">📊 Evaluate</div>
    <span class="arrow">→</span>
    <div class="node node-success">🔄 Optimize</div>
    <span class="arrow">→</span>
    <div class="node node-end">✅ Output HTML</div>
</div>
</div>

### Module Relationship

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

## Core Modules

<div class="grid">

<div class="module">
<div class="module-title">
    <span class="module-icon">🎯</span>
    core.py - Core Orchestrator
</div>
<p class="module-desc">Central coordinator of the system, responsible for managing the state machine, iteration control, and task coordination of the entire processing flow.</p>
<div class="features">
    <span class="feature">State Machine</span>
    <span class="feature">Iteration Control</span>
    <span class="feature">Task Coordination</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">🏗️</span>
    html_builder.py - HTML Builder
</div>
<p class="module-desc">Responsible for converting parsed document content into HTML, including chunked processing, parallel generation, and caching mechanisms.</p>
<div class="features">
    <span class="feature">Chunked Processing</span>
    <span class="feature">Parallel Generation</span>
    <span class="feature">Smart Caching</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">📊</span>
    comparator.py - Quality Evaluator
</div>
<p class="module-desc">Evaluates similarity between generated results and original documents, scoring from three dimensions: text, structure, and style.</p>
<div class="features">
    <span class="feature">Text Similarity</span>
    <span class="feature">Structure Analysis</span>
    <span class="feature">Style Evaluation</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">📖</span>
    universal_parser.py - Universal Parser
</div>
<p class="module-desc">Supports parsing of PDF, Word, Excel, PPT and other document formats, extracting text, tables, and images.</p>
<div class="features">
    <span class="feature">Multi-format</span>
    <span class="feature">Table Extraction</span>
    <span class="feature">Image Extraction</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">🧠</span>
    skill_manager.py - Skill Manager
</div>
<p class="module-desc">Manages document-type specific skills, supports skill evolution and memory functions, continuously optimizes generation quality.</p>
<div class="features">
    <span class="feature">Skill Evolution</span>
    <span class="feature">Memory Storage</span>
    <span class="feature">Type Adaptation</span>
</div>
</div>

<div class="module">
<div class="module-title">
    <span class="module-icon">⚡</span>
    performance_optimizer.py - Performance Optimizer
</div>
<p class="module-desc">Provides caching, parallel processing, early stopping and other optimization functions to improve overall system performance.</p>
<div class="features">
    <span class="feature">Result Cache</span>
    <span class="feature">Parallel Processing</span>
    <span class="feature">Early Stopping</span>
</div>
</div>

</div>

---

## Processing Flow

### Main Processing Flow

<div class="diagram">
<div class="diagram-title">Main Processing Flow</div>

```
                    ┌─────────────┐
                    │   1. Upload │
                    │   Document  │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │   2. Parse  │
                    │  Extract    │
                    │  Text/Tables│
                    │  /Images    │
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────┐
                    │  3. First   │
                    │  Generation │
                    │  HTML Pages │
                    └──────┬──────┘
                           │
                           ▼
                 ┌─────────┴─────────┐
                 │                   │
                 ▼                   ▼
          ┌───────────┐       ┌───────────┐
          │  4. Evaluate │      │ Convergence│
          │  Quality Score│────►│ Score>=0.92│
          └─────┬─────┘       └───────────┘
                │                   │
                │     ┌─────────────┤
                │     │             │
                │     ▼             ▼
                │  ┌─────────┐  ┌─────────┐
                │  │   End   │  │ Continue│
                │  └─────────┘  └────┬────┘
                │                   │
                │                   ▼
                │            ┌─────────────┐
                └───────────►│  5. Feedback│
                             │  Improvement  │
                             └──────┬──────┘
                                    │
                                    ▼
                             ┌─────────────┐
                             │  6. Optimize│
                             │  HTML Gen   │
                             └──────┬──────┘
                                    │
                                    └────► Back to Step 4
```

</div>

### Parallel Processing Flow

<div class="diagram">
<div class="diagram-title">Parallel Chunk Processing</div>

```
┌──────────────────────────────────────────────────────────────┐
│                    HTML Builder (Parallel)                    │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│   Document ──► Chunk ──► ┌─────┐ ┌─────┐ ┌─────┐          │
│                          │Chunk│ │Chunk│ │Chunk│          │
│                          │  1  │ │  2  │ │  3  │          │
│                          └──┬──┘ └──┬──┘ └──┬──┘          │
│                             │        │        │               │
│                             ▼        ▼        ▼               │
│                          ┌─────────────────────────┐          │
│                          │   LLM API (Parallel)     │          │
│                          └───────────┬─────────────┘          │
│                                      │                         │
│         ┌───────────────────────────┼──────────────────────┐ │
│         │                           │                       │ │
│         ▼                           ▼                       ▼ │
│   ┌──────────┐            ┌──────────┐            ┌──────────┐
│   │  HTML 1  │            │  HTML 2  │            │  HTML 3  │
│   │  +Cache  │            │  +Cache  │            │  +Cache  │
│   └────┬─────┘            └────┬─────┘            └────┬─────┘
│        │                       │                       │
│        └───────────────────────┼───────────────────────┘
│                                │
│                                ▼
│                        ┌──────────────┐
│                        │   Assemble   │
│                        │   & Merge    │
│                        │   Complete    │
│                        │   HTML       │
│                        └──────────────┘
└──────────────────────────────────────────────────────────────┘
```

</div>

---

## Tech Stack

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
    <span class="tech-tag">🧠 Ollama (Optional)</span>
</div>

---

## Configuration

### Configuration Structure

| Config | Description | Default |
|--------|-------------|---------|
| `llm.provider` | LLM Provider (api/ollama) | api |
| `llm.api.api_key` | DeepSeek API Key | - |
| `llm.api.model` | Model Name | deepseek-chat |
| `llm.api.max_tokens` | Max Output Tokens | 4096 |
| `agent.max_iterations` | Max Iterations | 3 |
| `agent.convergence_threshold` | Convergence Threshold | 0.92 |
| `agent.page_chunk_size` | Chunk Size | 3 |
| `document.extract_images` | Extract Images | true |
| `document.extract_tables` | Extract Tables | true |
| `web.port` | Web Service Port | 8767 |

### Environment Variables

| Variable | Description |
|----------|-------------|
| `DEEPSEEK_API_KEY` | DeepSeek API Key (alternative to config) |
| `DASHSCOPE_API_KEY` | Alibaba Cloud Vision API Key |

---

## Project Structure

```
document-rebuild/
├── agent/                    # Core agent modules
│   ├── core.py              # Main orchestrator
│   ├── html_builder.py      # HTML builder
│   ├── comparator.py        # Quality evaluation
│   ├── universal_parser.py   # Document parsing
│   ├── skill_manager.py     # Skill management
│   ├── llm_adapter.py       # LLM adapter
│   └── performance_optimizer.py  # Performance optimization
│
├── web/                      # Web service
│   ├── app.py               # FastAPI application
│   └── static/             # Frontend resources
│       ├── index.html       # Main page
│       ├── app.js           # Frontend logic
│       └── style.css        # Styles
│
├── skills/                   # Skills storage
│   └── core/                # Core skills
│
├── output/                   # Output directory
│   └── uploads/             # Uploaded files
│
├── config.yaml              # Configuration file
├── main.py                  # Entry file
└── requirements.txt         # Dependencies
```

---

<div class="card">
<strong>📝 License</strong><br>
This project is open source under MIT License. See <code>LICENSE</code> file for details.
</div>

</div>
</body>
</html>
