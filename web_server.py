"""Web API 服务器 - 为前端 Dashboard 提供接口"""
import os
import sys
import json
import logging
import threading
import traceback
from pathlib import Path
from dataclasses import asdict
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

from hello_agents import HelloAgentsLLM
from state import Blackboard, AnalysisContext
from tools import ProjectScanner, AnalysisService, KnowledgeService, ReportService
from agents import (
    CoordinatorAgent, CodeAnalyzerAgent, ArchAnalyzerAgent,
    StabilityAssessorAgent, ChangeManagerAgent,
)

app = Flask(__name__, static_folder="static", static_url_path="/static")
CORS(app)


@app.errorhandler(Exception)
def handle_exception(e):
    """全局异常处理 - 记录完整 traceback"""
    logger.error(f"Unhandled exception: {e}", exc_info=True)
    return jsonify({"error": str(e), "type": type(e).__name__}), 500

# ── 全局组件 ──────────────────────────────────────────────────────
blackboard = Blackboard()
context = AnalysisContext()
project_scanner = None
analysis_service = None
report_service = None
coordinator = None
current_project_path = None

# ── 异步任务状态 ────────────────────────────────────────────────
task_status = {
    "running": False,
    "label": "",
    "progress": [],
    "result": None,
    "error": None,
}
task_lock = threading.Lock()


def _reset_task():
    with task_lock:
        task_status.update(running=False, label="", progress=[], result=None, error=None)


def _start_task(label):
    with task_lock:
        task_status.update(running=True, label=label, progress=[], result=None, error=None)


def _task_add_progress(msg):
    with task_lock:
        task_status["progress"].append(msg)


def _finish_task(result=None, error=None):
    with task_lock:
        task_status["running"] = False
        task_status["result"] = result
        task_status["error"] = error


def _init_components():
    global project_scanner, analysis_service, report_service, coordinator
    logger.info("Initializing LLM...")
    llm = HelloAgentsLLM()
    logger.info("Initializing scanner and services...")
    project_scanner = ProjectScanner()
    analysis_service = AnalysisService()
    knowledge_service = KnowledgeService()
    report_service = ReportService()

    logger.info("Initializing agents...")
    coordinator = CoordinatorAgent(llm)
    coordinator.register_agent("code_analyzer", CodeAnalyzerAgent(llm, knowledge_service))
    coordinator.register_agent("arch_analyzer", ArchAnalyzerAgent(llm, knowledge_service))
    coordinator.register_agent("stability_assessor", StabilityAssessorAgent(llm, knowledge_service))
    coordinator.register_agent("change_manager", ChangeManagerAgent(llm, knowledge_service, analysis_service))
    logger.info("All components initialized.")


def _serialize(obj):
    """将 dataclass / enum 转为可 JSON 序列化的 dict"""
    if hasattr(obj, "value"):          # Enum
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


# ── 静态文件 ──────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory("static", "index.html")


# ── API 接口 ──────────────────────────────────────────────────────
@app.route("/api/scan", methods=["POST"])
def api_scan():
    global current_project_path
    try:
        data = request.get_json(force=True)
        path = data.get("path", "").strip()
        if not path:
            return jsonify({"error": "请提供项目路径"}), 400
        if not os.path.isdir(path):
            return jsonify({"error": f"路径不存在: {path}"}), 400

        logger.info(f"Scanning project: {path}")
        result = project_scanner.scan(path, blackboard)
        if "error" in result:
            return jsonify(result), 400

        current_project_path = path
        logger.info(f"Scan complete: {result}")
        return jsonify(_serialize(result))
    except Exception as e:
        logger.error(f"Scan error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/status")
def api_status():
    summary = blackboard.get_summary() if hasattr(blackboard, "get_summary") else {}
    return jsonify({
        "has_project": blackboard.project_info is not None,
        "project_name": blackboard.project_info.name if blackboard.project_info else None,
        "has_code_metrics": blackboard.code_metrics is not None,
        "has_arch": blackboard.arch_assessment is not None,
        "has_stability": blackboard.stability_score is not None,
        "current_path": current_project_path,
        "summary": summary,
    })


@app.route("/api/hotspots")
def api_hotspots():
    try:
        if not blackboard.code_metrics:
            return jsonify({"error": "请先扫描项目"}), 400
        top_n = request.args.get("top_n", 10, type=int)
        hotspots = analysis_service.get_hotspots(blackboard, top_n)
        return jsonify(_serialize(hotspots))
    except Exception as e:
        logger.error(f"Hotspots error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/module/<name>")
def api_module(name):
    try:
        if not blackboard.project_info:
            return jsonify({"error": "请先扫描项目"}), 400
        result = analysis_service.get_module_analysis(name, blackboard)
        return jsonify(_serialize(result))
    except Exception as e:
        logger.error(f"Module analysis error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/report")
