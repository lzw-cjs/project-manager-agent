"""知识检索服务 - RAG 封装"""
from pathlib import Path
from typing import List, Dict, Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

# 复用 agent框架 的 RAG 能力
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "agent框架"))
from core.rag import RAGPipeline, DocumentProcessor


class KnowledgeService:
    """知识检索服务

    封装 RAG 能力，为各 Agent 提供知识库查询。
    """

    def __init__(self, knowledge_base_path: str = None):
        self.kb_path = Path(knowledge_base_path) if knowledge_base_path else None
        self.rag = RAGPipeline()
        self._loaded = False

    def load_knowledge_base(self) -> Dict[str, int]:
        """加载知识库"""
        if not self.kb_path or not self.kb_path.exists():
            return {"error": "知识库路径不存在", "documents": 0}

        doc_count = 0
        for file_path in self.kb_path.rglob("*.md"):
            try:
                self.rag.add_file(str(file_path))
                doc_count += 1
            except Exception as e:
                print(f"加载失败 {file_path}: {e}")

        for file_path in self.kb_path.rglob("*.txt"):
            try:
                self.rag.add_file(str(file_path))
                doc_count += 1
            except Exception as e:
                print(f"加载失败 {file_path}: {e}")

        self._loaded = True
        return {"documents": doc_count, "path": str(self.kb_path)}

    def query(self, question: str, top_k: int = 3) -> Dict:
        """查询知识库"""
        if not self._loaded:
            return {
                "answer": "知识库未加载，请先调用 load_knowledge_base()",
                "sources": [],
            }

        results = self.rag.search(question, top_k=top_k)

        return {
            "query": question,
            "results": [
                {
                    "content": r["content"][:500],
                    "score": r.get("score", 0),
                    "source": r.get("source", "unknown"),
                }
                for r in results
            ],
        }

    def query_for_context(self, problem_type: str, problem_desc: str) -> str:
        """为 Agent 生成上下文查询

        Args:
            problem_type: 问题类型 (code_smell, arch_pattern, stability, change_strategy)
            problem_desc: 问题描述

        Returns:
            格式化的知识库上下文
        """
        from config import RAG_QUERY_TEMPLATES

        template = RAG_QUERY_TEMPLATES.get(problem_type, "{problem}")
        query = template.format(problem=problem_desc)

        result = self.query(query)

        if not result.get("results"):
            return ""

        parts = [f"相关知识（查询: {query}）:"]
        for i, r in enumerate(result["results"], 1):
            parts.append(f"{i}. {r['content']}")

        return "\n".join(parts)

    def get_stats(self) -> Dict:
        """获取知识库统计"""
        return {
            "loaded": self._loaded,
            "path": str(self.kb_path) if self.kb_path else None,
            "rag_stats": self.rag.get_stats() if self._loaded else {},
        }
