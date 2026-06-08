"""淘宝/闲鱼需求采集器 — 通过网页搜索解析付费服务需求

淘宝: 搜"Python代写""数据标注""环境配置"等，提取销量/价格/评价
闲鱼: 搜技能服务关键词，提取需求描述和价格

注意: 淘宝反爬严格，本模块提供两种策略:
1. 轻量: 手动搜索后复制HTML → 脚本解析
2. 自动化: 使用 Playwright (需额外安装)
"""

import re
import json
from typing import List, Dict, Optional
from pathlib import Path


class EcommerceDemandMiner:
    """电商平台需求挖掘器"""

    def parse_taobao_html(self, html_file: str) -> List[Dict]:
        """解析淘宝搜索结果页 HTML（手动保存的页面）。

        Args:
            html_file: 淘宝搜"Python代写"后右键保存的 .html 文件路径

        Returns:
            商品列表 [{title, price, sales, shop, url}]
        """
        html = Path(html_file).read_text(encoding="utf-8", errors="ignore")
        results = []

        # 淘宝商品标题通常在 class="title" 或 data-title 属性中
        title_patterns = [
            r'data-title="([^"]+)"',
            r'alt="([^"]+)"',
            r'class="[^"]*title[^"]*"[^>]*>([^<]+)<',
        ]
        price_pattern = r'<strong[^>]*>¥([\d.]+)</strong>'
        sales_pattern = r'(\d+)人付款'

        # 简陋但有效的分段解析
        items = re.split(r'<div[^>]*class="[^"]*item[^"]*"', html)
        if len(items) < 2:
            items = re.split(r'data-index=', html)

        for item in items[1:]:
            title = ""
            for pattern in title_patterns:
                m = re.search(pattern, item)
                if m:
                    title = m.group(1).strip()
                    break

            price_match = re.search(price_pattern, item)
            sales_match = re.search(sales_pattern, item)

            if title:
                results.append({
                    "title": title,
                    "price": float(price_match.group(1)) if price_match else None,
                    "sales": int(sales_match.group(1)) if sales_match else 0,
                    "source": "taobao"
                })

        # 按销量排序
        results.sort(key=lambda x: x["sales"], reverse=True)
        return results

    def search_keywords_config(self) -> Dict[str, List[str]]:
        """预设搜索关键词配置 — 匹配你的技能栈"""
        return {
            "taobao": [
                "Python代写",
                "Python脚本",
                "数据标注",
                "深度学习环境配置",
                "YOLO训练",
                "数据集制作",
                "论文降重",
                "论文润色",
                "图片批量处理",
                "视频剪辑脚本",
            ],
            "xianyu": [
                "Python代写",
                "脚本代写",
                "环境配置",
                "数据清洗",
                "爬虫",
                "AI换脸",
                "老照片修复",
            ]
        }

    @staticmethod
    def format_report(results: List[Dict], platform: str) -> str:
        """格式化电商需求报告"""
        if not results:
            return f"# {platform} Demand Report\n\nNo data yet. Save a search page HTML and run parse.\n"

        lines = [f"# {platform} Service Demand Report", ""]
        lines.append("| # | 标题 | 价格 | 销量 |")
        lines.append("|---|------|------|------|")
        for i, r in enumerate(results[:30], 1):
            title = r["title"][:50]
            price = f"¥{r['price']}" if r["price"] else "N/A"
            sales = str(r["sales"]) if r["sales"] else "-"
            lines.append(f"| {i} | {title} | {price} | {sales} |")
        return "\n".join(lines)


# ── 技能匹配引擎 ──

class SkillMatcher:
    """将挖掘到的需求和个人技能进行匹配打分"""

    MY_SKILLS = {
        "python": 10, "pytorch": 9, "docker": 8, "yolo": 9,
        "coco": 8, "data processing": 7, "data cleaning": 7,
        "object detection": 9, "pose estimation": 9,
        "action recognition": 8, "computer vision": 9,
        "deep learning": 9, "cuda": 7, "linux": 7,
        "annotation": 7, "opencv": 7, "video analysis": 7,
        "fastapi": 6, "git": 8, "ai": 6, "machine learning": 8,
        "爬虫": 5, "论文": 6, "脚本": 8,
    }

    def match(self, demand: Dict) -> Dict:
        """对单个需求打分"""
        text = (demand.get("title", "") + " " +
                demand.get("body_preview", "") +
                " " + demand.get("repo", "")).lower()

        score = 0
        matched = []
        for skill, weight in self.MY_SKILLS.items():
            if skill.lower() in text:
                score += weight
                matched.append(skill)

        return {
            **demand,
            "match_score": score,
            "matched_skills": matched,
            "confidence": "HIGH" if score > 20 else "MEDIUM" if score > 10 else "LOW"
        }

    def rank(self, demands: List[Dict]) -> List[Dict]:
        """对所有需求打分并排序"""
        scored = [self.match(d) for d in demands]
        scored.sort(key=lambda x: x["match_score"], reverse=True)
        return scored

    @staticmethod
    def format_ranked_report(ranked: List[Dict]) -> str:
        """格式化技能匹配报告"""
        lines = ["# 🎯 技能匹配需求排行\n"]
        lines.append("| 排名 | 匹配度 | 技能 | 标题 | 来源 |")
        lines.append("|------|--------|------|------|------|")
        for i, r in enumerate(ranked[:20], 1):
            score = r["match_score"]
            skills = ", ".join(r.get("matched_skills", [])[:4])
            title = r.get("title", "")[:40]
            source = r.get("source", "unknown")
            emoji = "🟢" if score > 20 else "🟡" if score > 10 else "⚪"
            lines.append(f"| {i} | {emoji} {score} | {skills} | {title} | {source} |")
        return "\n".join(lines)


if __name__ == "__main__":
    # 快速自检
    miner = EcommerceDemandMiner()
    keywords = miner.search_keywords_config()
    print("预设备选关键词:")
    for platform, kws in keywords.items():
        print(f"  {platform}: {', '.join(kws[:5])}...")

    matcher = SkillMatcher()
    test_demand = {
        "title": "Help wanted: YOLO data annotation pipeline",
        "body_preview": "Need Python script for COCO to YOLO conversion",
        "source": "github"
    }
    result = matcher.match(test_demand)
    print(f"\n测试匹配: score={result['match_score']}, skills={result['matched_skills']}")
