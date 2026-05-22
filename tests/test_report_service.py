"""测试报告生成服务"""
from state.blackboard import Blackboard
from tools.report_service import ReportService


class TestReportService:
    def test_generate_full_report(self, blackboard):
        service = ReportService()
        report = service.generate_full_report(blackboard)
        assert isinstance(report, str)
        assert len(report) > 0
        assert "test_project" in report

    def test_report_contains_sections(self, blackboard):
        service = ReportService()
        report = service.generate_full_report(blackboard)
        # 应包含关键章节
        assert "代码" in report or "code" in report.lower()
        assert "架构" in report or "arch" in report.lower()

    def test_generate_report_empty_blackboard(self):
        service = ReportService()
        bb = Blackboard()
        report = service.generate_full_report(bb)
        assert isinstance(report, str)

    def test_save_report(self, blackboard, tmp_path):
        service = ReportService(str(tmp_path))
        report = service.generate_full_report(blackboard)
        filepath = service.save_report(report, "test_report.md")
        assert filepath is not None
