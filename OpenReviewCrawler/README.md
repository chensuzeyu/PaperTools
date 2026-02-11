# OpenReview NeurIPS 2025 论文爬取工具

爬取 NeurIPS 2025 会议已接收论文（Oral/Spotlight/Poster）的完整信息。

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行爬取
python crawl.py
```

输出文件保存在 `output/` 目录：
- `neurips2025_papers.json` - JSON 格式
- `neurips2025_papers.csv` - CSV 格式

## 数据字段

| 字段 | 说明 |
|------|------|
| id | 论文唯一标识 |
| title | 标题 |
| abstract | 摘要 |
| category | 类别 (oral/spotlight/poster) |
| authors | 作者列表 |
| keywords | 关键词 |
| primary_area | 主题领域 |
| tldr | 一句话总结 |
| pdf_url | PDF 链接 |
| forum_url | 论文页面链接 |
| bibtex | BibTeX 引用 |

## 统计 (2025年12月)

| 类别 | 数量 |
|------|------|
| Oral | 77 |
| Spotlight | 687 |
| Poster | 4,523 |
| **总计** | **5,287** |

## 技术说明

本工具使用 [OpenReview 官方 API](https://docs.openreview.net/)，而非网页爬取：
- 数据完整可靠
- 无需模拟浏览器
- 符合网站使用规范

学习脚本 `show_raw_data.py` 展示了 API 返回的原始数据结构，可用于学习参考。

不同年份/会议在 OpenReview 上的 API 结构可能略有差异，若需爬其他会议或年份，建议按 **[CRAWL_DEBUG_GUIDE.md](./CRAWL_DEBUG_GUIDE.md)** 做「分步调试、每步展示中间结果、由人指导」的定制，避免一次性改错难以排查。

## 文件结构

```
OpenReviewCrawler/
├── crawl.py              # 主爬取脚本
├── show_raw_data.py      # 学习用：展示 API 数据结构
├── CRAWL_DEBUG_GUIDE.md  # 不同年份/会议定制与分步调试指南（详细）
├── CRAWLER_LOGIC.md      # 爬虫逻辑与流程图
├── requirements.txt
├── README.md
└── output/               # 输出目录
    ├── neurips2025_papers.json
    └── neurips2025_papers.csv
```

