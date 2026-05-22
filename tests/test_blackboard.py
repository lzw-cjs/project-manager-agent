"""测试 Blackboard 共享状态"""
from datetime import datetime
from models import Insight, Recommendation, Severity
from state.blackboard import Blackboard


class TestBlackboard:
    def test_empty_blackboard(self):
        bb = Blackboard()
        assert bb.project_info is None
        assert bb.code_metrics is None
        assert bb.insights == []
        assert bb.recommendations == []

    def test_update(self, project_info):
        bb = Blackboard()
        bb.update(project_info=project_info)
        assert bb.project_info is project_info
        assert bb.last_updated >= bb.created_at

    def test_update_ignores_unknown_keys(self):
        bb = Blackboard()
        bb.update(nonexistent_key="value")
        assert not hasattr(bb, "nonexistent_key") or bb.nonexistent_key != "value"

    def test_add_insight(self):
        bb = Blackboard()
        insight = Insight("code", "标题", "描述", Severity.INFO)
        bb.add_insight(insight)
        assert len(bb.insights) == 1
        assert bb.insights[0].title == "标题"

    def test_add_recommendation(self):
        bb = Blackboard()
        rec = Recommendation("标题", "描述", "high", "code", "small", "high")
        bb.add_recommendation(rec)
        assert len(bb.recommendations) == 1

    def test_get_summary_empty(self):
        bb = Blackboard()
        s = bb.get_summary()
        assert s["project_loaded"] is False
        assert s["insights_count"] == 0

    def test_get_summary_with_data(self, blackboard):
        s = blackboard.get_summary()
        assert s["project_loaded"] is True
        assert s["code_metrics_ready"] is True
        assert s["insights_count"] == 1
        assert s["recommendations_count"] == 1

    def test_to_context_string_empty(self):
        bb = Blackboard()
        assert "黑板为空" in bb.to_context_string()

    def test_to_context_string_with_data(self, blackboard):
        ctx = blackboard.to_context_string()
        assert "test_project" in ctx
        assert "代码指标" in ctx
        assert "依赖图" in ctx
        assert "架构" in ctx
        assert "稳定性" in ctx
        assert "1 个洞察" in ctx
        assert "1 条建议" in ctx