def api_report():
    try:
        if not blackboard.project_info:
            return jsonify({"error": "请先扫描项目"}), 400
        content = report_service.generate_full_report(blackboard)
        return jsonify({"content": content})
    except Exception as e:
        logger.error(f"Report error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/report/save", methods=["POST"])
def api_report_save():
    try:
        data = request.get_json(force=True)
        content = data.get("content", "")
        filename = data.get("filename")
        result = report_service.save_report(content, filename)
        return jsonify({"message": result})
    except Exception as e:
        logger.error(f"Report save error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@app.route("/api/task/status")
def api_task_status():
    """轮询任务进度"""
    with task_lock:
        return jsonify(task_status)


@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    if not blackboard.project_info:
        return jsonify({"error": "请先扫描项目"}), 400
    if task_status["running"]:
        return jsonify({"error": "有任务正在执行，请等待完成"}), 409

    def _run():
        _start_task("全面分析")
        try:
            _task_add_progress("正在制定分析计划...")
            result = coordinator.run("全面分析项目", blackboard)
            _task_add_progress("分析完成")
            _finish_task(result=result)
        except Exception as e:
            logger.error(f"Analyze error: {e}", exc_info=True)
            _finish_task(error=str(e))

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/analyze/code", methods=["POST"])
def api_analyze_code():
    if not blackboard.project_info:
        return jsonify({"error": "请先扫描项目"}), 400
    if task_status["running"]:
        return jsonify({"error": "有任务正在执行，请等待完成"}), 409

    def _run():
        _start_task("代码质量分析")
        try:
            _task_add_progress("正在分析代码质量...")
            agent = coordinator.agents.get("code_analyzer")
            if not agent:
                _finish_task(error="代码分析 Agent 未注册")
                return
            result = agent.run("分析代码质量", blackboard)
            _task_add_progress("分析完成")
            _finish_task(result=result)
        except Exception as e:
            logger.error(f"Code analysis error: {e}", exc_info=True)
            _finish_task(error=str(e))

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/analyze/arch", methods=["POST"])
def api_analyze_arch():
    if not blackboard.project_info:
        return jsonify({"error": "请先扫描项目"}), 400
    if task_status["running"]:
        return jsonify({"error": "有任务正在执行，请等待完成"}), 409

    def _run():
        _start_task("架构分析")
        try:
            _task_add_progress("正在评估架构健康度...")
            agent = coordinator.agents.get("arch_analyzer")
            if not agent:
                _finish_task(error="架构分析 Agent 未注册")
                return
            result = agent.run("评估架构健康度", blackboard)
            _task_add_progress("分析完成")
            _finish_task(result=result)
        except Exception as e:
            logger.error(f"Arch analysis error: {e}", exc_info=True)
            _finish_task(error=str(e))

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/analyze/stability", methods=["POST"])
def api_analyze_stability():
    if not blackboard.project_info:
        return jsonify({"error": "请先扫描项目"}), 400
    if task_status["running"]:
        return jsonify({"error": "有任务正在执行，请等待完成"}), 409

    def _run():
        _start_task("稳定性评估")
        try:
            _task_add_progress("正在评估系统稳定性...")
            agent = coordinator.agents.get("stability_assessor")
            if not agent:
                _finish_task(error="稳定性评估 Agent 未注册")
                return
            result = agent.run("评估系统稳定性", blackboard)
            _task_add_progress("评估完成")
            _finish_task(result=result)
        except Exception as e:
            logger.error(f"Stability analysis error: {e}", exc_info=True)
            _finish_task(error=str(e))

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/analyze/change", methods=["POST"])
def api_analyze_change():
    if not blackboard.project_info:
        return jsonify({"error": "请先扫描项目"}), 400
    if task_status["running"]:
        return jsonify({"error": "有任务正在执行，请等待完成"}), 409

    data = request.get_json(force=True)
    desc = data.get("description", "").strip()
    if not desc:
        return jsonify({"error": "请提供变更描述"}), 400

    def _run():
        _start_task("变更影响分析")
        try:
            _task_add_progress("正在分析变更影响...")
            agent = coordinator.agents.get("change_manager")
            if not agent:
                _finish_task(error="变更管理 Agent 未注册")
                return
            result = agent.run(desc, blackboard)
            _task_add_progress("分析完成")
            _finish_task(result=result)
        except Exception as e:
            logger.error(f"Change analysis error: {e}", exc_info=True)
            _finish_task(error=str(e))

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started"})


@app.route("/api/blackboard")
def api_blackboard():
    """返回黑板全部数据（用于前端可视化）"""
    try:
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
                "edges": [{"source": e.source, "target": e.target, "count": e.import_count} for e in dg.edges],
                "circular": dg.circular_deps,
                "external": dg.external_deps,
            }
        return jsonify(data)
    except Exception as e:
        logger.error(f"Blackboard error: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


# ── 启动 ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    logger.info("正在初始化组件...")
    _init_components()
    logger.info("初始化完成！")
    logger.info("Dashboard: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
