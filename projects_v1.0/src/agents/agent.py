"""
电商客服 Agent - 多轮对话管理核心代码
实现稳定的客服对话系统，支持意图识别、上下文记忆、格式控制
"""

import os
import json
from typing import Annotated
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage
from coze_coding_utils.runtime_ctx.context import default_headers
from storage.memory.memory_saver import get_memory_saver

# LLM 配置文件路径
LLM_CONFIG = "config/agent_llm_config.json"

# 多轮对话窗口大小：保留最近 20 轮对话（40 条消息）
MAX_MESSAGES = 40


def _windowed_messages(old, new):
    """
    滑动窗口机制：只保留最近 MAX_MESSAGES 条消息
    防止上下文过长导致性能下降和成本增加
    """
    return add_messages(old, new)[-MAX_MESSAGES:]  # type: ignore


class AgentState(MessagesState):
    """
    Agent 状态管理
    使用滑动窗口管理消息历史，保持对话连贯性
    """
    messages: Annotated[list[AnyMessage], _windowed_messages]


def build_agent(ctx=None):
    """
    构建客服 Agent
    
    核心特性：
    1. 多轮对话记忆：通过滑动窗口保留最近 20 轮对话
    2. Prompt 工程优化：专业客服人设 + 严格约束规则
    3. 意图识别能力：自动识别咨询/查单/退货/投诉等意图
    4. 格式控制：回答长度控制在 50-150 字
    
    Args:
        ctx: 运行时上下文（用于请求追踪）
    
    Returns:
        Agent 实例
    """
    # 获取工作空间路径
    workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")
    config_path = os.path.join(workspace_path, LLM_CONFIG)
    
    # 加载配置文件
    with open(config_path, 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    
    # 获取 API 凭证
    api_key = os.getenv("COZE_WORKLOAD_IDENTITY_API_KEY")
    base_url = os.getenv("COZE_INTEGRATION_MODEL_BASE_URL")
    
    # 初始化 LLM 模型
    llm = ChatOpenAI(
        model=cfg['config'].get("model"),
        api_key=api_key,
        base_url=base_url,
        temperature=cfg['config'].get('temperature', 0.3),  # 低温度保证稳定性
        streaming=True,
        timeout=cfg['config'].get('timeout', 600),
        extra_body={
            "thinking": {
                "type": cfg['config'].get('thinking', 'disabled')
            }
        },
        default_headers=default_headers(ctx) if ctx else {}
    )
    
    # 创建 Agent
    # 注意：这是纯 Prompt 工程项目，不需要工具
    # 所有能力（意图识别、对话生成、格式控制）都通过 Prompt 实现
    return create_agent(
        model=llm,
        system_prompt=cfg.get("sp"),
        tools=[],  # 纯 Prompt 工程，无需工具
        checkpointer=get_memory_saver(),  # 启用短期记忆
        state_schema=AgentState,  # 使用滑动窗口状态管理
    )
