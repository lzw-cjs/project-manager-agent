"""测试工具函数"""
import json
from pathlib import Path
from unittest.mock import MagicMock

from utils import safe_llm_invoke, save_blackboard, load_blackboard
from state.blackboard import Blackboard
from models import ProjectInfo, StabilityScore


class TestSafeLlmInvoke:
    def test_success(self):
        llm = MagicMock()
        response = MagicMock()
        response.content = "test response"
        llm.invoke.return_value = response
        result = safe_llm_invoke(llm, [{"role": "user", "content": "test"}])
        assert result == "test response"

    def test_empty_response_retries(self):
        llm = MagicMock()
        empty_resp = MagicMock()
        empty_resp.content = ""
        ok_resp = MagicMock()
        ok_resp.content = "ok"
        llm.invoke.side_effect = [empty_resp, ok_resp]
        result = safe_llm_invoke(llm, [{"role": "user", "content": "test"}], max_retries=3)
        assert result == "ok"

    def test_failure_raises_runtime_error(self):
        llm = MagicMock()
        llm.invoke.side_effect = Exception("API error")
        try:
            safe_llm_invoke(llm, [{"role": "user", "content": "test"}], max_retries=2)
            assert False, "Should have raised RuntimeError"
        except RuntimeError as e:
            assert "重试" in str(e)


class TestBlackboardPersistence:
    def test_save_and_load(self, tmp_path):
        cache = tmp_path / "cache.json"
        bb = Blackboard()
        bb.update(project_info=ProjectInfo(name="test", root_path=tmp_path))
        save_blackboard(bb, cache)
        assert cache.exists()

        bb2 = Blackboard()
        loaded = load_blackboard(bb2, cache)
        assert loaded is True

    def test_load_nonexistent(self, tmp_path):
        cache = tmp_path / "nonexistent.json"
        bb = Blackboard()
        assert load_blackboard(bb, cache) is False

    def test_save_with_all_data(self, blackboard, tmp_path):
        cache = tmp_path / "cache.json"
        save_blackboard(blackboard, cache)
        data = json.loads(cache.read_text(encoding="utf-8"))
        assert "project_info" in data
        assert "stability_score" in data
        assert "code_metrics" in data
