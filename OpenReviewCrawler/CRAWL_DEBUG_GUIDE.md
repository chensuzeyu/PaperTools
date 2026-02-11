# OpenReview 爬虫：不同年份/会议的定制与分步调试指南

## 一、为什么不同年份往往要「定制」？

### 1.1 不是「每个网站」一个爬虫，而是「同一平台、不同会议/年份」

- **OpenReview** 是同一个平台（同一套网站、同一套 API）。
- 不同会议、不同年份在 OpenReview 上对应不同的 **会议 ID（venue_id）** 和 **邀请（invitation）**。
- 问题在于：**同一会议不同年份**（例如 NeurIPS 2024 vs NeurIPS 2025）在 API 里可能：
  - **邀请路径不同**：如 `NeurIPS.cc/2025/Conference/-/Submission` vs `NeurIPS.cc/2024/Conference/-/Submission`；
  - **返回的 content 结构有差异**：字段名大小写（如 `TLDR` vs `tldr`）、有无某字段（如某年没有 `primary_area`）；
  - **venue 字符串格式不同**：如 `"NeurIPS 2025 oral"` vs `"NeurIPS 2024 Oral"`，或完全换了一种写法。

所以：**不是每个网站都要重写爬虫，而是每换一个会议/年份，都要「验证 + 必要时改配置/改解析」**。多数时候只需改会议 ID、invitation 和少量字段映射；少数年份结构变化大时，才需要多改几处逻辑。

### 1.2 没有爬虫经验时，推荐的做法

**让每一步都输出「中间结果」，由人看一眼再决定下一步**，而不是一次性写完整脚本再跑。这样：

- 你先看到「API 到底返回了什么」；
- 再和 AI 一起决定「要取哪些字段、怎么解析」；
- 每改一处就再跑一小步、再看一次结果，避免一次错太多。

下面就是按「每步展示中间结果、由人指导 debug」来写的具体流程，并说明如何与 Cursor 这类 AI 助手配合。

---

## 二、定制与调试的总体流程（五步）

整体顺序可以概括为：

```
第 1 步：确认「要爬的会议」在 OpenReview 上的 ID 和 Submission 邀请
        → 输出：可用的 invitation 字符串（或报错信息）

第 2 步：拉取「少量」论文（如 5～20 条），打印原始 API 结构
        → 输出：若干条 note 的 content 键名、样例值（可保存到文件）

第 3 步：人看结果，告诉 AI：字段名是否一致、venue 长什么样、要不要改解析
        → 输出：字段映射表 + venue 解析规则（可写在 .md 或注释里）

第 4 步：根据上一步规则改代码（或让 AI 改），只处理「前几条」并打印
        → 输出：解析后的 2～5 条论文（JSON 或表格），便于人核对

第 5 步：人确认无误后，再跑全量爬取并保存 JSON/CSV
        → 输出：最终 data 文件 + 简单统计
```

下面每一节对应一步，并给出「要展示的中间结果」和「如何让 AI 配合」的写法。

---

## 三、第 1 步：确认会议 ID 与 Invitation

### 目的

确认目标会议在 OpenReview 上存在，并拿到正确的 **invitation**（用于 `get_notes` / `get_all_notes`）。

### 操作方式（建议在项目里加一个小脚本或让 AI 写）

- 用 OpenReview API 列出该会议的 group，或直接尝试「常见 invitation 模板」。
- 常见模板：`{会议ID}/-/Submission`，例如：
  - NeurIPS: `NeurIPS.cc/2025/Conference/-/Submission`
  - ICLR: `ICLR.cc/2025/Conference/-/Submission`
  - 其他会议需查 OpenReview 或文档。

### 建议：先写一个「只查 invitation」的脚本

可以让 Cursor 帮你写一个脚本，例如 `step1_check_invitation.py`，逻辑大致是：

1. 连接 `openreview.api.OpenReviewClient(baseurl='https://api2.openreview.net')`。
2. 用你指定的 `venue_id`（如 `NeurIPS.cc/2025/Conference`）拼出 invitation：`f'{venue_id}/-/Submission'`。
3. 调用 `client.get_notes(invitation=..., limit=1)`。
4. **打印**：是否成功、若成功则打印第一条 note 的 `id` 和 `content` 的键名。

### 需要「展示的中间结果」

- 终端输出应包含：
  - 使用的 `venue_id` 和完整 `invitation` 字符串；
  - 是否取到数据（条数或「0 条」）；
  - 若有 1 条：打印 `list(note.content.keys())`，方便下一步知道有哪些字段。

### 人要做的事

- 若报错或 0 条：把**完整报错信息**或**终端输出**贴给 AI，并说明「会议名 + 年份」；让 AI 查 OpenReview 文档或换 invitation 写法（如 `-/Blind_Submission` 等）。
- 若成功：确认「这个 invitation 就是我要的会议/年份」，进入第 2 步。

---

## 四、第 2 步：拉取少量数据，打印原始 API 结构

