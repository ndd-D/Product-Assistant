"""
缓存管理模块 - 扩展层
提供高频问题和检索结果的缓存能力，提升响应速度和降低成本
"""

from typing import Dict, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class CacheItem:
    """缓存项"""
    key: str
    value: Any
    created_at: datetime
    expires_at: datetime
    hit_count: int = 0


class CacheManager:
    """
    缓存管理器
    
    功能：
    1. 高频问题缓存（退货流程、发货时间等）
    2. 商品检索结果缓存
    3. FAQ答案缓存
    4. 自动过期清理
    5. 缓存命中率统计
    """
    
    # 默认缓存时长（秒）
    DEFAULT_TTL = 3600  # 1小时
    
    # 高频问题预定义缓存
    HIGH_FREQUENCY_QUESTIONS = {
        "退货流程": "退货流程：登录APP→我的订单→选择订单→申请退货→选择原因→等待审核→寄回商品→退款到账（3-5个工作日）",
        "发货时间": "现货商品24小时内发货，您可在订单详情页查看物流信息。预售商品按页面提示时间发货。",
        "退换货政策": "支持7天无理由退货，商品需保持完好、包装齐全、不影响二次销售。质量问题支持15天换货。",
        "保修政策": "全国联保，主机1年保修，配件3个月保修。非人为损坏免费维修。",
        "支付方式": "支持支付宝、微信支付、银联卡、花呗分期等多种支付方式。",
        "运费政策": "订单满99元包邮，不满99元运费10元。",
        "发票问题": "下单时可选择开具电子发票，订单完成后自动发送到您的邮箱。",
        "物流查询": "登录APP→我的订单→点击订单→查看物流，可实时查看快递进度。",
    }
    
    def __init__(self, default_ttl: int = None):
        """
        初始化缓存管理器
        
        Args:
            default_ttl: 默认缓存时长（秒）
        """
        self.default_ttl = default_ttl or self.DEFAULT_TTL
        self.cache: Dict[str, CacheItem] = {}
        
        # 统计数据
        self.total_requests = 0
        self.cache_hits = 0
        self.cache_misses = 0
        
        # 初始化高频问题缓存
        self._init_high_frequency_cache()
    
    def _init_high_frequency_cache(self):
        """初始化高频问题缓存"""
        for question, answer in self.HIGH_FREQUENCY_QUESTIONS.items():
            self.set(
                key=f"faq_{question}",
                value=answer,
                ttl=86400  # 24小时
            )
        
        logger.info(f"Initialized {len(self.HIGH_FREQUENCY_QUESTIONS)} high-frequency cache items")
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            Optional[Any]: 缓存值，不存在或已过期返回None
        """
        self.total_requests += 1
        
        cache_item = self.cache.get(key)
        
        if not cache_item:
            self.cache_misses += 1
            return None
        
        # 检查是否过期
        if datetime.now() > cache_item.expires_at:
            self.cache_misses += 1
            del self.cache[key]
            logger.debug(f"Cache expired: {key}")
            return None
        
        # 命中缓存
        self.cache_hits += 1
        cache_item.hit_count += 1
        
        logger.debug(f"Cache hit: {key} (hits: {cache_item.hit_count})")
        return cache_item.value
    
    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ):
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 缓存时长（秒），不指定则使用默认值
        """
        ttl = ttl or self.default_ttl
        now = datetime.now()
        
        cache_item = CacheItem(
            key=key,
            value=value,
            created_at=now,
            expires_at=now + timedelta(seconds=ttl),
            hit_count=0
        )
        
        self.cache[key] = cache_item
        logger.debug(f"Cache set: {key} (TTL: {ttl}s)")
    
    def delete(self, key: str):
        """
        删除缓存
        
        Args:
            key: 缓存键
        """
        if key in self.cache:
            del self.cache[key]
            logger.debug(f"Cache deleted: {key}")
    
    def clear(self):
        """清空所有缓存"""
        self.cache.clear()
        logger.info("Cache cleared")
    
    def clear_expired(self):
        """清理过期缓存"""
        now = datetime.now()
        expired_keys = [
            key for key, item in self.cache.items()
            if now > item.expires_at
        ]
        
        for key in expired_keys:
            del self.cache[key]
        
        if expired_keys:
            logger.info(f"Cleared {len(expired_keys)} expired cache items")
    
    def get_hit_rate(self) -> float:
        """
        获取缓存命中率
        
        Returns:
            float: 命中率（0-1）
        """
        if self.total_requests == 0:
            return 0.0
        return self.cache_hits / self.total_requests
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            Dict: 统计信息
        """
        return {
            "total_items": len(self.cache),
            "total_requests": self.total_requests,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "hit_rate": self.get_hit_rate(),
            "top_items": self._get_top_items(10)
        }
    
    def _get_top_items(self, limit: int = 10) -> list:
        """获取访问次数最多的缓存项"""
        sorted_items = sorted(
            self.cache.items(),
            key=lambda x: x[1].hit_count,
            reverse=True
        )
        
        return [
            {
                "key": key,
                "hit_count": item.hit_count,
                "created_at": item.created_at.isoformat(),
                "expires_at": item.expires_at.isoformat()
            }
            for key, item in sorted_items[:limit]
        ]
    
    def cache_product_search(
        self,
        query: str,
        category: Optional[str],
        result: Dict
    ):
        """
        缓存商品检索结果
        
        Args:
            query: 搜索关键词
            category: 商品类别
            result: 检索结果
        """
        cache_key = f"product_search_{query}_{category or 'all'}"
        self.set(cache_key, result, ttl=1800)  # 30分钟
    
    def get_cached_product_search(
        self,
        query: str,
        category: Optional[str]
    ) -> Optional[Dict]:
        """
        获取缓存的商品检索结果
        
        Args:
            query: 搜索关键词
            category: 商品类别
            
        Returns:
            Optional[Dict]: 缓存的检索结果
        """
        cache_key = f"product_search_{query}_{category or 'all'}"
        return self.get(cache_key)
    
    def cache_product_info(
        self,
        product_id: str,
        question_type: str,
        result: Dict
    ):
        """
        缓存商品信息查询结果
        
        Args:
            product_id: 商品ID
            question_type: 问题类型
            result: 查询结果
        """
        cache_key = f"product_info_{product_id}_{question_type}"
        self.set(cache_key, result, ttl=1800)  # 30分钟
    
    def get_cached_product_info(
        self,
        product_id: str,
        question_type: str
    ) -> Optional[Dict]:
        """
        获取缓存的商品信息查询结果
        
        Args:
            product_id: 商品ID
            question_type: 问题类型
            
        Returns:
            Optional[Dict]: 缓存的查询结果
        """
        cache_key = f"product_info_{product_id}_{question_type}"
        return self.get(cache_key)


# 全局缓存管理器实例
_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """获取全局缓存管理器实例"""
    global _cache_manager
    if _cache_manager is None:
        _cache_manager = CacheManager()
    return _cache_manager
