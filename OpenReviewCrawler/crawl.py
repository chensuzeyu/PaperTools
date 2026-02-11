# -*- coding: utf-8 -*-
"""
OpenReview NeurIPS 2025 论文爬取脚本
爬取所有已接收论文 (oral/spotlight/poster) 的完整信息

输出:
  - output/neurips2025_papers.csv
  - output/neurips2025_papers.json
"""

import openreview
import json
import csv
import os
from datetime import datetime


def get_value(content_field):
    """从 OpenReview content 字段提取实际值"""
    if content_field is None:
        return None
    if isinstance(content_field, dict) and 'value' in content_field:
        return content_field['value']
    return content_field


def parse_category(venue_str):
    """从 venue 字符串解析论文类别"""
    venue_lower = venue_str.lower()
    if 'oral' in venue_lower:
        return 'oral'
    elif 'spotlight' in venue_lower:
        return 'spotlight'
    elif 'poster' in venue_lower:
        return 'poster'
    else:
        return 'submitted'  # 未接收


def extract_paper_info(note):
    """从 note 对象提取论文信息"""
    content = note.content
    
    # 提取各字段
    title = get_value(content.get('title', ''))
    abstract = get_value(content.get('abstract', ''))
    venue = get_value(content.get('venue', ''))
    authors = get_value(content.get('authors', []))
    keywords = get_value(content.get('keywords', []))
    primary_area = get_value(content.get('primary_area', ''))
    tldr = get_value(content.get('TLDR', ''))
    pdf_path = get_value(content.get('pdf', ''))
    bibtex = get_value(content.get('_bibtex', ''))
    
    # 构建完整 PDF 链接
    pdf_url = f"https://openreview.net{pdf_path}" if pdf_path else ''
    
    # 论文页面链接
    forum_url = f"https://openreview.net/forum?id={note.id}"
    
    return {
        'id': note.id,
        'title': title,
        'abstract': abstract,
        'category': parse_category(venue),
        'venue': venue,
        'authors': authors if isinstance(authors, list) else [authors],
        'keywords': keywords if isinstance(keywords, list) else [keywords] if keywords else [],
        'primary_area': primary_area,
        'tldr': tldr,
        'pdf_url': pdf_url,
        'forum_url': forum_url,
        'bibtex': bibtex
    }


def save_to_json(papers, filepath):
    """保存为 JSON 格式"""
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(papers, f, ensure_ascii=False, indent=2)
    print(f"  -> JSON 保存成功: {filepath}")


def save_to_csv(papers, filepath):
    """保存为 CSV 格式"""
    if not papers:
        print("  -> 没有数据可保存")
        return
    
    # CSV 字段 (列表字段转为分号分隔的字符串)
    fieldnames = [
        'id', 'title', 'category', 'primary_area', 'tldr',
        'authors', 'keywords', 'abstract', 
        'pdf_url', 'forum_url', 'bibtex'
    ]
    
    with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for paper in papers:
            row = paper.copy()
            # 列表字段转字符串
            row['authors'] = '; '.join(row['authors'])
            row['keywords'] = '; '.join(row['keywords'])
            # 移除 venue 字段 (CSV 中只保留 category)
            row.pop('venue', None)
            writer.writerow(row)
    
    print(f"  -> CSV 保存成功: {filepath}")


def main():
    print("=" * 60)
    print("OpenReview NeurIPS 2025 论文爬取")
    print("=" * 60)
    
    # 创建输出目录
    output_dir = 'output'
    os.makedirs(output_dir, exist_ok=True)
    
    # 连接 API
    print("\n[1/4] 连接 OpenReview API...")
    client = openreview.api.OpenReviewClient(baseurl='https://api2.openreview.net')
    print("  -> 连接成功")
    
    # 获取所有论文
    venue_id = 'NeurIPS.cc/2025/Conference'
    print(f"\n[2/4] 获取 {venue_id} 的所有论文...")
    print("  (这可能需要 1-2 分钟，请耐心等待...)")
    
    all_notes = client.get_all_notes(
        invitation=f'{venue_id}/-/Submission'
    )
    print(f"  -> 获取到 {len(all_notes)} 篇论文")
    
    # 处理数据
    print("\n[3/4] 处理论文数据...")
    papers = []
    stats = {'oral': 0, 'spotlight': 0, 'poster': 0, 'submitted': 0}
    
    for note in all_notes:
        paper = extract_paper_info(note)
        category = paper['category']
        
        # 只保留已接收的论文 (排除 submitted)
        if category != 'submitted':
            papers.append(paper)
            stats[category] += 1
        else:
            stats['submitted'] += 1
    
    print(f"  -> 已接收论文: {len(papers)} 篇")
    print(f"     - Oral: {stats['oral']} 篇")
    print(f"     - Spotlight: {stats['spotlight']} 篇")
    print(f"     - Poster: {stats['poster']} 篇")
    print(f"  -> 排除未接收: {stats['submitted']} 篇")
    
    # 按类别排序 (oral > spotlight > poster)
    category_order = {'oral': 0, 'spotlight': 1, 'poster': 2}
    papers.sort(key=lambda x: (category_order.get(x['category'], 99), x['title']))
    
    # 保存数据
    print("\n[4/4] 保存数据...")
    timestamp = datetime.now().strftime('%Y%m%d')
    
    json_path = os.path.join(output_dir, f'neurips2025_papers.json')
    csv_path = os.path.join(output_dir, f'neurips2025_papers.csv')
    
    save_to_json(papers, json_path)
    save_to_csv(papers, csv_path)
    
    # 完成
    print("\n" + "=" * 60)
    print("爬取完成!")
    print("=" * 60)
    print(f"\n输出文件:")
    print(f"  - {json_path}")
    print(f"  - {csv_path}")
    print(f"\n统计:")
    print(f"  - 总计: {len(papers)} 篇已接收论文")
    print(f"  - Oral: {stats['oral']} | Spotlight: {stats['spotlight']} | Poster: {stats['poster']}")


if __name__ == '__main__':
    main()

