"""变更管理 Agent - LLM 驱动的变更影响分析"""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from hello_agents import HelloAgentsLLM
from state import Blackboard
from models import Insight, Recommendation, ChangeRequest
from models.analysis_result import Severity
from config import AGENT_PROMPTS


class ChangeManagerAgent:
    """变更管理 Agent

    职责：
    1. 评估变更对系统的影响范围
    2. 分析变更的风险等级
    3. 制定变更实施方案
    4. 评估变更后的稳定性影响
    """

    def __init__(self, llm: HelloAgentsLLM, knowledge_service=None, analysis_service=None):
        self.llm = llm
        self.system_prompt = AGENT_PROMPTS["change_manager"]
        self.knowledge_service = knowledge_service
        self.analysis_service = analysis_service

    def run(self, task: str, blackboard: Blackboard, change_request: ChangeRequest = None) -> str:
        """执行变更分析"""
        # 1. 解析变更请求
        if not change_request:
            change_request = self._parse_change_request(task)

        # 2. 获取影响分析
        impact_data = self._analyze_impact(change_request, blackboard)

        # 3. 准备数据上下文
        data_context = self._prepare_data_context(change_request, impact_data, blackboard)

        # 4. 查询知识库
        kb_context = self._query_knowledge_base(change_request)

        # 5. 使用 LLM 生成变更方案
        insights = self._generate_insights(task, data_context, kb_context, blackboard)

        # 6. 生成实施建议
        recommendations = self._generate_recommendations(change_request, data_context, blackboard)

        # 7. 写入黑板
        for insight in insights:
            blackboard.add_insight(insight)
        for rec in recommendations:
            blackboard.add_recommendation(rec)

        return f"变更分析完成：{len(insights)} 个洞察，{len(recommendations)} 条建议"

    def _parse_change_request(self, task: str) -> ChangeRequest:
        """从任务描述中解析变更请求"""
        prompt = f"""从以下描述中解析变更请求：

{task}

返回 JSON 格式：
{{
    "description": "变更描述",
    "change_type": "add_api|modify_model|delete_module|refactor|bugfix|feature",
    "target_modules": ["模块名列表"],
    "constraints": ["约束条件列表"]
}}

只返回 JSON。"""

        messages = [
            {"role": "system", "content": "你是变更请求解析器"},
            {"role": "user", "content": prompt},
        ]

        response = self.llm.invoke(messages)
        response_text = response.content if hasattr(response, "content") else str(response)

        try:
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                data = json.loads(json_match.group())
                from models.change_request import ChangeType
                return ChangeRequest(
                    description=data.get("description", task),
                    change_type=ChangeType(data.get("change_type", "feature")),
                    target_modules=data.get("target_modules", []),
                    constraints=data.get("constraints", []),
                )
        except (json.JSONDecodeError, KeyError, ValueError):
            pass

        return ChangeRequest(description=task)

    def _analyze_impact(self, change_request: ChangeRequest, blackboard: Blackboard) -> Dict:
        """分析变更影响"""
        if not self.analysis_service or not blackboard.dependency_graph:
            return {"error": "缺少依赖数据"}

        impacts = {}
        for module in change_request.target_modules:
            impact = self.analysis_service.get_impact_analysis(module, blackboard)
            impacts[module] = impact

        return impacts

    def _prepare_data_context(
        self, change_request: ChangeRequest, impact_data: Dict, blackboard: Blackboard
    ) -> str:
        """准备数据上下文"""
        parts = [
            "## 变更分析数据",
            "",
            f"### 变更请求",
            f"- 描述: {change_request.description}",
            f"- 类型: {change_request.change_type.value}",
            f"- 目标模块: {', '.join(change_request.target_modules) if change_request.target_modules else '未指定'}",
            f"- 约束条件: {', '.join(change_request.constraints) if change_request.constraints else '无'}",
        ]

        # 影响分析
        if impact_data and "error" not in impact_data:
            parts.append(f"\n### 影响分析")
            for module, impact in impact_data.items():
                parts.append(f"\n**{module}**:")
                parts.append(f"- 直接影响: {', '.join(impact.get('direct_impact', []))}")
                parts.append(f"- 间接影响: {', '.join(impact.get('indirect_impact', []))}")
                parts.append(f"- 总影响范围: {impact.get('total_affected', 0)} 个模块")

        # 当前稳定性
        if blackboard.stability_score:
            s = blackboard.stability_score
            parts.extend([
                f"\n### 当前系统状态",
                f"- 稳定性评分: {s.overall_score:.1f}",
                f"- 风险等级: {s.risk_level}",
            ])

        return "\n".join(parts)

    def _query_knowledge_base(self, change_request: ChangeRequest) -> str:
        """查询知识库"""
        if not self.knowledge_service:
            return ""

        return self.knowledge_service.query_for_context(
            "change_strategy", change_request.description
        )

    def _generate_insights(
        self, task: str, data_context: str, kb_context: str, blackboard: Blackboard
    ) -> List[Insight]:
        """使用 LLM 生成变更洞察"""
        prompt = f"""分析以下变更请求，生成风险评估洞察。

任务：{task}

{data_context}

{f'相关知识：{kb_context}' if kb_context else ''}

请生成洞察，每个洞察包含：
1. category: "change"
2. title: 简短标题
3. description: 详细描述（评估变更的风险、影响和注意事项）
4. severity: "critical" | "warning" | "info"
5. evidence: 支撑证据列表
6. recommendation: 建议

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
                        category="change",
                        title=item.get("title", ""),
                        description=item.get("description", ""),
                        severity=Severity(item.get("severity", "info")),
                        evidence=item.get("evidence", []),
                        recommendation=item.get("recommendation", ""),
                    ))
        except (json.JSONDecodeError, KeyError, ValueError):
            insights.append(Insight(
                category="change",
                title="变更分析结果",
                description=response_text[:500],
                severity=Severity.INFO,
            ))

        return insights

    def _generate_recommendations(
        self, change_request: ChangeRequest, data_context: str, blackboard: Blackboard
    ) -> List[Recommendation]:
        """使用 LLM 生成变更实施建议"""
        prompt = f"""基于以下变更分析数据，生成实施方案建议。

{data_context}

请生成实施建议，每条建议包含：
1. title: 简短标题
2. description: 详细描述
3. priority: "high" | "medium" | "low"
4. category: "change"
5. effort: "small" | "medium" | "large"
6. impact: "high" | "medium" | "low"
7. steps: 具体实施步骤列表（要包含回滚策略）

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
                        category="change",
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
