"""
结构化日志模块 — 全局替换 print()，支持 request_id 注入
"""
import sys
from loguru import logger

from app.api.context import get_thread_context

LOG_FORMAT = (
    "<green>{time:HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{extra[thread_id]}</cyan> | "
    "<level>{message}</level>"
)

def _inject_thread_id(record: dict) -> None:
    try:
        record["extra"]["thread_id"] = get_thread_context() or "-"
    except Exception:
        record["extra"]["thread_id"] = "-"

logger.remove()
logger = logger.patch(_inject_thread_id)
logger.add(sys.stderr, level="INFO", format=LOG_FORMAT, colorize=True)
