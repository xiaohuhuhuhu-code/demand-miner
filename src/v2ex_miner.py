"""V2EX 需求采集器 v2 — 使用 v1 API (已验证可用)"""

import requests, json, time
from datetime import datetime
from typing import List, Dict
from pathlib import Path

V1_API = "https://www.v2ex.com/api"

TARGET_NODES = ["outsourcing", "jobs", "create"]

DEMAND_SIGNALS = [
    "python", "脚本", "代写", "docker", "爬虫", "数据",
    "标注", "yolo", "训练", "环境配置", "部署",
    "兼职", "cooperat", "freelance", "remote",
    "求", "需要", "有偿", "付费", "报价",
    "machine learning", "deep learning", "cv", "ai",
    "算法", "视觉", "识别", "检测",
]


class V2exMiner:
    def __init__(self, delay=0.6):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = "Mozilla/5.0 DemandMiner/0.2"
        self.delay = delay

    def fetch_node(self, node_name: str) -> List[Dict]:
        """抓取某个节点的主题列表"""
        url = f"{V1_API}/topics/show.json"
        try:
            resp = self.session.get(url, params={"node_name": node_name}, timeout=10)
            if resp.status_code == 200:
                return resp.json()
            return []
        except Exception as e:
            print(f"  Error {node_name}: {e}")
            return []

    def collect(self) -> List[Dict]:
        """采集所有目标节点"""
        all_topics = []
        for node in TARGET_NODES:
            print(f"Fetching {node}...")
            topics = self.fetch_node(node)
            for t in topics:
                t["_node"] = node
            all_topics.extend(topics)
            print(f"  Got {len(topics)} topics")
            time.sleep(self.delay)
        return all_topics

    def filter_demands(self, topics: List[Dict]) -> List[Dict]:
        """按需求信号过滤"""
        demands = []
        seen = set()
        for t in topics:
            tid = t.get("id")
            if tid in seen:
                continue
            seen.add(tid)

            title = (t.get("title") or "").lower()
            content = (t.get("content") or "").lower()
            text = title + " " + content

            matched = [s for s in DEMAND_SIGNALS if s.lower() in text]
            if not matched:
                continue

            demands.append({
                "id": tid,
                "title": t.get("title", ""),
                "node": t.get("_node", ""),
                "url": t.get("url", f"https://www.v2ex.com/t/{tid}"),
                "author": t.get("member", {}).get("username", ""),
                "created": datetime.fromtimestamp(t.get("created", 0)).strftime("%Y-%m-%d"),
                "replies": t.get("replies", 0),
                "matched_signals": matched,
                "content": (t.get("content") or "")[:400],
                "source": "v2ex"
            })

        demands.sort(key=lambda x: x["replies"], reverse=True)
        return demands

    def report(self, demands: List[Dict]) -> str:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            f"# V2EX 真实需求挖掘报告",
            f"生成: {now} | 节点: {', '.join(TARGET_NODES)} | 需求数: {len(demands)}",
            ""
        ]
        for i, d in enumerate(demands[:40], 1):
            lines.append(f"### {i}. {d['title']}")
            lines.append(f"**链接**: {d['url']} | **节点**: {d['node']} | **回复**: {d['replies']} | **作者**: {d['author']}")
            lines.append(f"**信号**: {', '.join(d['matched_signals'][:5])}")
            if d["content"]:
                lines.append(f"> {d['content'][:200].replace(chr(10), ' ')}")
            lines.append("")

        # 统计
        node_counts = {}
        signal_counts = {}
        for d in demands:
            node_counts[d["node"]] = node_counts.get(d["node"], 0) + 1
            for s in d["matched_signals"]:
                signal_counts[s] = signal_counts.get(s, 0) + 1

        lines.append("## 节点分布")
        for n, c in sorted(node_counts.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"- {n}: {c}")

        lines.append("")
        lines.append("## 高频信号 TOP 15")
        for s, c in sorted(signal_counts.items(), key=lambda x: x[1], reverse=True)[:15]:
            lines.append(f"- {s}: {c}")

        return "\n".join(lines)


def run():
    miner = V2exMiner()
    print("=" * 50)
    print("V2EX Demand Miner")
    print("=" * 50)

    topics = miner.collect()
    print(f"\nTotal topics: {len(topics)}")

    demands = miner.filter_demands(topics)
    print(f"Filtered demands: {len(demands)}")

    report = miner.report(demands)

    out_dir = Path(__file__).parent.parent / "reports"
    out_dir.mkdir(exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M")
    md_path = out_dir / f"v2ex_report_{ts}.md"
    md_path.write_text(report, encoding="utf-8")
    json_path = out_dir / f"v2ex_raw_{ts}.json"
    json_path.write_text(json.dumps(demands, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

    print(f"\nReport: {md_path}")
    print(f"Raw: {json_path}")

    # 打印 TOP 5
    print("\n" + "=" * 50)
    print("TOP 5 DEMANDS")
    print("=" * 50)
    for i, d in enumerate(demands[:5], 1):
        print(f"{i}. [{d['replies']}r] {d['title']}")
        print(f"   Signals: {d['matched_signals']}")
        print(f"   {d['url']}")
        print()

    return demands


if __name__ == "__main__":
    run()
