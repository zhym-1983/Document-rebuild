<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document Rebuild - User Manual</title>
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
            --danger: #ef4444;
            --danger-light: #fee2e2;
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
        .container { max-width: 900px; margin: 0 auto; }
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
        .step {
            display: flex;
            gap: 16px;
            margin: 20px 0;
            padding: 16px;
            background: var(--card-bg);
            border-radius: 12px;
            border: 1px solid var(--border);
        }
        .step-num {
            width: 40px;
            height: 40px;
            background: var(--primary);
            color: white;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            flex-shrink: 0;
        }
        .step-content { flex: 1; }
        .step-title { font-weight: 600; margin-bottom: 8px; }
        .tip {
            background: var(--primary-light);
            border-left: 4px solid var(--primary);
            padding: 16px;
            border-radius: 0 8px 8px 0;
            margin: 16px 0;
        }
        .warning {
            background: var(--warning-light);
            border-left: 4px solid var(--warning);
            padding: 16px;
            border-radius: 0 8px 8px 0;
            margin: 16px 0;
        }
        .danger {
            background: var(--danger-light);
            border-left: 4px solid var(--danger);
            padding: 16px;
            border-radius: 0 8px 8px 0;
            margin: 16px 0;
        }
        .feature-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 16px;
            margin: 20px 0;
        }
        .feature-card {
            background: var(--card-bg);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 20px;
        }
        .feature-icon { font-size: 2em; margin-bottom: 12px; }
        .feature-title { font-weight: 600; margin-bottom: 8px; }
        .feature-desc { color: var(--text-secondary); font-size: 0.95em; }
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
        }
        .shortcut {
            display: inline-block;
            background: var(--code-bg);
            padding: 4px 8px;
            border-radius: 4px;
            font-family: monospace;
            margin: 0 4px;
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
    </style>
</head>
<body>
<div class="container">

# Document Rebuild User Manual
<p class="subtitle">Intelligent Document Format Conversion Tool - From PDF/Office to HTML</p>

---

## Table of Contents

- [Quick Start](#quick-start)
- [Features](#features)
- [Interface Guide](#interface-guide)
- [Using the Editor](#using-the-editor)
- [Configuration](#configuration)
- [FAQ](#faq)

---

## Quick Start

<div class="step">
<div class="step-num">1</div>
<div class="step-content">
<div class="step-title">Install Dependencies</div>

```bash
pip install -r requirements.txt
```

Make sure Python 3.10 or higher is installed.
</div>
</div>

<div class="step">
<div class="step-num">2</div>
<div class="step-content">
<div class="step-title">Configure API Key</div>

Edit the <code>config.yaml</code> file and add your API key:

```yaml
llm:
  api:
    api_key: "your-deepseek-api-key"
    base_url: "https://api.deepseek.com/v1"
```

<div class="tip">💡 <strong>Tip</strong>: You can also set environment variable <code>DEEPSEEK_API_KEY</code></div>
</div>
</div>

<div class="step">
<div class="step-num">3</div>
<div class="step-content">
<div class="step-title">Start Service</div>

```bash
python main.py
```

After the service starts, open your browser and visit <code>http://localhost:8767</code>
</div>
</div>

<div class="step">
<div class="step-num">4</div>
<div class="step-content">
<div class="step-title">Upload and Convert</div>

1. Drag or click to upload a document (supports PDF, Word, Excel, PPT)
2. Set target language (optional)
3. Click "Start Rebuild"
4. Wait for processing to complete, view preview
</div>
</div>

---

## Features

<div class="feature-grid">

<div class="feature-card">
<div class="feature-icon">📄</div>
<div class="feature-title">Multi-format Support</div>
<div class="feature-desc">Supports PDF, Word (DOCX), Excel (XLSX), PowerPoint (PPTX) and other major document formats</div>
</div>

<div class="feature-card">
<div class="feature-icon">🖼</div>
<div class="feature-title">Smart Image Processing</div>
<div class="feature-desc">Automatically identify and extract images from documents, preserving original size and position</div>
</div>

<div class="feature-card">
<div class="feature-icon">📊</div>
<div class="feature-title">Table Extraction</div>
<div class="feature-desc">Accurately identify and convert tables in documents to HTML tables</div>
</div>

<div class="feature-card">
<div class="feature-icon">🌐</div>
<div class="feature-title">Multi-language Conversion</div>
<div class="feature-desc">Supports translating and converting document content to target language (Chinese, English, Japanese, etc.)</div>
</div>

<div class="feature-card">
<div class="feature-icon">🔄</div>
<div class="feature-title">Iterative Optimization</div>
<div class="feature-desc">Automatically evaluate output quality, multiple iterations until satisfactory result is achieved</div>
</div>

<div class="feature-card">
<div class="feature-icon">✏️</div>
<div class="feature-title">Manual Correction</div>
<div class="feature-desc">Built-in HTML editor supports manual adjustments and modifications</div>
</div>

</div>

---

## Interface Guide

<div class="card">

### Main Interface Layout

```
┌────────────────────────────────────────────────────────────┐
│  🔄 Document Rebuild         [Status Indicator]     [Lang] │
├────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 📤 Upload Area                                       │  │
│  │ Drag files or click to upload                        │  │
│  └──────────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────────┤
│  ⚙️ Settings        🌐 Target Language: [Dropdown]        │
├────────────────────────────────────────────────────────────┤
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐         │
│  │ Start Rebuild│ │    Pause   │ │   Interrupt  │         │
│  └─────────────┘ └─────────────┘ └─────────────┘         │
├────────────────────────────────────────────────────────────┤
│  Status Panel                                               │
│  ├── Current State: Parsing / Generating / Evaluating / Done │
│  ├── Iteration: 1/3                                         │
│  ├── Quality Score: Text 0.95 | Structure 0.88 | Style 0.75 │
│  └── Elapsed: 02:34                                         │
├────────────────────────────────────────────────────────────┤
│  Iteration History                                           │
│  ├── Iter 1: 0.82 (Best)                                   │
│  ├── Iter 2: 0.85                                           │
│  └── Iter 3: 0.88                                           │
├────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 🖼 HTML Preview                         [Refresh][New]│  │
│  │                                                       │  │
│  │        (HTML Preview Content)                         │  │
│  │                                                       │  │
│  └──────────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────────┤
│  📝 Logs                                                    │
└────────────────────────────────────────────────────────────┘
```

</div>

---

## Using the Editor

When manual correction is needed, click the **✏️ Edit** button in the top-right corner of the preview area to open the editor.

<div class="card">

### Editor Toolbar

| Button | Function | Shortcut |
|--------|----------|----------|
| 🖼 Insert Image | Upload local image | - |
| 🗑 Delete Selected | Delete selected image/table | Click to select first |
| ↩️ Undo | Undo last operation | <span class="shortcut">Ctrl+Z</span> |
| 💾 Save | Save changes | <span class="shortcut">Ctrl+S</span> |
| ✖ Close | Close editor | <span class="shortcut">Esc</span> |

### Editing Steps

1. **Select element**: Click on image or table to select, blue border appears when selected
2. **Edit text**: Directly modify text content in the editing area
3. **Delete element**: Select element then click "Delete Selected"
4. **Insert image**: Click "Insert Image" to select local image file
5. **Save**: Click "Save" after editing, changes will overwrite original HTML

<div class="warning">⚠️ <strong>Warning</strong>: Saved files cannot be recovered. Please operate with caution.</div>

</div>

---

## Configuration

### Basic Configuration (config.yaml)

| Config | Description | Recommended |
|--------|-------------|------------|
| `llm.provider` | LLM Provider | `api` |
| `llm.api.model` | Model Used | `deepseek-chat` |
| `llm.api.max_tokens` | Max Output Length | `4096` |
| `agent.max_iterations` | Max Iterations | `3-5` |
| `agent.convergence_threshold` | Convergence Threshold | `0.90-0.95` |
| `agent.page_chunk_size` | Pages Per Chunk | `2-4` |
| `document.extract_images` | Extract Images | `true` |
| `document.extract_tables` | Extract Tables | `true` |

### Advanced Configuration

```yaml
# Multi-vision model configuration (optional, for more precise quality assessment)
multi_vision:
  enabled: false  # Set to true to enable vision model assessment
  api_key: "your-vision-api-key"
  model: "qwen3.6-plus"

# Local Ollama configuration (optional)
llm:
  ollama:
    base_url: "http://localhost:11434"
    model: "qwen3.5:9b"
```

---

## FAQ

<div class="card">

### Q: What should I do if API call fails?

**A:** Check the following:
1. Confirm API key is correct and valid
2. Check network connection
3. View error message in logs
4. Confirm API balance is sufficient

</div>

<div class="card">

### Q: Output quality is not satisfactory?

**A:** Try these methods:
1. Increase `max_iterations` value for more iterations
2. Adjust `convergence_threshold` to lower threshold
3. Use editor to manually fix unsatisfactory areas
4. Try different `page_chunk_size` values

</div>

<div class="card">

### Q: Processing is too slow?

**A:** Optimization suggestions:
1. Reduce `page_chunk_size` value (but will increase API calls)
2. Reduce `max_iterations` value
3. Enable `skip_during_iterations: true` to skip vision assessment
4. Use local Ollama model instead of cloud API

</div>

<div class="card">

### Q: How to export results?

**A:** There are several ways:
1. Click "↗" button in preview area to open in new window, then right-click to save
2. Files are saved in `output/` directory, format is `{original_filename}_reconstructed.html`
3. Versions during iteration are saved in `output/iter_{N}_{original_filename}.html`

</div>

---

<div class="tip">

## 💡 Usage Tips

- **Batch Processing**: You can continuously upload multiple files for queued processing
- **Incremental Iteration**: If you're satisfied with an iteration, you can interrupt at any time
- **Skill Learning**: The system learns specific skills for each document type, subsequent same-type documents process faster and better
- **Version Comparison**: You can view different iteration versions through the dropdown and choose the best one

</div>

---

<div class="danger">

## ⚠️ Disclaimer

This tool is for learning and research purposes only. Users should comply with the following terms:

1. **Copyright Compliance**: Please ensure you have legal rights to use the original documents
2. **API Usage**: When using third-party API services, please comply with their Terms of Service and pricing policies
3. **Content Responsibility**: Converted content is the sole responsibility of the user; the system makes no guarantees regarding content accuracy
4. **Open Source License**: This project is open source under MIT license; authors are not liable for any direct or indirect damages caused by using this project

</div>

---

<div class="card">
<strong>📚 More Information</strong>

- Detailed Architecture: See <code>docs/ARCHITECTURE.md</code>
- Full API Documentation: See <code>docs/API.md</code>
- Issue Reporting: Submit GitHub Issue

<br><br>

<strong>🔗 Related Links</strong>
- DeepSeek API：https://platform.deepseek.com/
- GitHub Repository：[Project Address]

</div>

</div>
</body>
</html>
