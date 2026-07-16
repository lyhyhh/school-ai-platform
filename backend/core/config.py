"""配置管理 — 从环境变量读取"""

import os
from pathlib import Path


class Settings:
    """应用配置"""
    # 项目路径
    BASE_DIR: Path = Path(__file__).resolve().parent.parent
    DB_PATH: str = str(BASE_DIR / "school.db")

    # 自动加载 .env
    _env_path = BASE_DIR / ".env"
    if _env_path.exists():
        with open(_env_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip())

    # 数据库
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite+aiosqlite:///{DB_PATH}",
    )

    # JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "puiying-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8  # 8 小时

    # LLM
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_API_URL: str = "https://api.deepseek.com/v1/chat/completions"
    LOCAL_LLM_URL: str = os.getenv("LOCAL_LLM_URL", "http://localhost:11434/api/generate")
    USE_LOCAL_LLM: bool = os.getenv("USE_LOCAL_LLM", "false").lower() == "true"
    LLM_TIMEOUT: int = 120

    # 环境
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"


settings = Settings()
