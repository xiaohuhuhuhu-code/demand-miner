# Demand Miner — 真实需求挖掘系统

从多个渠道自动采集真实付费需求，匹配你的技能栈，输出可执行的项目清单。

## 核心理念

> 先验证需求，再动手做项目。不拍脑袋，看数据。

## 数据渠道

| 渠道 | 采集方式 | 状态 |
|------|---------|------|
| GitHub Issues | API 自动采集 | ✅ |
| 淘宝 | 手动保存HTML → 脚本解析 | ✅ |
| 闲鱼 | 手动保存HTML → 脚本解析 | ✅ |
| V2EX | API 采集 (待实现) | 🔜 |
| 小红书 | 爬虫 (待实现) | 🔜 |

## 快速开始

```bash
cd demand-miner

# 1. 从 GitHub 采集需求
python cli.py github

# 2. 技能匹配
python cli.py match

# 3. 查看报告
python cli.py report
```

有 GitHub token 的话（可选）：
```bash
python cli.py github --token ghp_xxxx
```
无 token 也能用，只是限制 60 次/小时。

## 技能匹配

内置你的技能标签自动打分：
Python、PyTorch、Docker、YOLO、COCO、OpenCV、Deep Learning、Computer Vision...

## 输出示例

```
# 🎯 技能匹配需求排行

| 排名 | 匹配度 | 技能 | 标题 | 来源 |
|------|--------|------|------|------|
| 1 | 🟢 27 | python, yolo, coco | YOLO annotation format converter needed | github |
| 2 | 🟡 15 | docker, python | Dockerize ML training pipeline | github |
| 3 | ⚪ 5 | python | CSV data cleaning script | github |
```

## 项目结构

```
demand-miner/
├── cli.py              # 命令行入口
├── src/
│   ├── github_miner.py # GitHub Issues 采集
│   └── ecommerce_miner.py # 淘宝/闲鱼采集 + 技能匹配
├── data/               # 采集缓存
└── reports/            # 输出报告
```

## 作者

xiaohuhuhuhu-code
