"""
评估监控模块 - 优化层
负责实时监控 Agent 性能和质量，支持持续优化
"""

from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class MetricRecord:
    """指标记录"""
    timestamp: str
    metric_name: str
    metric_value: float
    tags: Dict[str, str] = field(default_factory=dict)


@dataclass
class PerformanceMetrics:
    """性能指标"""
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    avg_response_time: float = 0.0
    p95_response_time: float = 0.0
    avg_tokens_used: int = 0
    
    def to_dict(self) -> Dict:
        return {
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "success_rate": (
                self.successful_requests / self.total_requests
                if self.total_requests > 0 else 0
            ),
            "avg_response_time": self.avg_response_time,
            "p95_response_time": self.p95_response_time,
            "avg_tokens_used": self.avg_tokens_used
        }


@dataclass
class QualityMetrics:
    """质量指标"""
    total_evaluated: int = 0
    avg_quality_score: float = 0.0
    excellent_count: int = 0
    good_count: int = 0
    acceptable_count: int = 0
    poor_count: int = 0
    dimension_scores: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "total_evaluated": self.total_evaluated,
            "avg_quality_score": self.avg_quality_score,
            "excellent_rate": (
                self.excellent_count / self.total_evaluated
                if self.total_evaluated > 0 else 0
            ),
            "good_rate": (
                (self.excellent_count + self.good_count) / self.total_evaluated
                if self.total_evaluated > 0 else 0
            ),
            "dimension_scores": self.dimension_scores
        }


