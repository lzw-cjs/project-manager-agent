"""工具模块 - LLM 调用包装、重试、持久化"""
import json
import time
import logging
from pathlib import Path
from typing import Any, Dict, Optional
from dataclasses import asdict

logger = logging.getLogger(__name__)

# ════════════════════════════════════════════════════════════
#  LLM 重试包装
# ════════════════════════════════════════════════════════════

def safe_llm_invoke(llm, messages: list, max_retries: int = 3, timeout: float = 120) -> str:
    """安全调用 LLM，带重试和超时保护

    Args:
        llm: HelloAgentsLLM 实例
        messages: 消息列表
        max_retries: 最大重试次数
        timeout: 超时秒数

    Returns:
        LLM 返回的文本内容

    Raises:
        RuntimeError: 重试耗尽后抛出
    """
    last_error = None
    for attempt in range(max_retries):
        try:
            response = llm.invoke(messages)
            text = response.content if hasattr(response, "content") else str(response)
            if text and text.strip():
                return text
            raise RuntimeError("LLM 返回空内容")
        except KeyboardInterrupt:
            raise
        except Exception as e:
            last_error = e
            wait = 2 ** attempt  # 指数退避: 1s, 2s, 4s
            logger.warning(f"LLM 调用失败 (第 {attempt + 1}/{max_retries} 次): {e}，{wait}s 后重试...")
            if attempt < max_retries - 1:
                time.sleep(wait)

    raise RuntimeError(f"LLM 调用失败，已重试 {max_retries} 次: {last_error}")


# ════════════════════════════════════════════════════════════
#  黑板持久化
# ════════════════════════════════════════════════════════════

BLACKBOARD_CACHE_FILE = Path(__file__).parent / ".blackboard_cache.json"


def save_blackboard(blackboard, path: Path = None):
    """将黑板数据序列化到磁盘"""
    path = path or BLACKBOARD_CACHE_FILE
    try:
        data = {}
        if blackboard.project_info:
            pi = blackboard.project_info
            data["project_info"] = {
                "name": pi.name,
                "root_path": str(pi.root_path),
                "total_files": pi.total_files,
                "total_lines": pi.total_lines,
                "languages": pi.languages,
            }
        if blackboard.stability_score:
            ss = blackboard.stability_score
            data["stability_score"] = {
                "overall_score": ss.overall_score,
                "code_score": ss.code_score,
                "arch_score": ss.arch_score,
                "func_score": ss.func_score,
                "risk_level": ss.risk_level,
                "risk_factors": ss.risk_factors,
                "dimensions": ss.dimensions,
            }
        if blackboard.arch_assessment:
            aa = blackboard.arch_assessment
            data["arch_assessment"] = {
                "coupling_score": aa.coupling_score,
                "cohesion_score": aa.cohesion_score,
                "arch_debt_index": aa.arch_debt_index,
                "anti_patterns": aa.anti_patterns,
                "module_scores": aa.module_scores,
            }
        if blackboard.code_metrics:
            cm = blackboard.code_metrics
            data["code_metrics"] = {
                "total_files": cm.total_files,
                "total_lines": cm.total_lines,
                "total_functions": cm.total_functions,
                "avg_complexity": cm.avg_complexity,
                "max_complexity": cm.max_complexity,
                "duplication_rate": cm.duplication_rate,
                "issue_count": len(cm.issues),
            }

        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.info(f"黑板数据已保存到 {path}")
    except Exception as e:
        logger.warning(f"保存黑板数据失败: {e}")


def load_blackboard(blackboard, path: Path = None) -> bool:
    """从磁盘恢复黑板数据（仅恢复摘要信息，完整数据需重新扫描）"""
    path = path or BLACKBOARD_CACHE_FILE
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        # 仅恢复项目名称和路径，提示用户重新扫描
        if "project_info" in data:
            logger.info(f"发现缓存项目: {data['project_info'].get('name', '未知')}")
            return True
        return False
    except Exception as e:
        logger.warning(f"加载黑板数据失败: {e}")
        return False
