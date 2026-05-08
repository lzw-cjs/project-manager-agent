"""变更请求数据模型"""
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class ChangeType(Enum):
    """变更类型"""
    ADD_API = "add_api"              # 新增 API 接口
    MODIFY_MODEL = "modify_model"    # 修改核心模型
    DELETE_MODULE = "delete_module"  # 删除废弃模块
    REFACTOR = "refactor"            # 重构
    BUGFIX = "bugfix"                # 修复 Bug
    FEATURE = "feature"              # 新功能


class RiskLevel(Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ChangeRequest:
    """变更请求"""
    description: str                          # 变更描述
    change_type: ChangeType = ChangeType.FEATURE
    target_modules: List[str] = field(default_factory=list)  # 目标模块
    constraints: List[str] = field(default_factory=list)      # 约束条件
    context: str = ""                         # 额外上下文
