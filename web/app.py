from __future__ import annotations

import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any

# 添加项目根目录到Python路径
sys.path.append(str(Path(__file__).parent.parent))

import httpx
import yaml
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse

from agent.core import DocumentRebuildAgent, AgentState
from agent.llm_adapter import OpenAILLM, OllamaLLM
from agent.output_converter import OutputConverter

from fastapi.middleware.cors import CORSMiddleware

logger = logging.getLogger(__name__)


class WebApp:
    def __init__(self, config: dict):
        self.config = config
        self.app = FastAPI(title="Document Rebuild Agent", version="1.0.0")
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        self.agent: DocumentRebuildAgent | None = None
        self._agent_task: asyncio.Task | None = None
        self._websockets: list[WebSocket] = []
        self._setup_routes()

    def _setup_routes(self):
        self.app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")

        @self.app.get("/api/health")
        async def health_check():
            return {
                "status": "healthy",
                "version": "1.0.0",
                "agent_state": self.agent.status.state.value if self.agent else "idle",
            }

        @self.app.get("/", response_class=HTMLResponse)
        async def index():
            static_dir = Path(__file__).parent / "static"
            html_file = static_dir / "index.html"
            return HTMLResponse(content=html_file.read_text(encoding="utf-8"))

        @self.app.post("/api/start")
        async def start_task(body: dict):
            pdf_path = body.get("pdf_path", "")
            task_description = body.get("task_description", "")
            target_language = body.get("target_language", "")
            task_config = body.get("task_config", {})
            logger.info(f"Start task: target_language='{target_language}', task_config keys={list(task_config.keys())}")
            logger.info(f"Start task: output config in task_config = {task_config.get('output', 'NOT FOUND')}")

            if self.agent and self.agent.status.state not in (
                AgentState.IDLE,
                AgentState.CONVERGED,
                AgentState.COMPLETED,
                AgentState.INTERRUPTED,
                AgentState.ERROR,
            ):
                raise HTTPException(status_code=400, detail="Agent is already running")

            resolved_path = Path(pdf_path)
            if not resolved_path.is_absolute():
                resolved_path = Path(__file__).parent.parent / pdf_path
            if not resolved_path.exists():
                raise HTTPException(status_code=404, detail=f"File not found: {pdf_path}")

            merged_config = {**self.config}
            for section, values in task_config.items():
                if section in merged_config and isinstance(merged_config[section], dict) and isinstance(values, dict):
                    merged_section = {**merged_config[section]}
                    for key, value in values.items():
                        if value not in ["", None] or key not in merged_section:
                            merged_section[key] = value
                    merged_config[section] = merged_section
                else:
                    merged_config[section] = values

            logger.info(f"Merged config multi_vision.skip_during_iterations={merged_config.get('multi_vision', {}).get('skip_during_iterations')}")
            logger.info(f"Merged config agent.use_hybrid_mode={merged_config.get('agent', {}).get('use_hybrid_mode')}")
            logger.info(f"Merged config output.format={merged_config.get('output', {}).get('format')}")
            logger.info(f"Original config output={self.config.get('output', {})}")

            self.agent = DocumentRebuildAgent(
                config=merged_config,
                task_description=task_description,
                target_language=target_language,
            )
            self.agent.on_status_update(self._broadcast_status)
            self._agent_task = asyncio.create_task(self._run_agent(pdf_path))
            return {
                "status": "started",
                "file_path": pdf_path,
                "task_description": task_description,
                "target_language": target_language,
            }

        @self.app.post("/api/upload")
        async def upload_file(file: UploadFile = File(...)):
            allowed_extensions = [".pdf", ".docx", ".xlsx", ".pptx"]
            if not any(file.filename.lower().endswith(ext) for ext in allowed_extensions):
                raise HTTPException(
                    status_code=400, 
                    detail=f"Only these file types are accepted: {', '.join(allowed_extensions)}"
                )

            upload_dir = Path(__file__).parent.parent / "output" / "uploads"
            upload_dir.mkdir(parents=True, exist_ok=True)
            file_path = upload_dir / file.filename

            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)

            return {"filename": file.filename, "path": str(file_path), "size": len(content)}

        @self.app.post("/api/pause")
        async def pause_agent():
            if self.agent:
                self.agent.pause()
                return {"status": "paused"}
            raise HTTPException(status_code=400, detail="No agent running")

        @self.app.post("/api/resume")
        async def resume_agent():
            if self.agent:
                self.agent.resume()
                return {"status": "resumed"}
            raise HTTPException(status_code=400, detail="No agent running")

        @self.app.post("/api/interrupt")
        async def interrupt_agent():
            if self.agent:
                self.agent.interrupt()
                if self._agent_task:
                    self._agent_task.cancel()
                    self._agent_task = None
                return {"status": "interrupted"}
            raise HTTPException(status_code=400, detail="No agent running")

        @self.app.get("/api/status")
        async def get_status():
            if self.agent:
                return self.agent.get_status_dict()
            return {"state": "idle", "message": "No agent initialized"}

        @self.app.get("/api/config")
        async def get_config():
            config_path = Path(__file__).parent.parent / "config.yaml"
            if config_path.exists():
                with open(config_path, "r", encoding="utf-8") as f:
                    return yaml.safe_load(f) or {}
            return {}

        @self.app.put("/api/config")
        async def update_config(config: dict):
            config_path = Path(__file__).parent.parent / "config.yaml"
            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config, f, default_flow_style=False, allow_unicode=True)

            self.config.update(config)
            logger.info("Configuration updated from web UI")
            return {"status": "updated"}

        @self.app.post("/api/config/test-connection")
        async def test_llm_connection(body: dict | None = Body(default=None)):
            test_config = body or {}
            provider = test_config.get("provider", "")

            try:
                if provider == "ollama":
                    base_url = test_config.get("base_url", "http://localhost:11434")
                    model = test_config.get("model", "")
                    async with httpx.AsyncClient(timeout=10.0) as client:
                        resp = await client.get(f"{base_url}/api/tags")
                        if resp.status_code != 200:
                            return {
                                "success": False,
                                "error": f"Ollama服务连接失败 ({resp.status_code}): {resp.text[:200]}",
                            }
                        models_data = resp.json().get("models", [])
                        models = [m["name"] for m in models_data]
                        has_model = model in models if model else True

                        if models:
                            test_model = model if model else models[0]
                            test_resp = await client.post(
                                f"{base_url}/api/generate",
                                json={"model": test_model, "prompt": "hi", "stream": False},
                                timeout=30.0,
                            )
                            if test_resp.status_code == 200:
                                result = test_resp.json()
                                return {
                                    "success": True,
                                    "provider": "ollama",
                                    "models": models,
                                    "test_model": test_model,
                                    "response_preview": result.get("response", "")[:100],
                                    "has_requested_model": has_model,
                                }
                            else:
                                return {
                                    "success": False,
                                    "error": f"模型测试失败: {test_resp.status_code}",
                                    "models": models,
                                    "has_requested_model": has_model,
                                }
                        return {
                            "success": False,
                            "error": "Ollama已连接但未发现可用模型。请先运行 ollama pull <model>",
                            "models": [],
                        }

                elif provider == "api":
                    base_url = test_config.get("base_url", "").rstrip("/")
                    api_key = test_config.get("api_key", "")
                    model = test_config.get("model", "")

                    if not api_key:
                        return {"success": False, "error": "API Key 未填写"}
                    if not base_url:
                        return {"success": False, "error": "Base URL 未填写"}

                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    }

                    async with httpx.AsyncClient(timeout=30.0) as client:
                        chat_resp = await client.post(
                            f"{base_url}/chat/completions",
                            headers=headers,
                            json={
                                "model": model or "MiniMax-M2.7-highspeed",
                                "messages": [{"role": "user", "content": "hi"}],
                                "max_tokens": 20,
                            },
                            timeout=60.0,
                        )
                        if chat_resp.status_code == 200:
                            data = chat_resp.json()
                            preview = (
                                data.get("choices", [{}])[0]
                                .get("message", {})
                                .get("content", "")[:100]
                            )
                            return {
                                "success": True,
                                "provider": "api",
                                "models": [model or "MiniMax-M2.7-highspeed"],
                                "test_model": model or "MiniMax-M2.7-highspeed",
                                "response_preview": preview,
                            }
                        else:
                            return {
                                "success": False,
                                "error": f"Chat测试失败 ({chat_resp.status_code}): {chat_resp.text[:300]}",
                                "models": [],
                            }

                elif provider == "vision":
                    base_url = test_config.get("base_url", "").rstrip("/")
                    api_key = test_config.get("api_key", "")
                    model = test_config.get("model", "") or "qwen-vl-plus"

                    if not api_key:
                        return {"success": False, "error": "视觉模型 API Key 未填写"}
                    if not base_url:
                        return {"success": False, "error": "视觉模型 Base URL 未填写"}

                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    }

                    async with httpx.AsyncClient(timeout=60.0) as client:
                        chat_resp = await client.post(
                            f"{base_url}/chat/completions",
                            headers=headers,
                            json={
                                "model": model,
                                "messages": [{"role": "user", "content": "Hi, respond with just 'OK' to test connection."}],
                                "max_tokens": 20,
                            },
                            timeout=60.0,
                        )
                        if chat_resp.status_code == 200:
                            data = chat_resp.json()
                            preview = (
                                data.get("choices", [{}])[0]
                                .get("message", {})
                                .get("content", "")[:100]
                            )
                            return {
                                "success": True,
                                "provider": "vision",
                                "models": [model],
                                "test_model": model,
                                "response_preview": preview,
                            }
                        else:
                            error_text = chat_resp.text[:300]
                            logger.warning(f"Vision model test failed: {chat_resp.status_code} - {error_text}")
                            return {
                                "success": False,
                                "error": f"视觉模型测试失败 ({chat_resp.status_code}): {error_text}",
                                "models": [],
                            }

                else:
                    return {"success": False, "error": f"未知提供商: {provider}"}

            except httpx.ConnectError:
                return {"success": False, "error": f"无法连接到 {provider} 服务端，请检查地址是否正确"}
            except httpx.TimeoutException:
                return {"success": False, "error": "连接超时，请检查网络或服务状态"}
            except Exception as e:
                logger.error(f"Connection test error: {e}", exc_info=True)
                return {"success": False, "error": str(e)}

        @self.app.get("/api/ollama/models")
        async def get_ollama_models():
            config = self.config.get("llm", {}).get("ollama", {})
            base_url = config.get("base_url", "http://localhost:11434")
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(f"{base_url}/api/tags")
                    if resp.status_code == 200:
                        models = [m["name"] for m in resp.json().get("models", [])]
                        return {"models": models}
                    return {"models": [], "error": f"Ollama未响应 ({resp.status_code})"}
            except Exception as e:
                return {"models": [], "error": str(e)}

        @self.app.get("/api/html")
        async def get_html(iteration: int = -1):
            if self.agent:
                if iteration == -1:
                    html = self.agent.status.current_html
                    if html:
                        return {"html": html, "iteration": "latest"}
                if iteration == 0:
                    html = self.agent.status.best_html or self.agent.status.current_html
                    if html:
                        return {"html": html, "iteration": "best"}

            output_dir = Path(__file__).parent.parent / self.config.get("output", {}).get("dir", "output")

            if self.agent and iteration > 0:
                raw_name = self.agent.status.pdf_filename
                stem = Path(raw_name).stem
                path = output_dir / f"iter_{iteration}_{stem}.html"
                if path.exists():
                    return {"html": path.read_text(encoding="utf-8"), "iteration": iteration}

                reconstructed = output_dir / f"{stem}_reconstructed.html"
                if reconstructed.exists():
                    return {"html": reconstructed.read_text(encoding="utf-8"), "iteration": "final"}

                return {"html": "", "iteration": "none", "message": f"No HTML available for iteration {iteration} of {stem}"}

            if not self.agent:
                html_files = list(output_dir.glob("iter_*_*.html"))
                if not html_files:
                    return {"html": "", "iteration": "none", "message": "No HTML available yet"}
                filename = html_files[0].stem
                filename = filename.split("_", 2)[-1]
                path = output_dir / f"iter_{iteration}_{filename}.html"
                if path.exists():
                    return {"html": path.read_text(encoding="utf-8"), "iteration": iteration}

            return {"html": "", "iteration": "none", "message": "No HTML available for this iteration"}

        @self.app.get("/api/pdf/{pdf_path:path}")
        async def get_pdf(pdf_path: str):
            from starlette.responses import Response
            import base64
            
            full_path = Path(pdf_path)
            if not full_path.exists():
                upload_dir = Path(__file__).parent.parent / "output" / "uploads"
                full_path = upload_dir / Path(pdf_path).name
            
            if not full_path.exists():
                raise HTTPException(status_code=404, detail="PDF not found")
            
            return Response(
                content=full_path.read_bytes(),
                media_type="application/pdf",
                headers={"Content-Disposition": f"inline; filename={full_path.name}"}
            )

        @self.app.post("/api/save-edited-html")
        async def save_edited_html(body: dict):
            html = body.get("html", "")
            iteration = body.get("iteration", "-1")
            
            output_dir = Path(__file__).parent.parent / self.config.get("output", {}).get("dir", "output")
            output_dir.mkdir(parents=True, exist_ok=True)
            
            if self.agent and self.agent.status.current_html_path:
                output_path = Path(self.agent.status.current_html_path)
            else:
                html_files = list(output_dir.glob("iter_*_*.html"))
                if html_files:
                    html_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                    output_path = html_files[0]
                elif self.agent:
                    raw_name = self.agent.status.pdf_filename
                    stem = Path(raw_name).stem
                    output_path = output_dir / f"iter_1_{stem}.html"
                else:
                    return {"success": False, "error": "No HTML file found"}
            
            output_path.write_text(html, encoding="utf-8")
            logger.info(f"Saved edited HTML (overwritten): {output_path}")

            return {"success": True, "path": str(output_path), "overwritten": True}

        @self.app.post("/api/export")
        async def export_document(body: dict = Body(...)):
            format_type = body.get("format", "pdf")
            html_content = body.get("html", "")
            filename = body.get("filename", "export")

            if not html_content:
                return {"success": False, "error": "No HTML content provided"}

            output_dir = Path(__file__).parent.parent / self.config.get("output", {}).get("dir", "output")
            output_dir.mkdir(parents=True, exist_ok=True)

            stem = Path(filename).stem if filename else "export"
            stem_name = f"{stem}_export"

            supported_formats = ["html", "docx", "pdf"]
            if format_type not in supported_formats:
                return {"success": False, "error": f"Unsupported format: {format_type}"}

            output_converter = OutputConverter(self.config)

            try:
                output_path = output_dir / f"{stem_name}.{format_type}"
                result_path = await output_converter.convert(html_content, format_type, str(output_path))

                file_size = output_path.stat().st_size if output_path.exists() else 0
                logger.info(f"Exported {format_type}: {result_path} ({file_size} bytes)")

                return {
                    "success": True,
                    "path": result_path,
                    "format": format_type,
                    "size": file_size
                }
            except Exception as e:
                logger.error(f"Export failed: {e}")
                return {"success": False, "error": str(e)}

        @self.app.get("/api/skills")
        async def get_skills():
            if self.agent:
                return self.agent.skill_manager.skills
            return {}

        @self.app.websocket("/ws")
        async def websocket_endpoint(ws: WebSocket):
            await ws.accept()
            self._websockets.append(ws)
            try:
                if self.agent:
                    await ws.send_json(self.agent.get_status_dict())
                else:
                    await ws.send_json({"state": "idle", "message": "No agent initialized"})
                while True:
                    data = await ws.receive_text()
                    try:
                        msg = json.loads(data)
                        if msg.get("action") == "pause":
                            if self.agent:
                                self.agent.pause()
                        elif msg.get("action") == "resume":
                            if self.agent:
                                self.agent.resume()
                        elif msg.get("action") == "interrupt":
                            if self.agent:
                                self.agent.interrupt()
                    except json.JSONDecodeError:
                        pass
            except WebSocketDisconnect:
                self._websockets.remove(ws)

    async def _run_agent(self, pdf_path: str):
        try:
            project_root = Path(__file__).parent.parent
            abs_path = Path(pdf_path)
            if not abs_path.is_absolute():
                abs_path = project_root / pdf_path
            result = await self.agent.run(str(abs_path))
            logger.info(f"Agent completed. HTML length: {len(result)}")
        except asyncio.CancelledError:
            logger.info("Agent task cancelled")
        except Exception as e:
            logger.error(f"Agent task error: {e}", exc_info=True)
        finally:
            self._agent_task = None

    async def _broadcast_status(self, status):
        data = self.agent.get_status_dict() if self.agent else {"state": "idle"}
        logger.info(f"Broadcasting status: state={data.get('state')}, vision_model={data.get('vision_model')}")
        dead_sockets = []
        for ws in self._websockets:
            try:
                await ws.send_json(data)
            except Exception as e:
                logger.warning(f"WebSocket send failed: {e}")
                dead_sockets.append(ws)
        for ws in dead_sockets:
            self._websockets.remove(ws)


# 主入口点
if __name__ == "__main__":
    import uvicorn
    import yaml
    import os
    
    # 找到项目根目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(current_dir)
    
    # 加载配置
    config_path = os.path.join(project_root, "config.yaml")
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    
    # 创建WebApp实例
    web_app = WebApp(config)
    
    # 从配置中读取端口
    web_config = config.get("web", {})
    port = web_config.get("port", 8767)
    
    # 启动服务器
    uvicorn.run(web_app.app, host="0.0.0.0", port=port, reload=False)
