"""
电商客服 Agent V1.2 - 集成知识库和缓存
基于分层设计原则，扩展知识增强能力

架构演进：
V1.0: LLM + Prompt + 记忆管理
V1.1: + 输入护栏 + 输出审核 + 意图路由 + 评估监控
V1.2: + RAG知识库 + 缓存机制
"""

import os
import json
import time
from typing import Annotated, Optional, Dict, Any
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages
from langchain_core.messages import AnyMessage, HumanMessage, AIMessage
from coze_coding_utils.runtime_ctx.context import default_headers
from storage.memory.memory_saver import get_memory_saver

# 导入分层模块
from safeguard.input_guardrail import InputGuardrail, RiskLevel
from safeguard.output_guardrail import OutputGuardrail, OutputQuality
from safeguard.error_handler import ErrorHandler, AgentException
from core.router import IntentRouter, IntentType
from optimization.monitor import get_monitor

# 导入知识库工具
from tools.knowledge_tools import (
    search_product,
    get_product_info,
    get_policy_info,
    get_faq_answer,
    get_promotions,
    search_by_price
)

# 配置文件路径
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


class CustomerServiceAgent:
    """
    电商客服 Agent V1.2
    
    分层架构：
    ┌─────────────────────────────────────┐
    │     优化层：评估监控 + 缓存          │
    ├─────────────────────────────────────┤
    │     保障层：护栏 + 异常处理            │
    ├─────────────────────────────────────┤
    │     扩展层：知识库RAG                 │
    ├─────────────────────────────────────┤
    │     核心层：LLM + 路由 + Prompt        │
    └─────────────────────────────────────┘
    """
    
    def __init__(self, ctx=None):
        """
        初始化 Agent
        
        Args:
            ctx: 运行时上下文（用于请求追踪）
        """
        self.ctx = ctx
        
        # 加载配置
        workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")
        config_path = os.path.join(workspace_path, LLM_CONFIG)
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self.cfg = json.load(f)
        
        # 初始化各层组件
        self._init_core_layer()
        self._init_safeguard_layer()
        self._init_extension_layer()  # V1.2: 扩展层
        self._init_optimization_layer()
    
    def _init_core_layer(self):
        """初始化核心层"""
        # LLM 引擎
        api_key = os.getenv("COZE_WORKLOAD_IDENTITY_API_KEY")
        base_url = os.getenv("COZE_INTEGRATION_MODEL_BASE_URL")
        
        self.llm = ChatOpenAI(
            model=self.cfg['config'].get("model"),
            api_key=api_key,
            base_url=base_url,
            temperature=self.cfg['config'].get('temperature', 0.3),
            streaming=True,
            timeout=self.cfg['config'].get('timeout', 600),
            extra_body={
                "thinking": {
                    "type": self.cfg['config'].get('thinking', 'disabled')
                }
            },
            default_headers=default_headers(self.ctx) if self.ctx else {}
        )
        
        # 意图路由器
        self.router = IntentRouter()
        
        # 系统提示词
        self.system_prompt = self.cfg.get("sp")
    
    def _init_safeguard_layer(self):
        """初始化保障层"""
        # 输入护栏
        self.input_guardrail = InputGuardrail()
        
        # 输出审核
        self.output_guardrail = OutputGuardrail()
    
    def _init_extension_layer(self):
        """初始化扩展层（V1.2）"""
        # 知识库
        from extension.knowledge_base import get_knowledge_base
        self.knowledge_base = get_knowledge_base()
        
        # 缓存管理器
        from optimization.cache import get_cache_manager
        self.cache_manager = get_cache_manager()
    
    def _init_optimization_layer(self):
        """初始化优化层"""
        # 性能监控
        self.monitor = get_monitor()
    
    def process_input(self, user_input: str) -> Dict[str, Any]:
        """
        处理用户输入（带护栏验证）
        
        Args:
            user_input: 用户输入文本
            
        Returns:
            Dict: 处理结果
        """
        start_time = time.time()
        
        try:
            # 步骤1：输入护栏验证
            validation_result = self.input_guardrail.validate(user_input)
            
            # 高风险输入直接拒绝
            if not validation_result.is_valid:
                error_response = ErrorHandler.handle_exception(
                    AgentException("Input validation failed"),
                    context={
                        "error_type": "sensitive" if validation_result.risk_level == RiskLevel.HIGH else "injection"
                    }
                )
                
                return {
                    "success": False,
                    "response": error_response,
                    "metadata": {
                        "risk_level": validation_result.risk_level.value,
                        "reason": validation_result.error_message
                    }
                }
            
            # 需要转人工的情况
            if self.input_guardrail.should_escalate_to_human(validation_result):
                return {
                    "success": True,
                    "response": "我理解您的心情，这个问题需要专业同事为您处理。我帮您转接人工客服，请稍等。",
                    "metadata": {
                        "escalate_to_human": True,
                        "reason": "high_risk_or_angry"
                    }
                }
            
            # 步骤2：意图识别与路由
            intent_result = self.router.identify_intent(user_input)
            complexity = self.router.assess_complexity(user_input, intent_result)
            routing_strategy = self.router.get_routing_strategy(intent_result, complexity)
            
            # 步骤3：调用 LLM 生成回复
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_input}
            ]
            
            # 根据路由策略选择模型和参数
            llm_response = self.llm.invoke(
                messages,
                temperature=routing_strategy["temperature"]
            )
            
            # 提取回复内容
            response_content = self._extract_content(llm_response.content)
            
            # 步骤4：输出审核
            audit_result = self.output_guardrail.audit(response_content, user_input)
            
            # 如果审核不通过，返回修正后的回复或重新生成
            if not audit_result.is_approved:
                logger.warning(f"Output audit failed: {audit_result.issues}")
                # 使用审核后的净化输出
                final_response = audit_result.sanitized_output
            else:
                final_response = audit_result.sanitized_output
            
            # 记录性能指标
            response_time = time.time() - start_time
            self.monitor.record_request(
                response_time=response_time,
                success=True,
                tokens_used=llm_response.response_metadata.get("token_usage", {}).get("total_tokens", 0)
            )
            
            # 记录质量指标
            self.monitor.record_quality(
                quality_scores=audit_result.scores,
                overall_quality=audit_result.quality.value
            )
            
            return {
                "success": True,
                "response": final_response,
                "metadata": {
                    "intent": intent_result.intent_type.value,
                    "complexity": complexity,
                    "quality": audit_result.quality.value,
                    "response_time": response_time,
                    "issues": audit_result.issues if audit_result.issues else None
                }
            }
        
        except Exception as e:
            # 异常处理
            response_time = time.time() - start_time
            self.monitor.record_request(
                response_time=response_time,
                success=False,
                error_message=str(e)
            )
            
            error_response = ErrorHandler.handle_exception(e)
            
            return {
                "success": False,
                "response": error_response,
                "metadata": {
                    "error": str(e)
                }
            }
    
    def _extract_content(self, content) -> str:
        """
        安全提取回复内容
        
        Args:
            content: 可能是 str 或 list 的内容
            
        Returns:
            str: 提取的文本内容
        """
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            # 处理 list[dict] 或 list[str] 的情况
            text_parts = []
            for item in content:
                if isinstance(item, str):
                    text_parts.append(item)
                elif isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            return " ".join(text_parts)
        else:
            return str(content)


def build_agent(ctx=None):
    """
    构建客服 Agent（兼容原接口）
    
    这个函数返回 LangGraph Agent，用于与现有框架集成
    完整的分层架构逻辑在 CustomerServiceAgent 类中实现
    
    Args:
        ctx: 运行时上下文
        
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
        temperature=cfg['config'].get('temperature', 0.3),
        streaming=True,
        timeout=cfg['config'].get('timeout', 600),
        extra_body={
            "thinking": {
                "type": cfg['config'].get('thinking', 'disabled')
            }
        },
        default_headers=default_headers(ctx) if ctx else {}
    )
    
    # 创建 Agent（V1.2：集成知识库工具）
    tools = [
        search_product,
        get_product_info,
        get_policy_info,
        get_faq_answer,
        get_promotions,
        search_by_price
    ]
    
    return create_agent(
        model=llm,
        system_prompt=cfg.get("sp"),
        tools=tools,  # V1.2：添加知识库工具
        checkpointer=get_memory_saver(),  # 启用短期记忆
        state_schema=AgentState,  # 使用滑动窗口状态管理
    )


# 导入日志
import logging
logger = logging.getLogger(__name__)