class AgentMonitor:
    """
    Agent 监控器
    
    功能：
    1. 实时性能监控（响应时间、成功率、Token 使用）
    2. 质量评估跟踪（多维度评分趋势）
    3. 异常告警（错误率、响应超时、质量下降）
    4. 数据记录（支持后续分析和优化）
    """
    
    def __init__(self, alert_thresholds: Optional[Dict] = None):
        """
        Args:
            alert_thresholds: 告警阈值配置
        """
        self.performance_metrics = PerformanceMetrics()
        self.quality_metrics = QualityMetrics()
        self.metric_records: List[MetricRecord] = []
        
        # 默认告警阈值
        self.alert_thresholds = alert_thresholds or {
            "error_rate": 0.05,  # 错误率超过 5%
            "response_time": 3.0,  # 响应时间超过 3 秒
            "quality_score": 3.5,  # 质量评分低于 3.5
        }
        
        # 响应时间记录（用于计算 P95）
        self._response_times: List[float] = []
    
    def record_request(
        self,
        response_time: float,
        success: bool,
        tokens_used: int = 0,
        error_message: Optional[str] = None
    ):
        """
        记录请求
        
        Args:
            response_time: 响应时间（秒）
            success: 是否成功
            tokens_used: 使用的 Token 数量
            error_message: 错误信息（如果失败）
        """
        # 更新性能指标
        self.performance_metrics.total_requests += 1
        
        if success:
            self.performance_metrics.successful_requests += 1
        else:
            self.performance_metrics.failed_requests += 1
            logger.warning(f"Request failed: {error_message}")
        
        # 更新响应时间统计
        self._response_times.append(response_time)
        self.performance_metrics.avg_response_time = (
            sum(self._response_times) / len(self._response_times)
        )
        
        # 计算 P95
        if len(self._response_times) >= 20:
            sorted_times = sorted(self._response_times)
            p95_index = int(len(sorted_times) * 0.95)
            self.performance_metrics.p95_response_time = sorted_times[p95_index]
        
        # 更新 Token 使用
        if tokens_used > 0:
            current_total = (
                self.performance_metrics.avg_tokens_used *
                (self.performance_metrics.total_requests - 1)
            )
            self.performance_metrics.avg_tokens_used = int(
                (current_total + tokens_used) /
                self.performance_metrics.total_requests
            )
        
        # 记录指标
        self._record_metric("response_time", response_time)
        self._record_metric("success_rate", 1.0 if success else 0.0)
        
        # 检查告警
        self._check_alerts()
    
    def record_quality(
        self,
        quality_scores: Dict[str, float],
        overall_quality: str
    ):
        """
        记录质量评估
        
        Args:
            quality_scores: 各维度评分
            overall_quality: 整体质量等级
        """
        self.quality_metrics.total_evaluated += 1
        
        # 更新计数
        if overall_quality == "excellent":
            self.quality_metrics.excellent_count += 1
        elif overall_quality == "good":
            self.quality_metrics.good_count += 1
        elif overall_quality == "acceptable":
            self.quality_metrics.acceptable_count += 1
        else:
            self.quality_metrics.poor_count += 1
        
        # 计算平均分
        avg_score = sum(quality_scores.values()) / len(quality_scores)
        
        current_total = (
            self.quality_metrics.avg_quality_score *
            (self.quality_metrics.total_evaluated - 1)
        )
        self.quality_metrics.avg_quality_score = (
            (current_total + avg_score) /
            self.quality_metrics.total_evaluated
        )
        
        # 更新维度评分
        for dimension, score in quality_scores.items():
            if dimension not in self.quality_metrics.dimension_scores:
                self.quality_metrics.dimension_scores[dimension] = 0.0
            
            current_dim_total = (
                self.quality_metrics.dimension_scores[dimension] *
                (self.quality_metrics.total_evaluated - 1)
            )
            self.quality_metrics.dimension_scores[dimension] = (
                (current_dim_total + score) /
                self.quality_metrics.total_evaluated
            )
        
        # 记录指标
        self._record_metric("quality_score", avg_score)
        for dimension, score in quality_scores.items():
            self._record_metric(f"quality_{dimension}", score, {"dimension": dimension})
    
    def _record_metric(
        self,
        metric_name: str,
        metric_value: float,
        tags: Optional[Dict[str, str]] = None
    ):
        """记录指标"""
        record = MetricRecord(
            timestamp=datetime.now().isoformat(),
            metric_name=metric_name,
            metric_value=metric_value,
            tags=tags or {}
        )
        self.metric_records.append(record)
        
        # 保持最近 1000 条记录
        if len(self.metric_records) > 1000:
            self.metric_records = self.metric_records[-1000:]
    
    def _check_alerts(self):
        """检查告警"""
        alerts = []
        
        # 检查错误率
        if self.performance_metrics.total_requests >= 10:
            error_rate = (
                self.performance_metrics.failed_requests /
                self.performance_metrics.total_requests
            )
            if error_rate > self.alert_thresholds["error_rate"]:
                alerts.append(
                    f"High error rate: {error_rate:.2%} "
                    f"(threshold: {self.alert_thresholds['error_rate']:.2%})"
                )
        
        # 检查响应时间
        if self.performance_metrics.p95_response_time > \
           self.alert_thresholds["response_time"]:
            alerts.append(
                f"Slow response: P95 = {self.performance_metrics.p95_response_time:.2f}s "
                f"(threshold: {self.alert_thresholds['response_time']}s)"
            )
        
        # 检查质量评分
        if self.quality_metrics.total_evaluated >= 5 and \
           self.quality_metrics.avg_quality_score < \
           self.alert_thresholds["quality_score"]:
            alerts.append(
                f"Low quality score: {self.quality_metrics.avg_quality_score:.2f} "
                f"(threshold: {self.alert_thresholds['quality_score']})"
            )
        
        # 记录告警
        if alerts:
            for alert in alerts:
                logger.warning(f"ALERT: {alert}")
    
    def get_dashboard(self) -> Dict:
        """
        获取监控面板数据
        
        Returns:
            Dict: 包含性能和质量的监控数据
        """
        return {
            "timestamp": datetime.now().isoformat(),
            "performance": self.performance_metrics.to_dict(),
            "quality": self.quality_metrics.to_dict(),
            "recent_metrics": [
                {
                    "timestamp": r.timestamp,
                    "name": r.metric_name,
                    "value": r.metric_value,
                    "tags": r.tags
                }
                for r in self.metric_records[-20:]  # 最近 20 条
            ]
        }
    
    def export_metrics(self, file_path: str):
        """
        导出指标数据
        
        Args:
            file_path: 导出文件路径
        """
        data = {
            "exported_at": datetime.now().isoformat(),
            "performance": self.performance_metrics.to_dict(),
            "quality": self.quality_metrics.to_dict(),
            "metrics": [
                {
                    "timestamp": r.timestamp,
                    "name": r.metric_name,
                    "value": r.metric_value,
                    "tags": r.tags
                }
                for r in self.metric_records
            ]
        }
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Metrics exported to {file_path}")
    
    def get_summary(self) -> str:
        """
        获取监控摘要
        
        Returns:
            str: 监控摘要文本
        """
        perf = self.performance_metrics
        qual = self.quality_metrics
        
        summary = f"""
=== Agent 监控摘要 ===

📊 性能指标
- 总请求数: {perf.total_requests}
- 成功率: {(perf.successful_requests / perf.total_requests * 100) if perf.total_requests > 0 else 0:.1f}%
- 平均响应时间: {perf.avg_response_time:.2f}s
- P95 响应时间: {perf.p95_response_time:.2f}s
- 平均 Token 使用: {perf.avg_tokens_used}

🎯 质量指标
- 评估次数: {qual.total_evaluated}
- 平均质量评分: {qual.avg_quality_score:.2f}/5.0
- 优秀率: {(qual.excellent_count / qual.total_evaluated * 100) if qual.total_evaluated > 0 else 0:.1f}%
- 良好率: {((qual.excellent_count + qual.good_count) / qual.total_evaluated * 100) if qual.total_evaluated > 0 else 0:.1f}%

📈 维度评分
"""
        
        for dimension, score in qual.dimension_scores.items():
            summary += f"- {dimension}: {score:.2f}/5.0\n"
        
        return summary


# 全局监控器实例
_global_monitor: Optional[AgentMonitor] = None


def get_monitor() -> AgentMonitor:
    """获取全局监控器实例"""
    global _global_monitor
    if _global_monitor is None:
        _global_monitor = AgentMonitor()
    return _global_monitor
