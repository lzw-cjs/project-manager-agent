"""pytest 公共 fixtures"""
import sys
from pathlib import Path

# 确保项目根目录在 sys.path 中
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from models import (
    CodeMetrics, CodeIssue, FunctionMetrics, Severity,
    DependencyGraph, DependencyEdge, ArchAssessment, StabilityScore,
    ProjectInfo, FileInfo, ModuleInfo, Insight, Recommendation,
)
from state.blackboard import Blackboard


# ── 样例项目 ──────────────────────────────────────────────

@pytest.fixture
def sample_project(tmp_path):
    """创建一个可分析的临时 Python 项目"""
    # main.py
    (tmp_path / "main.py").write_text(
        'import utils\n'
        'def main():\n'
        '    print("hello")\n'
        '    if True:\n'
        '        for i in range(10):\n'
        '            print(i)\n'
        'if __name__ == "__main__":\n'
        '    main()\n',
        encoding="utf-8",
    )
    # utils.py
    (tmp_path / "utils.py").write_text(
        'def add(a, b):\n'
        '    return a + b\n'
        '\n'
        'def greet(name):\n'
        '    return f"Hello, {name}"\n',
        encoding="utf-8",
    )
    # sub_pkg/__init__.py + helper.py
    sub = tmp_path / "sub_pkg"
    sub.mkdir()
    (sub / "__init__.py").write_text("")
    (sub / "helper.py").write_text(
        'from utils import add\n'
        'def helper_func(x):\n'
        '    return add(x, 1)\n',
        encoding="utf-8",
    )
    return tmp_path


# ── 模型 fixtures ─────────────────────────────────────────

@pytest.fixture
def code_metrics():
    return CodeMetrics(
        total_files=10,
        total_lines=500,
        total_functions=30,
        total_classes=5,
        avg_complexity=5.0,
        max_complexity=15,
        duplication_rate=0.1,
        issues=[
            CodeIssue("main.py", 10, "complexity", "复杂度偏高", Severity.WARNING),
            CodeIssue("utils.py", 5, "duplication", "重复代码", Severity.INFO),
        ],
        function_metrics=[
            FunctionMetrics("main", "main.py", 1, 15, 20, 0),
            FunctionMetrics("add", "utils.py", 1, 1, 2, 2),
        ],
        complexity_distribution={"good": 25, "warning": 4, "critical": 1},
    )


@pytest.fixture
def dependency_graph():
    return DependencyGraph(
        nodes=["main", "utils", "sub_pkg.helper"],
        edges=[
            DependencyEdge("main", "utils", 1, ["utils"]),
            DependencyEdge("sub_pkg.helper", "utils", 1, ["add"]),
        ],
        circular_deps=[],
        external_deps=["os", "sys"],
    )


@pytest.fixture
def arch_assessment():
    return ArchAssessment(
        coupling_score=25.0,
        cohesion_score=70.0,
        layer_violations=[],
        anti_patterns=[],
        arch_debt_index=15.0,
        module_scores={"main": 85.0, "utils": 90.0, "sub_pkg": 80.0},
    )


@pytest.fixture
def stability_score():
    return StabilityScore(
        overall_score=75.0,
        code_score=70.0,
        arch_score=80.0,
        func_score=75.0,
        risk_level="medium",
        risk_factors=["高复杂度函数"],
        dimensions={"code": 70.0, "arch": 80.0, "func": 75.0},
    )


@pytest.fixture
def project_info(tmp_path):
    return ProjectInfo(
        name="test_project",
        root_path=tmp_path,
        total_files=3,
        total_lines=50,
        languages={".py": 3},
    )


@pytest.fixture
def blackboard(project_info, code_metrics, dependency_graph, arch_assessment, stability_score):
    bb = Blackboard()
    bb.update(
        project_info=project_info,
        code_metrics=code_metrics,
        dependency_graph=dependency_graph,
        arch_assessment=arch_assessment,
        stability_score=stability_score,
    )
    bb.add_insight(Insight(
        category="code", title="测试洞察", description="描述",
        severity=Severity.WARNING, evidence=["证据1"],
    ))
    bb.add_recommendation(Recommendation(
        title="测试建议", description="描述", priority="high",
        category="code", effort="small", impact="high", steps=["步骤1"],
    ))
    return bb
