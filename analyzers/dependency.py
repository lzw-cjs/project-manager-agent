"""依赖关系分析器 - 纯计算，不依赖 LLM"""
import ast
import os
from pathlib import Path
from typing import List, Dict, Set, Tuple, Optional
from collections import defaultdict

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import DependencyGraph, DependencyEdge


class DependencyAnalyzer:
    """依赖关系分析器

    职责：解析 import 关系，构建依赖图，检测循环依赖。
    """

    def __init__(self, ignore_patterns: List[str] = None):
        self.ignore_patterns = ignore_patterns or [
            "__pycache__", ".git", ".venv", "venv",
            "node_modules", ".idea", ".vscode",
            ".next", "dist", "build", "coverage",
        ]

    def analyze_project(self, project_path: Path) -> DependencyGraph:
        """分析项目的依赖关系"""
        # 收集所有模块的 import 信息
        module_imports = {}  # {module_path: [(target_module, imported_names)]}

        for file_path in self._iter_python_files(project_path):
            rel_path = file_path.relative_to(project_path)
            module_name = self._path_to_module(rel_path)
            imports = self._extract_imports(file_path, project_path)
            if imports:
                module_imports[module_name] = imports

        # 构建依赖图
        graph = DependencyGraph()
        graph.nodes = list(module_imports.keys())

        seen_edges = set()
        for source, imports in module_imports.items():
            for target, names in imports:
                edge_key = (source, target)
                if edge_key not in seen_edges:
                    seen_edges.add(edge_key)
                    graph.edges.append(DependencyEdge(
                        source=source,
                        target=target,
                        import_count=1,
                        import_names=names,
                    ))

        # 检测循环依赖
        graph.circular_deps = self._detect_cycles(graph)

        # 检测外部依赖
        graph.external_deps = self._detect_external_deps(module_imports)

        return graph

    def _iter_python_files(self, project_path: Path):
        """迭代所有代码文件"""
        code_extensions = {".py", ".ts", ".tsx", ".js", ".jsx"}
        for root, dirs, files in os.walk(project_path):
            dirs[:] = [d for d in dirs if d not in self.ignore_patterns]
            for file in files:
                if Path(file).suffix in code_extensions:
                    yield Path(root) / file

    def _path_to_module(self, rel_path: Path) -> str:
        """将文件路径转换为模块名"""
        parts = list(rel_path.parts)
        if parts[-1] == "__init__.py":
            parts = parts[:-1]
        else:
            parts[-1] = parts[-1].replace(".py", "")
        return ".".join(parts)

    def _extract_imports(self, file_path: Path, project_path: Path) -> List[Tuple[str, List[str]]]:
        """提取文件中的 import 信息"""
        suffix = file_path.suffix
        if suffix == ".py":
            return self._extract_python_imports(file_path, project_path)
        elif suffix in (".ts", ".tsx", ".js", ".jsx"):
            return self._extract_js_ts_imports(file_path, project_path)
        return []

    def _extract_python_imports(self, file_path: Path, project_path: Path) -> List[Tuple[str, List[str]]]:
        """提取 Python 文件中的 import 信息"""
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(content, filename=str(file_path))
        except (SyntaxError, UnicodeDecodeError):
            return []

        imports = []
        project_name = project_path.name

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith(project_name + ".") or alias.name == project_name:
                        imports.append((alias.name, [alias.name]))

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    if node.level > 0:
                        current_module = self._path_to_module(
                            file_path.relative_to(project_path)
                        )
                        parts = current_module.split(".")
                        base_parts = parts[:-(node.level)] if node.level <= len(parts) else []
                        if node.module:
                            target = ".".join(base_parts + [node.module])
                        else:
                            target = ".".join(base_parts)
                        names = [alias.name for alias in node.names]
                        imports.append((target, names))

                    elif node.module.startswith(project_name + ".") or node.module == project_name:
                        names = [alias.name for alias in node.names]
                        imports.append((node.module, names))

        return imports

    def _extract_js_ts_imports(self, file_path: Path, project_path: Path) -> List[Tuple[str, List[str]]]:
        """提取 JS/TS 文件中的 import 信息"""
        import re

        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        except (UnicodeDecodeError, OSError):
            return []

        imports = []
        project_root_name = project_path.name

        # 匹配 import ... from '...'
        import_pattern = r"""(?:import|require)\s*(?:\{[^}]*\}|\*\s+as\s+\w+|\w+)?\s*(?:from\s+)?['"]([^'"]+)['"]"""

        for match in re.finditer(import_pattern, content):
            module_path = match.group(1)

            # 只处理相对导入（项目内部）
            if module_path.startswith('./') or module_path.startswith('../'):
                # 转换为模块名
                current_dir = file_path.parent
                resolved = (current_dir / module_path).resolve()
                try:
                    rel_path = resolved.relative_to(project_path)
                    module_name = str(rel_path).replace('\\', '/').replace('/', '.')
                    # 移除文件扩展名
                    for ext in ['.ts', '.tsx', '.js', '.jsx']:
                        module_name = module_name.replace(ext, '')
                    # 移除 /index
                    module_name = module_name.replace('.index', '')
                    imports.append((module_name, [module_name]))
                except ValueError:
                    pass

        return imports

    def _detect_cycles(self, graph: DependencyGraph) -> List[List[str]]:
        """检测循环依赖（使用 DFS）"""
        # 构建邻接表
        adj = defaultdict(list)
        for edge in graph.edges:
            adj[edge.source].append(edge.target)

        cycles = []
        visited = set()
        rec_stack = set()
        path = []

        def dfs(node):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in adj[node]:
                if neighbor not in visited:
                    dfs(neighbor)
                elif neighbor in rec_stack:
                    # 找到循环
                    cycle_start = path.index(neighbor)
                    cycle = path[cycle_start:] + [neighbor]
                    cycles.append(cycle)

            path.pop()
            rec_stack.discard(node)

        for node in graph.nodes:
            if node not in visited:
                dfs(node)

        return cycles

    def _detect_external_deps(self, module_imports: Dict[str, List[Tuple[str, List[str]]]]) -> List[str]:
        """检测外部依赖"""
        internal_modules = set(module_imports.keys())
        external = set()

        for source, imports in module_imports.items():
            for target, _ in imports:
                # 如果目标模块不在内部模块中，且不是内部模块的子模块
                is_internal = False
                for internal in internal_modules:
                    if target == internal or target.startswith(internal + "."):
                        is_internal = True
                        break
                if not is_internal:
                    # 取顶层包名
                    top_package = target.split(".")[0]
                    external.add(top_package)

        return sorted(list(external))

    def get_module_deps(self, graph: DependencyGraph, module: str) -> Dict[str, List[str]]:
        """获取指定模块的依赖信息"""
        depends_on = []  # 该模块依赖的模块
        depended_by = []  # 依赖该模块的模块

        for edge in graph.edges:
            if edge.source == module:
                depends_on.append(edge.target)
            if edge.target == module:
                depended_by.append(edge.source)

        return {
            "depends_on": depends_on,
            "depended_by": depended_by,
        }

    def calculate_impact(self, graph: DependencyGraph, module: str) -> List[Tuple[str, int]]:
        """计算模块变更的影响范围（BFS 传播）"""
        # 构建反向邻接表
        reverse_adj = defaultdict(list)
        for edge in graph.edges:
            reverse_adj[edge.target].append(edge.source)

        # BFS 传播影响
        impact = []
        visited = set()
        queue = [(module, 0)]

        while queue:
            current, depth = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            if depth > 0:
                impact.append((current, depth))

            for dependent in reverse_adj[current]:
                if dependent not in visited:
                    queue.append((dependent, depth + 1))

        return impact
