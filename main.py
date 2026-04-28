from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

import yaml
import uvicorn

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/agent.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


def main():
    config_path = Path("config.yaml")
    config = {}
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

    log_dir = Path("logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    from web.app import WebApp

    app = WebApp(config)

    host = config.get("web", {}).get("host", "0.0.0.0")
    port = config.get("web", {}).get("port", 8765)

    logger.info(f"Starting Document Rebuild Agent on http://{host}:{port}")
    logger.info(f"LLM Provider: {config.get('llm', {}).get('provider', 'ollama')}")

    uvicorn.run(app.app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
