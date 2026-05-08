"""数据模型"""
from .project import ProjectInfo, ModuleInfo, FileInfo
from .analysis_result import (
    CodeMetrics, CodeIssue, FunctionMetrics, DependencyEdge,
    DependencyGraph, LayerViolation, ArchAssessment,
    StabilityScore, ImpactNode, ChangeAnalysis,
    Insight, Recommendation, Severity
)
from .change_request import ChangeRequest, ChangeType, RiskLevel
from .plan import ExecutionPlan, PlanStep