### 目的

不看代码逻辑，先**亲眼看到** API 返回的一条/几条 note 长什么样：有哪些键、值是什么格式（字符串、列表、`{value: ...}` 等）。

### 操作方式

- 用第 1 步确认的 invitation，调用 `get_notes(invitation=..., limit=10)`（或 20）。
- 不要做复杂解析，只做两件事：
  1. **打印每条 note 的 `content` 的所有键**（可合并去重，避免刷屏）；
  2. **选 1～2 条「完整」的 note**，把其 `content` 转成 JSON 打印到终端，或**写入文件**（如 `output/raw_sample_note.json`），方便人和 AI 一起看。

### 建议：脚本 `step2_inspect_raw_notes.py`

- 连接 API，用第 1 步的 invitation，`get_notes(..., limit=10)`。
- 打印：
  - 共取到几条；
  - 所有出现过的 `content` 键名（例如用 `set()` 合并多条 note 的 `content.keys()`）；
  - 选第一条（或第一条非空的），把 `note.id`、`note.content` 写成可读 JSON（去掉或截断过长字段，避免终端爆掉），打印或写入 `output/raw_sample_note.json`。

### 需要「展示的中间结果」

- 终端：条数 + 所有 content 键名。
- 文件或终端：**至少 1 条** note 的完整 content（或主要字段）的 JSON，便于检查：
  - `title` / `abstract` 是直接字符串还是 `{value: "..."}`；
  - `venue` 长什么样（决定后面怎么解析 oral/spotlight/poster）；
  - 是否有 `TLDR`、`primary_area`、`keywords` 等，键名是否与当前 crawl.py 一致。

### 人要做的事

- 打开 `output/raw_sample_note.json`（或看终端），检查：
  - 字段名是否和现有代码里一致（如 `TLDR` vs `tldr`）；
  - venue 的样例值（如 `"NeurIPS 2025 oral"`），心里有数后面用「包含 oral/spotlight/poster」是否足够。
- 把观察到的**不一致**或**特殊点**告诉 AI，例如：
  - 「我们这边是 `tldr` 小写，没有 `TLDR`」；
  - 「venue 是 `Accept (Oral)` 这种格式」。

---

## 五、第 3 步：根据「人眼」结果定字段与解析规则

### 目的

把「API 实际结构」和「我们想要的字段」对齐，写成明确的**字段映射**和 **venue 解析规则**，避免 AI 或你猜错。

### 操作方式（文档化即可，不必先写代码）

在项目里建一个简单「配置」或直接在 .md 里写清楚，例如：

**字段映射表（示例）**

| 我们想要的字段 | API 里可能的键名 | 说明 |
|----------------|------------------|------|
| title | title | 用 get_value 取 value |
| abstract | abstract | 同上 |
| venue | venue | 用 get_value，再交给 parse_category |
| authors | authors | 同上，得到 list |
| tldr | TLDR 或 tldr | 今年实际是哪个就写哪个 |
| primary_area | primary_area | 若今年没有就填空或跳过 |
| … | … | … |

**venue 解析规则（示例）**

- 若 venue 字符串（转小写）包含 `oral` → category = `oral`；
- 否则包含 `spotlight` → `spotlight`；
- 否则包含 `poster` → `poster`；
- 否则 → `submitted`（未接收）。

若某年 venue 变成 `Accept (Oral)`，上述规则仍然适用；若变成 `Track 1` / `Track 2`，就要和 AI 说清楚，改成新规则。

### 需要「展示的中间结果」

- 就是这份**映射表 + venue 规则**（可以写在 `CRAWL_DEBUG_GUIDE.md` 或单独 `FIELD_MAPPING_NeurIPS2024.md`）。
- 人确认后，把该文档或要点发给 AI：「按这个表改 crawl.py / extract_paper_info」。

### 人要做的事

- 对照第 2 步的 raw JSON，把表填完；
- 特别标注「和现有 crawl.py 不一致」的地方，让 AI 只改这些地方，减少误伤。

---

## 六、第 4 步：改代码并只跑「前几条」，打印解析结果

### 目的

按第 3 步的映射和规则改代码（或让 AI 改），但**不要全量跑**，只对前 3～5 条做解析，并把解析结果打印出来，让人确认。

### 操作方式

- 在 `crawl.py` 里（或复制一份 `crawl_debug.py`）：
  - 仍用 `get_notes(..., limit=5)`，不要用 `get_all_notes`；
  - 对每条 note 调用 `extract_paper_info(note)`（或你重命名后的函数）；
  - **不写文件**，而是把得到的 `papers` 列表用 `json.dumps(..., ensure_ascii=False, indent=2)` 打印到终端，或写入 `output/parsed_sample_5.json`。

### 需要「展示的中间结果」

- 终端或文件里能看到 **2～5 条** 解析后的论文，每条包含：title、abstract、category、venue、authors、tldr 等。
- 人检查：
  - category 是否和 venue 一致（例如 venue 里是 oral，category 是否为 oral）；
  - 是否有字段全空、乱码或错位。

