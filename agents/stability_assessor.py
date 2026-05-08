"""稳定性评估 Agent - LLM 驱动的稳定性评估"""
import json
import re
from pathlib import Path
from typing import Dict, List

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from hello_agents import HelloAgentsLLM
from state import Blackboard
from models import Insight, Recommendation
from models.analysis_result import Severity
from config import AGENT_PROMPTS


class StabilityAssessorAgent:
    """稳定性评估 Agent

    职责：
    1. 综合多维度指标评估系统稳定性
    2. 识别关键风险点
    3. 量化风险等级
    4. 提供稳定性改进建议
    """

    def __init__(self, llm: HelloAgentsLLM, knowledge_service=None):
        self.llm = llm
        self.system_prompt = AGENT_PROMPTS["stability_assessor"]
        self.knowledge_service = knowledge_service

    def run(self, task: str, blackboard: Blackboard) -> str:
        """执行稳定性评估"""
        if not blackboard.stability_score:
            return "稳定性数据不存在，请先扫描项目"

        # 1. 准备数据上下文
        data_context = self._prepare_data_context(blackboard)

        # 2. 查询知识库
        kb_context = self._query_knowledge_base(blackboard)

        # 3. 使用 LLM 生成评估洞察
        insights = self._generate_insights(task, data_context, kb_context, blackboard)

        # 4. 生成改进建议
        recommendations = self._generate_recommendations(data_context, blackboard)

        # 5. 写入黑板
        for insight in insights:
            blackboard.add_insight(insight)
        for rec in recommendations:
            blackboard.add_recommendation(rec)

        return f"稳定性评估完成：{len(insights)} 个洞察，{len(recommendations)} 条建议"

    def _prepare_data_context(self, blackboard: Blackboard) -> str:
        """准备数据上下文"""
        s = blackboard.stability_score

        parts = [
            "## 稳定性评估数据",
            "",
            f"### 综合评分",
            f"- 总分: {s.overall_score:.1f}/100",
            f"- 风险等级: {s.risk_level}",
            "",
            f"### 各维度得分",
        ]

        for dim, score in s.dimensions.items():
            parts.append(f"- {dim}: {score:.1f}")

        # 风险因素
        if s.risk_factors:
            parts.append(f"\n### 风险因素")
            for factor in s.risk_factors:
                parts.append(f"- {factor}")

        # 补充代码指标
        if blackboard.code_metrics:
            m = blackboard.code_metrics
            parts.extend([
                f"\n### 代码指标补充",
                f"- 平均复杂度: {m.avg_complexity:.1f}",
                f"- 代码重复率: {m.duplication_rate:.1%}",
                f"- 严重问题数: {sum(1 for i in m.issues if i.severity == Severity.CRITICAL)}",
            ])

        # 补充架构指标
        if blackboard.arch_assessment:
            a = blackboard.arch_assessment
            parts.extend([
                f"\n### 架构指标补充",
                f"- 耦合度: {a.coupling_score:.1f}",
                f"- 内聚度: {a.cohesion_score:.1f}",
                f"- 循环依赖: {len(blackboard.dependency_graph.circular_deps) if blackboard.dependency_graph else 0}",
                f"- 分层违规: {len(a.layer_violations)}",
            ])

        return "\n".join(parts)

    def _query_knowledge_base(self, blackboard: Blackboard) -> str:
        """查询知识库"""
        if not self.knowledge_service:
            return ""

        if blackboard.stability_score and blackboard.stability_score.overall_score < 60:
            return self.knowledge_service.query_for_context(
                "stability", "系统稳定性改进"
            )
        return ""

    def _generate_insights(
        self, task: str, data_context: str, kb_context: str, blackboard: Blackboard
    ) -> List[Insight]:
        """使用 LLM 生成稳定性洞察"""
        prompt = f"""分析以下稳定性评估数据，生成有价值的洞察。

任务：{task}

{data_context}

{f'相关知识：{kb_context}' if kb_context else ''}

请生成洞察，每个洞察包含：
1. category: "stability"
2. title: 简短标题
3. description: 详细描述（要解释稳定性的薄弱环节、风险点和趋势）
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

        insights = []
        try:
            json_match = self._extract_json(response_text)
            if json_match:
                for item in json_match:
                    insights.append(Insight(
                        category="stability",
                        title=item.get("title", ""),
                        description=item.get("description", ""),
                        severity=Severity(item.get("severity", "info")),
                        evidence=item.get("evidence", []),
                        recommendation=item.get("recommendation", ""),
                    ))
        except (json.JSONDecodeError, KeyError, ValueError):
            insights.append(Insight(
                category="stability",
                title="稳定性评估结果",
                description=response_text[:500],
                severity=Severity.INFO,
            ))

        return insights

    def _generate_recommendations(self, data_context: str, blackboard: Blackboard) -> List[Recommendation]:
        """使用 LLM 生成稳定性改进建议"""
        prompt = f"""基于以下稳定性评估数据，生成改进建议。

{data_context}

请生成改进建议，每条建议包含：
1. title: 简短标题
2. description: 详细描述
3. priority: "high" | "medium" | "low"
4. category: "stability"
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
                        category="stability",
                        effort=item.get("effort", "medium"),
                        impact=item.get("impact", "medium"),
                        steps=item.get("steps", []),
                    ))
        except (json.JSONDecodeError, KeyError, ValueError):
            pass

        return recommendations

    def _extract_json(self, text: str):
        """从文本中提取 JSON"""
        match = re.search(r'\[[\s\S]*\]', text)
        if match:
            return json.loads(match.group())
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            return [json.loads(match.group())]
        return None
