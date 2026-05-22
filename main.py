"""项目管理助手 - 主入口"""
import os
import sys
import logging
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
from hello_agents import HelloAgentsLLM

from config import LLM_CONFIG, REPORTS_DIR, KNOWLEDGE_BASE_DIR
from state import Blackboard, AnalysisContext
from tools import ProjectScanner, AnalysisService, KnowledgeService, ReportService
from agents import (
    CoordinatorAgent, CodeAnalyzerAgent, ArchAnalyzerAgent,
    StabilityAssessorAgent, ChangeManagerAgent
)
from utils import save_blackboard, load_blackboard

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")


def create_llm() -> HelloAgentsLLM:
    """创建 LLM 实例"""
    # 确保环境变量已设置
    os.environ["LLM_API_KEY"] = LLM_CONFIG["api_key"]
    os.environ["LLM_MODEL_ID"] = LLM_CONFIG["model"]
    os.environ["LLM_BASE_URL"] = LLM_CONFIG["base_url"]
    os.environ["LLM_TIMEOUT"] = str(LLM_CONFIG["timeout"])

    return HelloAgentsLLM()


def setup_agents(llm: HelloAgentsLLM):
    """初始化所有 Agent 和服务"""
    # 创建服务
    scanner = ProjectScanner()
    analysis_service = AnalysisService()
    knowledge_service = KnowledgeService(str(KNOWLEDGE_BASE_DIR))
    report_service = ReportService(str(REPORTS_DIR))

    # 创建 Agent
    code_analyzer = CodeAnalyzerAgent(llm, knowledge_service)
    arch_analyzer = ArchAnalyzerAgent(llm, knowledge_service)
    stability_assessor = StabilityAssessorAgent(llm, knowledge_service)
    change_manager = ChangeManagerAgent(llm, knowledge_service, analysis_service)

    # 创建协调者并注册 Agent
    coordinator = CoordinatorAgent(llm)
    coordinator.register_agent("code_analyzer", code_analyzer)
    coordinator.register_agent("arch_analyzer", arch_analyzer)
    coordinator.register_agent("stability_assessor", stability_assessor)
    coordinator.register_agent("change_manager", change_manager)

    return {
        "coordinator": coordinator,
        "scanner": scanner,
        "analysis_service": analysis_service,
        "knowledge_service": knowledge_service,
        "report_service": report_service,
        "agents": {
            "code_analyzer": code_analyzer,
            "arch_analyzer": arch_analyzer,
            "stability_assessor": stability_assessor,
            "change_manager": change_manager,
        },
    }


def print_banner():
    """打印欢迎横幅"""
    print("=" * 60)
    print("  项目管理助手 Agent")
    print("  具备深度分析、架构感知和智能决策能力")
    print("=" * 60)
    print()
    print("可用命令：")
    print("  scan <路径>          - 扫描项目")
    print("  analyze              - 全面分析当前项目")
    print("  code                 - 代码质量分析")
    print("  arch                 - 架构健康度评估")
    print("  stability            - 稳定性评估")
    print("  change <描述>        - 变更影响分析")
    print("  module <模块名>      - 模块详情")
    print("  hotspots             - 代码热点")
    print("  report               - 生成报告")
    print("  status               - 查看当前状态")
    print("  help                 - 显示帮助")
    print("  quit/exit            - 退出")
    print()


