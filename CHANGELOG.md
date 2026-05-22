# Changelog

本文件记录项目的重要变更。格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)。

## [Unreleased]

## [0.2.0] - 2026-05-23

### Added

- MCP Server (`mcp_server.py`)，支持 Claude Desktop / Cursor / Trea / Open Claw 直接调用项目分析工具
  - 10 个 MCP Tools：scan_project、analyze_code_quality、analyze_architecture、assess_stability、analyze_change_impact、full_analysis、get_module_info、get_hotspots、generate_report、reset_session
  - 3 个 MCP Resources：project://status、project://blackboard、project://config
  - 3 个 MCP Prompts：analyze_project、review_changes、quick_health_check
- Web Dashboard 前端和 Flask API 服务器
  - `web_server.py`：REST API（扫描、分析、报告等接口）
  - `static/`：Chart.js 可视化仪表盘
- CLI 增加异常处理、黑板持久化和日志配置
  - 各命令添加 try/except 防止崩溃
  - 退出时自动保存黑板数据，启动时尝试恢复
- README 添加 MCP 配置指南（Claude Code、Cursor、Trea、Open Claw）
- 添加 MIT LICENSE 文件
- 添加 `.env.example` 配置模板

### Fixed

- 统一所有 Agent 的 LLM 调用为 `safe_llm_invoke()`（重试+超时）
- 修复 `change_manager.py` 中 response 变量名错误
- `project_scanner.py` 异常捕获从 bare except 改为具体类型

### Changed

- `requirements.txt` 添加 fastmcp、flask、flask-cors 依赖
- `.gitignore` 添加 rag_data/ 目录
- README 按 GitHub 标准格式重构，添加 badges 和多种使用方式说明

## [0.1.0] - 2026-05-20

### Added
- 项目管理助手 Agent 系统初始化
- 多 Agent 协作架构（Coordinator + 4 个专业 Agent）
- 纯计算分析引擎（代码质量、依赖、架构、指标）
- Blackboard 共享状态模式
- RAG 知识库增强
- CLI 交互界面
- 支持 Python / JS / TS 文件分析
