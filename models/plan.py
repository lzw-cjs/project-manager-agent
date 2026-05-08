"""执行计划数据模型"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class PlanStep:
    """计划步骤"""
    step_id: int
    agent: str                    # 要调用的 Agent 名称
    task: str                     # 具体任务描述
    depends_on: List[int] = field(default_factory=list)  # 依赖的步骤 ID
    parallel: bool = False        # 是否可以并行执行


@dataclass
class ExecutionPlan:
    """执行计划"""
    goal: str                                  # 用户目标
    steps: List[PlanStep] = field(default_factory=list)
    estimated_time: str = ""
    notes: str = ""
