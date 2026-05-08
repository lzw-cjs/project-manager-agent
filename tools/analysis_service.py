"""分析服务 - 组合分析、对比分析"""
from pathlib import Path
from typing import Dict, List, Optional, Any

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from state import Blackboard
from models import CodeMetrics, DependencyGraph, ArchAssessment
from analyzers import DependencyAnalyzer


class AnalysisService:
    """分析服务

    提供高级分析功能，整合多个 Analyzer 的结果。
    """

    def __init__(self):
        self.dep_analyzer = DependencyAnalyzer()

    def get_module_analysis(self, module_name: str, blackboard: Blackboard) -> Dict[str, Any]:
        """获取指定模块的详细分析"""
        result = {"module": module_name}

        # 代码指标
        if blackboard.code_metrics:
            module_functions = [
                f for f in blackboard.code_metrics.function_metrics
                if module_name in f.file_path
            ]
            if module_functions:
                complexities = [f.complexity for f in module_functions]
                result["functions"] = len(module_functions)
                result["avg_complexity"] = sum(complexities) / len(complexities)
                result["max_complexity"] = max(complexities)
                result["complex_functions"] = [
                    {"name": f.name, "complexity": f.complexity, "file": f.file_path}
                    for f in module_functions if f.complexity > 15
                ]

        # 依赖信息
        if blackboard.dependency_graph:
            deps = self.dep_analyzer.get_module_deps(
                blackboard.dependency_graph, module_name
            )
            result["depends_on"] = deps["depends_on"]
            result["depended_by"] = deps["depended_by"]

        # 架构评分
        if blackboard.arch_assessment:
            result["arch_score"] = blackboard.arch_assessment.module_scores.get(
                module_name, "N/A"
            )

        return result

    def get_impact_analysis(self, module_name: str, blackboard: Blackboard) -> Dict[str, Any]:
        """获取模块变更的影响分析"""
        if not blackboard.dependency_graph:
            return {"error": "请先扫描项目以获取依赖信息"}

        impact = self.dep_analyzer.calculate_impact(
            blackboard.dependency_graph, module_name
        )

        return {
            "module": module_name,
            "direct_impact": [m for m, d in impact if d == 1],
            "indirect_impact": [m for m, d in impact if d > 1],
            "total_affected": len(impact),
        }

    def compare_metrics(self, old_metrics: CodeMetrics, new_metrics: CodeMetrics) -> Dict[str, Any]:
        """对比两次分析的指标变化"""
        return {
            "files_delta": new_metrics.total_files - old_metrics.total_files,
            "lines_delta": new_metrics.total_lines - old_metrics.total_lines,
            "complexity_delta": new_metrics.avg_complexity - old_metrics.avg_complexity,
            "issues_delta": len(new_metrics.issues) - len(old_metrics.issues),
            "duplication_delta": new_metrics.duplication_rate - old_metrics.duplication_rate,
        }

    def get_hotspots(self, blackboard: Blackboard, top_n: int = 10) -> List[Dict[str, Any]]:
        """获取代码热点（问题最多的文件）"""
        if not blackboard.code_metrics:
            return []

        # 按文件统计问题数
        file_issues = {}
        for issue in blackboard.code_metrics.issues:
            if issue.file_path not in file_issues:
                file_issues[issue.file_path] = {"critical": 0, "warning": 0, "info": 0}
            file_issues[issue.file_path][issue.severity.value] += 1

        # 按严重程度排序
        hotspots = []
        for file_path, counts in file_issues.items():
            score = counts["critical"] * 10 + counts["warning"] * 3 + counts["info"]
            hotspots.append({
                "file": file_path,
                "score": score,
                "critical": counts["critical"],
                "warning": counts["warning"],
                "info": counts["info"],
            })

        hotspots.sort(key=lambda x: x["score"], reverse=True)
        return hotspots[:top_n]
