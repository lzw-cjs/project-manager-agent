"""报告生成服务"""
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from state import Blackboard
from models import StabilityScore


class ReportService:
    """报告生成服务

    将 Blackboard 中的分析结果格式化为可读报告。
    """

    def __init__(self, reports_dir: str = None):
        self.reports_dir = Path(reports_dir) if reports_dir else None

    def generate_full_report(self, blackboard: Blackboard) -> str:
        """生成完整的分析报告"""
        parts = [
            "=" * 60,
            "项目管理助手 - 分析报告",
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "=" * 60,
            "",
        ]

        # 项目概览
        parts.append(self._section_project_overview(blackboard))

        # 代码质量报告
        if blackboard.code_metrics:
            parts.append(self._section_code_quality(blackboard))

        # 架构分析报告
        if blackboard.arch_assessment:
            parts.append(self._section_architecture(blackboard))

        # 稳定性评估
        if blackboard.stability_score:
            parts.append(self._section_stability(blackboard))

        # 洞察和建议
        if blackboard.insights:
            parts.append(self._section_insights(blackboard))

        if blackboard.recommendations:
            parts.append(self._section_recommendations(blackboard))

        return "\n".join(parts)

    def _section_project_overview(self, blackboard: Blackboard) -> str:
        """项目概览部分"""
        lines = ["## 项目概览", ""]

        if blackboard.project_info:
            p = blackboard.project_info
            lines.extend([
                f"- **项目名称**: {p.name}",
                f"- **文件总数**: {p.total_files}",
                f"- **代码行数**: {p.total_lines}",
                f"- **主要语言**: {', '.join(f'{ext}({count})' for ext, count in sorted(p.languages.items(), key=lambda x: -x[1])[:5])}",
            ])

        if blackboard.dependency_graph:
            d = blackboard.dependency_graph
            lines.extend([
                f"- **模块数量**: {len(d.nodes)}",
                f"- **依赖关系**: {len(d.edges)}",
                f"- **外部依赖**: {len(d.external_deps)}",
            ])

        lines.append("")
        return "\n".join(lines)

    def _section_code_quality(self, blackboard: Blackboard) -> str:
        """代码质量部分"""
        m = blackboard.code_metrics
        lines = [
            "## 代码质量分析",
            "",
            f"| 指标 | 值 |",
            f"|------|-----|",
            f"| 函数总数 | {m.total_functions} |",
            f"| 类总数 | {m.total_classes} |",
            f"| 平均复杂度 | {m.avg_complexity:.1f} |",
            f"| 最大复杂度 | {m.max_complexity} |",
            f"| 代码重复率 | {m.duplication_rate:.1%} |",
            f"| 问题数量 | {len(m.issues)} |",
            "",
        ]

        # 复杂度分布
        if m.complexity_distribution:
            lines.extend([
                "### 复杂度分布",
                f"- 良好 (≤10): {m.complexity_distribution.get('good', 0)} 个函数",
                f"- 警告 (11-20): {m.complexity_distribution.get('warning', 0)} 个函数",
                f"- 严重 (>20): {m.complexity_distribution.get('critical', 0)} 个函数",
                "",
            ])

        # 严重问题列表
        critical_issues = [i for i in m.issues if i.severity.value == "critical"]
        if critical_issues:
            lines.extend([
                "### 严重问题",
                "",
            ])
            for issue in critical_issues[:10]:
                lines.append(f"- **{issue.file_path}:{issue.line}** - {issue.message}")
            lines.append("")

        return "\n".join(lines)

    def _section_architecture(self, blackboard: Blackboard) -> str:
        """架构分析部分"""
        a = blackboard.arch_assessment
        lines = [
            "## 架构分析",
            "",
            f"| 指标 | 值 | 评级 |",
            f"|------|-----|------|",
            f"| 耦合度 | {a.coupling_score:.1f} | {'高' if a.coupling_score > 50 else '中' if a.coupling_score > 20 else '低'} |",
            f"| 内聚度 | {a.cohesion_score:.1f} | {'低' if a.cohesion_score < 50 else '中' if a.cohesion_score < 80 else '高'} |",
            f"| 分层违规 | {len(a.layer_violations)} | {'严重' if len(a.layer_violations) > 5 else '存在' if a.layer_violations else '无'} |",
            f"| 架构债务指数 | {a.arch_debt_index:.1f} | {'高' if a.arch_debt_index > 50 else '中' if a.arch_debt_index > 20 else '低'} |",
            "",
        ]

        # 反模式
        if a.anti_patterns:
            lines.extend([
                "### 反模式",
                "",
            ])
            for pattern in a.anti_patterns:
                lines.append(f"- {pattern}")
            lines.append("")

        # 分层违规详情
        if a.layer_violations:
            lines.extend([
                "### 分层违规",
                "",
            ])
            for v in a.layer_violations[:10]:
                lines.append(f"- {v.source_module} ({v.source_layer}) → {v.target_module} ({v.target_layer})")
            lines.append("")

        return "\n".join(lines)

    def _section_stability(self, blackboard: Blackboard) -> str:
        """稳定性评估部分"""
        s = blackboard.stability_score
        lines = [
            "## 稳定性评估",
            "",
            f"**综合评分: {s.overall_score:.1f}/100**",
            f"**风险等级: {s.risk_level.upper()}**",
            "",
            "### 各维度得分",
            "",
        ]

        for dim, score in s.dimensions.items():
            filled = int(score / 10)
            bar = "#" * filled + "-" * (10 - filled)
            lines.append(f"- {dim}: [{bar}] {score:.1f}")

        lines.append("")

        # 风险因素
        if s.risk_factors:
            lines.extend([
                "### 风险因素",
                "",
            ])
            for factor in s.risk_factors:
                lines.append(f"- [!] {factor}")
            lines.append("")

        return "\n".join(lines)

    def _section_insights(self, blackboard: Blackboard) -> str:
        """洞察部分"""
        lines = [
            "## 分析洞察",
            "",
        ]

        for insight in blackboard.insights:
            icon = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(
                insight.severity.value, "⚪"
            )
            lines.extend([
                f"### {icon} {insight.title}",
                f"**类别**: {insight.category}",
                f"{insight.description}",
            ])
            if insight.evidence:
                lines.append("**证据**:")
                for e in insight.evidence:
                    lines.append(f"  - {e}")
            if insight.recommendation:
                lines.append(f"**建议**: {insight.recommendation}")
            lines.append("")

        return "\n".join(lines)

    def _section_recommendations(self, blackboard: Blackboard) -> str:
        """建议部分"""
        lines = [
            "## 改进建议",
            "",
        ]

        # 按优先级排序
        sorted_recs = sorted(
            blackboard.recommendations,
            key=lambda r: {"high": 0, "medium": 1, "low": 2}.get(r.priority, 3)
        )

        for i, rec in enumerate(sorted_recs, 1):
            priority_icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                rec.priority, "⚪"
            )
            lines.extend([
                f"### {i}. {priority_icon} {rec.title}",
                f"**优先级**: {rec.priority} | **工作量**: {rec.effort} | **影响**: {rec.impact}",
                rec.description,
            ])
            if rec.steps:
                lines.append("**步骤**:")
                for j, step in enumerate(rec.steps, 1):
                    lines.append(f"  {j}. {step}")
            lines.append("")

        return "\n".join(lines)

    def save_report(self, content: str, filename: str = None) -> str:
        """保存报告到文件"""
        if not self.reports_dir:
            return "报告目录未配置"

        self.reports_dir.mkdir(parents=True, exist_ok=True)

        if not filename:
            filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

        filepath = self.reports_dir / filename
        filepath.write_text(content, encoding="utf-8")

        return f"报告已保存: {filepath}"
