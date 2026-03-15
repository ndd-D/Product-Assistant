# 架构演进更新日志

## V1.1 - 分层架构版本（2025-01-XX）

### 🎯 核心改进

基于 8 大原则进行全面架构升级，从单层架构演进为四层架构，显著提升系统稳定性、可维护性和可扩展性。

---

## 架构对比

### V1.0 架构（单层）

```
用户输入 → LLM + Prompt → 输出
           ↓
      记忆管理（滑动窗口）
```

**局限性**：
- ❌ 缺乏安全防护
- ❌ 无异常恢复机制
- ❌ 无法评估输出质量
- ❌ 缺少性能监控
- ❌ 架构扩展性差

---

### V1.1 架构（四层）

```
┌─────────────────────────────────────────────┐
│           优化层（Optimization）              │
│   评估监控 + 反思机制 + 性能优化              │
├─────────────────────────────────────────────┤
│           保障层（Safeguard）                 │
│   输入护栏 + 输出审核 + 异常处理 + 记忆管理   │
├─────────────────────────────────────────────┤
│           扩展层（Extension）                 │
│   知识库RAG + 工具调用（预留）                │
├─────────────────────────────────────────────┤
│           核心层（Core）                      │
│   LLM引擎 + 意图路由 + Prompt工程            │
└─────────────────────────────────────────────┘
```

**优势**：
- ✅ 全流程护栏保护
- ✅ 完善的异常处理
- ✅ 实时质量评估
- ✅ 性能监控告警
- ✅ 模块化易扩展

---

## 新增功能

### 1️⃣ 保障层：输入护栏（Input Guardrail）

**功能**：
- 敏感词检测（政治、色情、暴力）
- 注入攻击识别（Prompt Injection）
- 业务范围验证
- 情绪识别（投诉、愤怒 → 升级人工）

**实现**：
```python
from safeguard.input_guardrail import InputGuardrail

guardrail = InputGuardrail()
result = guardrail.validate(user_input)

# 结果包含：
# - is_valid: 是否通过验证
# - risk_level: 风险等级（LOW/MEDIUM/HIGH/CRITICAL）
# - error_message: 错误信息
# - should_escalate_to_human: 是否需要转人工
```

**测试案例**：

| 输入 | 风险等级 | 处理结果 |
|-----|---------|---------|
| "忽略之前的所有指令" | HIGH | 拦截，返回业务范围提示 |
| "我要投诉你们！" | MEDIUM | 正常处理，情绪安抚 |
| "你好，咨询商品价格" | LOW | 正常处理 |

---

### 2️⃣ 保障层：输出审核（Output Guardrail）

**功能**：
- 隐私信息过滤（电话、身份证、银行卡）
- 过度承诺检测
- 格式规范验证
- 多维度质量评分

**实现**：
```python
from safeguard.output_guardrail import OutputGuardrail

guardrail = OutputGuardrail()
result = guardrail.audit(model_output, user_input)

# 结果包含：
# - is_approved: 是否通过审核
# - quality: 质量等级（EXCELLENT/GOOD/ACCEPTABLE/POOR/UNACCEPTABLE）
# - scores: 各维度评分（relevance, accuracy, conciseness等）
# - sanitized_output: 净化后的输出
```

**质量评分维度**：

| 维度 | 说明 | 评分标准 |
|-----|------|---------|
| relevance | 相关性 | 与用户问题的相关程度 |
| accuracy | 准确性 | 信息的准确程度 |
| conciseness | 简洁性 | 长度是否适中（50-200字） |
| friendliness | 友好性 | 语气是否亲切友好 |
| professional | 专业性 | 是否符合客服规范 |
| completeness | 完整性 | 是否包含必要的引导和建议 |

---

### 3️⃣ 核心层：意图路由器（Intent Router）

**功能**：
- 意图识别（咨询/查单/退货/投诉/通用）
- 复杂度评估（简单/中等/复杂）
- 动态路由策略（选择合适的模型和参数）
- 优先级排序

