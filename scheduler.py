import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
LOG_FILE = PROJECT_ROOT / "logs" / "scheduler.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)

AGENTS = {
    "daily_report": "agents.daily_report.agent",
}


def load_env():
    env_file = PROJECT_ROOT / ".env"
    if not env_file.exists():
        return
    import os

    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def run_agent(name: str):
    if name not in AGENTS:
        raise ValueError(f"未知 agent: {name}，可用: {list(AGENTS.keys())}")

    module_path = AGENTS[name]
    logger = logging.getLogger(name)
    logger.info(f"启动 agent: {name}")

    import importlib

    sys.path.insert(0, str(PROJECT_ROOT))
    mod = importlib.import_module(module_path)
    result = mod.run()
    logger.info(f"agent {name} 完成")
    return result


if __name__ == "__main__":
    load_env()
    agent_name = sys.argv[1] if len(sys.argv) > 1 else "daily_report"
    run_agent(agent_name)
