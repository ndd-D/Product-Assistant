"""
知识库查询工具 - Agent工具封装
为Agent提供知识库查询能力
"""

from typing import Dict, Any
from langchain.tools import tool

from extension.knowledge_base import get_knowledge_base
from optimization.cache import get_cache_manager


@tool
def search_product(query: str, category: str = None) -> str:
    """
    搜索商品信息
    
    Args:
        query: 搜索关键词（商品名称、品牌、功能等）
        category: 商品类别（手机、耳机、平板、笔记本、配件），可选
        
    Returns:
        str: 商品信息JSON字符串
    """
    cache = get_cache_manager()
    kb = get_knowledge_base()
    
    # 先查询缓存
    cached_result = cache.get_cached_product_search(query, category)
    if cached_result:
        import json
        return json.dumps(cached_result, ensure_ascii=False)
    
    # 查询知识库
    result = kb.search_product(query, category)
    
    if result.success:
        # 缓存结果
        cache.cache_product_search(query, category, result.data)
        import json
        return json.dumps(result.data, ensure_ascii=False)
    else:
        return f"未找到匹配'{query}'的商品"


@tool
def get_product_info(product_name: str, question_type: str = None) -> str:
    """
    获取商品的详细信息或特定问题的答案
    
    Args:
        product_name: 商品名称（如"Pro Max 旗舰手机"）
        question_type: 问题类型（续航、拍照、性能、重量等），可选
        
    Returns:
        str: 商品信息或答案
    """
    kb = get_knowledge_base()
    
    # 先搜索商品
    search_result = kb.search_product(product_name, max_results=1)
    
    if not search_result.success:
        return f"未找到商品'{product_name}'"
    
    product = search_result.data["products"][0]
    
    # 如果指定了问题类型
    if question_type:
        if question_type in product.get("common_questions", {}):
            answer = product["common_questions"][question_type]
            return f"{product['name']}的{question_type}情况：{answer}"
        else:
            # 返回规格信息
            return f"{product['name']}的主要规格：{product['specs']}"
    
    # 返回完整信息
    import json
    return json.dumps(product, ensure_ascii=False)


@tool
def get_policy_info(policy_type: str) -> str:
    """
    查询平台政策信息
    
    Args:
        policy_type: 政策类型（退货、保修、发货、运费、支付等）
        
    Returns:
        str: 政策内容
    """
    kb = get_knowledge_base()
    result = kb.get_policy(policy_type)
    
    if result.success:
        return result.data["content"]
    else:
        return f"未找到'{policy_type}'相关的政策信息"


@tool
def get_faq_answer(question: str) -> str:
    """
    查询常见问题答案
    
    Args:
        question: 用户问题
        
    Returns:
        str: FAQ答案
    """
    cache = get_cache_manager()
    
    # 先查询缓存
    cache_key = f"faq_{question}"
    cached_answer = cache.get(cache_key)
    if cached_answer:
        return cached_answer
    
    # 查询FAQ
    kb = get_knowledge_base()
    result = kb.get_faq(question)
    
    if result.success:
        # 缓存结果
        cache.set(cache_key, result.data["answer"], ttl=3600)
        return result.data["answer"]
    else:
        return "暂无此问题的标准答案，请咨询客服人员"


@tool
def get_promotions() -> str:
    """
    获取当前促销活动信息
    
    Returns:
        str: 促销活动列表
    """
    cache = get_cache_manager()
    
    # 先查询缓存
    cached_promotions = cache.get("promotions")
    if cached_promotions:
        import json
        return json.dumps(cached_promotions, ensure_ascii=False)
    
    # 查询促销活动
    kb = get_knowledge_base()
    result = kb.get_promotions()
    
    if result.success:
        # 缓存结果（促销活动缓存时间较短）
        cache.set("promotions", result.data, ttl=1800)
        import json
        return json.dumps(result.data, ensure_ascii=False)
    else:
        return "暂无促销活动"


@tool
def search_by_price(min_price: float, max_price: float, category: str = None) -> str:
    """
    按价格区间搜索商品
    
    Args:
        min_price: 最低价格
        max_price: 最高价格
        category: 商品类别，可选
        
    Returns:
        str: 符合价格区间的商品列表
    """
    kb = get_knowledge_base()
    result = kb.search_by_price_range(min_price, max_price, category)
    
    if result.success:
        import json
        return json.dumps(result.data, ensure_ascii=False)
    else:
        return result.message
