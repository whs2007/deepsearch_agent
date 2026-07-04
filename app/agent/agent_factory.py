"""
Agent 工厂模块 — 负责 create_deep_agent 的组装逻辑

工厂分离的好处：
1. 生产/开发环境的 checkpointer 切换集中管理
2. 中间件配置独立维护
3. 未来可以按配置动态选择不同的 agent 创建策略
"""
import os

from deepagents import create_deep_agent
from langgraph.checkpoint.memory import InMemorySaver

try:
    from langgraph.checkpoint.postgres import PostgresSaver
    _POSTGRES_AVAILABLE = True
except ImportError:
    _POSTGRES_AVAILABLE = False

try:
    from deepagents.middleware.model_call_limit import ModelCallLimitMiddleware
    from deepagents.middleware.summarization import SummarizationMiddleware
    _MIDDLEWARE_AVAILABLE = True
except ImportError:
    _MIDDLEWARE_AVAILABLE = False

from app.agent.llm import model
from app.agent.prompts import main_agent_content
from app.agent.subagents.database_query_agent import database_query_agent
from app.agent.subagents.knowledge_base_agent import knowledge_base_agent
from app.agent.subagents.network_search_agent import network_search_agent
from app.core.config import config as app_config
from app.core.logging import logger
from app.tools.markdown_tools import generate_markdown
from app.tools.pdf_tools import convert_md_to_pdf
from app.tools.upload_file_read_tool import read_file_content


def _create_checkpointer():
    """优先 PostgresSaver（生产），回退 InMemorySaver（开发）"""
    if _POSTGRES_AVAILABLE and app_config.postgres_url:
        logger.info("使用 PostgresSaver（生产级持久化）")
        return PostgresSaver.from_conn_string(app_config.postgres_url)
    logger.info("使用 InMemorySaver（开发环境，重启丢失）")
    return InMemorySaver()


def _build_middleware() -> list:
    """按配置构建中间件列表"""
    if not _MIDDLEWARE_AVAILABLE:
        return []
    return [
        ModelCallLimitMiddleware(
            run_limit=app_config.max_model_calls,
            tool_call_limit=app_config.max_tool_calls,
        ),
        SummarizationMiddleware(
            trigger_token_ratio=app_config.summary_trigger_ratio,
            keep_recent=4,
        ),
    ]


def build_agent():
    """创建并返回主 Agent 实例"""
    kwargs = {
        "model": model,
        "system_prompt": main_agent_content["system_prompt"],
        "tools": [generate_markdown, convert_md_to_pdf, read_file_content],
        "checkpointer": _create_checkpointer(),
        "subagents": [database_query_agent, network_search_agent, knowledge_base_agent],
    }

    middleware = _build_middleware()
    if middleware:
        kwargs["middleware"] = middleware

    return create_deep_agent(**kwargs)