def main():
    """主函数"""
    # 加载环境变量
    load_dotenv(Path(__file__).parent / ".env")

    print_banner()

    # 初始化
    print("正在初始化...")
    try:
        llm = create_llm()
        components = setup_agents(llm)
    except Exception as e:
        print(f"初始化失败: {e}")
        print("请检查 .env 文件中的 API 配置")
        return

    # 创建共享状态（尝试从缓存恢复）
    blackboard = Blackboard()
    context = AnalysisContext()
    if load_blackboard(blackboard):
        print("已恢复上次的项目数据（需重新扫描获取完整数据）")

    print("初始化完成！")
    print()

    # 主循环
    while True:
        try:
            user_input = input("项目助手> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue

        # 解析命令
        parts = user_input.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        if cmd in ("quit", "exit", "q"):
            print("再见！")
            break

        elif cmd == "help":
            print_banner()

        elif cmd == "scan":
            if not args:
                print("请提供项目路径，例如：scan ./my_project")
                continue
            print(f"正在扫描项目: {args}")
            result = components["scanner"].scan(args, blackboard)
            if "error" in result:
                print(f"错误: {result['error']}")
            else:
                print(f"扫描完成！")
                print(f"  项目: {result['project']}")
                print(f"  文件: {result['files']}")
                print(f"  代码行: {result['lines']}")
                print(f"  模块: {result['modules']}")
                print(f"  依赖: {result['dependencies']}")
                print(f"  循环依赖: {result['circular_deps']}")
                print(f"  稳定性评分: {result['stability_score']:.1f}")
                print(f"  风险等级: {result['risk_level']}")
            context.record_request(f"scan {args}")

        elif cmd == "analyze":
            if not blackboard.project_info:
                print("请先扫描项目：scan <路径>")
                continue
            print("正在进行全面分析...")
            try:
                result = components["coordinator"].run("全面分析项目", blackboard)
                print("\n" + result)
                context.record_agent_output("coordinator", result)
            except Exception as e:
                print(f"分析失败: {e}")
            context.record_request("analyze")

        elif cmd == "code":
            if not blackboard.code_metrics:
                print("请先扫描项目：scan <路径>")
                continue
            print("正在进行代码质量分析...")
            try:
                result = components["agents"]["code_analyzer"].run("分析代码质量", blackboard)
                print(f"\n{result}")
            except Exception as e:
                print(f"分析失败: {e}")
            context.record_request("code")

        elif cmd == "arch":
            if not blackboard.arch_assessment:
                print("请先扫描项目：scan <路径>")
                continue
            print("正在进行架构分析...")
            try:
                result = components["agents"]["arch_analyzer"].run("评估架构健康度", blackboard)
                print(f"\n{result}")
            except Exception as e:
                print(f"分析失败: {e}")
            context.record_request("arch")

        elif cmd == "stability":
            if not blackboard.stability_score:
                print("请先扫描项目：scan <路径>")
                continue
            print("正在进行稳定性评估...")
            try:
                result = components["agents"]["stability_assessor"].run("评估系统稳定性", blackboard)
                print(f"\n{result}")
            except Exception as e:
                print(f"分析失败: {e}")
            context.record_request("stability")

        elif cmd == "change":
            if not args:
                print("请描述变更内容，例如：change 修改用户认证模块的数据库连接")
                continue
            print("正在分析变更影响...")
            try:
                result = components["agents"]["change_manager"].run(args, blackboard)
                print(f"\n{result}")
            except Exception as e:
                print(f"分析失败: {e}")
            context.record_request(f"change {args}")

        elif cmd == "module":
            if not args:
                print("请提供模块名，例如：module auth")
                continue
            result = components["analysis_service"].get_module_analysis(args, blackboard)
            print(f"\n模块分析: {args}")
            for key, value in result.items():
                if key != "module":
                    print(f"  {key}: {value}")

        elif cmd == "hotspots":
            hotspots = components["analysis_service"].get_hotspots(blackboard)
            if not hotspots:
                print("没有热点数据，请先扫描项目")
                continue
            print("\n代码热点（问题最多的文件）：")
            for h in hotspots:
                print(f"  {h['file']}")
                print(f"    严重: {h['critical']}, 警告: {h['warning']}, 信息: {h['info']}")

        elif cmd == "report":
            report = components["report_service"].generate_full_report(blackboard)
            result = components["report_service"].save_report(report)
            print(f"\n{result}")
            print("\n报告预览：")
            print(report[:1000] + "..." if len(report) > 1000 else report)

        elif cmd == "status":
            summary = blackboard.get_summary()
            print("\n当前状态：")
            for key, value in summary.items():
                status = "✓" if value is True else "✗" if value is False else str(value)
                print(f"  {key}: {status}")

        else:
            # 未知命令，尝试让协调者处理
            print(f"正在处理: {user_input}")
            try:
                result = components["coordinator"].run(user_input, blackboard)
                print(f"\n{result}")
                context.record_agent_output("coordinator", result)
            except Exception as e:
                print(f"处理失败: {e}")
            context.record_request(user_input)

    # 退出时保存黑板数据
    save_blackboard(blackboard)
    print("数据已保存。")


if __name__ == "__main__":
    main()
