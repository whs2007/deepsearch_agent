"""
Agent 执行器模块 — 负责一次任务的完整生命周期

包含: 会话目录创建、上传文件复制、ContextVar 设置、astream 流式执行、
     子 Agent 调度监控、异常处理、上下文清理
"""
import asyncio
import shutil
from pathlib import Path

from app.agent.agent_factory import build_agent
from app.api.context import (
    reset_session_context,
    set_session_context,
    set_thread_context,
)
from app.api.monitor import monitor
from app.core.config import config
from app.core.logging import logger


async def run_deep_agent(task_query: str, session_id: str) -> None:
    """异步流式执行主智能体"""

    logger.info(f"开始执行会话 session_id={session_id} query_len={len(task_query)}")

    main_agent = build_agent()
    project_root = config.project_root

    # ── 会话目录 ──
    session_dir = project_root / "output" / f"session_{session_id}"
    session_dir.mkdir(parents=True, exist_ok=True)

    session_dir_str = str(session_dir).replace("\\", "/")
    relative_dir = str(session_dir.relative_to(project_root)).replace("\\", "/")

    # ── 上传文件 ──
    updated_dir = project_root / "updated" / f"session_{session_id}"
    upload_prompt = ""
    if updated_dir.exists():
        files = [f.name for f in updated_dir.iterdir() if f.is_file()]
        if files:
            for fname in files:
                shutil.copy2(updated_dir / fname, session_dir / fname)
            upload_prompt = (
                "\n    [已上传文件] 已加载到工作目录:\n"
                + "\n".join(f"    - {f}" for f in files)
                + "\n    请优先使用 read_file_content 读取这些文件。"
            )

    # ── ContextVar ──
    s_token = set_session_context(session_dir_str)
    t_token = set_thread_context(session_id)
    monitor.report_session_dir(session_dir_str)

    config_dict = {"configurable": {"thread_id": session_id}}

    path_instruction = f"""
    【工作环境指令】
    工作目录: {relative_dir}
    {upload_prompt}
    规则: 文件必须保存到 '{relative_dir}/filename'; 禁止绝对路径; 上传文件优先分析
    """

    try:
        async for chunk in main_agent.astream(
            {"messages": [{"role": "user", "content": task_query + path_instruction}]},
            config=config_dict,
        ):
            for node_name, state in chunk.items():
                if not state or "messages" not in state:
                    continue
                messages = state["messages"]
                if not (messages and isinstance(messages, list)):
                    continue
                last_msg = messages[-1]
                if node_name != "model":
                    continue

                if last_msg.tool_calls:
                    for tc in last_msg.tool_calls:
                        if tc["name"] == "task":
                            monitor.report_assistant(
                                tc["args"]["subagent_type"],
                                {"description": tc["args"]["description"]},
                            )
                elif last_msg.content:
                    logger.info(
                        f"Agent 输出 content_len={len(last_msg.content)}"
                    )
                    monitor.report_task_result(last_msg.content)

    except asyncio.CancelledError:
        monitor.report_task_cancelled()
        raise
    except Exception as e:
        logger.error(f"Agent 执行异常: {e}")
        monitor._emit("error", f"执行异常：{str(e)}")
    finally:
        reset_session_context(s_token, t_token)
        logger.info(f"会话结束 session_id={session_id}")
