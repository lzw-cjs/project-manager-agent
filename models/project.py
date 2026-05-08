"""项目数据模型"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class FileInfo:
    """文件信息"""
    path: Path
    name: str
    extension: str
    size_kb: float
    lines: int = 0
    functions: int = 0
    classes: int = 0


@dataclass
class ModuleInfo:
    """模块信息"""
    name: str
    path: Path
    files: List[FileInfo] = field(default_factory=list)
    sub_modules: List["ModuleInfo"] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    exported_names: List[str] = field(default_factory=list)


@dataclass
class ProjectInfo:
    """项目信息"""
    name: str
    root_path: Path
    modules: List[ModuleInfo] = field(default_factory=list)
    all_files: List[FileInfo] = field(default_factory=list)
    total_lines: int = 0
    total_files: int = 0
    languages: dict = field(default_factory=dict)  # {".py": 42, ".js": 10}
