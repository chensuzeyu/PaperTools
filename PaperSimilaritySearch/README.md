# 📚 Paper Similarity Search (论文相似度搜索系统)

基于语义 Embedding 的学术论文相似度搜索工具。输入论文的标题和摘要，在预先构建的论文数据库中快速找到最相关的论文。

## ✨ 功能特性

- 🔍 **语义搜索**: 基于深度学习 Embedding，理解论文语义而非关键词匹配
- 🚀 **缓存加速**: 自动缓存 Embedding，避免重复计算
- 📊 **多数据源**: 支持管理多个论文数据集 (NeurIPS, ICLR, ICML 等)
- 🎯 **灵活过滤**: 按论文类型过滤 (Oral/Poster/Spotlight/All)
- 📏 **多种算法**: 支持余弦相似度、欧氏距离、点积等
- 💻 **多种模式**: 交互式、单次查询、批量查询

## 🛠️ 环境要求

### 本地已安装的库

| 库名 | 版本 | 用途 |
|------|------|------|
| `sentence-transformers` | 5.1.2 | Embedding 模型加载与推理 |
| `transformers` | 4.57.3 | Hugging Face 模型基础库 |
| `torch` | 2.9.0 | PyTorch 深度学习框架 |
| `numpy` | - | 数值计算 |

### 本地已下载的 Embedding 模型

| 模型 | 路径 | 说明 | 推荐场景 |
|------|------|------|----------|
| **minilm** | `sentence-transformers/all-MiniLM-L6-v2` | ⭐ 通用语义模型，速度快 | **默认推荐** - 通用场景 |
| **specter** | `allenai/specter` | 学术论文专用模型 | 学术论文搜索 |

> 💡 默认使用 `minilm`，它是通用的高质量语义模型，速度快且效果好。
- 实测连个模型的运行效果互补，specter 最大输入 512 token
- 是 minilm 最大输入 256 token 的一倍，平均一个 abs 有 320 token
- 因此 minilm 常有截断，截断会有 warning 提醒


## 🚀 快速开始

### 1. 进入项目目录

在任意位置进入本仓库下的 `PaperSimilaritySearch` 目录即可，例如：

```bash
cd PaperSimilaritySearch
# 若在 PaperTools 父目录下：cd PaperTools/PaperSimilaritySearch
```

### 2. 首次运行 (自动构建索引)

```bash
python search.py
```

首次运行会自动为数据源生成 Embedding 并缓存 (约需 2-5 分钟，取决于论文数量)。

### 3. 交互式搜索

```
🔎 输入查询: Attention mechanism for efficient transformers with linear complexity

⏳ 正在搜索...

──────────────────────────────────────────────────────
  🔍 搜索结果 (Top 10) - 相似度方法: 余弦相似度
──────────────────────────────────────────────────────

【第 1 名】 相似度: 0.8723
  📄 标题: Linear Attention Is All You Need
  🏷️  类别: oral | 领域: deep_learning
  🔗 PDF: https://openreview.net/pdf/xxx.pdf
  ...
```

## 📖 使用方法

### 命令行参数

```bash
python search.py [OPTIONS]
```

| 参数 | 简写 | 默认值 | 说明 |
|------|------|--------|------|
| `--source` | `-s` | `neurips2025` | 数据源名称 |
| `--model` | `-m` | `specter` | Embedding 模型 |
| `--method` | - | `cosine` | 相似度算法 (`cosine`/`euclidean`/`dot`) |
| `--filter` | `-f` | `all` | 论文过滤 (`all`/`oral`/`poster`/`spotlight`) |
| `--top_k` | `-k` | `10` | 返回前 K 篇论文 |
| `--query` | `-q` | - | 单次查询模式 |
| `--batch` | `-b` | - | 批量查询 (从文件读取) |
| `--regenerate` | `-r` | - | 强制重新生成 Embedding |
| `--list-sources` | - | - | 列出所有数据源 |

### 使用示例

#### 交互式搜索 (默认)

```bash
python search.py
```

