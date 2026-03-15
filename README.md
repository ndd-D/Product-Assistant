# Product-Assistant — 多轮对话客服 Agent

> 一套基于 LangChain + LangGraph 构建的电商客服 AI Agent，通过系统化 Prompt 工程方法论实现稳定、可控、专业的客服对话，并持续迭代至知识驱动型四层架构。

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://www.python.org/)
[![LangChain](https://img.shields.io/badge/LangChain-1.0.3-green)](https://www.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.0.2-orange)](https://langchain-ai.github.io/langgraph/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## 📌 项目概览

本仓库包含客服 Agent 的两个演进版本，完整记录了从**单层 Prompt 优化**到**知识驱动型四层架构**的工程实践：

| 版本 | 目录 | 核心特性 |
|------|------|---------|
| **V1.0** | [`projects_v1.0/`](./projects_v1.0/) | 单层架构 · Prompt 工程优化 · 滑动窗口记忆 |
| **V1.2** | [`projects_v1.2/`](./projects_v1.2/) | 四层架构 · RAG 知识库 · 护栏机制 · 缓存优化 |

---

## 🏆 核心成果

| 指标 | 优化前 | 优化后 | 提升 |
|------|--------|--------|------|
| 平均回答长度 | 245 字 | 78 字 | ⬇️ 68% |
| 角色偏离率 | 35% | 0% | ⬇️ 100% |
| 拒绝服务率 | 28% | 0% | ⬇️ 100% |
| 意图识别准确率 | 52% | 91% | ⬆️ 75% |
| 用户满意度 | 3.5/5 | 4.7/5 | ⬆️ 34% |

---

## 🗂️ 仓库结构

```
Product-Assistant/
├── projects_v1.0/          # V1.0：Prompt 工程优化版本
│   ├── config/             # Agent 配置（含完整 System Prompt）
│   ├── docs/               # Prompt 迭代历程文档
│   ├── scripts/            # 运行脚本
│   ├── src/                # 源码
│   │   ├── agents/         # Agent 核心
│   │   ├── graphs/         # LangGraph 图定义
│   │   ├── storage/        # 记忆管理
│   │   ├── tools/          # 工具封装
│   │   └── utils/          # 工具函数
│   ├── README.md
│   └── requirements.txt
│
├── projects_v1.2/          # V1.2：知识驱动四层架构版本
│   ├── assets/data/        # 数码商品知识库（11款产品）
│   ├── config/             # Agent 配置
│   ├── docs/               # 架构演进 + 更新日志
│   ├── scripts/            # 运行脚本
│   ├── src/                # 源码
│   │   ├── agents/         # Agent 核心（V1.2）
│   │   ├── core/           # 核心层：意图路由
│   │   ├── extension/      # 扩展层：知识库 RAG
│   │   ├── safeguard/      # 保障层：护栏机制
│   │   ├── optimization/   # 优化层：监控 + 缓存
│   │   ├── tools/          # 知识库工具集
│   │   └── storage/        # 记忆管理
│   ├── README.md
│   └── requirements.txt
│
├── .gitignore
└── README.md               # 本文件
```

---

## 🚀 快速开始

### 环境要求

- Python 3.10+
- 豆包 API Key（模型：`doubao-seed-1-8-251228`）

### 安装依赖

```bash
# 进入对应版本目录
cd projects_v1.2   # 或 projects_v1.0

pip install -r requirements.txt
```

### 配置模型

编辑 `config/agent_llm_config.json`：

```json
{
  "config": {
    "model": "doubao-seed-1-8-251228",
    "temperature": 0.3,
    "max_completion_tokens": 10000
  }
}
```

### 运行

```bash
python src/main.py
```

---

## 🏗️ V1.2 四层架构

```
┌─────────────────────────────────────────────┐
│           优化层（Optimization）              │
│   评估监控 + 缓存机制 + 性能优化              │
├─────────────────────────────────────────────┤
│           保障层（Safeguard）                 │
│   输入护栏 + 输出审核 + 异常处理 + 记忆管理   │
├─────────────────────────────────────────────┤
│           扩展层（Extension）                 │
│   知识库 RAG + 缓存机制 + 工具集成            │
├─────────────────────────────────────────────┤
│           核心层（Core）                      │
│   LLM 引擎 + 意图路由 + Prompt 工程          │
└─────────────────────────────────────────────┘
```

---

## 📚 文档导航

| 文档 | 路径 | 说明 |
|------|------|------|
| V1.0 详细说明 | [projects_v1.0/README.md](./projects_v1.0/README.md) | Prompt 设计与测试验证 |
| V1.2 详细说明 | [projects_v1.2/README.md](./projects_v1.2/README.md) | 四层架构与知识库集成 |
| Prompt 迭代历程 | [projects_v1.2/docs/prompt_evolution.md](./projects_v1.2/docs/prompt_evolution.md) | V1.0→V3.0 优化过程 |
| 架构演进分析 | [projects_v1.2/docs/architecture_evolution.md](./projects_v1.2/docs/architecture_evolution.md) | 架构设计决策 |
| V1.1 更新日志 | [projects_v1.2/docs/changelog_v1.1.md](./projects_v1.2/docs/changelog_v1.1.md) | V1.1 新特性 |
| V1.2 更新日志 | [projects_v1.2/docs/changelog_v1.2.md](./projects_v1.2/docs/changelog_v1.2.md) | V1.2 新特性 |

---

## 🔮 后续规划

- **V1.3**：知识库自动更新 · 多轮对话知识关联 · 缓存预热优化
- **V2.0**：向量化检索 · 反思机制 · 用户个性化推荐
- **V3.0**：多智能体协作 · 复杂规划 · 知识推理

---

## 📄 License

[MIT License](LICENSE)

---

**作者**：AI Agent 开发团队
