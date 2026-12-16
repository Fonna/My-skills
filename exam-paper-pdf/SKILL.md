---
name: exam-paper-pdf
description: 【试卷整理与PDF制作】把微信公众号文章（或本地图片目录）中的试卷/练习图片整理成 PDF。支持抓取原文 /0 高清原图、双指纹判重（pHash 抓同图转载 + OCR SimHash 抓重拍改版，避免跨公众号重复制作）、按需倾斜校正、区分试题与答案分别出两个 PDF、或全部拼成单文档；文件名称优先使用卷内/图内正式名称。触发词：试卷整理、试卷PDF、公众号试卷、试卷判重、试卷去重、题目和答案分开、图片转PDF、拼接PDF、试题PDF、答案PDF、mp.weixin.qq.com、试卷制作、整理成pdf。
---

# 试卷整理与 PDF 制作

把「正文由图片堆叠」的公众号文章（教辅 / 试卷 / 练习册）或本地图片目录，整理成可打印 / 可存档的 PDF。典型产出：试题 PDF + 答案 PDF 两个文档 + 原图归档。

## 适用场景

- 用户发来 `https://mp.weixin.qq.com/s/xxxx`，要求「把试卷和答案分开做成 PDF」。
- 用户给一个本地图片目录，要求「拼成 PDF / 试题答案分开」。
- 图片可能来自拍照，存在倾斜，需要先校正。

## 输出命名规则（重要）

- **优先使用卷内 / 图内正式名称**作为 PDF 文件名（例如卷首写「2026 学年第一学期质量监控 高三数学试卷」就用它，答案卷首写「金山区一模试卷难题解析」就用它）。
- **只有卷内没有名称时**，才用公众号文章标题中的试卷名称。
- 不要自动追加 `-题目` / `-答案` 后缀；名称本身已能区分时保持原样。只有确实同名时，才用 `（试题）` / `（答案）` 之类的后缀区分。

## 工作流程

### 第 1 步：抓取并下载高清原图（公众号来源）

```bash
uv run --with pillow python "C:/Users/YQN/.workbuddy/skills/exam-paper-pdf/scripts/fetch_images.py" \
  --url "<公众号链接>" --outdir "<绝对路径，如 C:/Users/YQN/Desktop/试卷整理/工作目录>"
```

- 脚本已内置：桌面 UA + Referer（防 403）、`data-src` 提取去重保序、`/640` → `/0` 拿原图、失败降级原链接、重试。
- 产出：`<outdir>/images/img_01.jpg`…（按原文顺序）、`manifest.json`、`report.txt`。
- 若用户给的是**本地图片目录**，跳过此步，直接进入第 2 步，把图片目录当作 `images/`（命名为 `img_01.jpg` 等，或改脚本中的匹配规则）。

### 第 2 步：逐张查看图片，确定分组与正式名称（必须人工/多模态判断）

用 Read 工具逐张查看 `images/img_NN.jpg`，记录：

1. **分组边界**：哪些序号是试题、哪些是答案/解析（找卷首标题、页脚「第 N 页 共 M 页」、解析小标题作为分界）。
2. **正式名称**：试卷卷首的完整名称、答案卷首的完整名称（按上面的命名规则）。
3. 若答案只是「难题解析」而非全卷答案，交付时明确提醒用户。

### 第 3 步：双指纹判重（下载后、制作前必做）

用户会从不同公众号制作文档，同名不同卷、同卷不同名都很常见。**别比名字，比内容**。用 pHash + OCR SimHash 双轨比对全局指纹库，疑似重复时**暂停等用户确认，不替用户拍板**。

```bash
# 查重（role 用 question 或 answer，按卷首页图比对）
uv run --with pillow --with imagehash --with rapidocr_onnxruntime python "C:/Users/YQN/.workbuddy/skills/exam-paper-pdf/scripts/dedupe.py" \
  check --image "<images/img_01.jpg>" --role question

# 确认是新卷后入库（试题与答案分别建指纹，绝不揉成一个签名）
uv run --with pillow --with imagehash --with rapidocr_onnxruntime python "C:/Users/YQN/.workbuddy/skills/exam-paper-pdf/scripts/dedupe.py" \
  add --image "<images/img_01.jpg>" --role question \
  --name "<卷内正式名>" --source "<公众号名>" --title "<文章标题>"
```

