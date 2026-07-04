"""
主智能体模块 — 聚合入口

本文件作为 import 枢纽，向后兼容原有导入路径。
实际逻辑已拆分至 agent_factory.py（组装）和 executor.py（执行）。
"""
from app.agent.executor import run_deep_agent

__all__ = ["run_deep_agent"]

if __name__ == "__main__":
    import asyncio
    asyncio.run(
        run_deep_agent("从网络查询机器人信息，并生成Markdown文件", "test_session_001")
    )
