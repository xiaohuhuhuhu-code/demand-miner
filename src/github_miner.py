"""GitHub Issues 需求采集器 — 通过 GitHub API 搜索包含"help wanted""freelance""seeking"等关键词的 issue"""

import requests
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional

class GitHubDemandMiner:
    """从 GitHub Issues 中挖掘编程外包/协作需求"""

    BASE = "https://api.github.com"

    def __init__(self, token: Optional[str] = None, delay: float = 1.0):
        self.session = requests.Session()
        self.session.headers["Accept"] = "application/vnd.github.v3+json"
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"
        self.delay = delay

    def search_issues(self, keywords: List[str], days: int = 30, per_page: int = 50) -> List[Dict]:
        """搜索包含指定关键词的 issue。

        Args:
            keywords: 搜索关键词列表
            days: 只搜最近 N 天内的
            per_page: 每页数量 (max 100)

        Returns:
            issue 列表，已去重并按更新时间倒序
        """
        since = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
        all_items = []

        for kw in keywords:
            query = f"{kw} created:>={since}"
            page = 1
            while True:
                try:
                    resp = self.session.get(
                        f"{self.BASE}/search/issues",
                        params={"q": query, "per_page": per_page, "page": page, "sort": "updated", "order": "desc"}
                    )
                    if resp.status_code == 403:
                        print(f"  Rate limited, waiting 30s...")
                        time.sleep(30)
                        continue
                    if resp.status_code != 200:
                        break
                    data = resp.json()
                    items = data.get("items", [])
                    if not items:
                        break
                    all_items.extend(items)
                    page += 1
                    time.sleep(self.delay)
                except Exception as e:
                    print(f"  Error: {e}")
                    break

        # 去重
        seen = set()
        unique = []
        for item in sorted(all_items, key=lambda x: x.get("updated_at", ""), reverse=True):
            if item["id"] not in seen:
                seen.add(item["id"])
                unique.append(item)
        return unique

    def extract_demands(self, issues: List[Dict]) -> List[Dict]:
        """从原始 issue 数据中提取结构化需求"""
        demands = []
        for issue in issues:
            title = issue.get("title", "")
            body = issue.get("body", "") or ""
            labels = [l["name"] for l in issue.get("labels", [])]

            # 过滤噪声：只保留看起来像需求的
            help_signals = ["help wanted", "seeking", "looking for", "hire", "freelance",
                          "need help", "paid", "bounty", "collaborat", "外包", "求助"]
            is_demand = any(s in title.lower() or s in body.lower() for s in help_signals)
            is_labeled = any("help" in l.lower() or "good first issue" in l.lower() for l in labels)

            if is_demand or is_labeled:
                demands.append({
                    "id": issue["id"],
                    "title": title,
                    "url": issue["html_url"],
                    "repo": issue["repository_url"].split("/repos/")[-1] if issue.get("repository_url") else "",
                    "labels": labels,
                    "created_at": issue.get("created_at", ""),
                    "updated_at": issue.get("updated_at", ""),
                    "user": issue.get("user", {}).get("login", ""),
                    "body_preview": (body[:300] + "...") if len(body) > 300 else body,
                    "source": "github"
                })
        return demands

    @staticmethod
    def format_report(demands: List[Dict]) -> str:
        """格式化输出需求报告"""
        if not demands:
            return "No demands found.\n"

        lines = [f"# GitHub Demand Report ({len(demands)} items)\n"]
        for i, d in enumerate(demands, 1):
            lines.append(f"## {i}. {d['title']}")
            lines.append(f"  URL: {d['url']}")
            lines.append(f"  Repo: {d['repo']}")
            lines.append(f"  Labels: {', '.join(d['labels']) if d['labels'] else 'none'}")
            lines.append(f"  By: {d['user']} | Updated: {d['updated_at'][:10]}")
            lines.append(f"  Preview: {d['body_preview'][:200]}")
            lines.append("")
        return "\n".join(lines)


# ── 预设搜索策略 ──

SEARCH_KEYWORDS = [
    # DL/CV 相关
    '"help wanted" deep learning',
    '"help wanted" computer vision',
    '"help wanted" YOLO',
    '"seeking" Python developer',
    '"looking for" machine learning',
    # 通用编程
    '"data annotation" help',
    '"dataset preparation"',
    '"Docker" "help wanted"',
    '"Python script" bounty',
    '"paid" bug fix',
]

def run_github_miner(token: str = None):
    """命令行入口"""
    miner = GitHubDemandMiner(token=token)
    print("Searching GitHub Issues for demand signals...")
    print(f"Keywords: {len(SEARCH_KEYWORDS)} search queries\n")

    issues = miner.search_issues(SEARCH_KEYWORDS, days=60)
    print(f"Found {len(issues)} raw issues")

    demands = miner.extract_demands(issues)
    print(f"Filtered to {len(demands)} likely demands\n")

    report = miner.format_report(demands)
    print(report)

    # 保存
    from pathlib import Path
    out_dir = Path(__file__).parent.parent / "reports"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"github_demands_{datetime.now().strftime('%Y%m%d')}.md"
    out_path.write_text(report, encoding="utf-8")
    print(f"Report saved to {out_path}")

    return demands


if __name__ == "__main__":
    run_github_miner()
