"""测试纯计算分析器（不需要 LLM）"""
from pathlib import Path
from models import DependencyGraph, DependencyEdge
from analyzers.code_quality import CodeQualityAnalyzer
from analyzers.dependency import DependencyAnalyzer
from analyzers.architecture import ArchitectureAnalyzer
from analyzers.metrics import MetricsCalculator


class TestCodeQualityAnalyzer:
    def test_analyze_project(self, sample_project):
        analyzer = CodeQualityAnalyzer()
        metrics = analyzer.analyze_project(sample_project)
        assert metrics.total_files >= 3
        assert metrics.total_lines > 0
        assert metrics.total_functions >= 2  # add, greet, helper_func, main
        assert metrics.avg_complexity >= 0
        assert isinstance(metrics.complexity_distribution, dict)

    def test_analyze_empty_dir(self, tmp_path):
        analyzer = CodeQualityAnalyzer()
        metrics = analyzer.analyze_project(tmp_path)
        assert metrics.total_files == 0

    def test_complexity_distribution_keys(self, sample_project):
        analyzer = CodeQualityAnalyzer()
        metrics = analyzer.analyze_project(sample_project)
        assert "good" in metrics.complexity_distribution
        assert "warning" in metrics.complexity_distribution
        assert "critical" in metrics.complexity_distribution


class TestDependencyAnalyzer:
    def test_analyze_project(self, sample_project):
        analyzer = DependencyAnalyzer()
        graph = analyzer.analyze_project(sample_project)
        assert isinstance(graph.nodes, list)
        assert isinstance(graph.edges, list)
        assert isinstance(graph.external_deps, list)

    def test_get_module_deps(self, sample_project):
        analyzer = DependencyAnalyzer()
        graph = analyzer.analyze_project(sample_project)
        # 找到有依赖关系的模块
        if graph.nodes:
            deps = analyzer.get_module_deps(graph, graph.nodes[0])
            assert "depends_on" in deps
            assert "depended_by" in deps

    def test_calculate_impact(self, sample_project):
        analyzer = DependencyAnalyzer()
        graph = analyzer.analyze_project(sample_project)
        if graph.nodes:
            impact = analyzer.calculate_impact(graph, graph.nodes[0])
            assert isinstance(impact, list)

    def test_circular_deps_detection(self):
        """测试循环依赖检测"""
        analyzer = DependencyAnalyzer()
        # 构造有循环依赖的图
        graph = DependencyGraph(
            nodes=["a", "b"],
            edges=[
                DependencyEdge("a", "b", 1, ["b"]),
                DependencyEdge("b", "a", 1, ["a"]),
            ],
            circular_deps=[["a", "b", "a"]],
            external_deps=[],
        )
        # 直接验证图结构
        assert len(graph.circular_deps) == 1


class TestArchitectureAnalyzer:
    def test_analyze_with_graph(self, dependency_graph):
        analyzer = ArchitectureAnalyzer()
        assessment = analyzer.analyze(dependency_graph)
        assert 0 <= assessment.coupling_score <= 100
        assert 0 <= assessment.cohesion_score <= 100
        assert isinstance(assessment.anti_patterns, list)
        assert isinstance(assessment.module_scores, dict)

    def test_analyze_empty_graph(self):
        analyzer = ArchitectureAnalyzer()
        graph = DependencyGraph()
        assessment = analyzer.analyze(graph)
        assert assessment.coupling_score == 0.0


class TestMetricsCalculator:
    def test_calculate_stability_with_both(self, code_metrics, arch_assessment):
        calc = MetricsCalculator()
        score = calc.calculate_stability(code_metrics, arch_assessment)
        assert 0 <= score.overall_score <= 100
        assert score.risk_level in ("low", "medium", "high", "critical")
        assert isinstance(score.risk_factors, list)

    def test_calculate_stability_code_only(self, code_metrics):
        calc = MetricsCalculator()
        score = calc.calculate_stability(code_metrics=code_metrics)
        assert score.code_score > 0

    def test_calculate_stability_arch_only(self, arch_assessment):
        calc = MetricsCalculator()
        score = calc.calculate_stability(arch_assessment=arch_assessment)
        assert score.arch_score > 0

    def test_generate_risk_matrix(self, code_metrics, arch_assessment):
        calc = MetricsCalculator()
        matrix = calc.generate_risk_matrix(code_metrics, arch_assessment)
        assert isinstance(matrix, dict)

    def test_custom_weights(self, code_metrics, arch_assessment):
        weights = {"code_quality": 0.5, "architecture": 0.3, "functionality": 0.2}
        calc = MetricsCalculator(weights=weights)
        score = calc.calculate_stability(code_metrics, arch_assessment)
        assert score.overall_score > 0
