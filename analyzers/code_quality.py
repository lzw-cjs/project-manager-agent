"""代码质量分析器 - 纯计算，不依赖 LLM"""
import ast
import os
import hashlib
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from collections import defaultdict
from dataclasses import dataclass

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import CodeMetrics, CodeIssue, FunctionMetrics
from models.analysis_result import Severity


class CodeQualityAnalyzer:
    """代码质量分析器

    职责：通过 AST 解析计算代码指标，识别代码问题。
    不做解读，只做计算。
    """

    def __init__(self, ignore_patterns: List[str] = None):
        self.ignore_patterns = ignore_patterns or [
            "__pycache__", ".git", ".venv", "venv",
            "node_modules", ".idea", ".vscode",
        ]

    def analyze_project(self, project_path: Path) -> CodeMetrics:
        """分析整个项目的代码质量"""
        metrics = CodeMetrics()
        all_hashes = []  # 用于重复检测

        for file_path in self._iter_code_files(project_path):
            file_metrics = self._analyze_file(file_path)
            if file_metrics:
                metrics.total_files += 1
                metrics.total_lines += file_metrics["lines"]
                metrics.total_functions += file_metrics["functions"]
                metrics.total_classes += file_metrics["classes"]
                metrics.function_metrics.extend(file_metrics["function_details"])
                metrics.issues.extend(file_metrics["issues"])
                all_hashes.extend(file_metrics["line_hashes"])

        # 计算平均复杂度
        if metrics.function_metrics:
            complexities = [f.complexity for f in metrics.function_metrics]
            metrics.avg_complexity = sum(complexities) / len(complexities)
            metrics.max_complexity = max(complexities)
            metrics.complexity_distribution = self._complexity_distribution(complexities)

        # 计算重复率
        metrics.duplication_rate = self._calculate_duplication(all_hashes)

        return metrics

    def _iter_code_files(self, project_path: Path):
        """迭代所有代码文件"""
        for root, dirs, files in os.walk(project_path):
            # 过滤忽略的目录
            dirs[:] = [d for d in dirs if d not in self.ignore_patterns]
            for file in files:
                if file.endswith(".py"):
                    yield Path(root) / file

    def _analyze_file(self, file_path: Path) -> Optional[Dict]:
        """分析单个文件"""
        try:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(content, filename=str(file_path))
        except (SyntaxError, UnicodeDecodeError):
            return None

        lines = content.count("\n") + 1
        line_hashes = self._hash_lines(content)

        # 统计函数和类
        functions = []
        classes = []
        issues = []

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.append(node)
                # 计算圈复杂度
                complexity = self._calculate_complexity(node)
                func_metrics = FunctionMetrics(
                    name=node.name,
                    file_path=str(file_path),
                    line=node.lineno,
                    complexity=complexity,
                    lines=self._node_lines(node),
                    parameters=len(node.args.args),
                )
                functions[-1] = func_metrics

                # 检查复杂度问题
                if complexity > 20:
                    issues.append(CodeIssue(
                        file_path=str(file_path),
                        line=node.lineno,
                        issue_type="high_complexity",
                        message=f"函数 {node.name} 的圈复杂度为 {complexity}，过高",
                        severity=Severity.CRITICAL if complexity > 30 else Severity.WARNING,
                        suggestion="建议拆分为更小的函数",
                    ))

                # 检查参数过多
                if len(node.args.args) > 5:
                    issues.append(CodeIssue(
                        file_path=str(file_path),
                        line=node.lineno,
                        issue_type="too_many_params",
                        message=f"函数 {node.name} 有 {len(node.args.args)} 个参数",
                        severity=Severity.WARNING,
                        suggestion="考虑使用数据类或字典封装参数",
                    ))

            elif isinstance(node, ast.ClassDef):
                classes.append(node)
                # 检查上帝类
                methods = [n for n in ast.iter_child_nodes(node)
                          if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                if len(methods) > 20:
                    issues.append(CodeIssue(
                        file_path=str(file_path),
                        line=node.lineno,
                        issue_type="god_class",
                        message=f"类 {node.name} 有 {len(methods)} 个方法，可能是上帝类",
                        severity=Severity.WARNING,
                        suggestion="考虑拆分为更小的类",
                    ))

        return {
            "lines": lines,
            "functions": len(functions),
            "classes": len(classes),
            "function_details": functions,
            "issues": issues,
            "line_hashes": line_hashes,
        }

    def _calculate_complexity(self, node: ast.AST) -> int:
        """计算函数的圈复杂度

        圈复杂度 = 1 + 分支节点数
        """
        complexity = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(child, ast.ExceptHandler):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                # and/or 每个操作符 +1
                complexity += len(child.values) - 1
            elif isinstance(child, ast.Assert):
                complexity += 1
            elif isinstance(child, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                complexity += 1
        return complexity

    def _node_lines(self, node: ast.AST) -> int:
        """计算 AST 节点占用的行数"""
        if hasattr(node, "end_lineno") and node.end_lineno:
            return node.end_lineno - node.lineno + 1
        return 1

    def _hash_lines(self, content: str) -> List[str]:
        """对每行内容生成哈希（用于重复检测）"""
        hashes = []
        for line in content.split("\n"):
            stripped = line.strip()
            # 跳过空行、注释、import
            if stripped and not stripped.startswith("#") and not stripped.startswith("import") and not stripped.startswith("from"):
                hashes.append(hashlib.md5(stripped.encode()).hexdigest())
        return hashes

    def _calculate_duplication(self, line_hashes: List[str]) -> float:
        """计算代码重复率"""
        if not line_hashes:
            return 0.0
        from collections import Counter
        counts = Counter(line_hashes)
        duplicated = sum(count for count in counts.values() if count > 1)
        return duplicated / len(line_hashes) if line_hashes else 0.0

    def _complexity_distribution(self, complexities: List[int]) -> Dict[str, int]:
        """复杂度分布统计"""
        distribution = {"good": 0, "warning": 0, "critical": 0}
        for c in complexities:
            if c <= 10:
                distribution["good"] += 1
            elif c <= 20:
                distribution["warning"] += 1
            else:
                distribution["critical"] += 1
        return distribution
