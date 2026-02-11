"""
论文相似度搜索 - 配置文件
"""
import os
from pathlib import Path

# ============== 路径配置 ==============
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"

# 确保目录存在
DATA_DIR.mkdir(exist_ok=True)
EMBEDDINGS_DIR.mkdir(exist_ok=True)

# ============== 数据源配置 ==============
# 可以注册多个数据源，每个数据源对应一个 JSON 文件
# 使用相对路径便于整体搬移目录；若与 OpenReviewCrawler 同父目录，则如下即可
DATA_SOURCES = {
    "neurips2025": str(PROJECT_ROOT.parent / "OpenReviewCrawler" / "output" / "neurips2025_papers.json"),
    # 可继续添加更多数据源，例如：
    # "iclr2025": str(PROJECT_ROOT.parent / "其他爬虫目录" / "output" / "iclr2025_papers.json"),
}

# 默认使用的数据源
DEFAULT_DATA_SOURCE = "neurips2025"

# ============== 模型配置 ==============
# 可用的 Embedding 模型
# 格式: { 名称: (模型路径, 最大token数) }
AVAILABLE_MODELS = {
    "minilm": "sentence-transformers/all-MiniLM-L6-v2",  # 通用模型，256 tokens，速度快
    "mpnet": "sentence-transformers/all-mpnet-base-v2",  # 高质量模型，384 tokens
    "specter": "allenai/specter",  # 学术论文专用，512 tokens
}

# 模型的最大 token 数限制 (超过会被截断)
MODEL_MAX_TOKENS = {
    "minilm": 256,   # ~1000 字符
    "mpnet": 384,    # ~1500 字符
    "specter": 512,  # ~2000 字符
}

# 默认使用的模型
DEFAULT_MODEL = "specter"

# ============== 相似度算法配置 ==============
SIMILARITY_METHODS = {
    "cosine": "余弦相似度 (推荐，范围 -1 到 1)",
    "euclidean": "欧氏距离 (越小越相似)",
    "dot": "点积 (值越大越相似)",
}

DEFAULT_SIMILARITY_METHOD = "cosine"

# ============== 论文过滤模式 ==============
FILTER_MODES = {
    "all": "全部论文",
    "oral": "仅 Oral 论文",
    "poster": "仅 Poster 论文",
    "spotlight": "仅 Spotlight 论文",
}

DEFAULT_FILTER_MODE = "all"

# ============== 搜索配置 ==============
DEFAULT_TOP_K = 10  # 默认返回前 K 篇相似论文

# ============== Embedding 字段配置 ==============
# 用于生成 embedding 的论文字段 (按重要性排序)
EMBEDDING_FIELDS = [
    "title",
    "abstract", 
    "keywords",
    "tldr",
    "primary_area",
]

# 字段拼接分隔符
FIELD_SEPARATOR = " | "

