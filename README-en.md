# Document Rebuild

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-green.svg)

**AI-Powered Intelligent Document Format Conversion - Convert PDF/Office to High-Quality HTML**

[Features](#features) • [Quick Start](#quick-start) • [Usage](#usage) • [Configuration](#configuration) • [API](#api-documentation)

English | [中文](README.md)

</div>

---

## Features

Document Rebuild leverages Large Language Models to intelligently recognize document structure and layout, converting PDF, Word, Excel, PPT and other formats into beautifully rendered HTML pages. It supports iterative optimization, multi-language conversion, and precise reconstruction of images and tables.

### Core Capabilities

| Feature | Description |
|---------|-------------|
| **Multi-format Support** | PDF, Word, Excel, PowerPoint |
| **Smart Image Processing** | Auto extract, position, and embed images |
| **Table Conversion** | Preserve original table structure and styling |
| **Multi-language** | Supports document translation and reconstruction in Chinese, English, Japanese, Korean, and more |
| **Iterative Optimization** | Automatic quality evaluation with multi-round improvements until convergence |
| **Manual Editing** | Built-in HTML editor for manual adjustments and image insertion |
| **Adaptive Fonts** | Automatically selects appropriate fonts based on target language to prevent rendering issues |

### Quality Assessment

The system evaluates output quality across three dimensions:
- **Text Similarity**: Measures content fidelity
- **Structural Integrity**: Detects headings, lists, paragraphs, tables, images, and other elements
- **Style Consistency**: Evaluates visual presentation and layout fidelity

---

## Quick Start

### Prerequisites

- Python 3.10+
- LLM service with OpenAI-compatible API (e.g., DeepSeek, OpenAI, etc.)

### Installation

```bash
git clone https://github.com/yourusername/document-rebuild.git
cd document-rebuild

pip install -r requirements.txt
```

### Configuration

Copy the configuration template and edit it:

```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml` to set your API key:

```yaml
llm:
  provider: api
  api:
    api_key: "your-api-key-here"   # Replace with your API Key
    base_url: "https://api.deepseek.com/v1"
    model: "deepseek-chat"
```

> 💡 **Recommended Model**: Based on testing, **DeepSeek-v4** delivers the best performance in translation accuracy and instruction following. We recommend using it as the primary model. When using DeepSeek, set `model` to `"deepseek-chat"` (which maps to the v4 version).

Or configure via environment variable:

```bash
set DEEPSEEK_API_KEY=your-api-key
# Or use a .env file
```

### Run

```bash
python main.py
```

Open your browser and visit [http://localhost:8767](http://localhost:8767)

---

## Usage

### Basic Operations

1. **Upload Document**: Drag or click to upload PDF/Word/Excel/PPT files
2. **Select Language** (optional): Choose target translation language
3. **Start Rebuild**: Click the button to start AI conversion
4. **View Results**: Real-time preview of generated HTML
5. **Manual Correction**: Use the built-in editor for manual adjustments
6. **Save Export**: Download the final result

### Iterative Optimization

The system performs multiple rounds of iterative optimization by default:

```
Round 1 → Base HTML generation
Round 2 → Quality evaluation + targeted improvements
Round 3 → Further optimization until quality standards are met
```

The process stops automatically when the quality score reaches the convergence threshold (default: 0.92).

### Editor Features

- **Edit HTML**: Directly modify the source code
- **Insert Image**: Upload local images into the HTML
- **Delete Element**: Select and remove images/tables
- **Undo**: Multi-step undo support (Ctrl+Z)
- **Save**: Overwrite and save modifications

---

## Configuration

### Basic Options

| Parameter | Default | Description |
|-----------|---------|-------------|
| `llm.provider` | `api` | LLM provider: `api` (remote) or `ollama` (local) |
| `llm.api.api_key` | - | API key (can also be set via environment variable) |
| `llm.api.base_url` | `https://api.deepseek.com/v1` | API endpoint URL |
| `llm.api.model` | `deepseek-chat` | Model name |
| `max_iterations` | `3` | Maximum iterations |
| `convergence_threshold` | `0.92` | Quality convergence threshold (0-1) |
| `page_chunk_size` | `3` | Pages per chunk |

### Advanced Configuration

```yaml
# Vision model (optional, for more precise quality assessment)
multi_vision:
  enabled: false
  api_key: "your-vision-api-key"

# Local model (optional)
llm:
  provider: ollama
  ollama:
    base_url: "http://localhost:11434"
    model: "qwen3.5:9b"
```

For complete configuration options, refer to [config.example.yaml](config.example.yaml).

---

## Project Structure

```
document-rebuild/
├── agent/                    # Core engine
│   ├── core.py              # Main orchestrator
│   ├── html_builder.py      # HTML builder
│   ├── comparator.py        # Quality evaluation comparator
│   ├── universal_parser.py  # Document parser
│   ├── output_converter.py  # Output converter (PDF/DOCX/HTML)
│   ├── skill_manager.py     # Skill evolution manager
│   ├── llm_adapter.py       # LLM API adapter
│   ├── multi_model.py       # Multi-modal model adapter
│   └── tool_registry.py     # Tool registry
├── web/                      # Web interface
│   ├── app.py               # FastAPI application
│   └── static/              # Frontend static files
├── docs/                     # Documentation
├── main.py                   # Entry point
├── config.example.yaml       # Configuration template
├── config.yaml               # Local config (in .gitignore)
└── requirements.txt          # Python dependencies
```

---

## API Documentation

### WebSocket Status Push

Connect to WebSocket for real-time processing status:

```
ws://localhost:8767/ws/{task_id}
```

### REST API

**Submit a task**:
```bash
curl -X POST http://localhost:8767/upload \
  -F "file=@document.pdf" \
  -F "target_language=en" \
  -F "config=@config.yaml"
```

---

## Legal & Compliance

### Intellectual Property

Before processing any document with this tool, please ensure you have the legal right to use the document or have obtained explicit authorization from the rights holder. This tool serves solely as a technical aid; users bear full legal responsibility for any consequences arising from document usage.

### API Service Compliance

When using third-party LLM APIs, please strictly comply with the respective platform's Terms of Service, usage policies, and billing rules. API keys are sensitive information — keep them secure and avoid disclosure.

---

## License

[MIT License](LICENSE) © 2026 Document Rebuild
