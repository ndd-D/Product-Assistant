"""
意图路由器 - 核心层
负责识别用户意图并路由到合适的处理策略
"""

from typing import Dict, List, Tuple
from enum import Enum
from dataclasses import dataclass


class IntentType(Enum):
    """意图类型"""
    CONSULTATION = "consultation"  # 咨询类
    ORDER_QUERY = "order_query"    # 查单类
    RETURN_REFUND = "return_refund"  # 退货退款类
    COMPLAINT = "complaint"        # 投诉类
    GENERAL = "general"            # 通用类


@dataclass
class IntentResult:
    """意图识别结果"""
    intent_type: IntentType
    confidence: float
    keywords: List[str]
    sub_category: str
    priority: int  # 优先级，数字越小优先级越高


class IntentRouter:
    """
    意图路由器
    
    功能：
    1. 意图识别（咨询/查单/退货/投诉）
    2. 复杂度评估（简单/中等/复杂）
    3. 优先级排序
    4. 动态路由策略
    """
    
    # 意图关键词映射
    INTENT_KEYWORDS = {
        IntentType.CONSULTATION: {
            "keywords": [
                "商品", "产品", "价格", "优惠", "活动", "库存",
                "规格", "型号", "功能", "怎么样", "好不好",
                "对比", "推荐", "建议", "适合"
            ],
            "sub_categories": {
                "price": ["价格", "多少钱", "优惠", "便宜", "折扣"],
                "product": ["商品", "产品", "规格", "型号", "功能"],
                "advice": ["推荐", "建议", "适合", "怎么选"],
                "stock": ["库存", "有货", "什么时候有"]
            }
        },
        IntentType.ORDER_QUERY: {
            "keywords": [
                "订单", "发货", "物流", "快递", "配送",
                "到哪了", "什么时候到", "签收", "查订单"
            ],
            "sub_categories": {
                "status": ["订单状态", "到哪了", "发货了吗"],
                "logistics": ["快递", "物流", "配送", "送到哪了"],
                "time": ["什么时候到", "多久到", "预计"]
            }
        },
        IntentType.RETURN_REFUND: {
            "keywords": [
                "退货", "退款", "换货", "售后", "质量",
                "不喜欢", "不合适", "有问题", "坏了"
            ],
            "sub_categories": {
                "return": ["退货", "退了", "不想要"],
                "exchange": ["换货", "换一个", "更换"],
                "refund": ["退款", "退钱", "质量问题"],
                "quality": ["质量", "坏了", "有问题", "瑕疵"]
            }
        },
        IntentType.COMPLAINT: {
            "keywords": [
                "投诉", "举报", "差评", "不满", "垃圾",
                "骗子", "气愤", "愤怒", "态度差"
            ],
            "sub_categories": {
                "service": ["态度", "客服", "服务"],
                "logistics": ["快递", "配送", "物流"],
                "product": ["质量", "假货", "次品"],
                "general": ["投诉", "举报", "差评"]
            }
        },
        IntentType.GENERAL: {
            "keywords": ["你好", "在吗", "客服", "帮助", "谢谢"],
            "sub_categories": {
                "greeting": ["你好", "在吗", "客服"],
                "thanks": ["谢谢", "感谢"],
                "help": ["帮助", "怎么联系"]
            }
        }
    }
    
    # 复杂度评估规则
    COMPLEXITY_RULES = {
        "simple": {
            "patterns": ["你好", "在吗", "谢谢", "价格"],
            "max_length": 20
        },
        "medium": {
            "patterns": ["订单", "物流", "退货", "换货"],
            "max_length": 50
        },
        "complex": {
            "patterns": ["投诉", "质量", "纠纷", "赔偿"],
            "max_length": None
        }
    }
    
    def identify_intent(self, user_input: str) -> IntentResult:
        """
        识别用户意图
        
        Args:
            user_input: 用户输入
            
        Returns:
            IntentResult: 意图识别结果
        """
        user_input_lower = user_input.lower()
        
        # 计算各意图的匹配分数
        intent_scores = {}
        matched_keywords = {}
        
        for intent_type, intent_config in self.INTENT_KEYWORDS.items():
            score = 0
            keywords_found = []
            
            for keyword in intent_config["keywords"]:
                if keyword in user_input_lower:
                    score += 1
                    keywords_found.append(keyword)
            
            intent_scores[intent_type] = score
            matched_keywords[intent_type] = keywords_found
        
        # 选择得分最高的意图
        best_intent = max(intent_scores, key=intent_scores.get)
        best_score = intent_scores[best_intent]
        
        # 计算置信度
        total_keywords = len(self.INTENT_KEYWORDS[best_intent]["keywords"])
        confidence = min(best_score / max(total_keywords * 0.3, 1), 1.0)
        
        # 识别子类别
        sub_category = self._identify_sub_category(
            user_input_lower,
            self.INTENT_KEYWORDS[best_intent]["sub_categories"]
        )
        
        # 确定优先级
        priority = self._calculate_priority(best_intent, confidence)
        
        return IntentResult(
            intent_type=best_intent,
            confidence=confidence,
            keywords=matched_keywords[best_intent],
            sub_category=sub_category,
            priority=priority
        )
    
    def _identify_sub_category(
        self,
        user_input: str,
        sub_categories: Dict[str, List[str]]
    ) -> str:
        """识别子类别"""
        for sub_cat, keywords in sub_categories.items():
            for keyword in keywords:
                if keyword in user_input:
                    return sub_cat
        return "general"
    
    def _calculate_priority(
        self,
        intent_type: IntentType,
        confidence: float
    ) -> int:
        """
        计算优先级
        
        优先级规则：
        1. 投诉类优先级最高（1）
        2. 置信度越高优先级越高
        """
        base_priority = {
            IntentType.COMPLAINT: 1,
            IntentType.RETURN_REFUND: 2,
            IntentType.ORDER_QUERY: 3,
            IntentType.CONSULTATION: 4,
            IntentType.GENERAL: 5
        }
        
        priority = base_priority.get(intent_type, 5)
        
        # 置信度调整
        if confidence < 0.3:
            priority += 1
        
        return priority
    
    def assess_complexity(self, user_input: str, intent: IntentResult) -> str:
        """
        评估任务复杂度
        
        Args:
            user_input: 用户输入
            intent: 意图识别结果
            
        Returns:
            str: 复杂度等级（simple/medium/complex）
        """
        # 长度检查
        input_length = len(user_input)
        
        # 规则匹配
        for complexity, rules in self.COMPLEXITY_RULES.items():
            # 检查模式匹配
            for pattern in rules["patterns"]:
                if pattern in user_input:
                    # 检查长度限制
                    if rules["max_length"] is None or \
                       input_length <= rules["max_length"]:
                        return complexity
        
        # 默认复杂度
        if intent.intent_type == IntentType.COMPLAINT:
            return "complex"
        elif intent.intent_type in [IntentType.RETURN_REFUND, IntentType.ORDER_QUERY]:
            return "medium"
        else:
            return "simple"
    
    def get_routing_strategy(
        self,
        intent: IntentResult,
        complexity: str
    ) -> Dict:
        """
        获取路由策略
        
        Args:
            intent: 意图识别结果
            complexity: 复杂度评估
            
        Returns:
            Dict: 路由策略配置
        """
        strategy = {
            "model": "doubao-seed-1-8-251228",  # 默认模型
            "temperature": 0.3,
            "use_reflection": False,
            "need_tools": False,
            "priority": intent.priority
        }
        
        # 根据复杂度调整策略
        if complexity == "simple":
            strategy["model"] = "doubao-seed-1-6-flash-250615"  # 轻量模型
            strategy["temperature"] = 0.2
        
        elif complexity == "complex":
            strategy["model"] = "doubao-seed-2-0-pro-260215"  # 旗舰模型
            strategy["temperature"] = 0.4
            strategy["use_reflection"] = True  # 启用反思
        
        # 根据意图类型调整
        if intent.intent_type == IntentType.COMPLAINT:
            strategy["temperature"] = 0.5  # 更灵活的回复
            strategy["priority"] = 1
        
        return strategy
