# -*- coding: utf-8 -*-
"""
展示 OpenReview API 返回的原始数据结构
让用户直观了解 "AI 看到的数据" 长什么样
"""

import openreview
import json
import sys
import io

# 设置输出编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

client = openreview.api.OpenReviewClient(baseurl='https://api2.openreview.net')

print("=" * 80)
print("[AI 视角] OpenReview API 返回的原始数据结构")
print("=" * 80)

# 获取一篇 oral 论文作为示例
notes = client.get_notes(
    invitation='NeurIPS.cc/2025/Conference/-/Submission',
    limit=100
)

# 找一篇 oral 论文
oral_paper = None
for note in notes:
    venue = note.content.get('venue', {})
    if isinstance(venue, dict):
        venue = venue.get('value', '')
    if 'oral' in str(venue).lower():
        oral_paper = note
        break

if oral_paper:
    print("\n[示例] 一篇 Oral 论文的完整数据结构:\n")
    print("-" * 80)
    
    # 构建一个可读的数据展示
    data = {
        "id": oral_paper.id,
        "forum": oral_paper.forum,
        "content": {}
    }
    
    for key, value in oral_paper.content.items():
        if isinstance(value, dict) and 'value' in value:
            actual_value = value['value']
        else:
            actual_value = value
            
        # 截断过长的内容
        if isinstance(actual_value, str) and len(actual_value) > 300:
            actual_value = actual_value[:300] + "... [截断]"
        elif isinstance(actual_value, list) and len(actual_value) > 5:
            actual_value = actual_value[:5] + ["... 更多"]
            
        data["content"][key] = actual_value
    
    print(json.dumps(data, indent=2, ensure_ascii=False))
    
    print("\n" + "-" * 80)
    print("\n[关键字段解读]:")
    print(f"   |-- id: {oral_paper.id} (论文唯一标识)")
    title = data['content'].get('title', 'N/A')
    if len(title) > 60:
        title = title[:60] + "..."
    print(f"   |-- title: {title}")
    print(f"   |-- venue: {data['content'].get('venue', 'N/A')} <-- 关键! 这个字段告诉我们是 oral/spotlight/poster")
    print(f"   |-- abstract: [摘要内容]")
    print(f"   +-- 论文链接: https://openreview.net/forum?id={oral_paper.id}")

print("\n" + "=" * 80)
print("与浏览器看到的对比:")
print("=" * 80)
print("""
+-----------------------------------------------------------------------------+
|  [人类在浏览器看到的]:                                                       |
|                                                                             |
|  +---------------------------------------------------------------------+    |
|  |  NeurIPS 2025 Conference                                            |    |
|  |  ------------------------------------------------------------------ |    |
|  |  [Accept (Oral)] [Accept (Spotlight)] [Accept (Poster)]             |    |
|  |                                                                     |    |
|  |  * Paper Title Here                                                 |    |
|  |     Authors: Author1, Author2, Author3                              |    |
|  |     Abstract: This paper presents...                                |    |
|  |     [View PDF] [View Forum]                                         |    |
|  |                                                                     |    |
|  |  * Another Paper Title                                              |    |
|  |     ...                                                             |    |
|  +---------------------------------------------------------------------+    |
|                                                                             |
|  (漂亮的图形界面，有颜色、按钮、交互)                                         |
+-----------------------------------------------------------------------------+

+-----------------------------------------------------------------------------+
|  [AI/爬虫 看到的] (API 返回的 JSON):                                         |
|                                                                             |
|  {                                                                          |
|    "id": "KurYdcCbjv",                                                      |
|    "content": {                                                             |
|      "title": {"value": "Generalized Linear Mode Connectivity..."},        |
|      "abstract": {"value": "Understanding the geometry of..."},            |
|      "venue": {"value": "NeurIPS 2025 oral"},                              |
|      "authors": {"value": ["Author1", "Author2", ...]}                     |
|    }                                                                        |
|  }                                                                          |
|                                                                             |
|  (纯文本/结构化数据，没有样式，但更容易程序处理)                               |
+-----------------------------------------------------------------------------+
""")

print("=" * 80)
print("总结: API 返回的是结构化的 JSON 数据，比解析 HTML 网页简单得多!")
print("=" * 80)
