"""
集中配置模块 — 替代散落的 os.getenv()
"""
import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

PROJECT_ROOT = Path(__file__).parents[1].resolve()


@dataclass
class LLMConfig:
    base_url: str = field(default_factory=lambda: os.getenv("OPENAI_BASE_URL", ""))
    api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("LLM_QWEN_MAX", "gpt-4o"))


@dataclass
class DBConfig:
    host: str = field(default_factory=lambda: os.getenv("MYSQL_HOST", "localhost"))
    port: int = field(default_factory=lambda: int(os.getenv("MYSQL_PORT", "3306")))
    user: str = field(default_factory=lambda: os.getenv("MYSQL_USER", "root"))
    password: str = field(default_factory=lambda: os.getenv("MYSQL_PASSWORD", ""))
    database: str = field(default_factory=lambda: os.getenv("MYSQL_DATABASE", "deepsearch_db"))
    charset: str = field(default_factory=lambda: os.getenv("MYSQL_CHARSET", "utf8mb4"))


@dataclass
class AppConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    db: DBConfig = field(default_factory=DBConfig)
    postgres_url: str = field(default_factory=lambda: os.getenv("POSTGRES_URL", ""))
    tavily_api_key: str = field(default_factory=lambda: os.getenv("TAVILY_API_KEY", ""))
    ragflow_url: str = field(default_factory=lambda: os.getenv("RAGFLOW_API_URL", ""))
    ragflow_key: str = field(default_factory=lambda: os.getenv("RAGFLOW_API_KEY", ""))
    project_root: Path = PROJECT_ROOT
    max_model_calls: int = 25
    max_tool_calls: int = 15
    summary_trigger_ratio: float = 0.8


config = AppConfig()
