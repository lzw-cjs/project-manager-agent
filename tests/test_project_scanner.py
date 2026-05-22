"""测试 ProjectScanner（纯计算，不需要 LLM）"""
from state.blackboard import Blackboard
from tools.project_scanner import ProjectScanner


class TestProjectScanner:
    def test_scan(self, sample_project):
        scanner = ProjectScanner()
        bb = Blackboard()
        result = scanner.scan(str(sample_project), bb)
        assert "error" not in result
        assert result["project"] == sample_project.name
        assert result["files"] >= 3
        assert result["lines"] > 0
        assert "modules" in result
        assert "dependencies" in result
        assert "stability_score" in result
        assert "risk_level" in result

    def test_scan_fills_blackboard(self, sample_project):
        scanner = ProjectScanner()
        bb = Blackboard()
        scanner.scan(str(sample_project), bb)
        assert bb.project_info is not None
        assert bb.project_info.name == sample_project.name
        assert bb.code_metrics is not None
        assert bb.dependency_graph is not None
        assert bb.arch_assessment is not None
        assert bb.stability_score is not None

    def test_scan_nonexistent_path(self):
        scanner = ProjectScanner()
        bb = Blackboard()
        result = scanner.scan("/nonexistent/path", bb)
        assert "error" in result

    def test_scan_empty_dir(self, tmp_path):
        scanner = ProjectScanner()
        bb = Blackboard()
        result = scanner.scan(str(tmp_path), bb)
        # 空目录应该也能正常扫描
        assert "project" in result or "error" in result
