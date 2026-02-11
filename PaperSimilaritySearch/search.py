#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
论文相似度搜索 - 主程序入口
"""
import argparse
import sys
import os
from typing import List, Dict, Any

# 设置 Windows 终端为 UTF-8 编码 (更稳定的方式)
if sys.platform == 'win32':
    os.system('chcp 65001 > nul 2>&1')
    # 确保 stdout 使用行缓冲，避免输出重复
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        sys.stderr.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)

from config import (
    DATA_SOURCES,
    DEFAULT_DATA_SOURCE,
    DEFAULT_MODEL,
    DEFAULT_SIMILARITY_METHOD,
    DEFAULT_FILTER_MODE,
    DEFAULT_TOP_K,
    AVAILABLE_MODELS,
    SIMILARITY_METHODS,
    FILTER_MODES,
)
from data_loader import prepare_query_text, get_paper_display_info
from embedder import PaperEmbedder
from similarity import search_similar_papers


def print_banner():
    """打印程序 Banner"""
    print("\n" + "=" * 60)
    print("  [Paper Similarity Search] 论文相似度搜索系统")
    print("=" * 60)


def print_results(results: List[Dict[str, Any]], method: str):
    """
    格式化打印搜索结果
    
    Args:
        results: 搜索结果列表
        method: 使用的相似度方法
    """
    print("\n" + "-" * 60)
    print(f"  [Search Results] Top {len(results)} - Method: {SIMILARITY_METHODS.get(method, method)}")
    print("-" * 60)
    
    for paper in results:
        rank = paper['_rank']
        score = paper['_score']
        info = get_paper_display_info(paper)
        
        # 根据方法格式化分数
        if method == "euclidean":
            score_str = f"Distance: {score:.4f}"
        else:
            score_str = f"Similarity: {score:.4f}"
        
        print(f"\n[Rank {rank}] {score_str}")
        print(f"  Title: {info['title']}")
        print(f"  Category: {info['category']} | Area: {info['primary_area']}")
        print(f"  PDF: {info['pdf_url']}")
        
        # 可选：显示更多信息
        if info['tldr'] and info['tldr'] != 'N/A':
            tldr = info['tldr'][:150] + "..." if len(info['tldr']) > 150 else info['tldr']
            print(f"  TL;DR: {tldr}")
        
        if info['keywords'] and info['keywords'] != 'N/A':
            print(f"  Keywords: {info['keywords']}")
    
    print("\n" + "-" * 60)


def interactive_search(embedder: PaperEmbedder, embeddings, papers, args):
    """
    交互式搜索模式
    """
    print("\n[Input] Please enter paper info (title + abstract), press Enter to search")
    print("        Type 'q' or 'quit' to exit")
    print("        Type 'config' to view current settings")
    print("-" * 60)
    
    while True:
        try:
            query = input("\n[Query] > ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n[Bye!]")
            break
        
        if not query:
            print("[Warning] Please enter content")
            continue
        
        if query.lower() in ('q', 'quit', 'exit'):
            print("[Bye!]")
            break
        
        if query.lower() == 'config':
            print(f"\nCurrent Config:")
            print(f"  - Source: {args.source}")
            print(f"  - Model: {args.model}")
            print(f"  - Method: {args.method}")
            print(f"  - Filter: {args.filter}")
            print(f"  - Top K: {args.top_k}")
            continue
        
        # 清洗查询文本
        cleaned_query = prepare_query_text(query)
        
        if len(cleaned_query) < 10:
            print("[Warning] Input too short, please provide more info")
            continue
        
        print(f"\n[Searching...]")
        
        # 生成查询 embedding
        query_embedding = embedder.encode_query(cleaned_query)
        
        # 搜索
        results = search_similar_papers(
            query_embedding=query_embedding,
            embeddings=embeddings,
            papers=papers,
            method=args.method,
            top_k=args.top_k,
        )
        
        # 打印结果
        print_results(results, args.method)


def batch_search(embedder: PaperEmbedder, embeddings, papers, args, queries: List[str]):
    """
    批量搜索模式
    
    Args:
        queries: 查询列表
    """
    print(f"\n[Batch Mode] Total {len(queries)} queries")
    
    for i, query in enumerate(queries, 1):
        print(f"\n{'=' * 60}")
        print(f"  Query {i}/{len(queries)}")
        print(f"  Content: {query[:100]}..." if len(query) > 100 else f"  Content: {query}")
        print("=" * 60)
        
        cleaned_query = prepare_query_text(query)
        
        if len(cleaned_query) < 10:
            print("[Warning] Query too short, skip")
            continue
        
        query_embedding = embedder.encode_query(cleaned_query)
        
        results = search_similar_papers(
            query_embedding=query_embedding,
            embeddings=embeddings,
            papers=papers,
            method=args.method,
            top_k=args.top_k,
        )
        
        print_results(results, args.method)


def main():
    parser = argparse.ArgumentParser(
        description="Paper Similarity Search System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Interactive search (default)
  python search.py
  
  # Specify source and filter mode
  python search.py --source neurips2025 --filter oral
  
  # Use Euclidean distance, return Top 5
  python search.py --method euclidean --top_k 5
  
  # Single query mode
  python search.py --query "Attention mechanism for efficient transformers"
  
  # Batch query mode (read from file)
  python search.py --batch queries.txt
  
  # Force regenerate embeddings
  python search.py --regenerate
        """
    )
    
    # 数据源配置
    parser.add_argument(
        '--source', '-s',
        type=str,
        default=DEFAULT_DATA_SOURCE,
        choices=list(DATA_SOURCES.keys()),
        help=f"Data source name (default: {DEFAULT_DATA_SOURCE})"
    )
    
    # 模型配置
    parser.add_argument(
        '--model', '-m',
        type=str,
        default=DEFAULT_MODEL,
        choices=list(AVAILABLE_MODELS.keys()),
        help=f"Embedding model (default: {DEFAULT_MODEL})"
    )
    
    # 相似度方法
    parser.add_argument(
        '--method',
        type=str,
        default=DEFAULT_SIMILARITY_METHOD,
        choices=list(SIMILARITY_METHODS.keys()),
        help=f"Similarity method (default: {DEFAULT_SIMILARITY_METHOD})"
    )
    
    # 过滤模式
    parser.add_argument(
        '--filter', '-f',
        type=str,
        default=DEFAULT_FILTER_MODE,
        choices=list(FILTER_MODES.keys()),
        help=f"Paper filter mode (default: {DEFAULT_FILTER_MODE})"
    )
    
    # Top K
    parser.add_argument(
        '--top_k', '-k',
        type=int,
        default=DEFAULT_TOP_K,
        help=f"Return top K papers (default: {DEFAULT_TOP_K})"
    )
    
    # 单次查询
    parser.add_argument(
        '--query', '-q',
        type=str,
        default=None,
        help="Single query mode: directly input query text"
    )
    
    # 批量查询
    parser.add_argument(
        '--batch', '-b',
        type=str,
        default=None,
        help="Batch query mode: read queries from file (one per line)"
    )
    
    # 强制重新生成
    parser.add_argument(
        '--regenerate', '-r',
        action='store_true',
        help="Force regenerate embeddings (ignore cache)"
    )
    
    # 列出数据源
    parser.add_argument(
        '--list-sources',
        action='store_true',
        help="List all available data sources"
    )
    
    args = parser.parse_args()
    
    # 列出数据源
    if args.list_sources:
        print("\n[Available Data Sources]")
        for name, path in DATA_SOURCES.items():
            print(f"  - {name}: {path}")
        return
    
    print_banner()
    
    # 获取数据源路径
    if args.source not in DATA_SOURCES:
        print(f"[Error] Unknown data source: {args.source}")
        print(f"        Available sources: {list(DATA_SOURCES.keys())}")
        sys.exit(1)
    
    json_path = DATA_SOURCES[args.source]
    
    print(f"\n[Config]")
    print(f"  - Source: {args.source} ({json_path})")
    print(f"  - Model: {args.model} ({AVAILABLE_MODELS[args.model]})")
    print(f"  - Method: {args.method} ({SIMILARITY_METHODS[args.method]})")
    print(f"  - Filter: {args.filter} ({FILTER_MODES[args.filter]})")
    print(f"  - Top K: {args.top_k}")
    
    # 初始化 Embedder
    embedder = PaperEmbedder(model_name=args.model)
    
    # 获取 embedding (自动检测缓存)
    embeddings, papers = embedder.get_embeddings(
        data_source=args.source,
        json_path=json_path,
        filter_mode=args.filter,
        force_regenerate=args.regenerate,
    )
    
    # 执行搜索
    if args.query:
        # 单次查询模式
        cleaned_query = prepare_query_text(args.query)
        query_embedding = embedder.encode_query(cleaned_query)
        results = search_similar_papers(
            query_embedding=query_embedding,
            embeddings=embeddings,
            papers=papers,
            method=args.method,
            top_k=args.top_k,
        )
        print_results(results, args.method)
        
    elif args.batch:
        # 批量查询模式
        try:
            with open(args.batch, 'r', encoding='utf-8') as f:
                queries = [line.strip() for line in f if line.strip()]
            batch_search(embedder, embeddings, papers, args, queries)
        except FileNotFoundError:
            print(f"[Error] Batch query file not found: {args.batch}")
            sys.exit(1)
    else:
        # 交互式模式
        interactive_search(embedder, embeddings, papers, args)


if __name__ == "__main__":
    main()
