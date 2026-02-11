"""
相似度计算模块
"""
from typing import List, Dict, Any, Tuple

import numpy as np
from numpy.linalg import norm


def cosine_similarity(query_embedding: np.ndarray, embeddings: np.ndarray) -> np.ndarray:
    """
    计算余弦相似度
    
    Args:
        query_embedding: 查询向量 (d,)
        embeddings: 文档向量矩阵 (n, d)
        
    Returns:
        相似度分数数组 (n,)，范围 [-1, 1]，越大越相似
    """
    # 归一化
    query_norm = query_embedding / (norm(query_embedding) + 1e-10)
    embeddings_norm = embeddings / (norm(embeddings, axis=1, keepdims=True) + 1e-10)
    
    # 点积得到余弦相似度
    similarities = embeddings_norm @ query_norm
    return similarities


def euclidean_distance(query_embedding: np.ndarray, embeddings: np.ndarray) -> np.ndarray:
    """
    计算欧氏距离 (转换为相似度分数)
    
    Args:
        query_embedding: 查询向量 (d,)
        embeddings: 文档向量矩阵 (n, d)
        
    Returns:
        距离分数数组 (n,)，越小越相似
    """
    # 计算 L2 距离
    distances = np.sqrt(np.sum((embeddings - query_embedding) ** 2, axis=1))
    return distances


def dot_product(query_embedding: np.ndarray, embeddings: np.ndarray) -> np.ndarray:
    """
    计算点积相似度
    
    Args:
        query_embedding: 查询向量 (d,)
        embeddings: 文档向量矩阵 (n, d)
        
    Returns:
        点积分数数组 (n,)，越大越相似
    """
    return embeddings @ query_embedding


def compute_similarity(
    query_embedding: np.ndarray,
    embeddings: np.ndarray,
    method: str = "cosine"
) -> Tuple[np.ndarray, bool]:
    """
    计算相似度
    
    Args:
        query_embedding: 查询向量
        embeddings: 文档向量矩阵
        method: 相似度方法 (cosine/euclidean/dot)
        
    Returns:
        (分数数组, 是否越大越好)
    """
    if method == "cosine":
        scores = cosine_similarity(query_embedding, embeddings)
        higher_is_better = True
    elif method == "euclidean":
        scores = euclidean_distance(query_embedding, embeddings)
        higher_is_better = False  # 距离越小越好
    elif method == "dot":
        scores = dot_product(query_embedding, embeddings)
        higher_is_better = True
    else:
        raise ValueError(f"未知的相似度方法: {method}")
    
    return scores, higher_is_better


def search_similar_papers(
    query_embedding: np.ndarray,
    embeddings: np.ndarray,
    papers: List[Dict[str, Any]],
    method: str = "cosine",
    top_k: int = 10,
) -> List[Dict[str, Any]]:
    """
    搜索相似论文
    
    Args:
        query_embedding: 查询向量
        embeddings: 论文 embedding 矩阵
        papers: 论文列表
        method: 相似度方法
        top_k: 返回前 K 篇
        
    Returns:
        带有相似度分数的论文列表
    """
    scores, higher_is_better = compute_similarity(query_embedding, embeddings, method)
    
    # 排序获取 top-k 索引
    if higher_is_better:
        top_indices = np.argsort(scores)[::-1][:top_k]
    else:
        top_indices = np.argsort(scores)[:top_k]
    
    # 构建结果
    results = []
    for rank, idx in enumerate(top_indices, 1):
        paper = papers[idx].copy()
        paper['_rank'] = rank
        paper['_score'] = float(scores[idx])
        paper['_method'] = method
        results.append(paper)
    
    return results