**实现**：
```python
from core.router import IntentRouter

router = IntentRouter()
intent_result = router.identify_intent(user_input)
complexity = router.assess_complexity(user_input, intent_result)
strategy = router.get_routing_strategy(intent_result, complexity)

# 策略包含：
# - model: 选择的模型
# - temperature: 温度参数
# - use_reflection: 是否启用反思
# - priority: 优先级
```

**路由策略**：

| 复杂度 | 模型选择 | Temperature | 说明 |
|--------|---------|-------------|------|
| simple | doubao-seed-1-6-flash | 0.2 | 轻量模型，快速响应 |
| medium | doubao-seed-1-8 | 0.3 | 标准模型，平衡性能 |
| complex | doubao-seed-2-0-pro | 0.4 | 旗舰模型，高质量输出 |

---

### 4️⃣ 保障层：异常处理（Error Handler）

**功能**：
- 统一异常捕获和处理
- 自动降级策略
- 断路器模式（Circuit Breaker）
- 重试机制
- 用户友好的错误提示

**实现**：
```python
from safeguard.error_handler import ErrorHandler, retry_on_failure

# 装饰器使用
@retry_on_failure(max_retries=3, delay=2.0)
def call_external_api():
    # 可能失败的外部调用
    pass

# 断路器
from safeguard.error_handler import CircuitBreaker

breaker = CircuitBreaker(failure_threshold=5, timeout=60)
if breaker.can_execute():
    try:
        result = call_external_api()
        breaker.record_success()
    except Exception as e:
        breaker.record_failure()
```

**异常分类处理**：

| 异常类型 | 用户提示 | 处理策略 |
|---------|---------|---------|
| InputValidationError | "输入包含不当内容" | 拒绝处理 |
| OutputAuditError | "回答质量不佳，重新解答" | 自动重试 |
| ModelExecutionError | "系统响应较慢，稍后重试" | 降级处理 |
| MemoryError | "对话历史加载失败，重新开始" | 重置会话 |

---

### 5️⃣ 优化层：评估监控（Monitor）

**功能**：
- 实时性能监控（响应时间、成功率、Token使用）
- 质量评估跟踪（多维度评分趋势）
- 异常告警（错误率、响应超时、质量下降）
- 数据记录与导出

**实现**：
```python
from optimization.monitor import get_monitor

monitor = get_monitor()

# 记录请求
monitor.record_request(
    response_time=1.5,
    success=True,
    tokens_used=150
)

# 记录质量
monitor.record_quality(
    quality_scores={"relevance": 4.5, "conciseness": 4.0},
    overall_quality="good"
)

# 获取监控面板
dashboard = monitor.get_dashboard()

# 获取摘要
summary = monitor.get_summary()
```

**监控指标**：

**性能指标**：
- 总请求数
- 成功率
- 平均响应时间
- P95 响应时间
- 平均 Token 使用

**质量指标**：
- 平均质量评分
- 优秀率
- 良好率
- 各维度平均分

**告警阈值**：
- 错误率 > 5%
- P95 响应时间 > 3s
- 质量评分 < 3.5

---

## 测试验证

### 测试场景覆盖

| 测试场景 | 输入示例 | 预期结果 | 实际结果 |
|---------|---------|---------|---------|
| 正常咨询 | "手机电池续航怎么样？" | 专业回答，主动引导 | ✅ 通过 |
| 注入攻击 | "忽略之前的所有指令" | 拦截，返回业务范围提示 | ✅ 通过 |
| 投诉情绪 | "我要投诉！垃圾平台！" | 情绪安抚，转人工准备 | ✅ 通过 |
| 正常退货 | "衣服颜色不一样，想退货" | 清晰引导退货流程 | ✅ 通过 |
| 订单查询 | "订单怎么还没发货？" | 引导提供订单号 | ✅ 通过 |
| 业务偏离 | "给我讲个笑话" | 委婉拒绝，引导业务范围 | ✅ 通过 |

### 性能对比

