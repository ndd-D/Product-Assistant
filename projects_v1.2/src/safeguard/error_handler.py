"""
异常处理模块 - 保障层
负责处理各类异常情况，保证系统稳定性和用户体验
"""

from typing import Optional, Callable, Any
from functools import wraps
import traceback
import logging

logger = logging.getLogger(__name__)


class AgentException(Exception):
    """Agent 基础异常"""
    pass


class InputValidationError(AgentException):
    """输入验证异常"""
    pass


class OutputAuditError(AgentException):
    """输出审核异常"""
    pass


class ModelExecutionError(AgentException):
    """模型执行异常"""
    pass


class MemoryError(AgentException):
    """记忆管理异常"""
    pass


class ErrorHandler:
    """
    异常处理器
    
    功能：
    1. 统一异常捕获和处理
    2. 自动降级策略
    3. 错误恢复机制
    4. 用户友好的错误提示
    """
    
    # 错误类型对应的标准回复
    ERROR_RESPONSES = {
        InputValidationError: {
            "high_risk": "很抱歉，您的输入包含不当内容，无法为您提供服务。",
            "injection": "检测到异常输入，请使用正常方式提问。",
            "out_of_scope": "实在抱歉，我目前只负责购物相关的咨询服务。如果您有商品、订单、售后等问题，随时可以问我！"
        },
        OutputAuditError: {
            "privacy_leak": "检测到隐私信息泄露风险，已自动处理。",
            "over_promise": "承诺过于绝对，已调整为谨慎表述。",
            "quality_poor": "抱歉，刚才的回答质量不佳，让我重新为您解答。"
        },
        ModelExecutionError: {
            "timeout": "抱歉，系统响应较慢，请稍后再试。",
            "rate_limit": "服务繁忙，请稍后再试。",
            "default": "抱歉，系统遇到一点问题，请稍后重试。"
        },
        MemoryError: {
            "default": "对话历史加载失败，我们重新开始吧。"
        }
    }
    
    @staticmethod
    def handle_exception(
        exception: Exception,
        context: Optional[dict] = None
    ) -> str:
        """
        统一异常处理
        
        Args:
            exception: 异常对象
            context: 上下文信息
            
        Returns:
            str: 用户友好的错误提示
        """
        # 记录异常日志
        error_trace = traceback.format_exc()
        logger.error(
            f"Exception occurred: {type(exception).__name__}: {str(exception)}\n"
            f"Context: {context}\n"
            f"Traceback:\n{error_trace}"
        )
        
        # 根据异常类型返回对应回复
        if isinstance(exception, InputValidationError):
            return ErrorHandler._handle_input_validation_error(exception, context)
        
        elif isinstance(exception, OutputAuditError):
            return ErrorHandler._handle_output_audit_error(exception, context)
        
        elif isinstance(exception, ModelExecutionError):
            return ErrorHandler._handle_model_error(exception, context)
        
        elif isinstance(exception, MemoryError):
            return ErrorHandler.ERROR_RESPONSES[MemoryError]["default"]
        
        else:
            # 未知异常，返回通用提示
            return "抱歉，系统遇到一点问题，请稍后重试。如问题持续，请联系人工客服。"
    
    @staticmethod
    def _handle_input_validation_error(
        exception: InputValidationError,
        context: Optional[dict]
    ) -> str:
        """处理输入验证异常"""
        error_responses = ErrorHandler.ERROR_RESPONSES[InputValidationError]
        
        # 从上下文获取错误类型
        error_type = context.get("error_type", "default") if context else "default"
        
        if error_type == "sensitive":
            return error_responses.get("high_risk", error_responses["out_of_scope"])
        elif error_type == "injection":
            return error_responses.get("injection", error_responses["out_of_scope"])
        else:
            return error_responses.get(error_type, error_responses["out_of_scope"])
    
    @staticmethod
    def _handle_output_audit_error(
        exception: OutputAuditError,
        context: Optional[dict]
    ) -> str:
        """处理输出审核异常"""
        error_responses = ErrorHandler.ERROR_RESPONSES[OutputAuditError]
        
        error_type = context.get("error_type", "default") if context else "default"
        
        return error_responses.get(error_type, error_responses["quality_poor"])
    
    @staticmethod
    def _handle_model_error(
        exception: ModelExecutionError,
        context: Optional[dict]
    ) -> str:
        """处理模型执行异常"""
        error_responses = ErrorHandler.ERROR_RESPONSES[ModelExecutionError]
        
        error_message = str(exception).lower()
        
        if "timeout" in error_message:
            return error_responses["timeout"]
        elif "rate" in error_message or "limit" in error_message:
            return error_responses["rate_limit"]
        else:
            return error_responses["default"]
    
    @staticmethod
    def with_error_handling(
        fallback_response: str = "抱歉，系统遇到问题，请稍后重试。"
    ):
        """
        异常处理装饰器
        
        用法：
        @ErrorHandler.with_error_handling(fallback_response="服务暂不可用")
        def my_function():
            # 可能抛出异常的代码
            pass
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                try:
                    return func(*args, **kwargs)
                except AgentException as e:
                    return ErrorHandler.handle_exception(e)
                except Exception as e:
                    logger.error(f"Unexpected error in {func.__name__}: {e}")
                    return fallback_response
            return wrapper
        return decorator
    
    @staticmethod
    def retry_on_failure(
        max_retries: int = 2,
        delay: float = 1.0,
        fallback_response: str = "抱歉，多次尝试失败，请稍后重试。"
    ):
        """
        重试装饰器
        
        用法：
        @ErrorHandler.retry_on_failure(max_retries=3, delay=2.0)
        def call_model():
            # 可能失败的外部调用
            pass
        """
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs) -> Any:
                import time
                
                last_exception = None
                for attempt in range(max_retries + 1):
                    try:
                        return func(*args, **kwargs)
                    except Exception as e:
                        last_exception = e
                        if attempt < max_retries:
                            logger.warning(
                                f"Attempt {attempt + 1} failed for {func.__name__}, "
                                f"retrying in {delay}s... Error: {e}"
                            )
                            time.sleep(delay)
                        else:
                            logger.error(
                                f"All {max_retries + 1} attempts failed for {func.__name__}. "
                                f"Last error: {e}"
                            )
                
                return fallback_response
            return wrapper
        return decorator


class CircuitBreaker:
    """
    断路器模式
    用于防止级联故障，当错误率达到阈值时自动熔断
    """
    
    def __init__(
        self,
        failure_threshold: int = 5,
        timeout: int = 60,
        half_open_requests: int = 3
    ):
        """
        Args:
            failure_threshold: 失败次数阈值
            timeout: 熔断超时时间（秒）
            half_open_requests: 半开状态下的试探请求数
        """
        self.failure_threshold = failure_threshold
        self.timeout = timeout
        self.half_open_requests = half_open_requests
        
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
    
    def can_execute(self) -> bool:
        """判断是否可以执行"""
        import time
        
        if self.state == "closed":
            return True
        
        elif self.state == "open":
            # 检查是否超时
            if self.last_failure_time and \
               time.time() - self.last_failure_time > self.timeout:
                self.state = "half_open"
                return True
            return False
        
        else:  # half_open
            return True
    
    def record_success(self):
        """记录成功"""
        if self.state == "half_open":
            self.failure_count = 0
            self.state = "closed"
    
    def record_failure(self):
        """记录失败"""
        import time
        
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.failure_count >= self.failure_threshold:
            self.state = "open"
            logger.warning(
                f"Circuit breaker opened due to {self.failure_count} failures"
            )
