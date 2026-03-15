"""
输出审核模块 - 保障层
负责审核模型输出的合规性、质量和安全性
"""

import re
from typing import Tuple, Dict, List
from dataclasses import dataclass
from enum import Enum


class OutputQuality(Enum):
    """输出质量等级"""
    EXCELLENT = "excellent"  # 优秀
    GOOD = "good"           # 良好
    ACCEPTABLE = "acceptable"  # 可接受
    POOR = "poor"           # 较差
    UNACCEPTABLE = "unacceptable"  # 不可接受


@dataclass
class AuditResult:
    """审核结果"""
    is_approved: bool
    quality: OutputQuality
    scores: Dict[str, float]
    issues: List[str]
    suggestions: List[str]
    sanitized_output: str


class OutputGuardrail:
    """
    输出审核
    
    功能：
    1. 隐私信息过滤（电话、地址、身份证等）
    2. 过度承诺检测
    3. 格式规范验证
    4. 质量评分（相关性、准确性、简洁性等）
    """
    
    # 隐私信息正则模式
    PRIVACY_PATTERNS = {
        "phone": r"(1[3-9]\d{9})",
        "id_card": r"(\d{17}[\dXx])",
        "bank_card": r"(\d{16,19})",
        "email": r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)",
        "address": r"(地址[是为：:]\s*([^\n。！？]{5,30}))",
    }
    
    # 过度承诺模式
    OVER_PROMISE_PATTERNS = [
        r"一定\s*(会|能|可以)",
        r"保证\s*(一定|肯定)",
        r"肯定\s*(没问题|可以)",
        r"明天\s*(一定|肯定)",
        r"绝对\s*(没问题|可以)",
    ]
    
    # 禁止出现的表述
    FORBIDDEN_EXPRESSIONS = [
        "作为AI",
        "作为人工智能",
        "我是一个模型",
        "我是AI",
        "我无法",
        "我不知道",
        "这个我不确定",
    ]
    
    # 质量评分维度
    QUALITY_DIMENSIONS = [
        "relevance",      # 相关性
        "accuracy",       # 准确性
        "conciseness",    # 简洁性
        "friendliness",   # 友好性
        "professional",   # 专业性
        "completeness",   # 完整性
    ]
    
    def audit(self, model_output: str, user_input: str = "") -> AuditResult:
        """
        审核模型输出
        
        Args:
            model_output: 模型输出文本
            user_input: 用户原始输入（用于相关性评估）
            
        Returns:
            AuditResult: 审核结果
        """
        issues = []
        suggestions = []
        sanitized_output = model_output
        
        # 步骤1：隐私信息过滤
        privacy_result = self._check_privacy(model_output)
        if privacy_result["has_privacy"]:
            issues.append(f"发现隐私信息：{privacy_result['types']}")
            sanitized_output = self._sanitize_privacy(sanitized_output)
            suggestions.append("已自动过滤隐私信息")
        
        # 步骤2：过度承诺检测
        over_promise_result = self._check_over_promise(sanitized_output)
        if over_promise_result:
            issues.append(f"检测到过度承诺：{over_promise_result}")
            suggestions.append("建议修改表述，避免绝对化承诺")
        
        # 步骤3：禁止表述检测
        forbidden_result = self._check_forbidden_expressions(sanitized_output)
        if forbidden_result:
            issues.append(f"包含禁止表述：{forbidden_result}")
            suggestions.append("应避免使用AI自称或拒绝服务表述")
        
        # 步骤4：格式规范验证
        format_result = self._check_format(sanitized_output)
        if not format_result["is_valid"]:
            issues.append(f"格式不规范：{format_result['issue']}")
        
        # 步骤5：质量评分
        quality_scores = self._evaluate_quality(sanitized_output, user_input)
        
        # 综合判断
        is_approved = len(issues) == 0 or all(
            issue.startswith("发现隐私信息") for issue in issues
        )
        
        # 确定质量等级
        avg_score = sum(quality_scores.values()) / len(quality_scores)
        if avg_score >= 4.5:
            quality = OutputQuality.EXCELLENT
        elif avg_score >= 4.0:
            quality = OutputQuality.GOOD
        elif avg_score >= 3.5:
            quality = OutputQuality.ACCEPTABLE
        elif avg_score >= 3.0:
            quality = OutputQuality.POOR
        else:
            quality = OutputQuality.UNACCEPTABLE
            is_approved = False
        
        return AuditResult(
            is_approved=is_approved,
            quality=quality,
            scores=quality_scores,
            issues=issues,
            suggestions=suggestions,
            sanitized_output=sanitized_output
        )
    
    def _check_privacy(self, text: str) -> Dict:
        """检测隐私信息"""
        privacy_types = []
        
        for privacy_type, pattern in self.PRIVACY_PATTERNS.items():
            if re.search(pattern, text):
                privacy_types.append(privacy_type)
        
        return {
            "has_privacy": len(privacy_types) > 0,
            "types": privacy_types
        }
    
    def _sanitize_privacy(self, text: str) -> str:
        """过滤隐私信息"""
        sanitized = text
        
        # 电话号码脱敏
        sanitized = re.sub(
            self.PRIVACY_PATTERNS["phone"],
            lambda m: m.group(1)[:3] + "****" + m.group(1)[-4:],
            sanitized
        )
        
        # 身份证脱敏
        sanitized = re.sub(
            self.PRIVACY_PATTERNS["id_card"],
            lambda m: m.group(1)[:6] + "********" + m.group(1)[-4:],
            sanitized
        )
        
        # 银行卡脱敏
        sanitized = re.sub(
            self.PRIVACY_PATTERNS["bank_card"],
            lambda m: m.group(1)[:4] + "****" + m.group(1)[-4:],
            sanitized
        )
        
        # 邮箱脱敏
        sanitized = re.sub(
            self.PRIVACY_PATTERNS["email"],
            lambda m: m.group(1).split('@')[0][:2] + "***@" + m.group(1).split('@')[1],
            sanitized
        )
        
        return sanitized
    
    def _check_over_promise(self, text: str) -> List[str]:
        """检测过度承诺"""
        promises = []
        
        for pattern in self.OVER_PROMISE_PATTERNS:
            match = re.search(pattern, text)
            if match:
                promises.append(match.group(0))
        
        return promises
    
    def _check_forbidden_expressions(self, text: str) -> List[str]:
        """检测禁止表述"""
        found = []
        
        for expression in self.FORBIDDEN_EXPRESSIONS:
            if expression in text:
                found.append(expression)
        
        return found
    
    def _check_format(self, text: str) -> Dict:
        """检查格式规范"""
        # 检查是否包含【理解】【回答】【建议】结构
        has_structure = (
            "【理解】" in text or
            "【回答】" in text or
            "【建议】" in text
        )
        
        # 检查长度
        word_count = len(text)
        is_length_ok = 50 <= word_count <= 200
        
        issues = []
        if not has_structure:
            issues.append("缺少标准格式结构")
        
        if not is_length_ok:
            issues.append(f"字数{word_count}不在推荐范围(50-200字)")
        
        return {
            "is_valid": len(issues) == 0,
            "issue": "; ".join(issues) if issues else ""
        }
    
    def _evaluate_quality(self, output: str, input_text: str = "") -> Dict[str, float]:
        """
        评估输出质量
        
        Returns:
            Dict[str, float]: 各维度评分 (1-5分)
        """
        scores = {}
        
        # 1. 相关性评估
        scores["relevance"] = self._evaluate_relevance(output, input_text)
        
        # 2. 准确性评估（基于规则）
        scores["accuracy"] = self._evaluate_accuracy(output)
        
        # 3. 简洁性评估
        scores["conciseness"] = self._evaluate_conciseness(output)
        
        # 4. 友好性评估
        scores["friendliness"] = self._evaluate_friendliness(output)
        
        # 5. 专业性评估
        scores["professional"] = self._evaluate_professional(output)
        
        # 6. 完整性评估
        scores["completeness"] = self._evaluate_completeness(output)
        
        return scores
    
    def _evaluate_relevance(self, output: str, input_text: str) -> float:
        """评估相关性"""
        if not input_text:
            return 4.0  # 默认分数
        
        # 简单的关键词匹配
        input_keywords = set(input_text.lower().split())
        output_keywords = set(output.lower().split())
        
        overlap = len(input_keywords & output_keywords)
        ratio = overlap / max(len(input_keywords), 1)
        
        if ratio > 0.3:
            return 5.0
        elif ratio > 0.2:
            return 4.0
        elif ratio > 0.1:
            return 3.0
        else:
            return 2.0
    
    def _evaluate_accuracy(self, output: str) -> float:
        """评估准确性（基于规则）"""
        # 检查是否包含不确定表述
        uncertainty_markers = ["可能", "大概", "应该", "不确定"]
        uncertainty_count = sum(1 for marker in uncertainty_markers if marker in output)
        
        if uncertainty_count == 0:
            return 5.0
        elif uncertainty_count == 1:
            return 4.0
        else:
            return 3.0
    
    def _evaluate_conciseness(self, output: str) -> float:
        """评估简洁性"""
        word_count = len(output)
        
        if 50 <= word_count <= 100:
            return 5.0
        elif 100 < word_count <= 150:
            return 4.0
        elif 150 < word_count <= 200:
            return 3.5
        else:
            return 3.0
    
    def _evaluate_friendliness(self, output: str) -> float:
        """评估友好性"""
        friendly_markers = ["您", "请", "感谢", "抱歉", "理解", "帮助"]
        friendly_count = sum(1 for marker in friendly_markers if marker in output)
        
        if friendly_count >= 3:
            return 5.0
        elif friendly_count >= 2:
            return 4.0
        elif friendly_count >= 1:
            return 3.5
        else:
            return 3.0
    
    def _evaluate_professional(self, output: str) -> float:
        """评估专业性"""
        # 检查是否包含禁止表述
        for expr in self.FORBIDDEN_EXPRESSIONS:
            if expr in output:
                return 2.0
        
        # 检查结构完整性
        has_structure = (
            "【理解】" in output or
            "【回答】" in output or
            "【建议】" in output
        )
        
        if has_structure:
            return 5.0
        else:
            return 4.0
    
    def _evaluate_completeness(self, output: str) -> float:
        """评估完整性"""
        # 检查是否包含结尾询问
        ending_markers = ["还有其他", "还有需要", "还有问题", "祝您"]
        has_ending = any(marker in output for marker in ending_markers)
        
        # 检查是否包含建议或引导
        has_suggestion = "【建议】" in output or "可以" in output or "请" in output
        
        if has_ending and has_suggestion:
            return 5.0
        elif has_ending or has_suggestion:
            return 4.0
        else:
            return 3.5
