# 项目管理助手 Agent

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-Compatible-orange.svg)](https://modelcontextprotocol.io)

一个具备深度分析、架构感知和智能决策能力的智能体系统，支持 MCP 协议，可被 Claude、Cursor、Trea 等 AI 工具直接调用。

## 功能特性

### 核心能力

- **多维项目分析**：代码质量、架构健康度、稳定性评估
- **智能变更管理**：影响分析、风险评估、实施方案
- **知识库支持**：RAG 增强的分析建议
- **多 Agent 协作**：专业分工，深度分析
- **MCP Server**：标准化协议，支持主流 AI 工具直接调用

### 分析维度

- **代码质量**：圈复杂度、代码重复率、函数统计、问题检测
- **架构健康度**：耦合度、内聚度、分层违规、反模式识别
- **稳定性评估**：综合评分、风险矩阵、风险因素识别

## 快速开始

### 1. 安装依赖

```bash
git clone https://github.com/lzw-cjs/project-manager-agent.git
cd project-manager-agent
pip install -r requirements.txt
```

### 2. 配置 API

复制并编辑 `.env` 文件：

```bash
cp .env.example .env
```

```env
LLM_API_KEY=your_deepseek_api_key
LLM_MODEL_ID=deepseek-chat
LLM_BASE_URL=https://api.deepseek.com/v1
```

### 3. 使用方式

本项目提供三种使用方式：CLI 命令行、MCP Server、Web Dashboard。

#### 方式一：CLI 命令行

```bash
python main.py
```

```text
项目助手> scan ./test_projects/sample_project   # 扫描项目
项目助手> analyze                                # 全面分析
项目助手> code                                   # 代码质量分析
项目助手> arch                                   # 架构分析
项目助手> stability                              # 稳定性评估
项目助手> change 修改认证模块                      # 变更影响分析
项目助手> hotspots                               # 代码热点
项目助手> report                                 # 生成报告
```

#### 方式二：MCP Server（推荐）

MCP Server 让 Claude、Cursor、Trea 等 AI 工具直接调用项目分析能力。

**MCP Tools（10 个）**：

| Tool | 功能 | 说明 |
| --- | --- | --- |
| `scan_project` | 扫描项目 | 必须首先调用，填充分析状态 |
| `analyze_code_quality` | 代码质量分析 | LLM 驱动，返回洞察和建议 |
| `analyze_architecture` | 架构分析 | 耦合度、内聚度、反模式 |
| `assess_stability` | 稳定性评估 | 风险等级、维度评分 |
| `analyze_change_impact` | 变更影响分析 | 风险评估、回滚策略 |
| `full_analysis` | 完整分析 | 多 Agent 协作，30-120 秒 |
| `get_module_info` | 模块详情 | 指定模块的详细分析 |
| `get_hotspots` | 代码热点 | 问题最多的文件 |
| `generate_report` | 生成报告 | Markdown 完整报告 |
| `reset_session` | 重置会话 | 清除所有分析数据 |

**MCP Resources（3 个）**：`project://status`、`project://blackboard`、`project://config`

**MCP Prompts（3 个）**：`analyze_project`、`review_changes`、`quick_health_check`

#### 方式三：Web Dashboard

```bash
python web_server.py
# 浏览器访问 http://localhost:5000
```

#### 方式四：Gradio Demo

```bash
pip install gradio
python demo/app.py
# 浏览器访问 http://localhost:7860
```

## MCP 配置指南

### Claude Code / Claude Desktop

编辑配置文件：

- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "project-manager": {
      "command": "python",
      "args": [
        "/absolute/path/to/project-manager-agent/mcp_server.py"
      ]
    }
  }
}
```

如果使用 Claude Code CLI，也可以在项目根目录创建 `.mcp.json`：

```json
{
  "mcpServers": {
    "project-manager": {
      "command": "python",
      "args": ["./mcp_server.py"]
    }
  }
}
```

### Cursor

编辑 `~/.cursor/mcp.json`：

```json
{
  "mcpServers": {
    "project-manager": {
      "command": "python",
      "args": [
        "/absolute/path/to/project-manager-agent/mcp_server.py"
      ]
    }
  }
}
```

### Trea（字节跳动 AI IDE）

在 Trea 设置中找到 MCP 配置项（`设置 → AI → MCP Servers → 添加服务器`），添加：

```json
{
  "command": "python",
  "args": [
    "/absolute/path/to/project-manager-agent/mcp_server.py"
  ]
}
```

### Open Claw

在 Open Claw 的 MCP 配置中添加：

```json
{
  "project-manager": {
    "command": "python",
    "args": [
      "/absolute/path/to/project-manager-agent/mcp_server.py"
    ]
  }
}
```

### 通用配置说明

| 参数 | 说明 |
| --- | --- |
| `command` | 启动命令，使用 `python` 或 `python3`（取决于环境） |
| `args` | MCP Server 脚本的**绝对路径** |
| `transport` | 传输方式，默认 `stdio`（无需配置） |

> **前提条件**：运行环境需安装项目依赖（`pip install -r requirements.txt`），且 `.env` 中配置了 LLM API Key。

### 验证 MCP 连接

配置完成后，在 AI 工具中输入以下提示验证：

```text
请扫描项目 /path/to/your/project
```

如果 AI 工具自动调用了 `scan_project` 工具，说明 MCP 配置成功。

## 项目结构

```text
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
├── tests/                  # 测试代码（54 个用例）
│   ├── conftest.py         # 公共 fixtures
│   ├── test_models.py      # 数据模型测试
│   ├── test_blackboard.py  # Blackboard 测试
│   ├── test_analyzers.py   # 分析器测试
│   ├── test_project_scanner.py
│   ├── test_report_service.py
│   └── test_utils.py       # 工具函数测试
│
├── demo/                   # Gradio Demo
│   └── app.py              # Web 界面
│
├── metrics_collector.py    # 量化指标收集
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

```text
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

```text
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

```text
架构分析：
- 耦合度: 35.2 (中等)
- 内聚度: 62.5 (中等)
- 循环依赖: 1 个

洞察：
1. [警告] auth 和 users 模块存在循环依赖
   - 建议：引入接口抽象，使用依赖注入
```

## 测试

```bash
# 安装测试依赖
pip install pytest pytest-cov

# 运行测试
pytest tests/ -v

# 运行测试并生成覆盖率报告
pytest tests/ --cov=. --cov-report=term-missing
```

当前测试覆盖：54 个用例，核心模块覆盖率 85%+（models 100%、state 100%、analyzers 85%+、utils 88%）。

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
