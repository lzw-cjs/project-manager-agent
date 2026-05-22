"""测试数据模型"""
from pathlib import Path
from models import (
    FileInfo, ModuleInfo, ProjectInfo,
    CodeIssue, FunctionMetrics, CodeMetrics, Severity,
    DependencyEdge, DependencyGraph,
    LayerViolation, ArchAssessment,
    StabilityScore, ImpactNode, ChangeAnalysis,
    Insight, Recommendation,
    ChangeRequest, ChangeType, RiskLevel,
    PlanStep, ExecutionPlan,
)


class TestProjectModels:
    def test_file_info_defaults(self):
        fi = FileInfo(path=Path("a.py"), name="a.py", extension=".py", size_kb=1.0)
        assert fi.lines == 0
        assert fi.functions == 0

    def test_module_info_defaults(self):
        mi = ModuleInfo(name="mod", path=Path("mod"))
        assert mi.files == []
        assert mi.sub_modules == []

    def test_project_info_defaults(self):
        pi = ProjectInfo(name="proj", root_path=Path("/tmp"))
        assert pi.total_files == 0
        assert pi.languages == {}


class TestAnalysisResultModels:
    def test_severity_enum(self):
        assert Severity.INFO.value == "info"
        assert Severity.WARNING.value == "warning"
        assert Severity.CRITICAL.value == "critical"

    def test_code_issue(self):
        issue = CodeIssue("f.py", 10, "type", "msg", Severity.WARNING)
        assert issue.severity == Severity.WARNING
        assert issue.suggestion == ""

    def test_code_metrics_defaults(self):
        cm = CodeMetrics()
        assert cm.total_files == 0
        assert cm.issues == []

    def test_dependency_graph_defaults(self):
        dg = DependencyGraph()
        assert dg.nodes == []
        assert dg.circular_deps == []

    def test_stability_score_defaults(self):
        ss = StabilityScore()
        assert ss.risk_level == "unknown"

    def test_insight(self):
        i = Insight("code", "标题", "描述", Severity.INFO)
        assert i.evidence == []

    def test_recommendation(self):
        r = Recommendation("标题", "描述", "high", "code", "small", "high")
        assert r.steps == []


class TestChangeRequestModels:
    def test_change_type_enum(self):
        assert ChangeType.REFACTOR.value == "refactor"

    def test_change_request_defaults(self):
        cr = ChangeRequest(description="重构认证模块")
        assert cr.change_type == ChangeType.FEATURE
        assert cr.target_modules == []


class TestPlanModels:
    def test_plan_step(self):
        ps = PlanStep(step_id=1, agent="code_analyzer", task="分析代码")
        assert ps.depends_on == []
        assert ps.parallel is False

    def test_execution_plan(self):
        ep = ExecutionPlan(goal="分析项目", steps=[])
        assert ep.estimated_time == ""
