"""
知识库检索模块 - 扩展层
负责加载和检索商品知识库，提供动态信息查询能力
"""

import json
import os
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class Product:
    """商品信息"""
    product_id: str
    name: str
    brand: str
    category: str
    price: float
    original_price: float
    specs: Dict[str, str]
    features: List[str]
    stock_status: str
    promotion: str
    tags: List[str]
    common_questions: Dict[str, str]


@dataclass
class SearchResult:
    """检索结果"""
    success: bool
    data: Optional[Dict]
    message: str
    relevance_score: float


class KnowledgeBase:
    """
    知识库检索系统
    
    功能：
    1. 商品信息检索（关键词匹配）
    2. 政策信息查询（退货、保修、发货等）
    3. FAQ 快速查询
    4. 促销活动查询
    """
    
    def __init__(self, knowledge_file: str = "assets/data/digital_products.json"):
        """
        初始化知识库
        
        Args:
            knowledge_file: 知识库文件路径
        """
        self.knowledge_file = knowledge_file
        self.products: List[Product] = []
        self.policies: Dict = {}
        self.faqs: Dict = {}
        self.promotions: List[Dict] = []
        
        self._load_knowledge_base()
    
    def _load_knowledge_base(self):
        """加载知识库数据"""
        try:
            workspace_path = os.getenv("COZE_WORKSPACE_PATH", "/workspace/projects")
            file_path = os.path.join(workspace_path, self.knowledge_file)
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 加载商品
            for product_data in data.get("products", []):
                product = Product(
                    product_id=product_data["product_id"],
                    name=product_data["name"],
                    brand=product_data["brand"],
                    category=product_data["category"],
                    price=product_data["price"],
                    original_price=product_data["original_price"],
                    specs=product_data["specs"],
                    features=product_data["features"],
                    stock_status=product_data["stock_status"],
                    promotion=product_data["promotion"],
                    tags=product_data["tags"],
                    common_questions=product_data["common_questions"]
                )
                self.products.append(product)
            
            # 加载政策
            self.policies = data.get("policies", {})
            
            # 加载FAQ
            self.faqs = data.get("faqs", {})
            
            # 加载促销
            self.promotions = data.get("promotions", [])
            
            logger.info(
                f"Knowledge base loaded: {len(self.products)} products, "
                f"{len(self.faqs)} FAQs"
            )
        
        except Exception as e:
            logger.error(f"Failed to load knowledge base: {e}")
            raise
    
    def search_product(
        self,
        query: str,
        category: Optional[str] = None,
        max_results: int = 3
    ) -> SearchResult:
        """
        搜索商品
        
        Args:
            query: 搜索关键词
            category: 商品类别（手机、耳机、平板、笔记本、配件）
            max_results: 最大返回结果数
            
        Returns:
            SearchResult: 检索结果
        """
        query_lower = query.lower()
        scored_products = []
        
        for product in self.products:
            # 类别过滤
            if category and product.category != category:
                continue
            
            # 计算相关性分数
            score = self._calculate_relevance(query_lower, product)
            
            if score > 0:
                scored_products.append((product, score))
        
        # 按相关性排序
        scored_products.sort(key=lambda x: x[1], reverse=True)
        
        # 返回结果
        if not scored_products:
            return SearchResult(
                success=False,
                data=None,
                message=f"未找到匹配'{query}'的商品",
                relevance_score=0.0
            )
        
        # 取前 max_results 个
        top_products = scored_products[:max_results]
        
        return SearchResult(
            success=True,
            data={
                "products": [
                    {
                        "product_id": p.product_id,
                        "name": p.name,
                        "brand": p.brand,
                        "category": p.category,
                        "price": p.price,
                        "original_price": p.original_price,
                        "specs": p.specs,
                        "features": p.features,
                        "stock_status": p.stock_status,
                        "promotion": p.promotion,
                        "tags": p.tags,
                        "common_questions": p.common_questions,
                        "relevance_score": score
                    }
                    for p, score in top_products
                ],
                "total_found": len(scored_products)
            },
            message=f"找到 {len(top_products)} 个相关商品",
            relevance_score=top_products[0][1]
        )
    
    def _calculate_relevance(self, query: str, product: Product) -> float:
        """
        计算查询与商品的相关性分数
        
        Args:
            query: 查询文本
            product: 商品对象
            
        Returns:
            float: 相关性分数（0-1）
        """
        score = 0.0
        
        # 商品名称匹配
        if query in product.name.lower():
            score += 0.5
        
        # 品牌匹配
        if query in product.brand.lower():
            score += 0.3
        
        # 标签匹配
        for tag in product.tags:
            if query in tag.lower():
                score += 0.2
        
        # 类别匹配
        if query in product.category.lower():
            score += 0.2
        
        # 规格关键词匹配
        for spec_value in product.specs.values():
            if query in spec_value.lower():
                score += 0.1
        
        # 特性匹配
        for feature in product.features:
            if query in feature.lower():
                score += 0.1
        
        return min(score, 1.0)  # 限制最大值为1.0
    
    def get_product_by_id(self, product_id: str) -> Optional[Product]:
        """
        根据商品ID获取商品
        
        Args:
            product_id: 商品ID
            
        Returns:
            Optional[Product]: 商品对象，未找到返回None
        """
        for product in self.products:
            if product.product_id == product_id:
                return product
        return None
    
    def get_product_info(self, product_id: str, question_type: str) -> SearchResult:
        """
        获取商品的特定信息
        
        Args:
            product_id: 商品ID
            question_type: 问题类型（续航、拍照、性能等）
            
        Returns:
            SearchResult: 检索结果
        """
        product = self.get_product_by_id(product_id)
        
        if not product:
            return SearchResult(
                success=False,
                data=None,
                message=f"未找到商品ID为'{product_id}'的商品",
                relevance_score=0.0
            )
        
        # 查询常见问题
        if question_type in product.common_questions:
            return SearchResult(
                success=True,
                data={
                    "product_name": product.name,
                    "question_type": question_type,
                    "answer": product.common_questions[question_type]
                },
                message="找到相关信息",
                relevance_score=1.0
            )
        
        # 未找到特定问题类型
        return SearchResult(
            success=True,
            data={
                "product_name": product.name,
                "specs": product.specs,
                "features": product.features
            },
            message="未找到特定问题答案，返回商品规格信息",
            relevance_score=0.5
        )
    
    def get_policy(self, policy_type: str) -> SearchResult:
        """
        获取政策信息
        
        Args:
            policy_type: 政策类型（退货、保修、发货、运费、支付等）
            
        Returns:
            SearchResult: 检索结果
        """
        # 关键词映射
        policy_mapping = {
            "退货": "return_policy",
            "退换货": "return_policy",
            "保修": "warranty",
            "维修": "warranty",
            "发货": "delivery",
            "配送": "delivery",
            "运费": "shipping_fee",
            "包邮": "shipping_fee",
            "支付": "payment",
            "付款": "payment"
        }
        
        policy_key = None
        for keyword, key in policy_mapping.items():
            if keyword in policy_type:
                policy_key = key
                break
        
        if not policy_key:
            return SearchResult(
                success=False,
                data=None,
                message=f"未找到'{policy_type}'相关的政策信息",
                relevance_score=0.0
            )
        
        policy_value = self.policies.get(policy_key, "")
        
        return SearchResult(
            success=True,
            data={
                "policy_type": policy_type,
                "content": policy_value
            },
            message="找到政策信息",
            relevance_score=1.0
        )
    
    def get_faq(self, question: str) -> SearchResult:
        """
        查询FAQ
        
        Args:
            question: 用户问题
            
        Returns:
            SearchResult: 检索结果
        """
        question_lower = question.lower()
        
        # 关键词匹配FAQ
        for faq_question, faq_answer in self.faqs.items():
            if faq_question in question_lower or any(
                keyword in question_lower
                for keyword in faq_question.split()
            ):
                return SearchResult(
                    success=True,
                    data={
                        "question": faq_question,
                        "answer": faq_answer
                    },
                    message="找到FAQ答案",
                    relevance_score=0.8
                )
        
        return SearchResult(
            success=False,
            data=None,
            message="未找到相关FAQ",
            relevance_score=0.0
        )
    
    def get_promotions(self) -> SearchResult:
        """
        获取当前促销活动
        
        Returns:
            SearchResult: 检索结果
        """
        return SearchResult(
            success=True,
            data={
                "promotions": self.promotions,
                "total_count": len(self.promotions)
            },
            message=f"当前有 {len(self.promotions)} 个促销活动",
            relevance_score=1.0
        )
    
    def get_categories(self) -> List[str]:
        """获取所有商品类别"""
        return list(set(product.category for product in self.products))
    
    def get_brands(self, category: Optional[str] = None) -> List[str]:
        """
        获取品牌列表
        
        Args:
            category: 可选的商品类别过滤
            
        Returns:
            List[str]: 品牌列表
        """
        brands = set()
        for product in self.products:
            if category and product.category != category:
                continue
            brands.add(product.brand)
        return list(brands)
    
    def search_by_price_range(
        self,
        min_price: float,
        max_price: float,
        category: Optional[str] = None
    ) -> SearchResult:
        """
        按价格区间搜索商品
        
        Args:
            min_price: 最低价格
            max_price: 最高价格
            category: 可选的商品类别过滤
            
        Returns:
            SearchResult: 检索结果
        """
        matched_products = []
        
        for product in self.products:
            if category and product.category != category:
                continue
            
            if min_price <= product.price <= max_price:
                matched_products.append(product)
        
        if not matched_products:
            return SearchResult(
                success=False,
                data=None,
                message=f"未找到价格在{min_price}-{max_price}元的商品",
                relevance_score=0.0
            )
        
        # 按价格排序
        matched_products.sort(key=lambda p: p.price)
        
        return SearchResult(
            success=True,
            data={
                "products": [
                    {
                        "product_id": p.product_id,
                        "name": p.name,
                        "brand": p.brand,
                        "price": p.price,
                        "category": p.category
                    }
                    for p in matched_products
                ],
                "price_range": f"{min_price}-{max_price}元",
                "total_found": len(matched_products)
            },
            message=f"找到 {len(matched_products)} 个商品",
            relevance_score=1.0
        )


# 全局知识库实例
_knowledge_base: Optional[KnowledgeBase] = None


def get_knowledge_base() -> KnowledgeBase:
    """获取全局知识库实例"""
    global _knowledge_base
    if _knowledge_base is None:
        _knowledge_base = KnowledgeBase()
    return _knowledge_base
