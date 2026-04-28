# Document Rebuild

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-green.svg)

**AI 驱动的智能文档格式转换工具 - 将 PDF/Office 文档转换为高质量 HTML**

[功能介绍](#功能介绍) • [快速开始](#快速开始) • [使用说明](#使用说明) • [配置](#配置选项) • [API](#api文档)

[English](README-en.md) | 中文

</div>

---

## 功能介绍

Document Rebuild 利用大语言模型智能识别文档结构与排版，将 PDF、Word、Excel、PPT 等格式文档转换为精美的 HTML 页面。支持迭代优化、多语言转换、图片与表格的精确还原。

### 核心特性

| 特性 | 说明 |
|------|------|
| **多格式支持** | PDF、Word、Excel、PowerPoint |
| **智能图片处理** | 自动提取、定位、嵌入图片 |
| **表格转换** | 保留原始表格结构和样式 |
| **多语言转换** | 支持中、英、日、韩等语言的文档翻译与重构 |
| **迭代优化** | 自动质量评估与多轮改进，达到满意效果后收敛 |
| **人工修正** | 内置 HTML 编辑器，支持手动调整与图片插入 |
| **自适配字体** | 根据目标语言自动选择合适字体，避免乱码 |

### 质量评估

系统从三个维度自动评估输出质量：
- **文本相似度**：检查内容还原程度
- **结构完整性**：检测标题、列表、段落、表格、图片等元素
- **样式一致性**：评估视觉呈现与排版的还原效果

---

## 快速开始

### 环境要求

- Python 3.10+
- 兼容 OpenAI API 的大语言模型服务（如 DeepSeek、OpenAI 等）

### 安装

```bash
git clone https://github.com/yourusername/document-rebuild.git
cd document-rebuild

pip install -r requirements.txt
```

### 配置

复制配置模板并编辑：

```bash
cp config.example.yaml config.yaml
```

编辑 `config.yaml`，设置你的 API 密钥：

```yaml
llm:
  provider: api
  api:
    api_key: "your-api-key-here"   # 替换为你的 API Key
    base_url: "https://api.deepseek.com/v1"
    model: "deepseek-chat"
```

> 💡 **推荐模型**：经测试，**DeepSeek-v4** 在翻译准确度和指令遵循性方面表现最优，建议作为主模型使用。若使用 DeepSeek，可将 `model` 设为 `"deepseek-chat"`（对应 v4 版本）。

也可以通过环境变量配置：

```bash
set DEEPSEEK_API_KEY=your-api-key
# 或使用 .env 文件
```

### 运行

```bash
python main.py
```

打开浏览器访问 [http://localhost:8767](http://localhost:8767)

---

## 使用说明

### 基本操作

1. **上传文档**：拖拽或点击上传 PDF/Word/Excel/PPT 文件
2. **选择语言**（可选）：选择目标翻译语言
3. **开始重构**：点击按钮启动 AI 转换
4. **查看结果**：实时预览生成的 HTML
5. **人工修正**：使用内置编辑器手动调整
6. **保存导出**：下载最终结果

### 迭代优化

系统默认进行多轮迭代优化：

```
第 1 轮 → 基础 HTML 生成
第 2 轮 → 质量评估 + 针对性改进
第 3 轮 → 进一步优化，直到满足质量标准
```

当质量评分达到收敛阈值（默认 0.92）时自动停止。

### 编辑器功能

- **编辑 HTML**：直接修改源代码
- **插入图片**：上传本地图片到 HTML
- **删除元素**：选中图片/表格后移除
- **撤销**：支持多步撤销（Ctrl+Z）
- **保存**：覆盖保存修改

---

## 配置选项

### 基础配置

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `llm.provider` | `api` | LLM 提供商：`api`（远程）或 `ollama`（本地） |
| `llm.api.api_key` | - | API 密钥（也可通过环境变量设置） |
| `llm.api.base_url` | `https://api.deepseek.com/v1` | API 地址 |
| `llm.api.model` | `deepseek-chat` | 模型名称 |
| `max_iterations` | `3` | 最大迭代次数 |
| `convergence_threshold` | `0.92` | 质量收敛阈值（0-1） |
| `page_chunk_size` | `3` | 每块处理的页数 |

### 高级配置

```yaml
# 多模态视觉模型（可选，用于更精确的质量评估）
multi_vision:
  enabled: false
  api_key: "your-vision-api-key"

# 本地模型（可选）
llm:
  provider: ollama
  ollama:
    base_url: "http://localhost:11434"
    model: "qwen3.5:9b"
```

完整配置选项请参考 [config.example.yaml](config.example.yaml)。

---

## 项目结构

```
document-rebuild/
├── agent/                    # 核心引擎
│   ├── core.py              # 主调度器
│   ├── html_builder.py      # HTML 构建器
│   ├── comparator.py        # 质量评估比较器
│   ├── universal_parser.py  # 文档解析器
│   ├── output_converter.py  # 输出转换（PDF/DOCX/HTML）
│   ├── skill_manager.py     # 技能进化管理器
│   ├── llm_adapter.py       # LLM API 适配器
│   ├── multi_model.py       # 多模态模型适配
│   └── tool_registry.py     # 工具注册表
├── web/                      # Web 界面
│   ├── app.py               # FastAPI 应用
│   └── static/              # 前端静态文件
├── docs/                     # 文档
├── main.py                   # 入口文件
├── config.example.yaml       # 配置模板
├── config.yaml               # 本地配置（已加入 .gitignore）
└── requirements.txt          # Python 依赖
```

---

## API 文档

### WebSocket 状态推送

连接 WebSocket 获取实时处理状态：

```
ws://localhost:8767/ws/{task_id}
```

### REST API

**提交任务**：
```bash
curl -X POST http://localhost:8767/upload \
  -F "file=@document.pdf" \
  -F "target_language=zh" \
  -F "config=@config.yaml"
```

---

## 法律与合规

### 知识产权声明

使用本工具处理文档前，请确保您拥有该文档的合法使用权或已获得权利人的明确授权。本工具仅作为技术辅助手段，使用者须自行承担因文档使用产生的全部法律责任。

### API 服务合规

使用第三方大语言模型 API 时，请严格遵守相应平台的服务条款、使用政策及计费规则。API 密钥属于敏感信息，请妥善保管，避免泄露。

---

## 许可

[MIT License](LICENSE) © 2026 Document Rebuild
