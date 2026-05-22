"""测试 AnalysisService"""
from state.blackboard import Blackboard
from tools.analysis_service import AnalysisService
from tools.project_scanner import ProjectScanner


class TestAnalysisService:
    def test_get_module_analysis(self, sample_project):
        scanner = ProjectScanner()
        bb = Blackboard()
        scanner.scan(str(sample_project), bb)
        service = AnalysisService()
        result = service.get_module_analysis("main", bb)
        assert isinstance(result, dict)

    def test_get_hotspots(self, sample_project):
        scanner = ProjectScanner()
        bb = Blackboard()
        scanner.scan(str(sample_project), bb)
        service = AnalysisService()
        hotspots = service.get_hotspots(bb, top_n=5)
        assert isinstance(hotspots, list)

    def test_get_hotspots_empty_blackboard(self):
        bb = Blackboard()
        service = AnalysisService()
        hotspots = service.get_hotspots(bb)
        assert isinstance(hotspots, list)
