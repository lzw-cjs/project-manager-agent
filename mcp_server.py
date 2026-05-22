"""MCP Project Manager Server

基于 MCP 协议的项目管理助手，让 Claude Desktop / Cursor 可以直接调用项目分析工具。
使用 FastMCP SDK，stdio 传输。
"""
import os
import sys
import logging
from pathlib import Path
from dataclasses import asdict
from typing import Any

# 确保项目根目录在 sys.path 中
sys.path.insert(0, str(Path(__file__).parent))

# 日志输出到 stderr，避免污染 stdio 协议
logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)
logger = logging.getLogger(__name__)

from dotenv import load_dotenv
from fastmcp import FastMCP, Context
from fastmcp.server.lifespan import lifespan

from hello_agents import HelloAgentsLLM
from state import Blackboard
from tools import ProjectScanner, AnalysisService, KnowledgeService, ReportService
from agents import (
    CoordinatorAgent, CodeAnalyzerAgent, ArchAnalyzerAgent,
    StabilityAssessorAgent, ChangeManagerAgent,
)
from config import LLM_CONFIG, REPORTS_DIR, KNOWLEDGE_BASE_DIR


# ── 辅助函数 ──────────────────────────────────────────────────────

def _serialize(obj: Any) -> Any:
    """将 dataclass / enum / Path 转为可 JSON 序列化的对象"""
    if hasattr(obj, "value"):       # Enum
        return obj.value
    if hasattr(obj, "__dataclass_fields__"):
        return {k: _serialize(v) for k, v in asdict(obj).items()}
    if isinstance(obj, list):
        return [_serialize(i) for i in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if isinstance(obj, Path):
        return str(obj)
    return obj


def _require_scanned(blackboard: Blackboard) -> str | None:
    """检查项目是否已扫描，未扫描返回错误信息"""
    if not blackboard.project_info:
        return "请先调用 scan_project 扫描项目"
    return None


# ── Lifespan 初始化 ───────────────────────────────────────────────

@lifespan
async def app_lifespan(server):
    """服务器启动时初始化所有组件，关闭时清理"""
    load_dotenv(Path(__file__).parent / ".env")

    # 设置环境变量（复用 main.py 的模式）
    os.environ["LLM_API_KEY"] = LLM_CONFIG["api_key"]
    os.environ["LLM_MODEL_ID"] = LLM_CONFIG["model"]
    os.environ["LLM_BASE_URL"] = LLM_CONFIG["base_url"]
    os.environ["LLM_TIMEOUT"] = str(LLM_CONFIG["timeout"])

    logger.info("Initializing LLM...")
    llm = HelloAgentsLLM()

    blackboard = Blackboard()
    scanner = ProjectScanner()
    analysis_service = AnalysisService()
    report_service = ReportService(str(REPORTS_DIR))

    # KnowledgeService 可选（依赖外部 agent框架 包）
    knowledge_service = None
    try:
        knowledge_service = KnowledgeService(str(KNOWLEDGE_BASE_DIR))
        logger.info("KnowledgeService initialized")
    except Exception:
        logger.warning("KnowledgeService unavailable; agents will run without RAG context")

    logger.info("Initializing agents...")
    code_analyzer = CodeAnalyzerAgent(llm, knowledge_service)
    arch_analyzer = ArchAnalyzerAgent(llm, knowledge_service)
    stability_assessor = StabilityAssessorAgent(llm, knowledge_service)
    change_manager = ChangeManagerAgent(llm, knowledge_service, analysis_service)

    coordinator = CoordinatorAgent(llm)
    coordinator.register_agent("code_analyzer", code_analyzer)
    coordinator.register_agent("arch_analyzer", arch_analyzer)
    coordinator.register_agent("stability_assessor", stability_assessor)
    coordinator.register_agent("change_manager", change_manager)

    logger.info("All components initialized.")

    try:
        yield {
            "llm": llm,
            "blackboard": blackboard,
            "scanner": scanner,
            "analysis_service": analysis_service,
            "report_service": report_service,
            "knowledge_service": knowledge_service,
            "coordinator": coordinator,
            "agents": {
                "code_analyzer": code_analyzer,
                "arch_analyzer": arch_analyzer,
                "stability_assessor": stability_assessor,
                "change_manager": change_manager,
            },
            "current_project_path": None,
        }
    finally:
        logger.info("Shutting down MCP Server...")


# ── MCP Server ────────────────────────────────────────────────────

mcp = FastMCP("ProjectManagerAgent", lifespan=app_lifespan)


# ── Tools ─────────────────────────────────────────────────────────

@mcp.tool
def scan_project(project_path: str, ctx: Context) -> dict:
    """扫描项目目录，填充分析状态。大多数其他工具需要先调用此工具。

    Args:
        project_path: 项目根目录的绝对路径

    Returns:
        扫描摘要：文件数、代码行数、模块数、依赖数、稳定性评分、风险等级
    """
    try:
        path = Path(project_path).resolve()
        if not path.is_dir():
            return {"error": f"路径不存在或不是目录: {project_path}"}

        blackboard = ctx.lifespan_context["blackboard"]
        scanner = ctx.lifespan_context["scanner"]

        logger.info(f"Scanning project: {path}")
        result = scanner.scan(str(path), blackboard)

        if "error" not in result:
            ctx.lifespan_context["current_project_path"] = str(path)
            logger.info(f"Scan complete: {result['project']}")

        return _serialize(result)
    except Exception as e:
        logger.exception("scan_project failed")
        return {"error": f"扫描失败: {e}"}


@mcp.tool
def analyze_code_quality(task: str = "分析代码质量", ctx: Context = None) -> str:
    """运行 LLM 驱动的代码质量分析。需要先调用 scan_project。

    Args:
        task: 具体分析任务描述

    Returns:
        代码质量洞察和建议的摘要
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return err

        agent = ctx.lifespan_context["agents"]["code_analyzer"]
        return agent.run(task, blackboard)
    except Exception as e:
        logger.exception("analyze_code_quality failed")
        return f"代码分析失败: {e}"


@mcp.tool
def analyze_architecture(task: str = "评估架构健康度", ctx: Context = None) -> str:
    """运行 LLM 驱动的架构分析。需要先调用 scan_project。

    Args:
        task: 具体分析任务描述

    Returns:
        架构洞察：耦合度、内聚度、反模式、改进建议
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return err

        agent = ctx.lifespan_context["agents"]["arch_analyzer"]
        return agent.run(task, blackboard)
    except Exception as e:
        logger.exception("analyze_architecture failed")
        return f"架构分析失败: {e}"


@mcp.tool
def assess_stability(task: str = "评估系统稳定性", ctx: Context = None) -> str:
    """运行 LLM 驱动的稳定性评估。需要先调用 scan_project。

    Args:
        task: 具体评估任务描述

    Returns:
        稳定性评估：风险等级、维度评分、风险因素、改进建议
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return err

        agent = ctx.lifespan_context["agents"]["stability_assessor"]
        return agent.run(task, blackboard)
    except Exception as e:
        logger.exception("assess_stability failed")
        return f"稳定性评估失败: {e}"


@mcp.tool
def analyze_change_impact(
    description: str,
    target_modules: list[str] = None,
    ctx: Context = None,
) -> str:
    """分析 proposed change 对项目的影响。需要先调用 scan_project。

    Args:
        description: 变更描述（如"修改用户认证模块"）
        target_modules: 可选，受影响的模块名列表

    Returns:
        变更影响分析：风险评估、受影响模块、实施方案、回滚策略
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return err

        agent = ctx.lifespan_context["agents"]["change_manager"]

        # 如果指定了目标模块，构造 ChangeRequest
        if target_modules:
            from models.change_request import ChangeRequest, ChangeType
            change_request = ChangeRequest(
                description=description,
                change_type=ChangeType.REFACTOR,
                target_modules=target_modules,
                constraints=[],
            )
            return agent.run(description, blackboard, change_request)

        return agent.run(description, blackboard)
    except Exception as e:
        logger.exception("analyze_change_impact failed")
        return f"变更影响分析失败: {e}"


@mcp.tool
def full_analysis(
    request: str = "全面分析项目",
    ctx: Context = None,
) -> str:
    """运行完整的多 Agent 分析流水线。需要先调用 scan_project。

    协调者 Agent 制定执行计划，调度代码分析、架构分析、稳定性评估等专业 Agent。
    此操作较重，可能需要 30-120 秒。

    Args:
        request: 自然语言描述的分析需求

    Returns:
        综合分析摘要
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return err

        coordinator = ctx.lifespan_context["coordinator"]
        return coordinator.run(request, blackboard)
    except Exception as e:
        logger.exception("full_analysis failed")
        return f"全面分析失败: {e}"


@mcp.tool
def get_module_info(module_name: str, ctx: Context = None) -> dict:
    """获取指定模块的详细分析。需要先调用 scan_project。

    Args:
        module_name: 模块名（如 "auth"、"users"、"api"）

    Returns:
        模块详情：函数数量、复杂度、依赖关系、架构评分
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return {"error": err}

        analysis_service = ctx.lifespan_context["analysis_service"]
        result = analysis_service.get_module_analysis(module_name, blackboard)
        return _serialize(result)
    except Exception as e:
        logger.exception("get_module_info failed")
        return {"error": f"模块分析失败: {e}"}


@mcp.tool
def get_hotspots(top_n: int = 10, ctx: Context = None) -> list:
    """获取代码热点（问题最多的文件）。需要先调用 scan_project。

    Args:
        top_n: 返回的热点文件数量，默认 10

    Returns:
        热点文件列表，按问题严重程度排序
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return [{"error": err}]

        analysis_service = ctx.lifespan_context["analysis_service"]
        result = analysis_service.get_hotspots(blackboard, top_n)
        return _serialize(result)
    except Exception as e:
        logger.exception("get_hotspots failed")
        return [{"error": f"获取热点失败: {e}"}]


@mcp.tool
def generate_report(ctx: Context = None) -> str:
    """生成完整的 Markdown 分析报告。需要先调用 scan_project。

    建议在生成报告前先运行分析工具（analyze_code_quality 等），
    这样报告会包含洞察和建议。

    Returns:
        Markdown 格式的完整分析报告
    """
    try:
        blackboard = ctx.lifespan_context["blackboard"]
        err = _require_scanned(blackboard)
        if err:
            return err

        report_service = ctx.lifespan_context["report_service"]
        return report_service.generate_full_report(blackboard)
    except Exception as e:
        logger.exception("generate_report failed")
        return f"报告生成失败: {e}"


@mcp.tool
def reset_session(ctx: Context = None) -> str:
    """重置分析会话，清除所有扫描数据和洞察。

    重置后需要重新调用 scan_project 才能使用其他工具。

    Returns:
        确认消息
    """
    ctx.lifespan_context["blackboard"] = Blackboard()
    ctx.lifespan_context["current_project_path"] = None
    return "会话已重置。请调用 scan_project 开始新的分析。"


# ── Resources ─────────────────────────────────────────────────────

@mcp.resource("project://status")
def get_project_status(ctx: Context = None) -> dict:
    """当前分析会话状态"""
    blackboard = ctx.lifespan_context["blackboard"]
    return {
        "project_loaded": blackboard.project_info is not None,
        "project_name": blackboard.project_info.name if blackboard.project_info else None,
        "current_path": ctx.lifespan_context.get("current_project_path"),
        "has_code_metrics": blackboard.code_metrics is not None,
        "has_dependency_graph": blackboard.dependency_graph is not None,
        "has_arch_assessment": blackboard.arch_assessment is not None,
        "has_stability_score": blackboard.stability_score is not None,
        "insights_count": len(blackboard.insights),
        "recommendations_count": len(blackboard.recommendations),
    }


@mcp.resource("project://blackboard")
def get_blackboard_data(ctx: Context = None) -> dict:
    """黑板全部数据（含所有分析结果）"""
    blackboard = ctx.lifespan_context["blackboard"]
    data = {}

    if blackboard.project_info:
        pi = blackboard.project_info
        data["project"] = {
            "name": pi.name,
            "total_files": pi.total_files,
            "total_lines": pi.total_lines,
            "languages": pi.languages,
            "modules": [m.name for m in pi.modules],
        }

    if blackboard.code_metrics:
        cm = blackboard.code_metrics
        data["code"] = {
            "total_files": cm.total_files,
            "total_lines": cm.total_lines,
            "total_functions": cm.total_functions,
            "total_classes": cm.total_classes,
            "avg_complexity": cm.avg_complexity,
            "max_complexity": cm.max_complexity,
            "duplication_rate": cm.duplication_rate,
            "issue_count": len(cm.issues),
            "critical": sum(1 for i in cm.issues if i.severity.value == "critical"),
            "warning": sum(1 for i in cm.issues if i.severity.value == "warning"),
            "info": sum(1 for i in cm.issues if i.severity.value == "info"),
            "complexity_distribution": cm.complexity_distribution,
        }

    if blackboard.arch_assessment:
        aa = blackboard.arch_assessment
        data["arch"] = {
            "coupling_score": aa.coupling_score,
            "cohesion_score": aa.cohesion_score,
            "layer_violations": len(aa.layer_violations),
            "anti_patterns": aa.anti_patterns,
            "arch_debt_index": aa.arch_debt_index,
            "module_scores": aa.module_scores,
        }

    if blackboard.stability_score:
        ss = blackboard.stability_score
        data["stability"] = {
            "overall_score": ss.overall_score,
            "code_score": ss.code_score,
            "arch_score": ss.arch_score,
            "func_score": ss.func_score,
            "risk_level": ss.risk_level,
            "risk_factors": ss.risk_factors,
            "dimensions": ss.dimensions,
        }

    if blackboard.dependency_graph:
        dg = blackboard.dependency_graph
        data["deps"] = {
            "nodes": dg.nodes,
            "edges": [
                {"source": e.source, "target": e.target, "count": e.import_count}
                for e in dg.edges
            ],
            "circular": dg.circular_deps,
            "external": dg.external_deps,
        }

    return data


@mcp.resource("project://config")
def get_analysis_config() -> dict:
    """分析配置（阈值、权重）"""
    from config import ANALYSIS_CONFIG, STABILITY_WEIGHTS
    return {
        "analysis_config": ANALYSIS_CONFIG,
        "stability_weights": STABILITY_WEIGHTS,
    }


# ── Prompts ───────────────────────────────────────────────────────

@mcp.prompt
def analyze_project(project_path: str) -> str:
    """启动完整项目分析流程"""
    return f"""我需要分析项目: {project_path}

请按以下流程操作：
1. 先调用 scan_project 扫描路径 "{project_path}"
2. 调用 full_analysis 运行多 Agent 分析流水线
3. 调用 generate_report 生成完整报告

分析报告完成后，请总结最关键的 3 个发现和建议的行动。"""


@mcp.prompt
def review_changes(project_path: str, change_description: str) -> str:
    """审查 proposed change 的影响"""
    return f"""我需要审查一个 proposed change 对项目的影响: {project_path}

变更描述: {change_description}

请按以下流程操作：
1. 先调用 scan_project 扫描路径 "{project_path}"
2. 调用 analyze_change_impact，描述为 "{change_description}"
3. 调用 get_hotspots 获取现有问题热点

最后总结：风险、受影响区域、推荐的实施方案（含回滚策略）。"""


@mcp.prompt
def quick_health_check(project_path: str) -> str:
    """快速项目健康检查（无需 LLM 分析）"""
    return f"""对项目进行快速健康检查: {project_path}

请按以下流程操作：
1. 先调用 scan_project 扫描路径 "{project_path}"
2. 调用 get_hotspots 获取 top_n=5 的热点文件

根据扫描结果和热点，给出快速健康摘要：
- 整体稳定性评分和风险等级
- 最有问题的 5 个文件
- 是否需要更深入的分析"""


# ── 入口 ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    mcp.run()
