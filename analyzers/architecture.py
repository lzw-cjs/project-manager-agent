"""架构分析器 - 纯计算，不依赖 LLM"""
from pathlib import Path
from typing import List, Dict, Set, Tuple
from collections import defaultdict
from dataclasses import dataclass

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import DependencyGraph, ArchAssessment
from models.analysis_result import LayerViolation


@dataclass
class LayerDefinition:
    """分层定义"""
    name: str
    modules: List[str]
    allowed_dependencies: List[str]  # 允许依赖的层


class ArchitectureAnalyzer:
    """架构分析器

    职责：计算耦合度、内聚度、分层违规等架构指标。
    """

    # 默认分层定义（从上到下）
    DEFAULT_LAYERS = [
        LayerDefinition(
            name="presentation",
            modules=["ui", "view", "frontend", "web", "api", "handler", "controller"],
            allowed_dependencies=["business", "domain", "service"],
        ),
        LayerDefinition(
            name="business",
            modules=["service", "business", "domain", "use_case", "interactor"],
            allowed_dependencies=["data", "repository", "infrastructure"],
        ),
        LayerDefinition(
            name="data",
            modules=["repository", "dao", "data", "model", "entity"],
            allowed_dependencies=["infrastructure"],
        ),
        LayerDefinition(
            name="infrastructure",
            modules=["infrastructure", "util", "common", "config", "db", "cache"],
            allowed_dependencies=[],
        ),
    ]

    def __init__(self, layers: List[LayerDefinition] = None):
        self.layers = layers or self.DEFAULT_LAYERS

    def analyze(self, graph: DependencyGraph) -> ArchAssessment:
        """分析架构健康度"""
        assessment = ArchAssessment()

        # 计算耦合度
        assessment.coupling_score = self._calculate_coupling(graph)

        # 计算内聚度
        assessment.cohesion_score = self._calculate_cohesion(graph)

        # 检测分层违规
        assessment.layer_violations = self._detect_layer_violations(graph)

        # 检测反模式
        assessment.anti_patterns = self._detect_anti_patterns(graph)

        # 计算架构债务指数
        assessment.arch_debt_index = self._calculate_debt_index(assessment)

        # 计算各模块得分
        assessment.module_scores = self._calculate_module_scores(graph)

        return assessment

    def _calculate_coupling(self, graph: DependencyGraph) -> float:
        """计算耦合度 (0-100, 越低越好)

        耦合度 = 实际依赖数 / 最大可能依赖数
        """
        n = len(graph.nodes)
        if n <= 1:
            return 0.0

        max_edges = n * (n - 1)  # 有向图最大边数
        actual_edges = len(graph.edges)

        # 归一化到 0-100
        coupling = (actual_edges / max_edges) * 100 if max_edges > 0 else 0.0
        return min(coupling, 100.0)

    def _calculate_cohesion(self, graph: DependencyGraph) -> float:
        """计算内聚度 (0-100, 越高越好)

        内聚度 = 模块内部依赖 / (模块内部依赖 + 模块外部依赖)
        这里简化为：同一包内的依赖占总依赖的比例
        """
        if not graph.edges:
            return 100.0  # 没有依赖时，内聚度为 100

        internal_deps = 0
        for edge in graph.edges:
            # 检查是否是同一包内的依赖
            source_parts = edge.source.split(".")
            target_parts = edge.target.split(".")
            if len(source_parts) > 1 and len(target_parts) > 1:
                if source_parts[0] == target_parts[0]:
                    internal_deps += 1

        cohesion = (internal_deps / len(graph.edges)) * 100
        return cohesion

    def _detect_layer_violations(self, graph: DependencyGraph) -> List[LayerViolation]:
        """检测分层违规"""
        violations = []

        # 构建模块到层的映射
        module_to_layer = {}
        for layer in self.layers:
            for module in graph.nodes:
                module_lower = module.lower()
                for pattern in layer.modules:
                    if pattern in module_lower:
                        module_to_layer[module] = layer.name
                        break

        # 检查每条依赖是否违反分层规则
        for edge in graph.edges:
            source_layer = module_to_layer.get(edge.source)
            target_layer = module_to_layer.get(edge.target)

            if source_layer and target_layer:
                # 查找源层的定义
                source_layer_def = next(
                    (l for l in self.layers if l.name == source_layer), None
                )
                if source_layer_def:
                    # 检查目标层是否在允许的依赖列表中
                    if target_layer not in source_layer_def.allowed_dependencies and target_layer != source_layer:
                        violations.append(LayerViolation(
                            source_layer=source_layer,
                            target_layer=target_layer,
                            source_module=edge.source,
                            target_module=edge.target,
                            violation_type="layer_violation",
                        ))

        return violations

    def _detect_anti_patterns(self, graph: DependencyGraph) -> List[str]:
        """检测架构反模式"""
        patterns = []

        # 构建邻接表
        in_degree = defaultdict(int)
        out_degree = defaultdict(int)
        for edge in graph.edges:
            out_degree[edge.source] += 1
            in_degree[edge.target] += 1

        # 检测上帝模块（被太多模块依赖）
        avg_in = sum(in_degree.values()) / len(graph.nodes) if graph.nodes else 0
        for node, degree in in_degree.items():
            if degree > avg_in * 3 and degree > 5:
                patterns.append(f"上帝模块: {node} (被 {degree} 个模块依赖)")

        # 检测高扇出模块（依赖太多模块）
        avg_out = sum(out_degree.values()) / len(graph.nodes) if graph.nodes else 0
        for node, degree in out_degree.items():
            if degree > avg_out * 3 and degree > 5:
                patterns.append(f"高扇出模块: {node} (依赖 {degree} 个模块)")

        # 检测循环依赖
        if graph.circular_deps:
            for cycle in graph.circular_deps:
                patterns.append(f"循环依赖: {' -> '.join(cycle)}")

        # 检测孤立模块
        connected = set()
        for edge in graph.edges:
            connected.add(edge.source)
            connected.add(edge.target)
        isolated = set(graph.nodes) - connected
        if isolated and len(graph.nodes) > 3:
            patterns.append(f"孤立模块: {', '.join(list(isolated)[:5])}")

        return patterns

    def _calculate_debt_index(self, assessment: ArchAssessment) -> float:
        """计算架构债务指数 (0-100, 越低越好)"""
        score = 0.0

        # 耦合度贡献
        score += assessment.coupling_score * 0.3

        # 内聚度贡献（反转）
        score += (100 - assessment.cohesion_score) * 0.3

        # 分层违规贡献
        violation_score = min(len(assessment.layer_violations) * 10, 100)
        score += violation_score * 0.2

        # 反模式贡献
        pattern_score = min(len(assessment.anti_patterns) * 15, 100)
        score += pattern_score * 0.2

        return min(score, 100.0)

    def _calculate_module_scores(self, graph: DependencyGraph) -> Dict[str, float]:
        """计算各模块的健康度得分 (0-100, 越高越好)"""
        scores = {}

        in_degree = defaultdict(int)
        out_degree = defaultdict(int)
        for edge in graph.edges:
            out_degree[edge.source] += 1
            in_degree[edge.target] += 1

        for node in graph.nodes:
            score = 100.0

            # 高入度扣分
            in_d = in_degree.get(node, 0)
            if in_d > 10:
                score -= min((in_d - 10) * 5, 30)

            # 高出度扣分
            out_d = out_degree.get(node, 0)
            if out_d > 5:
                score -= min((out_d - 5) * 5, 30)

            # 循环依赖扣分
            for cycle in graph.circular_deps:
                if node in cycle:
                    score -= 20
                    break

            scores[node] = max(score, 0.0)

        return scores