#### 仅搜索 Oral 论文

```bash
python search.py --filter oral
```

#### 使用欧氏距离，返回 Top 5

```bash
python search.py --method euclidean --top_k 5
```

#### 单次查询模式 (一般都用批量模式, 单行即可, .txt 方便管理)

```bash
python search.py --query "Deep reinforcement learning for robot manipulation with sparse rewards"
```

#### 批量查询模式

创建查询文件 `queries.txt`，每行一个查询 (同一篇的标题和摘要需放到一行):

```
Attention mechanism for transformers
Graph neural networks for molecular property prediction
Diffusion models for image generation
```

然后运行:

```bash
python search.py --batch queries.txt --top_k 20
```

#### 强制重新生成 Embedding

```bash
python search.py --regenerate
```

## ⚙️ 配置说明

### 添加新数据源

编辑 `config.py` 中的 `DATA_SOURCES`（`PROJECT_ROOT` 在文件顶部已定义）。与 OpenReviewCrawler 同属 PaperTools 时用相对路径即可：

```python
DATA_SOURCES = {
    "neurips2025": str(PROJECT_ROOT.parent / "OpenReviewCrawler" / "output" / "neurips2025_papers.json"),
    "iclr2025": str(PROJECT_ROOT.parent / "其他爬虫目录" / "output" / "iclr2025_papers.json"),  # 新增
    "icml2025": str(PROJECT_ROOT.parent / "其他爬虫目录" / "output" / "icml2025_papers.json"),  # 新增
}
```

### 数据格式要求

JSON 文件应为论文对象数组，每个对象需包含:

```json
{
  "id": "paper_id",
  "title": "论文标题",
  "abstract": "论文摘要",
  "category": "oral/poster/spotlight",
  "keywords": ["keyword1", "keyword2"],
  "tldr": "一句话总结",
  "primary_area": "研究领域",
  "pdf_url": "PDF链接",
  "forum_url": "论坛链接"
}
```

### Embedding 字段配置

默认使用以下字段生成 Embedding:

```python
EMBEDDING_FIELDS = [
    "title",      # 标题
    "abstract",   # 摘要
    "keywords",   # 关键词
    "tldr",       # 简要总结
    "primary_area", # 主要领域
]
```

## 📁 项目结构

```
PaperSimilaritySearch/
├── config.py          # 配置文件
├── data_loader.py     # 数据加载与预处理
├── embedder.py        # Embedding 生成与缓存
├── similarity.py      # 相似度计算
├── search.py          # 主程序入口
├── requirements.txt   # 依赖列表
├── README.md          # 本文档
└── data/
    └── embeddings/    # Embedding 缓存目录
```

## 🔧 技术细节

### 数据预处理

1. 移除 LaTeX 公式中的特殊符号
2. 合并多余空白和换行
3. 将多个字段用 ` | ` 分隔符拼接

### 相似度算法

| 方法 | 公式 | 特点 |
|------|------|------|
| **余弦相似度** | `cos(θ) = A·B / (‖A‖‖B‖)` | 归一化，范围 [-1, 1]，推荐 |
| **欧氏距离** | `d = ‖A - B‖₂` | 越小越相似 |
| **点积** | `A · B` | 受向量长度影响 |

### 缓存机制

- 缓存文件名格式: `{数据源}_{模型}_{过滤模式}.pkl`
- 自动检测源数据变化 (MD5 hash)
- 存储: Embedding 矩阵 + 论文元数据

## 🐛 常见问题

### Q: 首次运行很慢？

A: 首次需要为所有论文生成 Embedding，这是一次性操作。后续运行会使用缓存。

### Q: 如何更新数据？

A: 当源 JSON 文件内容变化时，系统会自动检测并重新生成 Embedding。也可以用 `--regenerate` 强制更新。

### Q: 搜索结果不准确？

A: 尝试:
1. 输入更完整的论文标题和摘要
2. 使用 `specter` 模型 (专门为学术论文设计)
3. 使用 `cosine` 相似度方法

## 📜 License

MIT License

