# 项目管理助手 Agent

一个具备深度分析、架构感知和智能决策能力的智能体系统。

## 功能特性

### 核心能力
- **多维项目分析**：代码质量、架构健康度、稳定性评估
- **智能变更管理**：影响分析、风险评估、实施方案
- **知识库支持**：RAG 增强的分析建议
- **多 Agent 协作**：专业分工，深度分析

### 分析维度
- **代码质量**：圈复杂度、代码重复率、函数统计、问题检测
- **架构健康度**：耦合度、内聚度、分层违规、反模式识别
- **稳定性评估**：综合评分、风险矩阵、风险因素识别

## 快速开始

### 1. 配置 API

编辑 `.env` 文件，配置 DeepSeek API：

```env
LLM_API_KEY=your_deepseek_api_key
LLM_MODEL_ID=deepseek-chat
LLM_BASE_URL=https://api.deepseek.com/v1
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 启动程序

```bash
python main.py
```

### 4. 使用命令

```
项目助手> scan ./test_projects/sample_project   # 扫描项目
项目助手> analyze                                # 全面分析
项目助手> code                                   # 代码质量分析
项目助手> arch                                   # 架构分析
项目助手> stability                              # 稳定性评估
项目助手> change 修改认证模块                      # 变更影响分析
项目助手> hotspots                               # 代码热点
项目助手> report                                 # 生成报告
```

## 项目结构

```
project-manager-agent/
├── .env                    # API 配置
├── main.py                 # 主入口
├── config.py               # 配置文件
├── requirements.txt        # 依赖列表
│
├── agents/                 # 多智能体系统
│   ├── coordinator.py      # 总协调 Agent（Plan-Execute）
│   ├── code_analyzer.py    # 代码分析 Agent
│   ├── arch_analyzer.py    # 架构分析 Agent
│   ├── stability_assessor.py # 稳定性评估 Agent
│   └── change_manager.py   # 变更管理 Agent
│
├── analyzers/              # 分析引擎（纯计算）
│   ├── code_quality.py     # 代码质量分析
│   ├── dependency.py       # 依赖关系分析
│   ├── architecture.py     # 架构分析
│   └── metrics.py          # 综合指标计算
│
├── tools/                  # 工具服务层
│   ├── project_scanner.py  # 项目扫描
│   ├── analysis_service.py # 分析服务
│   ├── knowledge_service.py # 知识检索
│   └── report_service.py   # 报告生成
│
├── state/                  # 共享状态
│   ├── blackboard.py       # Blackboard 模式
│   └── context.py          # 分析上下文
│
├── models/                 # 数据模型
│   ├── project.py          # 项目模型
│   ├── analysis_result.py  # 分析结果
│   ├── change_request.py   # 变更请求
│   └── plan.py             # 执行计划
│
├── knowledge_base/         # RAG 知识库
│   ├── architecture_patterns/
│   ├── best_practices/
│   └── refactoring_guides/
│
└── test_projects/          # 测试项目
```

## 架构设计

### 核心设计原则

1. **Agent 与 Analyzer 分离**
   - Analyzer：纯计算，不依赖 LLM
   - Agent：LLM 驱动的推理、决策、解释

2. **Blackboard 共享状态**
   - Agent 间通过 Blackboard 共享数据
   - 避免重复计算，实现解耦协作

3. **Plan-Execute 编排**
   - Coordinator 动态生成执行计划
   - 支持并行执行和依赖管理

4. **RAG 知识增强**
   - 各 Agent 按需查询知识库
   - 提供有深度的专业建议

### 数据流

```
用户请求
    ↓
Coordinator (Plan)
    ↓
专业 Agent (Execute)
    ↓
Analyzer (计算) → Blackboard
    ↓
Agent (解读) → 洞察/建议
    ↓
Coordinator (汇总)
    ↓
最终报告
```

## 示例输出

### 代码分析
```
代码质量分析：
- 平均复杂度: 15.2 (偏高)
- 最大复杂度: 45 (严重)
- 代码重复率: 12.3%
- 严重问题: 3 个

洞察：
1. [严重] authenticate 函数复杂度过高 (45)
   - 建议：拆分为多个小函数，使用策略模式

2. [警告] 密码使用 MD5 哈希，不安全
   - 建议：使用 bcrypt 或 argon2
```

### 架构分析
```
架构分析：
- 耦合度: 35.2 (中等)
- 内聚度: 62.5 (中等)
- 循环依赖: 1 个

洞察：
1. [警告] auth 和 users 模块存在循环依赖
   - 建议：引入接口抽象，使用依赖注入
```

## 扩展指南

### 添加新的 Analyzer

1. 在 `analyzers/` 创建新的分析器
2. 实现纯计算逻辑，不依赖 LLM
3. 在 `tools/project_scanner.py` 中集成

### 添加新的 Agent

1. 在 `agents/` 创建新的 Agent
2. 实现 `run()` 方法
3. 在 `main.py` 中注册到 Coordinator

### 扩展知识库

在 `knowledge_base/` 下添加 Markdown 文件，系统会自动加载。

## 注意事项

1. **API 配置**：确保 `.env` 中的 DeepSeek API Key 有效
2. **项目路径**：扫描时使用绝对路径或相对路径
3. **大项目**：大型项目扫描可能需要较长时间
4. **知识库**：首次使用需要加载知识库

## 许可证

MIT
