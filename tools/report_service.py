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

        # 快速摘要
        parts.append(self._section_summary(blackboard))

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

    def _section_summary(self, blackboard: Blackboard) -> str:
        """快速摘要 — 通俗易懂的项目健康概述"""
        lines = ["## 快速摘要", ""]

        good_news = []
        warnings = []

        if blackboard.stability_score:
            s = blackboard.stability_score
            if s.overall_score >= 80:
                good_news.append(f"项目整体健康度良好（{s.overall_score:.0f}分/100分）")
            elif s.overall_score >= 60:
                warnings.append(f"项目健康度中等（{s.overall_score:.0f}分/100分），有些地方需要改进")
            else:
                warnings.append(f"项目健康度偏低（{s.overall_score:.0f}分/100分），建议优先处理下面的问题")

        if blackboard.code_metrics:
            m = blackboard.code_metrics
            critical_count = sum(1 for i in m.issues if i.severity.value == "critical")
            if critical_count == 0:
                good_news.append("没有发现严重代码问题")
            else:
                warnings.append(f"有 {critical_count} 个严重代码问题需要处理")
            if m.avg_complexity <= 10:
                good_news.append("代码复杂度控制得不错，容易理解和维护")
            elif m.avg_complexity > 20:
                warnings.append("部分代码过于复杂，建议拆分简化")

        if blackboard.dependency_graph:
            d = blackboard.dependency_graph
            if len(d.circular_deps) == 0:
                good_news.append("模块之间没有循环依赖")
            else:
                warnings.append(f"有 {len(d.circular_deps)} 个循环依赖，会导致代码难以修改和测试")

        if not good_news:
            good_news.append("暂无扫描数据，请先扫描项目")

        lines.append("**好消息：**")
        for g in good_news:
            lines.append(f"  - {g}")
        if warnings:
            lines.append("")
            lines.append("**需要注意：**")
            for w in warnings:
                lines.append(f"  - {w}")
        lines.append("")
        return "\n".join(lines)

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

        def _complexity_hint(val):
            if val <= 10: return "良好，容易理解和维护"
            if val <= 20: return "偏高，建议适当简化"
            return "过高，建议拆分重构"

        def _duplication_hint(val):
            if val <= 0.05: return "良好，重复很少"
            if val <= 0.10: return "可以接受，但有改进空间"
            return "偏高，重复代码改一处容易漏另一处，建议提取公共函数"

        lines = [
            "## 代码质量分析",
            "",
            f"| 指标 | 值 | 说明 |",
            f"|------|-----|------|",
            f"| 函数总数 | {m.total_functions} | 项目中的函数数量 |",
            f"| 类总数 | {m.total_classes} | 项目中的类数量 |",
            f"| 平均复杂度 | {m.avg_complexity:.1f} | {_complexity_hint(m.avg_complexity)}（建议 ≤10） |",
            f"| 最大复杂度 | {m.max_complexity} | 单个函数的最高复杂度，越高越难读懂 |",
            f"| 代码重复率 | {m.duplication_rate:.1%} | {_duplication_hint(m.duplication_rate)} |",
            f"| 问题数量 | {len(m.issues)} | 工具检测到的代码问题 |",
            "",
        ]

        # 复杂度分布
        if m.complexity_distribution:
            lines.extend([
                "### 复杂度分布",
                f"- 简单 (≤10): {m.complexity_distribution.get('good', 0)} 个函数 — 容易读懂和修改",
                f"- 中等 (11-20): {m.complexity_distribution.get('warning', 0)} 个函数 — 还行，但可以更简洁",
                f"- 复杂 (>20): {m.complexity_distribution.get('critical', 0)} 个函数 — 建议拆分成小函数",
                "",
            ])

        # 严重问题列表
        critical_issues = [i for i in m.issues if i.severity.value == "critical"]
        if critical_issues:
            lines.extend([
                "### 需要优先处理的问题",
                "",
            ])
            for issue in critical_issues[:10]:
                lines.append(f"- **{issue.file_path}:{issue.line}** - {issue.message}")
            lines.append("")

        return "\n".join(lines)

    def _section_architecture(self, blackboard: Blackboard) -> str:
        """架构分析部分"""
        a = blackboard.arch_assessment

        def _coupling_hint(val):
            if val <= 20: return "低 — 模块之间比较独立，改一个地方不太会影响其他地方"
            if val <= 50: return "中等 — 模块间有一定关联，修改时需要注意影响范围"
            return "高 — 模块之间关联紧密，改一个地方可能引发连锁问题"

        def _cohesion_hint(val):
            if val >= 80: return "高 — 每个模块各司其职，职责清晰"
            if val >= 50: return "中等 — 部分模块职责不够单一，可以进一步整理"
            return "低 — 模块里混杂了太多不相关的功能，建议拆分"

        def _debt_hint(val):
            if val <= 20: return "低 — 架构比较健康"
            if val <= 50: return "中等 — 有一些技术债务，可以逐步偿还"
            return "高 — 技术债务较多，建议优先重构"

        lines = [
            "## 架构分析",
            "",
            "**什么是架构？** 架构就是模块之间的组织方式。好的架构让代码容易修改和扩展，差的架构改一处牵一发动全身。",
            "",
            f"| 指标 | 值 | 通俗解释 |",
            f"|------|-----|----------|",
            f"| 耦合度 | {a.coupling_score:.1f} | {_coupling_hint(a.coupling_score)} |",
            f"| 内聚度 | {a.cohesion_score:.1f} | {_cohesion_hint(a.cohesion_score)} |",
            f"| 分层违规 | {len(a.layer_violations)} | {'无' if not a.layer_violations else f'{len(a.layer_violations)} 个 — 低层模块不该依赖高层模块'} |",
            f"| 技术债务 | {a.arch_debt_index:.1f} | {_debt_hint(a.arch_debt_index)} |",
            "",
        ]

        # 反模式 → 架构问题
        if a.anti_patterns:
            lines.extend([
                "### 发现的架构问题",
                "",
            ])
            pattern_hints = {
                "god_module": "某个模块承担了太多职责，像一个\"万能模块\" — 建议拆分成多个小模块",
                "high_fan_out": "某个模块依赖太多其他模块 — 建议减少依赖，用接口隔离",
                "circular_dependency": "模块之间互相引用，形成死循环 — 建议提取公共部分到新模块",
                "isolated_module": "某个模块和其他模块没有关联 — 可能是废弃代码，也可能是需要集成的独立功能",
            }
            for pattern in a.anti_patterns:
                hint = ""
                for key, desc in pattern_hints.items():
                    if key in pattern.lower():
                        hint = f"（{desc}）"
                        break
                lines.append(f"- {pattern}{hint}")
            lines.append("")

        # 分层违规详情
        if a.layer_violations:
            lines.extend([
                "### 分层违规详情",
                "",
            ])
            for v in a.layer_violations[:10]:
                lines.append(f"- {v.source_module} ({v.source_layer}) → {v.target_module} ({v.target_layer})")
            lines.append("")

        return "\n".join(lines)

    def _section_stability(self, blackboard: Blackboard) -> str:
        """稳定性评估部分"""
        s = blackboard.stability_score

        risk_hints = {
            "low": "低 — 项目状态良好，可以放心开发新功能",
            "medium": "中等 — 有一些风险，建议在开发新功能的同时逐步改进",
            "high": "较高 — 建议优先处理下面的问题，再进行新功能开发",
            "critical": "高 — 项目有较大风险，建议立即安排重构",
        }
        dim_names = {
            "code_quality": "代码质量",
            "architecture": "架构健康度",
            "functionality": "功能稳定性",
        }

        lines = [
            "## 稳定性评估",
            "",
            f"**综合评分: {s.overall_score:.0f} 分 / 100 分**",
            f"**风险等级: {risk_hints.get(s.risk_level, s.risk_level)}**",
            "",
            "### 各维度得分",
            "",
        ]

        for dim, score in s.dimensions.items():
            filled = int(score / 10)
            bar = "★" * filled + "☆" * (10 - filled)
            dim_display = dim_names.get(dim, dim)
            lines.append(f"- {dim_display}: {bar} {score:.0f}分")

        lines.append("")

        # 风险因素
        if s.risk_factors:
            lines.extend([
                "### 需要关注的风险",
                "",
            ])
            for factor in s.risk_factors:
                lines.append(f"- {factor}")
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
