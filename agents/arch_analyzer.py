"""架构分析 Agent - LLM 驱动的架构评估"""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from hello_agents import HelloAgentsLLM
from state import Blackboard
from models import Insight, Recommendation
from models.analysis_result import Severity
from config import AGENT_PROMPTS


class ArchAnalyzerAgent:
    """架构分析 Agent

    职责：
    1. 评估系统架构的健康度
    2. 识别架构反模式
    3. 分析架构问题的根因和影响
    4. 制定架构改进路线图
    """

    def __init__(self, llm: HelloAgentsLLM, knowledge_service=None):
        self.llm = llm
        self.system_prompt = AGENT_PROMPTS["arch_analyzer"]
        self.knowledge_service = knowledge_service

    def run(self, task: str, blackboard: Blackboard) -> str:
        """执行架构分析"""
        if not blackboard.dependency_graph or not blackboard.arch_assessment:
            return "架构数据不存在，请先扫描项目"

        # 1. 准备数据上下文
        data_context = self._prepare_data_context(blackboard)

        # 2. 查询知识库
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

        return f"架构分析完成：{len(insights)} 个洞察，{len(recommendations)} 条建议"

    def _prepare_data_context(self, blackboard: Blackboard) -> str:
        """准备数据上下文"""
        a = blackboard.arch_assessment
        d = blackboard.dependency_graph

        parts = [
            "## 架构分析数据",
            "",
            f"### 基本指标",
            f"- 模块数量: {len(d.nodes)}",
            f"- 依赖关系数: {len(d.edges)}",
            f"- 耦合度: {a.coupling_score:.1f} (0-100, 越低越好)",
            f"- 内聚度: {a.cohesion_score:.1f} (0-100, 越高越好)",
            f"- 架构债务指数: {a.arch_debt_index:.1f}",
        ]

        # 循环依赖
        if d.circular_deps:
            parts.append(f"\n### 循环依赖 ({len(d.circular_deps)} 个)")
            for cycle in d.circular_deps[:5]:
                parts.append(f"- {' → '.join(cycle)}")

        # 分层违规
        if a.layer_violations:
            parts.append(f"\n### 分层违规 ({len(a.layer_violations)} 个)")
            for v in a.layer_violations[:5]:
                parts.append(f"- {v.source_module} ({v.source_layer}) → {v.target_module} ({v.target_layer})")

        # 反模式
        if a.anti_patterns:
            parts.append(f"\n### 反模式")
            for pattern in a.anti_patterns:
                parts.append(f"- {pattern}")

        # 模块得分（取最低的几个）
        if a.module_scores:
            sorted_scores = sorted(a.module_scores.items(), key=lambda x: x[1])
            parts.append(f"\n### 模块健康度（最低的模块）")
            for module, score in sorted_scores[:5]:
                parts.append(f"- {module}: {score:.1f}")

        return "\n".join(parts)

    def _query_knowledge_base(self, blackboard: Blackboard) -> str:
        """查询知识库"""
        if not self.knowledge_service:
            return ""

        contexts = []

        # 如果有循环依赖
        if blackboard.dependency_graph and blackboard.dependency_graph.circular_deps:
            ctx = self.knowledge_service.query_for_context(
                "arch_pattern", "循环依赖解耦"
            )
            if ctx:
                contexts.append(ctx)

        # 如果耦合度高
        if blackboard.arch_assessment and blackboard.arch_assessment.coupling_score > 50:
            ctx = self.knowledge_service.query_for_context(
                "arch_pattern", "降低模块耦合度"
            )
            if ctx:
                contexts.append(ctx)

        return "\n\n".join(contexts)

    def _generate_insights(
        self, task: str, data_context: str, kb_context: str, blackboard: Blackboard
    ) -> List[Insight]:
        """使用 LLM 生成架构洞察"""
        prompt = f"""分析以下架构数据，生成有价值的洞察。

任务：{task}

{data_context}

{f'相关知识：{kb_context}' if kb_context else ''}

请生成洞察，每个洞察包含：
1. category: "arch"
2. title: 简短标题
3. description: 详细描述（要解释架构问题的根因、影响和演化趋势）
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
                        category="arch",
                        title=item.get("title", ""),
                        description=item.get("description", ""),
                        severity=Severity(item.get("severity", "info")),
                        evidence=item.get("evidence", []),
                        recommendation=item.get("recommendation", ""),
                    ))
        except (json.JSONDecodeError, KeyError, ValueError):
            insights.append(Insight(
                category="arch",
                title="架构分析结果",
                description=response_text[:500],
                severity=Severity.INFO,
            ))

        return insights

    def _generate_recommendations(self, data_context: str, blackboard: Blackboard) -> List[Recommendation]:
        """使用 LLM 生成架构改进建议"""
        prompt = f"""基于以下架构数据，生成架构改进建议。

{data_context}

请生成改进建议，每条建议包含：
1. title: 简短标题
2. description: 详细描述
3. priority: "high" | "medium" | "low"
4. category: "arch"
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
                        category="arch",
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
