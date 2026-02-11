"""
数据加载与预处理模块
"""
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

from config import EMBEDDING_FIELDS, FIELD_SEPARATOR, FILTER_MODES


def load_papers_from_json(json_path: str) -> List[Dict[str, Any]]:
    """
    从 JSON 文件加载论文数据
    
    Args:
        json_path: JSON 文件路径
        
    Returns:
        论文列表
    """
    path = Path(json_path)
    if not path.exists():
        raise FileNotFoundError(f"数据文件不存在: {json_path}")
    
    with open(path, 'r', encoding='utf-8') as f:
        papers = json.load(f)
    
    print(f"✓ 已加载 {len(papers)} 篇论文 from {path.name}")
    return papers


def clean_text(text: str) -> str:
    """
    清洗文本数据
    
    - 移除多余空白
    - 移除特殊字符
    - 统一格式
    """
    if not text:
        return ""
    
    # 移除 LaTeX 公式中的特殊符号 (简单处理)
    text = re.sub(r'\$[^$]+\$', ' [MATH] ', text)
    text = re.sub(r'\\[a-zA-Z]+\{[^}]*\}', '', text)
    
    # 移除多余空白和换行
    text = re.sub(r'\s+', ' ', text)
    
    # 移除首尾空白
    text = text.strip()
    
    return text


def prepare_paper_text(paper: Dict[str, Any], fields: List[str] = None) -> str:
    """
    将论文的多个字段合并为一个文本，用于 embedding
    
    Args:
        paper: 论文字典
        fields: 要合并的字段列表
        
    Returns:
        合并后的文本
    """
    if fields is None:
        fields = EMBEDDING_FIELDS
    
    text_parts = []
    
    for field in fields:
        value = paper.get(field, "")
        
        # 处理列表类型 (如 keywords)
        if isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        
        # 清洗并添加
        cleaned = clean_text(str(value))
        if cleaned:
            text_parts.append(cleaned)
    
    return FIELD_SEPARATOR.join(text_parts)


def filter_papers(papers: List[Dict[str, Any]], mode: str = "all") -> List[Dict[str, Any]]:
    """
    根据模式过滤论文
    
    Args:
        papers: 论文列表
        mode: 过滤模式 (all/oral/poster/spotlight)
        
    Returns:
        过滤后的论文列表
    """
    if mode == "all":
        return papers
    
    filtered = []
    for paper in papers:
        category = paper.get("category", "").lower()
        venue = paper.get("venue", "").lower()
        
        # 检查 category 或 venue 是否包含目标类型
        if mode in category or mode in venue:
            filtered.append(paper)
    
    print(f"✓ 过滤模式 [{mode}]: {len(papers)} → {len(filtered)} 篇论文")
    return filtered


def prepare_query_text(query: str) -> str:
    """
    清洗用户输入的查询文本 (论文标题 + 摘要)
    
    Args:
        query: 用户输入的原始文本
        
    Returns:
        清洗后的文本
    """
    return clean_text(query)


def get_paper_display_info(paper: Dict[str, Any]) -> Dict[str, str]:
    """
    获取论文的展示信息
    
    Args:
        paper: 论文字典
        
    Returns:
        包含展示信息的字典
    """
    return {
        "id": paper.get("id", "N/A"),
        "title": paper.get("title", "N/A"),
        "category": paper.get("category", "N/A"),
        "primary_area": paper.get("primary_area", "N/A"),
        "pdf_url": paper.get("pdf_url", "N/A"),
        "forum_url": paper.get("forum_url", "N/A"),
        "authors": ", ".join(paper.get("authors", [])),
        "keywords": ", ".join(paper.get("keywords", [])),
        "tldr": paper.get("tldr", "N/A"),
    }