### 人要做的事

- 若有不对，直接指出：「第 2 条 category 应该是 spotlight 不是 poster」或「tldr 都是空的，是不是键名错了」；
- AI 根据反馈只改解析逻辑，再跑一次 step4，直到 2～5 条都正确。

---

## 七、第 5 步：全量爬取并保存

### 目的

确认前几步无误后，再对**全量**数据跑一遍：`get_all_notes`，解析，过滤 submitted，排序，保存 JSON/CSV。

### 操作方式

- 恢复或使用「正式」爬虫逻辑：`get_all_notes(invitation=...)`，遍历、解析、过滤、排序，再 `save_to_json` / `save_to_csv`。
- 建议：**先打印简单统计**（总条数、各 category 数量），再写文件；若有进度条或每 N 条打印一次，更好排查中途问题。

### 需要「展示的中间结果」

- 终端：总条数、oral/spotlight/poster 数量、输出文件路径；
- 可选：打开 JSON 前几条再看一眼，确认和 step4 格式一致。

### 人要做的事

- 确认数量是否合理（例如与官网或往年数量级一致）；
- 抽样打开几条记录，确认没有大面积空字段或错位。

---

## 八、和 Cursor（AI）配合时的具体用法

### 8.1 每步都「先跑脚本、再贴结果、再让 AI 改」

- **第 1 步**：让 AI 写 `step1_check_invitation.py`，你运行，把终端输出（或报错）复制给 AI，让 AI 根据结果调 invitation 或查文档。
- **第 2 步**：让 AI 写 `step2_inspect_raw_notes.py`，你运行，把 `output/raw_sample_note.json` 的内容（或关键部分）贴给 AI，并说「你帮我看下 content 里有哪些键，和现有 crawl.py 的 get_value 用到的键是否一致」。
- **第 3 步**：你或 AI 根据第 2 步结果在 .md 里写字段映射表；你确认后，让 AI「按这个表改 extract_paper_info」。
- **第 4 步**：运行改后的脚本（只取 5 条），把 `output/parsed_sample_5.json` 或终端输出贴给 AI，说「你检查下 category 和 venue 是否对应正确」；若有错，指出具体条数，让 AI 只改解析逻辑。
- **第 5 步**：全量跑，把统计结果和（可选）前几条再贴一次，做最后确认。

这样**每一步都有「可粘贴的中间结果」**，人随时可以介入，避免一次性改太多、难以定位问题。

### 8.2 和 AI 对话时可以怎么描述需求

- 「我要爬 NeurIPS 2024，你按 CRAWL_DEBUG_GUIDE 第 1 步帮我写一个检查 invitation 的脚本，运行后我会把终端输出贴给你。」
- 「这是 step2 生成的 raw_sample_note.json 内容：[粘贴]。请对比我们 crawl.py 里的 content.get('...')，列出不一致的字段名。」
- 「我们 2024 的 venue 是 'Accept (Oral)' 这种，请改 parse_category 兼容这种写法，并只跑前 5 条把解析结果打印到 output/parsed_sample_5.json。」

### 8.3 建议在项目里保留的「调试用」文件

- `step1_check_invitation.py`：检查会议 ID / invitation；
- `step2_inspect_raw_notes.py`：拉少量 note、打 raw JSON；
- `output/raw_sample_note.json`：第 2 步产出，供人和 AI 看；
- `output/parsed_sample_5.json`：第 4 步产出，供人核对解析；
- 本文件 `CRAWL_DEBUG_GUIDE.md`：流程说明 + 每步「要展示什么、人要看什么」。

正式爬取时仍用 `crawl.py`；换会议/年份时，从第 1 步重新走一遍即可。

---

## 九、小结表：每步输出与人的动作

| 步骤 | 脚本/操作 | 要展示的中间结果 | 人要做的事 |
|------|-----------|------------------|------------|
| 1 | 检查 invitation | 终端：venue_id、invitation、是否取到 1 条、content 键名 | 确认 invitation 正确或把报错贴给 AI |
| 2 | 拉 10 条 raw note | 所有 content 键名 + 1 条完整 content 的 JSON（文件/终端） | 看字段名、venue 格式，把不一致告诉 AI |
| 3 | 不跑脚本，写文档 | 字段映射表 + venue 解析规则 | 确认表与规则，让 AI 按此改代码 |
| 4 | 只解析前 5 条 | 2～5 条解析后的 JSON（文件/终端） | 核对 category、字段是否对，不对就指出让 AI 改 |
| 5 | 全量爬取 | 终端统计 + 输出文件路径 | 确认数量与抽样内容 |

按这个流程，即使没有爬虫经验，也可以靠「每步展示中间结果 + 人看一眼再指导」和 AI 一起把不同年份/会议的 OpenReview 爬虫稳妥地定制好。
