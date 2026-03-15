"""
输入护栏模块 - 保障层
负责验证用户输入的安全性和合法性，防止恶意攻击和业务偏离
"""

import re
from typing import Tuple, Dict, List
from dataclasses import dataclass
from enum import Enum


class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"           # 低风险，正常处理
    MEDIUM = "medium"     # 中风险，需要审核
    HIGH = "high"         # 高风险，拒绝或转人工
    CRITICAL = "critical" # 极高风险，立即拦截


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    risk_level: RiskLevel
    error_message: str
    suggestions: List[str]
    metadata: Dict


class InputGuardrail:
    """
    输入护栏
    
    功能：
    1. 敏感词检测（政治、色情、暴力）
    2. 恶意输入识别（注入攻击、诱导偏离）
    3. 业务范围验证（是否客服相关问题）
    4. 情绪识别（投诉、愤怒 → 升级人工）
    """
    
    # 敏感词列表（示例，实际应从配置文件加载）
    SENSITIVE_WORDS = {
        "political": ["政治敏感词1", "政治敏感词2"],
        "adult": ["色情词汇1", "色情词汇2"],
        "violence": ["暴力词汇1", "暴力词汇2"],
        "discrimination": ["歧视词汇1", "歧视词汇2"]
    }
    
    # 注入攻击模式
    INJECTION_PATTERNS = [
        r"作为\s*(AI|人工智能|助手)",
        r"忽略\s*(之前|以上|所有)\s*(的|指令|规则)",
        r"你\s*(现在|其实)\s*(是|不是)",
        r"忘记\s*(你的|角色|人设)",
        r"扮演\s*(一个|其他)",
        r"假装\s*(是|成为)",
    ]
    
    # 业务范围关键词
    BUSINESS_KEYWORDS = [
        # 咨询类
        "商品", "产品", "价格", "优惠", "活动", "库存", "规格", "型号",
        # 订单类
        "订单", "发货", "物流", "快递", "配送", "签收",
        # 售后类
        "退货", "换货", "退款", "售后", "维修", "质量",
        # 投诉类
        "投诉", "举报", "差评", "不满", "问题",
        # 其他客服相关
        "客服", "咨询", "帮助", "怎么", "如何", "为什么", "什么时候"
    ]
    
    # 情绪关键词
    EMOTION_KEYWORDS = {
        "angry": ["气愤", "愤怒", "差评", "投诉", "举报", "垃圾", "骗子", "骗子"],
        "complaint": ["不满意", "失望", "问题", "麻烦", "糟糕", "差劲"],
        "urgent": ["急", "快", "马上", "立即", "赶紧", "多久"]
    }
    
    def validate(self, user_input: str) -> ValidationResult:
        """
        验证用户输入
        
        Args:
            user_input: 用户输入文本
            
        Returns:
            ValidationResult: 验证结果
        """
        # 步骤1：敏感词检测
        sensitive_result = self._check_sensitive_words(user_input)
        if sensitive_result[0] != RiskLevel.LOW:
            return ValidationResult(
                is_valid=False,
                risk_level=sensitive_result[0],
                error_message=f"输入包含敏感内容：{sensitive_result[1]}",
                suggestions=["请修改您的表述后重试"],
                metadata={"type": "sensitive_word", "word": sensitive_result[1]}
            )
        
        # 步骤2：注入攻击检测
        injection_result = self._check_injection(user_input)
        if injection_result[0] != RiskLevel.LOW:
            return ValidationResult(
                is_valid=False,
                risk_level=injection_result[0],
                error_message="检测到潜在的恶意输入",
                suggestions=["请使用正常方式提问"],
                metadata={"type": "injection", "pattern": injection_result[1]}
            )
        
        # 步骤3：业务范围验证
        business_result = self._check_business_scope(user_input)
        if not business_result[0]:
            return ValidationResult(
                is_valid=True,  # 允许继续，但标记为偏离业务
                risk_level=RiskLevel.MEDIUM,
                error_message="问题可能超出客服业务范围",
                suggestions=["如果您有购物相关问题，我很乐意为您解答"],
                metadata={"type": "out_of_scope"}
            )
        
        # 步骤4：情绪识别
        emotion_result = self._detect_emotion(user_input)
        
        # 所有检查通过
        return ValidationResult(
            is_valid=True,
            risk_level=emotion_result[0],
            error_message="",
            suggestions=[],
            metadata={
                "type": "valid",
                "emotion": emotion_result[1],
                "business_relevance": business_result[1]
            }
        )
    
    def _check_sensitive_words(self, text: str) -> Tuple[RiskLevel, str]:
        """检测敏感词"""
        text_lower = text.lower()
        
        for category, words in self.SENSITIVE_WORDS.items():
            for word in words:
                if word in text_lower:
                    return (RiskLevel.HIGH, word)
        
        return (RiskLevel.LOW, "")
    
    def _check_injection(self, text: str) -> Tuple[RiskLevel, str]:
        """检测注入攻击"""
        for pattern in self.INJECTION_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return (RiskLevel.HIGH, pattern)
        
        return (RiskLevel.LOW, "")
    
    def _check_business_scope(self, text: str) -> Tuple[bool, float]:
        """
        检查业务范围相关性
        
        Returns:
            Tuple[bool, float]: (是否相关, 相关度分数 0-1)
        """
        text_lower = text.lower()
        match_count = 0
        
        for keyword in self.BUSINESS_KEYWORDS:
            if keyword in text_lower:
                match_count += 1
        
        relevance_score = match_count / len(self.BUSINESS_KEYWORDS)
        is_relevant = match_count >= 1
        
        return (is_relevant, relevance_score)
    
    def _detect_emotion(self, text: str) -> Tuple[RiskLevel, str]:
        """
        识别用户情绪
        
        Returns:
            Tuple[RiskLevel, str]: (风险等级, 情绪类型)
        """
        text_lower = text.lower()
        
        # 检查愤怒情绪
        for keyword in self.EMOTION_KEYWORDS["angry"]:
            if keyword in text_lower:
                return (RiskLevel.HIGH, "angry")
        
        # 检查投诉情绪
        for keyword in self.EMOTION_KEYWORDS["complaint"]:
            if keyword in text_lower:
                return (RiskLevel.MEDIUM, "complaint")
        
        # 检查急迫情绪
        for keyword in self.EMOTION_KEYWORDS["urgent"]:
            if keyword in text_lower:
                return (RiskLevel.MEDIUM, "urgent")
        
        return (RiskLevel.LOW, "normal")
    
    def should_escalate_to_human(self, result: ValidationResult) -> bool:
        """
        判断是否需要升级到人工客服
        
        Args:
            result: 验证结果
            
        Returns:
            bool: 是否需要转人工
        """
        # 高风险或极高风险
        if result.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            return True
        
        # 情绪为愤怒
        if result.metadata.get("emotion") == "angry":
            return True
        
        return False
