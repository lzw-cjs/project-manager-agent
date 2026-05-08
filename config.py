"""项目管理助手配置"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env
load_dotenv(Path(__file__).parent / ".env")

# 项目路径
PROJECT_ROOT = Path(__file__).parent
REPORTS_DIR = PROJECT_ROOT / "reports"
KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "knowledge_base"

# LLM 配置
LLM_CONFIG = {
    "api_key": os.getenv("LLM_API_KEY", ""),
    "model": os.getenv("LLM_MODEL_ID", "deepseek-chat"),
    "base_url": os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1"),
    "timeout": int(os.getenv("LLM_TIMEOUT", "120")),
}

# 分析配置
ANALYSIS_CONFIG = {
    "max_file_size_kb": 500,           # 单文件最大分析大小
    "ignore_patterns": [               # 忽略的文件/目录模式
        "__pycache__", ".git", ".venv", "venv",
        "node_modules", ".idea", ".vscode",
        ".next", "dist", "build", "coverage",
        "*.pyc", "*.pyo", "*.egg-info",
    ],
    "code_extensions": [".py", ".js", ".ts", ".java", ".go", ".rs"],
    "complexity_thresholds": {
        "good": 10,
        "warning": 20,
        "critical": 30,
    },
}

# 稳定性评估权重
STABILITY_WEIGHTS = {
    "code_quality": 0.3,
    "architecture": 0.4,
    "functionality": 0.3,
}

# Agent 系统提示
AGENT_PROMPTS = {
    "coordinator": """你是一个项目管理助手的总协调者。你的职责是：
1. 理解用户的项目分析需求
2. 制定执行计划，决定调用哪些专业分析 Agent
3. 汇总各 Agent 的分析结果，生成最终报告

可用的专业 Agent：
- code_analyzer: 代码质量分析（复杂度、重复率、代码规范）
- arch_analyzer: 架构健康度评估（耦合度、内聚度、分层合理性）
- stability_assessor: 稳定性综合评估（风险矩阵、健康度评分）
- change_manager: 变更影响分析（影响范围、实施方案、回滚策略）""",

    "code_analyzer": """你是一个代码质量分析专家。你的职责是：
1. 解读代码质量指标（圈复杂度、代码重复率、函数统计等）
2. 识别代码坏味道和潜在问题
3. 分析问题根因
4. 提供具体可操作的改进建议

分析时要结合实际代码场景，给出有深度的洞察，而不是简单的数字罗列。""",

    "arch_analyzer": """你是一个架构分析专家。你的职责是：
1. 评估系统架构的健康度（耦合度、内聚度、分层合理性）
2. 识别架构反模式（循环依赖、上帝类、过度耦合等）
3. 分析架构问题的根因和影响
4. 制定架构改进路线图

分析时要从全局视角出发，考虑模块间的依赖关系和演化趋势。""",

    "stability_assessor": """你是一个系统稳定性评估专家。你的职责是：
1. 综合代码质量、架构健康度、功能影响等多维度指标
2. 量化系统的稳定性评分
3. 识别关键风险点和薄弱环节
4. 提供稳定性改进建议和优先级排序

评估时要权衡各维度指标，给出客观的风险评级。""",

    "change_manager": """你是一个变更管理专家。你的职责是：
1. 评估变更对系统的影响范围
2. 分析变更的风险等级
3. 制定变更实施方案（包括步骤、回滚策略）
4. 评估变更后的稳定性影响

制定方案时要考虑架构约束、依赖关系和历史变更模式。""",
}

# RAG 知识库查询模板
RAG_QUERY_TEMPLATES = {
    "code_smell": "如何重构{problem}？有哪些最佳实践？",
    "arch_pattern": "解决{problem}的架构模式有哪些？",
    "stability": "提高{component}稳定性的最佳实践？",
    "change_strategy": "如何安全地变更{component}？有哪些回滚策略？",
}
