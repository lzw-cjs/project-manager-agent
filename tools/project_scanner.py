"""项目扫描服务 - 整合所有 Analyzer，填充 Blackboard"""
import os
from pathlib import Path
from typing import Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import ProjectInfo, FileInfo, ModuleInfo
from state import Blackboard
from analyzers import CodeQualityAnalyzer, DependencyAnalyzer, ArchitectureAnalyzer, MetricsCalculator


class ProjectScanner:
    """项目扫描服务

    整合所有分析器，一次性完成项目扫描，填充 Blackboard。
    这是 Agent 调用分析能力的主要入口。
    """

    def __init__(self, ignore_patterns: list = None):
        self.code_analyzer = CodeQualityAnalyzer(ignore_patterns)
        self.dep_analyzer = DependencyAnalyzer(ignore_patterns)
        self.arch_analyzer = ArchitectureAnalyzer()
        self.metrics_calculator = MetricsCalculator()

    def scan(self, project_path: str, blackboard: Blackboard) -> dict:
        """扫描项目并填充黑板

        Args:
            project_path: 项目路径
            blackboard: 共享黑板

        Returns:
            扫描摘要
        """
        project_path = Path(project_path)
        if not project_path.exists():
            return {"error": f"路径不存在: {project_path}"}

        # 1. 收集项目基本信息
        project_info = self._collect_project_info(project_path)
        blackboard.update(project_info=project_info)

        # 2. 代码质量分析
        code_metrics = self.code_analyzer.analyze_project(project_path)
        blackboard.update(code_metrics=code_metrics)

        # 3. 依赖关系分析
        dep_graph = self.dep_analyzer.analyze_project(project_path)
        blackboard.update(dependency_graph=dep_graph)

        # 4. 架构分析
        arch_assessment = self.arch_analyzer.analyze(dep_graph)
        blackboard.update(arch_assessment=arch_assessment)

        # 5. 综合评分
        stability = self.metrics_calculator.calculate_stability(
            code_metrics, arch_assessment
        )
        blackboard.update(stability_score=stability)

        return {
            "project": project_info.name,
            "files": project_info.total_files,
            "lines": project_info.total_lines,
            "modules": len(dep_graph.nodes),
            "dependencies": len(dep_graph.edges),
            "circular_deps": len(dep_graph.circular_deps),
            "stability_score": stability.overall_score,
            "risk_level": stability.risk_level,
        }

    def _collect_project_info(self, project_path: Path) -> ProjectInfo:
        """收集项目基本信息"""
        info = ProjectInfo(
            name=project_path.name,
            root_path=project_path,
        )

        ignore = {"__pycache__", ".git", ".venv", "venv", "node_modules", ".idea", ".vscode"}

        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in ignore]
            for file in files:
                ext = Path(file).suffix
                if ext:
                    info.languages[ext] = info.languages.get(ext, 0) + 1

                file_path = Path(root) / file
                try:
                    lines = sum(1 for _ in open(file_path, encoding="utf-8", errors="ignore"))
                except (OSError, UnicodeDecodeError):
                    lines = 0

                info.all_files.append(FileInfo(
                    path=file_path,
                    name=file,
                    extension=ext,
                    size_kb=file_path.stat().st_size / 1024,
                    lines=lines,
                ))
                info.total_files += 1
                info.total_lines += lines

        return info

    def rescan_code(self, project_path: str, blackboard: Blackboard) -> dict:
        """仅重新扫描代码质量"""
        project_path = Path(project_path)
        code_metrics = self.code_analyzer.analyze_project(project_path)
        blackboard.update(code_metrics=code_metrics)

        # 重新计算稳定性
        stability = self.metrics_calculator.calculate_stability(
            code_metrics, blackboard.arch_assessment
        )
        blackboard.update(stability_score=stability)

        return {
            "files": code_metrics.total_files,
            "issues": len(code_metrics.issues),
            "avg_complexity": code_metrics.avg_complexity,
        }