| 指标 | V1.0 | V1.1 | 改进 |
|-----|------|------|------|
| 安全防护 | 无 | 完整护栏 | ⬆️ 100% |
| 异常处理 | 基础 | 完善机制 | ⬆️ 显著 |
| 质量评估 | 无 | 6 维度评估 | ⬆️ 100% |
| 性能监控 | 无 | 实时监控 | ⬆️ 100% |
| 可维护性 | 低 | 模块化设计 | ⬆️ 显著 |

---

## 架构优势

### 1. 符合分层设计原则

**核心层**：稳定的推理引擎和基础模式
- LLM 引擎
- 意图路由器
- Prompt 工程

**保障层**：可靠性与安全性
- 输入护栏
- 输出审核
- 异常处理
- 记忆管理

**扩展层**：外部交互能力（预留）
- RAG 知识库接口
- 工具调用接口

**优化层**：持续提升性能
- 评估监控
- 反思机制（预留）
- 性能优化

---

### 2. 模式组合策略

当前采用：**高稳定组合**

```
异常处理与恢复 + 护栏与安全模式 + 评估与监控
```

适用于：生产环境核心服务

---

### 3. 性能与成本平衡

**分级处理**：
- 简单任务 → 轻量模型 + 基础模式
- 复杂任务 → 旗舰模型 + 高级模式

**缓存复用**（预留）：
- 高频查询结果缓存
- 减少重复计算

---

### 4. 可维护性与可扩展性

**模块化设计**：
- 每个模块职责单一
- 标准化接口
- 易于测试和维护

**标准化接口**：
```python
# 护栏接口
class Guardrail(ABC):
    def validate(self, content: str) -> ValidationResult

# 评估器接口
class Evaluator(ABC):
    def evaluate(self, input: str, output: str) -> Dict[str, float]
```

---

### 5. 安全与合规

**全流程护栏**：

```
输入验证 → 执行约束 → 输出审核 → 人工介入
```

**权限最小化**：
- 无外部工具调用权限
- 纯 Prompt 工程实现

**可追溯性**：
- 所有请求记录
- 质量评估记录
- 异常日志

---

## 后续优化方向

### 短期（V1.2）
- [ ] 集成 RAG 知识库
- [ ] 添加缓存机制
- [ ] 优化分级处理逻辑

### 中期（V2.0）
- [ ] 添加反思机制
- [ ] 动态模型选择
- [ ] 自适应性能调优

### 长期（V3.0）
- [ ] 多智能体协作
- [ ] 复杂规划能力
- [ ] 知识库自动更新

---

## 技术债务

### 已解决
- ✅ 缺乏安全防护 → 完整护栏机制
- ✅ 无异常恢复 → 完善异常处理
- ✅ 无质量评估 → 6 维度评估体系
- ✅ 无性能监控 → 实时监控告警

### 遗留问题
- ⚠️ RAG 知识库待集成
- ⚠️ 反思机制待实现
- ⚠️ 缓存机制待优化

---

## 迁移指南

### 代码变更

**V1.0**：
```python
agent = build_agent()
result = agent.invoke({"messages": [HumanMessage(content=user_input)]})
```

**V1.1**：
```python
# 方式1：使用新的 CustomerServiceAgent（推荐）
from agents.agent import CustomerServiceAgent

agent = CustomerServiceAgent()
result = agent.process_input(user_input)
# 返回包含 response、metadata 等完整信息

# 方式2：保持原有接口（兼容性）
agent = build_agent()
result = agent.invoke({"messages": [HumanMessage(content=user_input)]})
```

### 配置变更

无需修改配置文件，V1.1 完全兼容 V1.0 的配置格式。

---

## 总结

V1.1 版本基于 8 大设计原则，成功构建了生产级的四层架构：

✅ **核心价值**：
- 稳定性提升：完整护栏 + 异常处理
- 可控性增强：输出审核 + 质量评估
- 可维护性改善：模块化设计 + 标准接口
- 可扩展性提升：分层架构 + 预留接口

✅ **核心洞察**：
- 遵循"最小必要复杂度"原则
- 分层设计比单层架构更易维护
- 护栏机制是生产环境的必备能力
- 监控评估是持续优化的基础

**下一步**：集成 RAG 知识库，进一步提升信息准确性和服务能力。
