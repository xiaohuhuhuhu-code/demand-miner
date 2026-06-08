"""Demand Miner CLI — 一键运行所有渠道的需求采集"""

import argparse
from datetime import datetime
from pathlib import Path

from src.github_miner import GitHubDemandMiner, SEARCH_KEYWORDS, run_github_miner
from src.ecommerce_miner import SkillMatcher

REPORT_DIR = Path(__file__).parent / "reports"
REPORT_DIR.mkdir(exist_ok=True)


def main():
    parser = argparse.ArgumentParser(description="Demand Miner - 真实需求挖掘系统")
    sub = parser.add_subparsers(dest="cmd")

    # github 命令
    gh = sub.add_parser("github", help="从 GitHub Issues 挖掘需求")
    gh.add_argument("--token", help="GitHub personal access token (可选, 无token限制60次/小时)")
    gh.add_argument("--days", type=int, default=60, help="搜索最近N天 (default: 60)")

    # match 命令
    match_p = sub.add_parser("match", help="技能匹配并排序")
    match_p.add_argument("--report", help="之前生成的报告文件路径")

    # report 命令
    report_p = sub.add_parser("report", help="生成综合需求报告")

    args = parser.parse_args()

    if args.cmd == "github":
        demands = run_github_miner(token=args.token)
        if demands:
            matcher = SkillMatcher()
            ranked = matcher.rank(demands)
            ranked_report = matcher.format_ranked_report(ranked)
            rp = REPORT_DIR / f"ranked_demands_{datetime.now().strftime('%Y%m%d')}.md"
            rp.write_text(ranked_report, encoding="utf-8")
            print(f"Ranked report saved to {rp}")

    elif args.cmd == "match":
        matcher = SkillMatcher()
        print("技能匹配引擎就绪")
        print(f"技能库: {len(matcher.MY_SKILLS)} 项")
        test = {
            "title": "Help wanted: YOLO object detection pipeline",
            "body_preview": "Need Python script for data preprocessing",
            "source": "demo"
        }
        result = matcher.match(test)
        print(f"测试: score={result['match_score']}, matched={result['matched_skills']}")

    elif args.cmd == "report":
        # 汇总所有已有报告
        reports = sorted(REPORT_DIR.glob("*.md"), reverse=True)
        print(f"已有报告 ({len(reports)}):")
        for r in reports[:10]:
            print(f"  {r.name} ({r.stat().st_size} bytes)")

    else:
        parser.print_help()
        print("\n快速开始:")
        print("  python cli.py github          # 从GitHub采集需求")
        print("  python cli.py match           # 技能匹配测试")
        print("  python cli.py report          # 查看已有报告")


if __name__ == "__main__":
    main()
