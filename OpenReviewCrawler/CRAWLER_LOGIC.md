# OpenReview 爬虫逻辑说明与框架图

## 一、整体思路

本爬虫**不抓网页 HTML**，而是使用 **OpenReview 官方 API**（`openreview-py`）拉取结构化数据：

- 数据来源：`https://api2.openreview.net`
- 通过「会议 + Submission 邀请」一次性拿到该会议所有投稿的 note 列表
- 每条 note 是 JSON 结构，内含 title、abstract、venue、authors 等，需做**字段解包与归一化**
- 按 **venue** 判断论文是否已接收及类型（oral/spotlight/poster），过滤掉未接收后排序、导出 JSON/CSV

---

## 二、逻辑框架图

### 2.1 主流程（高层）

```mermaid
flowchart TB
    subgraph 入口
        A([开始: python crawl.py])
    end

    subgraph 连接与拉取
        B[创建 output 目录]
        C[连接 OpenReview API<br/>baseurl=api2.openreview.net]
        D[get_all_notes<br/>invitation=会议/Submission]
    end

    subgraph 数据处理
        E[遍历每条 note]
        F[extract_paper_info<br/>解析单篇论文]
        G[parse_category<br/>venue → oral/spotlight/poster]
        H{category == submitted?}
        I[丢弃未接收]
        J[加入 papers 并统计]
        K[按类别与标题排序]
    end

    subgraph 输出
        L[save_to_json]
        M[save_to_csv]
        N([结束])
    end

    A --> B --> C --> D --> E
    E --> F --> G --> H
    H -->|是| I
    H -->|否| J
    I --> E
    J --> E
    E --> K
    K --> L --> M --> N
```

### 2.2 单条 note 的解析流程（extract_paper_info）

```mermaid
flowchart TB
    subgraph 输入
        N([note 对象])
    end

    subgraph 解包 content
        O[content = note.content]
        P[各字段用 get_value 取实际值]
    end

    subgraph 字段映射
        Q[title, abstract, venue<br/>authors, keywords]
        R[primary_area, TLDR<br/>pdf, _bibtex]
    end

    subgraph 派生与归一
        S[parse_category<br/>venue → category]
        T[拼 pdf_url, forum_url]
        U[authors/keywords<br/>统一为 list]
    end

    subgraph 输出
        V([单篇 paper 字典])
    end

    N --> O --> P --> Q --> R --> S --> T --> U --> V
```

### 2.3 get_value 与 parse_category 逻辑

**get_value：从 content 字段取实际值**

```mermaid
flowchart TB
    A1[content_field 入参]
    A2{是否为 None?}
    A3[return None]
    A4{是 dict 且含 value?}
    A5[return 其 value 字段]
    A6[return content_field]
    A1 --> A2
    A2 -->|是| A3
    A2 -->|否| A4
    A4 -->|是| A5
    A4 -->|否| A6
```

**parse_category：从 venue 得到 oral/spotlight/poster**

```mermaid
flowchart TB
    B1[venue 字符串]
    B2[转小写]
    B3{venue 含 oral?}
    B4{venue 含 spotlight?}
    B5{venue 含 poster?}
    B6[return oral]
    B7[return spotlight]
    B8[return poster]
    B9[return submitted]
    B1 --> B2 --> B3
    B3 -->|是| B6
    B3 -->|否| B4
    B4 -->|是| B7
    B4 -->|否| B5
    B5 -->|是| B8
    B5 -->|否| B9
```

### 2.4 数据流总览（从 API 到文件）

```mermaid
flowchart TB
    subgraph 数据源
        API[OpenReview API<br/>api2.openreview.net]
    end

    subgraph 拉取
        INV[Invitation: 会议/Submission]
        NOTES[all_notes 列表]
    end

    subgraph 内存处理
        EXTRACT[extract_paper_info<br/>+ parse_category]
        FILTER[过滤 submitted]
        SORT[按 category, title 排序]
        PAPERS[(papers 列表)]
    end

    subgraph 输出文件
        JSON[neurips2025_papers.json]
        CSV[neurips2025_papers.csv]
    end

    API --> INV --> NOTES --> EXTRACT --> FILTER --> SORT --> PAPERS
    PAPERS --> JSON
    PAPERS --> CSV
```

---

## 三、关键点小结

| 环节 | 说明 |
|------|------|
| **数据获取** | `client.get_all_notes(invitation=...)` 一次拉取该会议所有 Submission，无需分页或翻页逻辑。 |
| **字段解包** | API 返回的 content 中很多字段是 `{ "value": 实际值 }`，用 `get_value()` 统一取出实际值。 |
| **类别判定** | 仅根据 `venue` 字符串是否包含 "oral"/"spotlight"/"poster" 判断类型，否则视为 `submitted`。 |
| **过滤** | 只保留 `category != 'submitted'` 的论文，即只保留已接收（oral/spotlight/poster）。 |
| **排序** | 先按 oral → spotlight → poster 顺序，再按 title 字母序。 |
| **输出** | 同一份 `papers` 分别用 `save_to_json`、`save_to_csv` 写入；CSV 中列表字段转为分号分隔字符串。 |

---

## 四、与「网页爬虫」的对比

| 对比项 | 本方案（API） | 传统网页爬虫 |
|--------|----------------|----------------|
| 数据形式 | 结构化 JSON（note + content） | HTML 需解析 |
| 请求方式 | 官方 SDK 调用 `get_all_notes` | HTTP 请求页面或接口 |
| 反爬与稳定性 | 符合规范，稳定 | 易受页面改版、反爬影响 |
| 字段完整性 | 与官网一致，含 BibTeX 等 | 依赖当前页面结构 |

若要扩展为其他会议，只需修改 `venue_id` 和对应的 `invitation`，主流程与上述逻辑框架不变。
