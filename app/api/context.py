"""
请求上下文管理模块

负责在异步请求链路中保存当前任务的 thread_id 和 session_dir
工具、智能体和监控模块可以在深层调用中读取这些值，而不需要层层传参
"""

from contextvars import ContextVar, Token
from pathlib import Path
from typing import Optional

# ContextVar 是协程级上下文变量，适合 FastAPI 这类异步 Web 服务
# 它可以避免多个并发请求共用全局变量时出现 thread_id 或 session_dir 串台
_session_dir_ctx: ContextVar[Optional[str]] = ContextVar(
    "session_dir",
    default=None,
)
_thread_id_ctx: ContextVar[Optional[str]] = ContextVar(
    "thread_id",
    default=None,
)


def set_session_context(path: str) -> Token[Optional[str]]:
    """
    设置当前请求链路的会话目录

    :param path: 当前任务的工作目录
    :return: reset 时需要使用的上下文 token
    """
    return _session_dir_ctx.set(path)


def get_session_context() -> str:
    """
    获取当前请求链路的会话目录

    增强：返回兜底默认值（替代原版返回 None 导致下游空指针）
    :return: 当前任务工作目录；未设置时返回项目根 output 目录下的 unknown_session
    """
    val = _session_dir_ctx.get()
    if val is None:
        # 兜底路径：避免下游文件工具在 session_dir=None 时误写入项目根目录
        fallback = str(
            Path(__file__).parents[1].resolve() / "output" / "unknown_session"
        )
        return fallback
    return val


def set_thread_context(thread_id: str) -> Token[Optional[str]]:
    """
    设置当前请求链路的线程 ID

    :param thread_id: 前端连接和 Agent 执行共用的任务 ID
    :return: reset 时需要使用的上下文 token
    """
    return _thread_id_ctx.set(thread_id)


def get_thread_context() -> Optional[str]:
    """
    获取当前请求链路的线程 ID

    :return: 当前任务 ID；未设置时返回 None
    """
    return _thread_id_ctx.get()


def reset_session_context(
    session_token: Token[Optional[str]],
    thread_token: Optional[Token[Optional[str]]] = None,
) -> None:
    """
    恢复请求上下文，避免本次任务信息残留到后续请求

    增强：记录清理前后的上下文值，用于检测 ContextVar 泄漏
    :param session_token: set_session_context 返回的 token
    :param thread_token: set_thread_context 返回的 token
    """
    before = _session_dir_ctx.get()
    _session_dir_ctx.reset(session_token)
    after = _session_dir_ctx.get()
    # ContextVar 泄漏检测：如果 reset 后值异常，说明存在未正确清理的嵌套 set
    if after != before and after is not None and before is not None:
        import builtins
        builtins.print(
            f"[ContextLeak] session_dir not fully reset: before={before}, after={after}"
        )
    if thread_token is not None:
        _thread_id_ctx.reset(thread_token)
