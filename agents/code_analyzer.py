"""代码分析 Agent - LLM 驱动的代码洞察生成"""
import json
from pathlib import Path
from typing import Dict, List, Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from hello_agents import HelloAgentsLLM
from state import Blackboard
from models import Insight, Recommendation
from models.analysis_result import Severity
from config import AGENT_PROMPTS


class CodeAnalyzerAgent:
    """代码分析 Agent

    职责：
    1. 解读代码质量指标（不是简单罗列数字）
    2. 识别代码坏味道的根因
    3. 生成有深度的代码洞察
    4. 提供具体可操作的改进建议
    """

    def __init__(self, llm: HelloAgentsLLM, knowledge_service=None):
        self.llm = llm
        self.system_prompt = AGENT_PROMPTS["code_analyzer"]
        self.knowledge_service = knowledge_service

    def run(self, task: str, blackboard: Blackboard) -> str:
        """执行代码分析"""
        if not blackboard.code_metrics:
            return "代码指标数据不存在，请先扫描项目"

        # 1. 准备数据上下文
        data_context = self._prepare_data_context(blackboard)

        # 2. 查询知识库（如果有相关问题）
        kb_context = self._query_knowledge_base(blackboard)

        # 3. 使用 LLM 生成洞察
        insights = self._generate_insights(task, data_context, kb_context, blackboard)

        # 4. 生成改进建议
        recommendations = self._generate_recommendations(data_context, blackboard)

        # 5. 写入黑板
        for insight in insights:
            blackboard.add_insight(insight)
        for rec in recommendations:
            blackboard.add_recommendation(rec)

        return f"代码分析完成：{len(insights)} 个洞察，{len(recommendations)} 条建议"

    def _prepare_data_context(self, blackboard: Blackboard) -> str:
        """准备数据上下文"""
        m = blackboard.code_metrics
        parts = [
            f"## 代码质量指标",
            f"- 文件总数: {m.total_files}",
            f"- 代码行数: {m.total_lines}",
            f"- 函数总数: {m.total_functions}",
            f"- 类总数: {m.total_classes}",
            f"- 平均复杂度: {m.avg_complexity:.1f}",
            f"- 最大复杂度: {m.max_complexity}",
            f"- 代码重复率: {m.duplication_rate:.1%}",
            f"- 问题数量: {len(m.issues)}",
        ]

        # 复杂度分布
        if m.complexity_distribution:
            parts.append(f"\n### 复杂度分布")
            parts.append(f"- 良好 (≤10): {m.complexity_distribution.get('good', 0)}")
            parts.append(f"- 警告 (11-20): {m.complexity_distribution.get('warning', 0)}")
            parts.append(f"- 严重 (>20): {m.complexity_distribution.get('critical', 0)}")

        # 高复杂度函数
        complex_funcs = [f for f in m.function_metrics if f.complexity > 15]
        if complex_funcs:
            parts.append(f"\n### 高复杂度函数 (>{15})")
            for f in sorted(complex_funcs, key=lambda x: -x.complexity)[:10]:
                parts.append(f"- {f.name} (复杂度: {f.complexity}, 文件: {f.file_path}:{f.line})")

        # 严重问题
        critical_issues = [i for i in m.issues if i.severity == Severity.CRITICAL]
        if critical_issues:
            parts.append(f"\n### 严重问题")
            for issue in critical_issues[:10]:
                parts.append(f"- {issue.file_path}:{issue.line} - {issue.message}")

        return "\n".join(parts)

    def _query_knowledge_base(self, blackboard: Blackboard) -> str:
        """查询知识库获取相关知识"""
        if not self.knowledge_service:
            return ""

        m = blackboard.code_metrics
        contexts = []

        # 如果有高复杂度问题
        if m.avg_complexity > 15:
            ctx = self.knowledge_service.query_for_context(
                "code_smell", "高圈复杂度函数重构"
            )
            if ctx:
                contexts.append(ctx)

        # 如果有重复代码
        if m.duplication_rate > 0.1:
            ctx = self.knowledge_service.query_for_context(
                "code_smell", "代码重复消除"
            )
            if ctx:
                contexts.append(ctx)

        return "\n\n".join(contexts)

    def _generate_insights(
        self, task: str, data_context: str, kb_context: str, blackboard: Blackboard
    ) -> List[Insight]:
        """使用 LLM 生成代码洞察"""
        prompt = f"""分析以下代码质量数据，生成有价值的洞察。

任务：{task}

{data_context}

{f'相关知识：{kb_context}' if kb_context else ''}

请生成洞察，每个洞察包含：
1. category: "code"
2. title: 简短标题
3. description: 详细描述（要解释问题的根因和影响，不只是罗列数字）
4. severity: "critical" | "warning" | "info"
5. evidence: 支撑证据列表
6. recommendation: 改进建议

返回 JSON 数组格式，只返回 JSON。"""

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt},
        ]

        response = self.llm.invoke(messages)
        response_text = response.content if hasattr(response, "content") else str(response)

        # 解析结果
        insights = []
        try:
            json_match = self._extract_json(response_text)
            if json_match:
                for item in json_match:
                    insights.append(Insight(
                        category="code",
                        title=item.get("title", ""),
                        description=item.get("description", ""),
                        severity=Severity(item.get("severity", "info")),
                        evidence=item.get("evidence", []),
                        recommendation=item.get("recommendation", ""),
                    ))
        except (json.JSONDecodeError, KeyError, ValueError):
            # 如果解析失败，创建一个默认洞察
            insights.append(Insight(
                category="code",
                title="代码分析结果",
                description=response_text[:500],
                severity=Severity.INFO,
            ))

        return insights

    def _generate_recommendations(self, data_context: str, blackboard: Blackboard) -> List[Recommendation]:
        """使用 LLM 生成改进建议"""
        prompt = f"""基于以下代码质量数据，生成改进建议。

{data_context}

请生成改进建议，每条建议包含：
1. title: 简短标题
2. description: 详细描述
3. priority: "high" | "medium" | "low"
4. category: "code"
5. effort: "small" | "medium" | "large"
6. impact: "high" | "medium" | "low"
7. steps: 具体步骤列表

返回 JSON 数组格式，只返回 JSON。"""

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt},
        ]

        response = self.llm.invoke(messages)
        response_text = response.content if hasattr(response, "content") else str(response)

        recommendations = []
        try:
            json_match = self._extract_json(response_text)
            if json_match:
                for item in json_match:
                    recommendations.append(Recommendation(
                        title=item.get("title", ""),
                        description=item.get("description", ""),
                        priority=item.get("priority", "medium"),
                        category="code",
                        effort=item.get("effort", "medium"),
                        impact=item.get("impact", "medium"),
                        steps=item.get("steps", []),
                    ))
        except (json.JSONDecodeError, KeyError, ValueError):
            pass

        return recommendations

    def _extract_json(self, text: str):
        """从文本中提取 JSON"""
        import re
        # 尝试提取 JSON 数组
        match = re.search(r'\[[\s\S]*\]', text)
        if match:
            return json.loads(match.group())
        # 尝试提取 JSON 对象并包装为数组
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            return [json.loads(match.group())]
        return None
