<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Document Rebuild - 用户手册</title>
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
        .container {
            max-width: 900px;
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
        .toc a {
            color: var(--primary);
            text-decoration: none;
            display: block;
            padding: 6px 0;
        }
        .toc a:hover { text-decoration: underline; }
    </style>
</head>
<body>
<div class="container">

# Document Rebuild 用户手册
<p class="subtitle">智能文档格式转换工具 - 从 PDF/Office 到 HTML</p>

---

## 目录

- [快速开始](#快速开始)
- [功能说明](#功能说明)
- [界面介绍](#界面介绍)
- [编辑器使用](#编辑器使用)
- [配置说明](#配置说明)
- [常见问题](#常见问题)

---

## 快速开始

<div class="step">
<div class="step-num">1</div>
<div class="step-content">
<div class="step-title">安装依赖</div>

```bash
pip install -r requirements.txt
```

确保已安装 Python 3.10 或更高版本。
</div>
</div>

<div class="step">
<div class="step-num">2</div>
<div class="step-content">
<div class="step-title">配置 API 密钥</div>

编辑 <code>config.yaml</code> 文件，填入你的 API 密钥：

```yaml
llm:
  api:
    api_key: "your-deepseek-api-key"
    base_url: "https://api.deepseek.com/v1"
```

<div class="tip">💡 <strong>提示</strong>：你也可以设置环境变量 <code>DEEPSEEK_API_KEY</code></div>
</div>
</div>

<div class="step">
<div class="step-num">3</div>
<div class="step-content">
<div class="step-title">启动服务</div>

```bash
python main.py
```

服务启动后，打开浏览器访问 <code>http://localhost:8767</code>
</div>
</div>

<div class="step">
<div class="step-num">4</div>
<div class="step-content">
<div class="step-title">上传并转换</div>

1. 拖拽或点击上传文档（支持 PDF、Word、Excel、PPT）
2. 设置目标语言（可选）
3. 点击「开始重构」
4. 等待处理完成，查看预览
</div>
</div>

---

## 功能说明

<div class="feature-grid">

<div class="feature-card">
<div class="feature-icon">📄</div>
<div class="feature-title">多格式支持</div>
<div class="feature-desc">支持 PDF、Word (DOCX)、Excel (XLSX)、PowerPoint (PPTX) 等主流文档格式</div>
</div>

<div class="feature-card">
<div class="feature-icon">🖼</div>
<div class="feature-title">智能图片处理</div>
<div class="feature-desc">自动识别并提取文档中的图片，保留原始尺寸和位置</div>
</div>

<div class="feature-card">
<div class="feature-icon">📊</div>
<div class="feature-title">表格提取</div>
<div class="feature-desc">准确识别并转换文档中的表格为 HTML 表格</div>
</div>

<div class="feature-card">
<div class="feature-icon">🌐</div>
<div class="feature-title">多语言转换</div>
<div class="feature-desc">支持将文档内容翻译并转换为目标语言（中文、英文、日文等）</div>
</div>

<div class="feature-card">
<div class="feature-icon">🔄</div>
<div class="feature-title">迭代优化</div>
<div class="feature-desc">自动评估输出质量，多轮迭代直到达到满意效果</div>
</div>

<div class="feature-card">
<div class="feature-icon">✏️</div>
<div class="feature-title">人工修正</div>
<div class="feature-desc">内置 HTML 编辑器，支持手动调整和修改</div>
</div>

</div>

---

## 界面介绍

<div class="card">

### 主界面布局

```
┌────────────────────────────────────────────────────────────┐
│  🔄 Document Rebuild                      [状态指示器]     │
├────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 📤 上传区域                                          │  │
│  │ 拖拽文件或点击上传                                    │  │
│  └──────────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────────┤
│  ⚙️ 设置        🌐 目标语言: [下拉选择]                    │
├────────────────────────────────────────────────────────────┤
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐        │
│  │  开始重构    │ │    暂停     │ │    中断     │        │
│  └─────────────┘ └─────────────┘ └─────────────┘        │
├────────────────────────────────────────────────────────────┤
│  状态面板                                                   │
│  ├── 当前状态: 解析文档 / 生成HTML / 比较评分 / 完成       │
│  ├── 迭代进度: 1/3                                         │
│  ├── 质量分数: 文本 0.95 | 结构 0.88 | 样式 0.75          │
│  └── 用时: 02:34                                          │
├────────────────────────────────────────────────────────────┤
│  迭代历史                                                   │
│  ├── Iter 1: 0.82 (最优)                                   │
│  ├── Iter 2: 0.85                                          │
│  └── Iter 3: 0.88                                          │
├────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────────────┐  │
│  │ 🖼 HTML预览                            [刷新][新窗口] │  │
│  │                                                      │  │
│  │        (HTML 预览内容)                                │  │
│  │                                                      │  │
│  └──────────────────────────────────────────────────────┘  │
├────────────────────────────────────────────────────────────┤
│  📝 运行日志                                               │
└────────────────────────────────────────────────────────────┘
```

</div>

---

## 编辑器使用

当需要手动修正时，点击预览区右上角的 **✏️ 编辑** 按钮打开编辑器。

<div class="card">

### 编辑器工具栏

| 按钮 | 功能 | 快捷操作 |
|------|------|----------|
| 🖼 插入图片 | 从本地上传图片 | - |
| 🗑 删除选中 | 删除选中的图片或表格 | 先点击选中 |
| ↩️ 撤销 | 撤销上次操作 | <span class="shortcut">Ctrl+Z</span> |
| 💾 保存 | 保存修改 | <span class="shortcut">Ctrl+S</span> |
| ✖ 关闭 | 关闭编辑器 | <span class="shortcut">Esc</span> |

### 编辑步骤

1. **选择元素**：直接点击要编辑的图片或表格，选中后显示蓝色边框
2. **编辑文字**：直接在编辑区域修改文本内容
3. **删除元素**：选中元素后点击「删除选中」按钮
4. **插入图片**：点击「插入图片」选择本地图片文件
5. **保存**：编辑完成后点击「保存」，修改会覆盖原 HTML

<div class="warning">⚠️ <strong>注意</strong>：保存后无法恢复原版本，请谨慎操作</div>

</div>

---

## 配置说明

### 基础配置 (config.yaml)

| 配置项 | 说明 | 推荐值 |
|--------|------|--------|
| `llm.provider` | LLM 提供商 | `api` |
| `llm.api.model` | 使用的模型 | `deepseek-chat` |
| `llm.api.max_tokens` | 最大输出长度 | `4096` |
| `agent.max_iterations` | 最大迭代次数 | `3-5` |
| `agent.convergence_threshold` | 收敛阈值 | `0.90-0.95` |
| `agent.page_chunk_size` | 每块页数 | `2-4` |
| `document.extract_images` | 提取图片 | `true` |
| `document.extract_tables` | 提取表格 | `true` |

### 高级配置

```yaml
# 多视觉模型配置（可选，用于更精确的质量评估）
multi_vision:
  enabled: false  # 设为 true 可启用视觉模型评估
  api_key: "your-vision-api-key"
  model: "qwen3.6-plus"

# 本地 Ollama 配置（可选）
llm:
  ollama:
    base_url: "http://localhost:11434"
    model: "qwen3.5:9b"
```

---

## 常见问题

<div class="card">

### Q: API 调用失败怎么办？

**A:** 检查以下几点：
1. 确认 API 密钥正确且有效
2. 检查网络连接
3. 查看日志中的错误信息
4. 确认 API 余额充足

</div>

<div class="card">

### Q: 生成质量不理想？

**A:** 可以尝试以下方法：
1. 增加 `max_iterations` 值进行更多迭代
2. 调整 `convergence_threshold` 降低阈值
3. 使用编辑器手动修正不满意的区域
4. 尝试不同的 `page_chunk_size` 值

</div>

<div class="card">

### Q: 处理速度太慢？

**A:** 优化建议：
1. 减少 `page_chunk_size` 值（但会增加 API 调用次数）
2. 降低 `max_iterations` 值
3. 启用 `skip_during_iterations: true` 跳过视觉评估
4. 使用本地 Ollama 模型替代云端 API

</div>

<div class="card">

### Q: 如何导出结果？

**A:** 有以下几种方式：
1. 点击预览区的「↗」按钮在新窗口打开，然后右键保存
2. 文件保存在 `output/` 目录下，格式为 `{原文件名}_reconstructed.html`
3. 迭代过程中的版本保存在 `output/iter_{N}_{原文件名}.html`

</div>

---

<div class="tip">

## 💡 使用技巧

- **批量处理**：可以连续上传多个文件排队处理
- **增量迭代**：如果对某次迭代满意，可以随时中断
- **技能学习**：系统会为每种文档类型学习专属技能，后续同类型文档处理更快更好
- **版本对比**：可以通过下拉框查看不同迭代版本，选择最佳版本

</div>

---

<div class="danger">

## ⚠️ 免责声明

本工具仅供学习和研究使用。使用者应遵守以下条款：

1. **版权合规**：请确保对原始文档拥有合法的使用权限
2. **API 使用**：使用第三方 API 服务时，请遵守其服务条款和定价政策
3. **内容责任**：转换后的内容由使用者自行负责，系统不对内容准确性做任何保证
4. **开源许可**：本项目基于 MIT 许可证开源，作者不对使用本项目造成的任何直接或间接损失承担责任

</div>

---

<div class="card">
<strong>📚 更多信息</strong>

- 详细架构设计：查看 <code>docs/ARCHITECTURE.md</code>
- 完整 API 文档：查看 <code>docs/API.md</code>
- 问题反馈：提交 GitHub Issue

<br><br>

<strong>🔗 相关链接</strong>
- DeepSeek API：https://platform.deepseek.com/
- GitHub 仓库：[项目地址]

</div>

</div>
</body>
</html>