- 指纹库默认在 skill 目录 `data/fingerprints.json`（全局共享，跨公众号/跨工作目录通用），可用 `--db` 覆盖。
- 判定阈值（64 位汉明距离）：pHash ≤5 重复 / 6–15 灰区 / >15 不同；SimHash ≤3 重复 / 4–6 灰区 / >6 不同。
- `check` 返回码：**0 = 新卷可继续；2 = 疑似重复或灰区，必须暂停**，把疑似对应的正式名、来源公众号、文章标题和相似度报给用户，由其决定跳过还是继续。
- **标题与公众号名只作溯源存库，不参与判重**——名字不可靠，正是这条要解决的问题。
- 两条轨道互为兜底：同图转载靠 pHash（抗压缩缩放），重拍/改版靠 SimHash（抗像素变化）；SimHash 只取中文词组 + 数字 + 锚点，公式/英文不参与（OCR 不稳）。
- 若尚未建库或库为空，`check` 返回 0（新卷），制作完成后用 `add` 建档，供日后比对。

### 第 4 步：倾斜校正（可选，拍照图才需要）

```bash
uv run --with pillow --with opencv-python-headless python "C:/Users/YQN/.workbuddy/skills/exam-paper-pdf/scripts/fix_skew.py" \
  "<图片目录>" "<输出目录，如 images_deskewed>" --threshold 0.5
```

- 原理：Canny 边缘 + 霍夫直线取文字行角度中位数，超阈值才旋转（画布扩展、白底、双三次插值），再自动裁白边；未超阈值原样复制，避免无谓插值损失。
- 判断是否需要：先跑一次脚本看输出的角度。中位角度接近 0°（如 < 0.5°）说明本来就是正的，**不要校正**。
- 若校正过，后续 PDF 用校正后的目录。

### 第 5 步：生成 PDF

**双文档（试题 + 答案）：**

```bash
uv run --with img2pdf python "C:/Users/YQN/.workbuddy/skills/exam-paper-pdf/scripts/make_pdfs.py" \
  --outdir "<目录>" \
  --q-name "<试题正式名>" --a-name "<答案正式名>" \
  --questions 1,2,3,4 --answers 5,6,7
```

**单文档（全部图片拼一个 PDF）：**

```bash
uv run --with img2pdf python "C:/Users/YQN/.workbuddy/skills/exam-paper-pdf/scripts/make_pdfs.py" \
  --outdir "<目录>" --single-name "<正式名>" --all
```

**打印版（A4 contain 居中，适合打印）：** 在上面命令后加 `--mode printable`；需要 `uv run --with reportlab --with pillow`。

- 默认 `mode=lossless`：img2pdf 无损封装，保留 JPEG 原始字节，清晰度最高；页宽约 A4，按原图比例。
- `--mode printable`：reportlab A4 竖版 contain 等比居中，留白不裁切。
- 图片文件名约定 `img_NN.jpg`，序号从 1 开始。

### 第 6 步：验证与交付

- 用 `pypdf` 或直接查看确认页数、页面尺寸正确。
- 确认是新卷的，在第 3 步已用 `add` 入库；若当时跳过了，交付后补建。
- 向用户展示两个 PDF，说明页数、图片数、命名来源、判重结论。
- 若答案不全（如只是难题解析），明确说明覆盖范围。
- 原图目录保留，方便用户自查或重新排版。

## 关键技术点（排查时参考）

- 公众号图片在 `data-src`（懒加载），不在 `src`；链接含 `&amp;` 需解码；`#imgIndex=N` 片段要去掉。
- 微信图床 URL 中 `/640` 是尺寸段，改成 `/0` 可拿到更大原图（实测 1080px → 1280px）；`/2000` 会 400。
- 下载必须带浏览器 UA + `Referer: https://mp.weixin.qq.com/`，否则 403。
- 图片格式按魔数判断，不信任 URL 后缀。
- 无损 PDF 用 img2pdf 直接封装 JPEG；reportlab 的 `drawImage` 会重编码，故仅用于打印版。
- 判重 SimHash 用 `hashlib.sha256` 生成摘要保证 64 位均匀；直接用整数取模会产生位偏置导致误判。题号/分值等数字是关键区分信号，必须纳入 token。
- Python 一律用 uv 管理环境（`uv run --with ...`），不要建固定 venv。

## 资源

- `scripts/fetch_images.py`：抓文章 → 提取图片 → 下载 /0 原图 → manifest/report。
- `scripts/dedupe.py`：双指纹判重（check / add / build），全局库 `data/fingerprints.json`。
- `scripts/fix_skew.py`：倾斜检测 + 校正 + 裁白边。
- `scripts/make_pdfs.py`：图片分组生成 PDF（无损 / 打印两种模式）。
