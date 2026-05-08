"""Blackboard 共享状态 - Agent 间共享数据的黑板模式"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import (
    ProjectInfo, CodeMetrics, DependencyGraph,
    ArchAssessment, StabilityScore, ChangeAnalysis,
    Insight, Recommendation
)


@dataclass
class Blackboard:
    """Agent 间共享的黑板

    所有 Agent 通过读写 Blackboard 共享中间结果，
    避免重复计算，实现解耦协作。
    """
    # 项目基本信息（由 project_scanner 填充）
    project_info: Optional[ProjectInfo] = None

    # 分析结果（由各 Analyzer 填充，由各 Agent 解读）
    code_metrics: Optional[CodeMetrics] = None
    dependency_graph: Optional[DependencyGraph] = None
    arch_assessment: Optional[ArchAssessment] = None
    stability_score: Optional[StabilityScore] = None
    change_analysis: Optional[ChangeAnalysis] = None

    # Agent 产出
    insights: List[Insight] = field(default_factory=list)
    recommendations: List[Recommendation] = field(default_factory=list)

    # 原始数据缓存（Analyzer 的中间计算结果）
    raw_data: Dict[str, Any] = field(default_factory=dict)

    # 元信息
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)

    def update(self, **kwargs):
        """更新黑板数据"""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.last_updated = datetime.now()

    def add_insight(self, insight: Insight):
        """添加洞察"""
        self.insights.append(insight)
        self.last_updated = datetime.now()

    def add_recommendation(self, recommendation: Recommendation):
        """添加建议"""
        self.recommendations.append(recommendation)
        self.last_updated = datetime.now()

    def get_summary(self) -> Dict[str, Any]:
        """获取黑板摘要"""
        return {
            "project_loaded": self.project_info is not None,
            "code_metrics_ready": self.code_metrics is not None,
            "dependency_graph_ready": self.dependency_graph is not None,
            "arch_assessment_ready": self.arch_assessment is not None,
            "stability_score_ready": self.stability_score is not None,
            "change_analysis_ready": self.change_analysis is not None,
            "insights_count": len(self.insights),
            "recommendations_count": len(self.recommendations),
        }

    def to_context_string(self) -> str:
        """将黑板内容转换为 LLM 上下文字符串"""
        parts = []

        if self.project_info:
            p = self.project_info
            parts.append(f"项目: {p.name}, {p.total_files} 文件, {p.total_lines} 行代码")

        if self.code_metrics:
            m = self.code_metrics
            parts.append(
                f"代码指标: 平均复杂度 {m.avg_complexity:.1f}, "
                f"最大复杂度 {m.max_complexity}, "
                f"重复率 {m.duplication_rate:.1%}, "
                f"{len(m.issues)} 个问题"
            )

        if self.dependency_graph:
            d = self.dependency_graph
            parts.append(
                f"依赖图: {len(d.nodes)} 模块, {len(d.edges)} 依赖关系, "
                f"{len(d.circular_deps)} 个循环依赖"
            )

        if self.arch_assessment:
            a = self.arch_assessment
            parts.append(
                f"架构: 耦合度 {a.coupling_score:.1f}, 内聚度 {a.cohesion_score:.1f}, "
                f"{len(a.layer_violations)} 个分层违规, "
                f"债务指数 {a.arch_debt_index:.1f}"
            )

        if self.stability_score:
            s = self.stability_score
            parts.append(
                f"稳定性: 综合评分 {s.overall_score:.1f}, "
                f"风险等级 {s.risk_level}"
            )

        if self.insights:
            parts.append(f"已发现 {len(self.insights)} 个洞察")

        if self.recommendations:
            parts.append(f"已生成 {len(self.recommendations)} 条建议")

        return "\n".join(parts) if parts else "黑板为空，请先扫描项目"
