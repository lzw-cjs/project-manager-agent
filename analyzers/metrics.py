"""综合指标计算 - 纯计算，不依赖 LLM"""
from pathlib import Path
from typing import List, Dict, Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import CodeMetrics, ArchAssessment, StabilityScore
from models.analysis_result import Severity


class MetricsCalculator:
    """综合指标计算器

    职责：将多维度分析结果汇总为综合评分和风险矩阵。
    """

    def __init__(self, weights: Dict[str, float] = None):
        self.weights = weights or {
            "code_quality": 0.3,
            "architecture": 0.4,
            "functionality": 0.3,
        }

    def calculate_stability(
        self,
        code_metrics: Optional[CodeMetrics] = None,
        arch_assessment: Optional[ArchAssessment] = None,
    ) -> StabilityScore:
        """计算综合稳定性评分"""
        score = StabilityScore()

        # 计算代码质量评分
        if code_metrics:
            score.code_score = self._score_code_quality(code_metrics)

        # 计算架构健康度评分
        if arch_assessment:
            score.arch_score = self._score_architecture(arch_assessment)

        # 功能稳定性评分（基于问题数量和严重程度）
        score.func_score = self._score_functionality(code_metrics)

        # 计算综合评分
        score.overall_score = (
            score.code_score * self.weights["code_quality"] +
            score.arch_score * self.weights["architecture"] +
            score.func_score * self.weights["functionality"]
        )

        # 确定风险等级
        score.risk_level = self._determine_risk_level(score.overall_score)

        # 识别风险因素
        score.risk_factors = self._identify_risk_factors(code_metrics, arch_assessment)

        # 各维度得分
        score.dimensions = {
            "代码质量": score.code_score,
            "架构健康度": score.arch_score,
            "功能稳定性": score.func_score,
        }

        return score

    def _score_code_quality(self, metrics: CodeMetrics) -> float:
        """计算代码质量评分 (0-100, 越高越好)"""
        score = 100.0

        # 复杂度扣分
        if metrics.avg_complexity > 20:
            score -= min((metrics.avg_complexity - 20) * 2, 30)
        elif metrics.avg_complexity > 10:
            score -= (metrics.avg_complexity - 10) * 1

        # 最大复杂度扣分
        if metrics.max_complexity > 30:
            score -= min((metrics.max_complexity - 30) * 1, 20)

        # 重复率扣分
        if metrics.duplication_rate > 0.1:
            score -= min(metrics.duplication_rate * 100, 30)

        # 问题扣分
        critical_count = sum(1 for i in metrics.issues if i.severity == Severity.CRITICAL)
        warning_count = sum(1 for i in metrics.issues if i.severity == Severity.WARNING)
        score -= critical_count * 10
        score -= warning_count * 3

        return max(score, 0.0)

    def _score_architecture(self, assessment: ArchAssessment) -> float:
        """计算架构健康度评分 (0-100, 越高越好)"""
        score = 100.0

        # 耦合度扣分（耦合度越高越差）
        if assessment.coupling_score > 50:
            score -= min((assessment.coupling_score - 50) * 0.5, 25)

        # 内聚度扣分（内聚度越低越差）
        if assessment.cohesion_score < 50:
            score -= min((50 - assessment.cohesion_score) * 0.5, 25)

        # 分层违规扣分
        score -= len(assessment.layer_violations) * 5

        # 反模式扣分
        score -= len(assessment.anti_patterns) * 8

        # 架构债务指数扣分
        score -= assessment.arch_debt_index * 0.2

        return max(score, 0.0)

    def _score_functionality(self, metrics: Optional[CodeMetrics]) -> float:
        """计算功能稳定性评分 (0-100, 越高越好)"""
        if not metrics:
            return 70.0  # 无数据时给默认分

        score = 100.0

        # 基于问题严重程度扣分
        for issue in metrics.issues:
            if issue.severity == Severity.CRITICAL:
                score -= 15
            elif issue.severity == Severity.WARNING:
                score -= 5
            else:
                score -= 1

        return max(score, 0.0)

    def _determine_risk_level(self, overall_score: float) -> str:
        """确定风险等级"""
        if overall_score >= 80:
            return "low"
        elif overall_score >= 60:
            return "medium"
        elif overall_score >= 40:
            return "high"
        else:
            return "critical"

    def _identify_risk_factors(
        self,
        code_metrics: Optional[CodeMetrics],
        arch_assessment: Optional[ArchAssessment],
    ) -> List[str]:
        """识别风险因素"""
        factors = []

        if code_metrics:
            if code_metrics.avg_complexity > 20:
                factors.append(f"平均复杂度过高 ({code_metrics.avg_complexity:.1f})")
            if code_metrics.max_complexity > 30:
                factors.append(f"存在极高复杂度函数 ({code_metrics.max_complexity})")
            if code_metrics.duplication_rate > 0.1:
                factors.append(f"代码重复率偏高 ({code_metrics.duplication_rate:.1%})")

            critical_count = sum(1 for i in code_metrics.issues if i.severity == Severity.CRITICAL)
            if critical_count > 0:
                factors.append(f"存在 {critical_count} 个严重代码问题")

        if arch_assessment:
            if arch_assessment.coupling_score > 50:
                factors.append(f"模块耦合度过高 ({arch_assessment.coupling_score:.1f})")
            if arch_assessment.cohesion_score < 50:
                factors.append(f"模块内聚度偏低 ({arch_assessment.cohesion_score:.1f})")
            if arch_assessment.anti_patterns:
                factors.append(f"存在 {len(arch_assessment.anti_patterns)} 个架构反模式")
            if arch_assessment.layer_violations:
                factors.append(f"存在 {len(arch_assessment.layer_violations)} 个分层违规")

        return factors

    def generate_risk_matrix(
        self,
        code_metrics: Optional[CodeMetrics] = None,
        arch_assessment: Optional[ArchAssessment] = None,
    ) -> Dict[str, Dict[str, str]]:
        """生成风险矩阵"""
        matrix = {
            "代码级": {
                "指标": "圈复杂度、重复率、测试覆盖率、静态分析问题",
                "风险": "unknown",
                "得分": "N/A",
            },
            "架构级": {
                "指标": "模块耦合度、分层清晰度、依赖方向性、接口一致性",
                "风险": "unknown",
                "得分": "N/A",
            },
            "功能级": {
                "指标": "关键路径影响、用户影响范围、回滚复杂度、数据一致性风险",
                "风险": "unknown",
                "得分": "N/A",
            },
        }

        if code_metrics:
            code_score = self._score_code_quality(code_metrics)
            matrix["代码级"]["得分"] = f"{code_score:.1f}"
            matrix["代码级"]["风险"] = self._determine_risk_level(code_score)

        if arch_assessment:
            arch_score = self._score_architecture(arch_assessment)
            matrix["架构级"]["得分"] = f"{arch_score:.1f}"
            matrix["架构级"]["风险"] = self._determine_risk_level(arch_score)

        if code_metrics:
            func_score = self._score_functionality(code_metrics)
            matrix["功能级"]["得分"] = f"{func_score:.1f}"
            matrix["功能级"]["风险"] = self._determine_risk_level(func_score)

        return matrix
