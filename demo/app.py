"""Gradio Web Demo — Project Manager Agent"""
import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
sys.path.insert(0, str(Path(__file__).parent.parent))

import gradio as gr
from state.blackboard import Blackboard
from tools.project_scanner import ProjectScanner
from tools.analysis_service import AnalysisService
from tools.report_service import ReportService
from models import Severity


def scan_project(project_path: str) -> str:
    """扫描项目并返回摘要"""
    if not project_path or not project_path.strip():
        return "请输入项目路径"
    path = Path(project_path.strip())
    if not path.is_dir():
        return f"路径不存在或不是目录: {project_path}"

    bb = Blackboard()
    scanner = ProjectScanner()
    result = scanner.scan(str(path), bb)

    if "error" in result:
        return f"扫描失败: {result['error']}"

    # 保存到全局状态
    global _blackboard
    _blackboard = bb

    lines = [
        f"# 项目扫描结果",
        f"",
        f"| 指标 | 数值 |",
        f"| --- | --- |",
        f"| 项目名 | {result['project']} |",
        f"| 文件数 | {result['files']} |",
        f"| 代码行数 | {result['lines']} |",
        f"| 模块数 | {result['modules']} |",
        f"| 依赖数 | {result['dependencies']} |",
        f"| 循环依赖 | {result['circular_deps']} |",
        f"| 稳定性评分 | {result['stability_score']:.1f} |",
        f"| 风险等级 | {result['risk_level']} |",
    ]
    return "\n".join(lines)


def get_hotspots(top_n: int = 5) -> str:
    """获取代码热点"""
    if _blackboard is None:
        return "请先扫描项目"
    service = AnalysisService()
    hotspots = service.get_hotspots(_blackboard, int(top_n))
    if not hotspots:
        return "未发现热点文件"

    lines = ["# 代码热点", "", "| 排名 | 文件 | 问题数 | 复杂度 |", "| --- | --- | --- | --- |"]
    for i, h in enumerate(hotspots, 1):
        lines.append(f"| {i} | {h.get('file', '?')} | {h.get('issue_count', 0)} | {h.get('complexity', '?')} |")
    return "\n".join(lines)


def generate_report() -> str:
    """生成分析报告"""
    if _blackboard is None:
        return "请先扫描项目"
    service = ReportService()
    return service.generate_full_report(_blackboard)


# 全局状态
_blackboard = None


def create_demo():
    with gr.Blocks(title="Project Manager Agent", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# Project Manager Agent")
        gr.Markdown("基于 Multi-Agent 的智能项目管理助手 — MCP Server Demo")

        with gr.Tab("项目扫描"):
            with gr.Row():
                path_input = gr.Textbox(label="项目路径", placeholder="输入项目根目录的绝对路径")
                scan_btn = gr.Button("扫描", variant="primary")
            scan_output = gr.Markdown()
            scan_btn.click(fn=scan_project, inputs=path_input, outputs=scan_output)

        with gr.Tab("代码热点"):
            with gr.Row():
                top_n = gr.Slider(minimum=3, maximum=20, value=5, step=1, label="显示数量")
                hotspot_btn = gr.Button("获取热点", variant="primary")
            hotspot_output = gr.Markdown()
            hotspot_btn.click(fn=get_hotspots, inputs=top_n, outputs=hotspot_output)

        with gr.Tab("分析报告"):
            report_btn = gr.Button("生成报告", variant="primary")
            report_output = gr.Markdown()
            report_btn.click(fn=generate_report, outputs=report_output)

    return demo


if __name__ == "__main__":
    demo = create_demo()
    demo.launch(server_name="0.0.0.0", server_port=7860)
