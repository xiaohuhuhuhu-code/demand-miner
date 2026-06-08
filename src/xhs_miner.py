"""小红书需求挖掘器 — 通过 Playwright 自动化搜索 + 解析

使用方式:
1. 先手动在浏览器打开 https://www.xiaohongshu.com 并登录
2. 运行本脚本，自动搜索关键词，采集笔记内容和评论区的需求信号
3. 输出结构化需求报告

也可直接粘贴手动搜索结果页面的 HTML 进行解析（Parse模式）
"""

import re, json, time
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime

# 搜索关键词（小红书常见的求助/需求模式）
XHS_DEMAND_KEYWORDS = [
    "求推荐 Python 工具",
    "有没有能自动处理图片的",
    "找人写脚本",
    "深度学习 代做",
    "数据标注 求助",
    "论文降重 工具",
    "视频剪辑 脚本",
    "AI 换脸 教程",
    "老照片修复",
    "自动化 办公 脚本",
]

# 需求信号词
DEMAND_PATTERNS = [
    "求推荐", "有没有", "谁能", "帮忙", "求助",
    "代做", "代写", "找人", "哪里可以", "怎么做",
    "有偿", "付费", "报价", "多少钱", "收费",
    "接单", "私聊", "联系方式",
]


class XHSDemandParser:
    """小红书页面解析器 — 输入HTML或笔记文本，输出结构化需求"""

    def __init__(self):
        self.results: List[Dict] = []

    def parse_search_html(self, html: str) -> List[Dict]:
        """解析小红书搜索结果页HTML"""
        results = []

        # 提取笔记标题
        title_pattern = r'class="title[^"]*"[^>]*>([^<]+)<'
        # 提取笔记ID
        id_pattern = r'/explore/([a-f0-9]+)'
        # 提取作者
        author_pattern = r'class="name[^"]*"[^>]*>([^<]+)<'
        # 提取点赞数
        like_pattern = r'class="like[^"]*"[^>]*>([^<]+)<'

        titles = re.findall(title_pattern, html, re.DOTALL)
        note_ids = re.findall(id_pattern, html)
        authors = re.findall(author_pattern, html, re.DOTALL)
        likes = re.findall(like_pattern, html, re.DOTALL)

        for i, title in enumerate(titles[:30]):
            title_clean = re.sub(r'<[^>]+>', '', title).strip()
            results.append({
                "title": title_clean,
                "url": f"https://www.xiaohongshu.com/explore/{note_ids[i]}" if i < len(note_ids) else "",
                "author": authors[i].strip() if i < len(authors) else "",
                "likes": likes[i].strip() if i < len(likes) else "?",
                "source": "xiaohongshu"
            })

        return results

    def parse_text(self, text: str) -> List[Dict]:
        """从纯文本中提取需求（适用于粘贴的笔记内容/评论区）"""
        demands = []
        lines = text.split("\n")

        current = None
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 检测是否是新的需求
            is_demand = any(p in line for p in DEMAND_PATTERNS)
            if is_demand:
                if current:
                    demands.append(current)
                current = {"title": line[:100], "content": line, "signals": []}
                # 提取信号
                for p in DEMAND_PATTERNS:
                    if p in line:
                        current["signals"].append(p)
            elif current:
                current["content"] += " " + line

        if current:
            demands.append(current)

        return demands

    def match_skills(self, demands: List[Dict]) -> List[Dict]:
        """将需求和你的技能栈匹配"""
        skills = {
            "python": ["python", "脚本", "自动化", "爬虫"],
            "dl_cv": ["深度学习", "yolo", "检测", "识别", "视觉", "图像", "图片"],
            "docker": ["部署", "docker", "环境"],
            "data": ["数据", "标注", "清洗", "处理"],
            "video": ["视频", "剪辑", "ai视频"],
            "paper": ["论文", "降重", "润色"],
        }

        for d in demands:
            text = (d.get("title", "") + " " + d.get("content", "")).lower()
            matched = []
            for skill, keywords in skills.items():
                if any(k in text for k in keywords):
                    matched.append(skill)
            d["matched_skills"] = matched
            d["match_count"] = len(matched)

        # 排降序
        demands.sort(key=lambda x: x.get("match_count", 0), reverse=True)
        return demands

    def report(self, demands: List[Dict], source: str = "小红书") -> str:
        """生成需求报告"""
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        lines = [
            f"# {source} 需求挖掘报告",
            f"生成: {now} | 需求数: {len(demands)}",
            ""
        ]

        for i, d in enumerate(demands[:20], 1):
            skills = ", ".join(d.get("matched_skills", [])) or "未匹配"
            signals = ", ".join(d.get("signals", []))
            lines.append(f"### {i}. {d.get('title', '')[:60]}")
            if d.get("url"):
                lines.append(f"**链接**: {d['url']}")
            lines.append(f"**匹配技能**: {skills} | **信号**: {signals}")
            if d.get("content"):
                lines.append(f"> {d['content'][:200]}")
            lines.append("")

        # 统计
        skill_counts = {}
        for d in demands:
            for s in d.get("matched_skills", []):
                skill_counts[s] = skill_counts.get(s, 0) + 1

        if skill_counts:
            lines.append("## 技能匹配分布")
            for s, c in sorted(skill_counts.items(), key=lambda x: x[1], reverse=True):
                labels = {"python": "Python开发", "dl_cv": "DL/CV",
                         "docker": "Docker部署", "data": "数据处理",
                         "video": "视频处理", "paper": "论文服务"}
                lines.append(f"- {labels.get(s, s)}: {c}")

        return "\n".join(lines)


# ── 模拟演示数据（当没有真实数据时，展示系统能力）──

DEMO_DATA = """
求推荐一个能自动给图片打标签的工具，训练YOLO用

谁能帮我写个Python脚本，批量重命名1000张图片并按文件夹分类，有偿

有没有人做过视频里的动作计数？游泳划水次数统计，有偿求助

找人做数据集标注，COCO格式，大概2000张，带报价来

深度学习环境配置求助，CUDA 12.4 + PyTorch 2.3，装了3天没搞定

求一个论文降重的工具推荐，知网查重率太高了

有没有自动剪辑视频的工具，AI那种，最好免费的

接Python脚本代写，数据处理、爬虫、自动化都行

YOLOv11训练求助，mAP上不去，调参调了半个月

老照片修复有没有推荐的？付费也行
"""


def run_demo():
    """用演示数据跑一遍完整流程"""
    parser = XHSDemandParser()
    demands = parser.parse_text(DEMO_DATA)
    demands = parser.match_skills(demands)
    report = parser.report(demands)

    out_dir = Path(__file__).parent.parent / "reports"
    out_dir.mkdir(exist_ok=True)
    out_path = out_dir / f"xhs_demo_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
    out_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"\n报告已保存: {out_path}")
    return demands


if __name__ == "__main__":
    run_demo()
