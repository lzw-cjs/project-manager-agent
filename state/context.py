"""分析上下文 - 管理分析过程的状态"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from .blackboard import Blackboard


@dataclass
class AnalysisContext:
    """分析上下文

    管理一次完整的分析会话，包括黑板、历史记录和配置。
    """
    blackboard: Blackboard = field(default_factory=Blackboard)
    session_id: str = ""
    user_requests: List[str] = field(default_factory=list)
    agent_outputs: Dict[str, List[str]] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def record_request(self, request: str):
        """记录用户请求"""
        self.user_requests.append(request)

    def record_agent_output(self, agent_name: str, output: str):
        """记录 Agent 输出"""
        if agent_name not in self.agent_outputs:
            self.agent_outputs[agent_name] = []
        self.agent_outputs[agent_name].append(output)

    def get_agent_history(self, agent_name: str) -> List[str]:
        """获取指定 Agent 的历史输出"""
        return self.agent_outputs.get(agent_name, [])

    def get_full_history(self) -> str:
        """获取完整历史记录"""
        parts = []
        for i, request in enumerate(self.user_requests):
            parts.append(f"用户请求 {i+1}: {request}")
        for agent, outputs in self.agent_outputs.items():
            for j, output in enumerate(outputs):
                parts.append(f"[{agent}] 输出 {j+1}: {output[:200]}...")
        return "\n".join(parts)
