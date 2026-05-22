"""量化指标收集器 — 收集分析性能和质量指标"""
import time
from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class AnalysisMetrics:
    """单次分析指标"""
    start_time: float
    end_time: float
    files_analyzed: int
    issues_found: int
    suggestions_given: int

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time

    @property
    def files_per_second(self) -> float:
        return self.files_analyzed / self.duration if self.duration > 0 else 0


class MetricsCollector:
    """指标收集器"""

    def __init__(self):
        self.metrics: List[AnalysisMetrics] = []

    def start(self):
        self._start_time = time.time()

    def stop(self, files_analyzed: int, issues_found: int, suggestions_given: int) -> AnalysisMetrics:
        metric = AnalysisMetrics(
            start_time=self._start_time,
            end_time=time.time(),
            files_analyzed=files_analyzed,
            issues_found=issues_found,
            suggestions_given=suggestions_given,
        )
        self.metrics.append(metric)
        return metric

    def get_summary(self) -> Dict:
        if not self.metrics:
            return {}
        total_duration = sum(m.duration for m in self.metrics)
        total_files = sum(m.files_analyzed for m in self.metrics)
        total_issues = sum(m.issues_found for m in self.metrics)
        return {
            "total_analyses": len(self.metrics),
            "total_duration": round(total_duration, 2),
            "total_files": total_files,
            "total_issues": total_issues,
            "avg_duration": round(total_duration / len(self.metrics), 2),
            "avg_files_per_analysis": round(total_files / len(self.metrics), 1),
            "avg_issues_per_analysis": round(total_issues / len(self.metrics), 1),
        }
