"""分析结果数据模型"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from enum import Enum


class Severity(Enum):
    """问题严重程度"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class CodeIssue:
    """代码问题"""
    file_path: str
    line: int
    issue_type: str
    message: str
    severity: Severity
    suggestion: str = ""


@dataclass
class FunctionMetrics:
    """函数指标"""
    name: str
    file_path: str
    line: int
    complexity: int  # 圈复杂度
    lines: int
    parameters: int


@dataclass
class CodeMetrics:
    """代码质量指标"""
    total_files: int = 0
    total_lines: int = 0
    total_functions: int = 0
    total_classes: int = 0
    avg_complexity: float = 0.0
    max_complexity: int = 0
    duplication_rate: float = 0.0
    issues: List[CodeIssue] = field(default_factory=list)
    function_metrics: List[FunctionMetrics] = field(default_factory=list)
    complexity_distribution: Dict[str, int] = field(default_factory=dict)


@dataclass
class DependencyEdge:
    """依赖边"""
    source: str
    target: str
    import_count: int = 1
    import_names: List[str] = field(default_factory=list)


@dataclass
class DependencyGraph:
    """依赖关系图"""
    nodes: List[str] = field(default_factory=list)
    edges: List[DependencyEdge] = field(default_factory=list)
    circular_deps: List[List[str]] = field(default_factory=list)
    external_deps: List[str] = field(default_factory=list)


@dataclass
class LayerViolation:
    """分层违规"""
    source_layer: str
    target_layer: str
    source_module: str
    target_module: str
    violation_type: str


@dataclass
class ArchAssessment:
    """架构评估结果"""
    coupling_score: float = 0.0       # 耦合度 (0-100, 越低越好)
    cohesion_score: float = 0.0       # 内聚度 (0-100, 越高越好)
    layer_violations: List[LayerViolation] = field(default_factory=list)
    anti_patterns: List[str] = field(default_factory=list)
    arch_debt_index: float = 0.0      # 架构债务指数
    module_scores: Dict[str, float] = field(default_factory=dict)


@dataclass
class StabilityScore:
    """稳定性评分"""
    overall_score: float = 0.0        # 综合评分 (0-100)
    code_score: float = 0.0           # 代码质量评分
    arch_score: float = 0.0           # 架构健康度评分
    func_score: float = 0.0           # 功能稳定性评分
    risk_level: str = "unknown"       # low, medium, high, critical
    risk_factors: List[str] = field(default_factory=list)
    dimensions: Dict[str, float] = field(default_factory=dict)


@dataclass
class ImpactNode:
    """影响节点"""
    module: str
    impact_level: str  # direct, indirect, potential
    description: str


@dataclass
class ChangeAnalysis:
    """变更分析结果"""
    change_description: str = ""
    impacted_modules: List[ImpactNode] = field(default_factory=list)
    risk_level: str = "unknown"
    risk_score: float = 0.0
    rollback_complexity: str = "unknown"
    estimated_effort: str = ""
    steps: List[str] = field(default_factory=list)


@dataclass
class Insight:
    """分析洞察"""
    category: str           # code, arch, stability, change
    title: str
    description: str
    severity: Severity
    evidence: List[str] = field(default_factory=list)
    recommendation: str = ""


@dataclass
class Recommendation:
    """改进建议"""
    title: str
    description: str
    priority: str           # high, medium, low
    category: str
    effort: str             # small, medium, large
    impact: str             # high, medium, low
    steps: List[str] = field(default_factory=list)
