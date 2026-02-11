"""
Embedding 生成与存储模块
"""
import hashlib
import pickle
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

import numpy as np
from sentence_transformers import SentenceTransformer

from config import (
    EMBEDDINGS_DIR, 
    AVAILABLE_MODELS, 
    DEFAULT_MODEL,
    EMBEDDING_FIELDS,
    MODEL_MAX_TOKENS,
)
from data_loader import load_papers_from_json, prepare_paper_text, filter_papers


class PaperEmbedder:
    """论文 Embedding 管理器"""
    
    def __init__(self, model_name: str = None):
        """
        初始化 Embedder
        
        Args:
            model_name: 模型名称 (specter/minilm)
        """
        if model_name is None:
            model_name = DEFAULT_MODEL
        
        if model_name not in AVAILABLE_MODELS:
            raise ValueError(f"未知模型: {model_name}. 可用模型: {list(AVAILABLE_MODELS.keys())}")
        
        self.model_name = model_name
        self.model_path = AVAILABLE_MODELS[model_name]
        self.model: Optional[SentenceTransformer] = None
        
    def _load_model(self):
        """懒加载模型"""
        if self.model is None:
            print(f"⏳ 加载模型: {self.model_path} ...")
            self.model = SentenceTransformer(self.model_path)
            print(f"✓ 模型加载完成")
    
    def _get_cache_path(self, data_source: str, filter_mode: str = "all") -> Path:
        """
        获取 embedding 缓存文件路径
        
        使用数据源名称 + 模型名称 + 过滤模式 生成唯一文件名
        """
        cache_name = f"{data_source}_{self.model_name}_{filter_mode}.pkl"
        return EMBEDDINGS_DIR / cache_name
    
    def _get_data_hash(self, json_path: str) -> str:
        """计算数据文件的 hash，用于检测数据变化"""
        with open(json_path, 'rb') as f:
            return hashlib.md5(f.read()).hexdigest()[:16]
    
    def has_cached_embeddings(self, data_source: str, json_path: str, filter_mode: str = "all") -> bool:
        """
        检查是否存在有效的缓存 embedding
        
        Args:
            data_source: 数据源名称
            json_path: 原始 JSON 文件路径
            filter_mode: 过滤模式
            
        Returns:
            是否存在有效缓存
        """
        cache_path = self._get_cache_path(data_source, filter_mode)
        
        if not cache_path.exists():
            return False
        
        # 检查数据文件是否有变化
        try:
            with open(cache_path, 'rb') as f:
                cached_data = pickle.load(f)
            
            current_hash = self._get_data_hash(json_path)
            cached_hash = cached_data.get('data_hash', '')
            
            if current_hash != cached_hash:
                print(f"⚠ 检测到数据文件变化，需要重新生成 embedding")
                return False
            
            return True
        except Exception as e:
            print(f"⚠ 缓存文件读取失败: {e}")
            return False
    
    def load_cached_embeddings(
        self, 
        data_source: str, 
        filter_mode: str = "all"
    ) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        加载缓存的 embedding
        
        Returns:
            (embeddings 数组, 论文列表)
        """
        cache_path = self._get_cache_path(data_source, filter_mode)
        
        with open(cache_path, 'rb') as f:
            cached_data = pickle.load(f)
        
        embeddings = cached_data['embeddings']
        papers = cached_data['papers']
        
        print(f"✓ 已加载缓存 embedding: {len(papers)} 篇论文, 维度 {embeddings.shape[1]}")
        return embeddings, papers
    
    def generate_and_cache_embeddings(
        self,
        data_source: str,
        json_path: str,
        filter_mode: str = "all",
        batch_size: int = 32,
    ) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        生成论文 embedding 并缓存
        
        Args:
            data_source: 数据源名称
            json_path: JSON 文件路径
            filter_mode: 过滤模式
            batch_size: 批处理大小
            
        Returns:
            (embeddings 数组, 论文列表)
        """
        self._load_model()
        
        # 加载并过滤数据
        papers = load_papers_from_json(json_path)
        papers = filter_papers(papers, filter_mode)
        
        if not papers:
            raise ValueError(f"过滤后没有论文数据")
        
        # 准备文本
        print(f"⏳ 准备论文文本...")
        texts = [prepare_paper_text(paper) for paper in papers]
        
        # 生成 embedding
        print(f"⏳ 生成 embedding (共 {len(texts)} 篇)...")
        embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            convert_to_numpy=True,
        )
        
        # 缓存
        cache_path = self._get_cache_path(data_source, filter_mode)
        cache_data = {
            'embeddings': embeddings,
            'papers': papers,
            'data_hash': self._get_data_hash(json_path),
            'model_name': self.model_name,
            'filter_mode': filter_mode,
            'fields': EMBEDDING_FIELDS,
        }
        
        with open(cache_path, 'wb') as f:
            pickle.dump(cache_data, f)
        
        print(f"✓ Embedding 已缓存到: {cache_path}")
        print(f"✓ 共 {len(papers)} 篇论文, 维度 {embeddings.shape[1]}")
        
        return embeddings, papers
    
    def get_embeddings(
        self,
        data_source: str,
        json_path: str,
        filter_mode: str = "all",
        force_regenerate: bool = False,
    ) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """
        获取论文 embedding (优先使用缓存)
        
        Args:
            data_source: 数据源名称
            json_path: JSON 文件路径
            filter_mode: 过滤模式
            force_regenerate: 是否强制重新生成
            
        Returns:
            (embeddings 数组, 论文列表)
        """
        if not force_regenerate and self.has_cached_embeddings(data_source, json_path, filter_mode):
            print(f"📦 使用缓存的 embedding...")
            return self.load_cached_embeddings(data_source, filter_mode)
        else:
            print(f"🔧 生成新的 embedding...")
            return self.generate_and_cache_embeddings(data_source, json_path, filter_mode)
    
    def encode_query(self, query_text: str, warn_truncation: bool = True) -> np.ndarray:
        """
        将查询文本转换为 embedding
        
        Args:
            query_text: 查询文本
            warn_truncation: 是否警告文本被截断
            
        Returns:
            embedding 向量
        """
        self._load_model()
        
        # 检查文本长度并警告
        if warn_truncation:
            max_tokens = MODEL_MAX_TOKENS.get(self.model_name, 256)
            # 粗略估算: 1 token ≈ 4 字符 (英文)
            estimated_tokens = len(query_text) // 4
            
            if estimated_tokens > max_tokens:
                print(f"[Warning] Input text is ~{estimated_tokens} tokens, "
                      f"but model '{self.model_name}' only supports {max_tokens} tokens.")
                print(f"          Text beyond {max_tokens} tokens will be TRUNCATED!")
                print(f"          Consider using 'mpnet' (384) or 'specter' (512) for longer texts.")
        
        return self.model.encode([query_text], convert_to_numpy=True)[0]

