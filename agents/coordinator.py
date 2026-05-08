"""总协调 Agent - Plan-Execute 编排模式"""
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Any

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from hello_agents import HelloAgentsLLM
from state import Blackboard, AnalysisContext
from models import ExecutionPlan, PlanStep
from config import AGENT_PROMPTS


class CoordinatorAgent:
    """总协调 Agent

    职责：
    1. 理解用户意图
    2. 制定执行计划（Plan）
    3. 调度专业 Agent 执行（Execute）
    4. 汇总结果生成报告
    """

    def __init__(self, llm: HelloAgentsLLM):
        self.llm = llm
        self.system_prompt = AGENT_PROMPTS["coordinator"]
        self.agents = {}  # 注册的专业 Agent

    def register_agent(self, name: str, agent):
        """注册专业 Agent"""
        self.agents[name] = agent

    def run(self, user_request: str, blackboard: Blackboard) -> str:
        """处理用户请求

        完整流程：理解意图 → 制定计划 → 执行 → 汇总
        """
        # 1. 制定执行计划
        plan = self._create_plan(user_request, blackboard)

        # 2. 执行计划
        self._execute_plan(plan, blackboard)

        # 3. 汇总结果
        summary = self._summarize(user_request, blackboard)

        return summary

    def _create_plan(self, user_request: str, blackboard: Blackboard) -> ExecutionPlan:
        """使用 LLM 制定执行计划"""
        context = blackboard.to_context_string()

        prompt = f"""你是一个项目管理助手的协调者。根据用户请求和当前状态，制定执行计划。

当前状态：
{context}

用户请求：{user_request}

可用的 Agent：
- code_analyzer: 代码质量分析（解读代码指标、识别问题、生成建议）
- arch_analyzer: 架构分析（评估架构健康度、识别反模式、制定改进方案）
- stability_assessor: 稳定性评估（综合评分、风险矩阵、改进建议）
- change_manager: 变更管理（影响评估、实施方案、回滚策略）

请生成执行计划，返回 JSON 格式：
{{
    "goal": "目标描述",
    "steps": [
        {{"step_id": 1, "agent": "agent_name", "task": "具体任务描述", "depends_on": []}}
    ],
    "notes": "备注"
}}

注意：
1. 如果用户没有指定项目路径，第一步应该是询问或提示用户提供
2. 如果黑板已有数据，可以直接进入分析阶段
3. 步骤之间可以有依赖关系
4. 只返回 JSON，不要其他文字"""

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": prompt},
        ]

        response = self.llm.invoke(messages)
        response_text = response.content if hasattr(response, "content") else str(response)

        # 解析 JSON
        try:
            # 提取 JSON
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                plan_data = json.loads(json_match.group())
                return ExecutionPlan(
                    goal=plan_data.get("goal", ""),
                    steps=[
                        PlanStep(
                            step_id=s.get("step_id", i),
                            agent=s.get("agent", ""),
                            task=s.get("task", ""),
                            depends_on=s.get("depends_on", []),
                        )
                        for i, s in enumerate(plan_data.get("steps", []))
                    ],
                    notes=plan_data.get("notes", ""),
                )
        except (json.JSONDecodeError, KeyError):
            pass

        # 默认计划：全量分析
        return ExecutionPlan(
            goal="全面分析项目",
            steps=[
                PlanStep(step_id=1, agent="code_analyzer", task="分析代码质量"),
                PlanStep(step_id=2, agent="arch_analyzer", task="评估架构健康度", depends_on=[1]),
                PlanStep(step_id=3, agent="stability_assessor", task="计算稳定性评分", depends_on=[1, 2]),
            ],
        )

    def _execute_plan(self, plan: ExecutionPlan, blackboard: Blackboard):
        """执行计划"""
        executed = set()

        for step in plan.steps:
            # 检查依赖
            if all(dep in executed for dep in step.depends_on):
                agent = self.agents.get(step.agent)
                if agent:
                    try:
                        agent.run(step.task, blackboard)
                    except Exception as e:
                        print(f"[Coordinator] Agent {step.agent} 执行失败: {e}")
                executed.add(step.step_id)

    def _summarize(self, user_request: str, blackboard: Blackboard) -> str:
        """使用 LLM 汇总结果"""
        context = blackboard.to_context_string()

        # 收集各 Agent 的洞察和建议
        insights_text = ""
        for insight in blackboard.insights:
            insights_text += f"- [{insight.category}] {insight.title}: {insight.description}\n"

        recommendations_text = ""
        for rec in blackboard.recommendations:
            recommendations_text += f"- [{rec.priority}] {rec.title}: {rec.description}\n"

        prompt = f"""用户请求：{user_request}

分析结果：
{context}

发现的洞察：
{insights_text if insights_text else "暂无"}

生成的建议：
{recommendations_text if recommendations_text else "暂无"}

请用自然语言总结分析结果，给出有价值的结论和行动建议。
要求：
1. 简洁明了，重点突出
2. 按重要性排序
3. 给出具体可操作的建议
4. 使用中文回答"""

        messages = [
            {"role": "system", "content": "你是一个专业的项目管理助手，请用专业但易懂的语言总结分析结果。"},
            {"role": "user", "content": prompt},
        ]

        response = self.llm.invoke(messages)
        return response.content if hasattr(response, "content") else str(response)
