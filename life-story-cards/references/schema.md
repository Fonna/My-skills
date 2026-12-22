# spec 字段说明

一份 spec 是一个 JSON 文件：顶层信息（`person` / `theme` / `meta`）+ 人生阶段（`phases`）+ 页面（`pages`）+ 可选发布文案（`publish`）。完整示例见 `examples/yuan-longping/spec.json`。

时间一律写成带小数的年份：9 月 7 日 ≈ `1930.68`（当年的第 250 天 ÷ 365），5 月 22 日 ≈ `2021.39`。

## 顶层

| 字段 | 必填 | 说明 |
|---|---|---|
| `person` | 是 | 人物名，只做记录（封面名字默认取它） |
| `theme` | 否 | `ink`（默认，墨白朱红）/ `night`（夜蓝琥珀）/ `rose`（胭脂灰调）/ `forest`（松烟绿） |
| `meta` | 是 | 见下表 |
| `phases` | 是 | 人生阶段，3~5 个 |
| `pages` | 是 | 页面列表，4~18 页（建议 12~18） |
| `publish` | 否 | 小红书发布文案 |
| `forbid` | 否 | 禁用词数组，出现在生成结果里会报错 |
| `ai` | 否 | AI 插画说明 `{model, generated_at, prompt_dir, note}`，用于生成 `manifest.md` |

### meta

| 字段 | 必填 | 说明 |
|---|---|---|
| `birth` | 是 | 出生时间（十进制年份） |
| `end` | 是 | 结束时间：健在的人写当前时间，已故的人写去世时间 |
| `ongoing` | 否 | `true` 表示还在路上，封面时间范围显示「至今」 |
| `life_line` | 否 | 一句话主线，封面 hook 默认取它 |
| `route` | 否 | 走过的地方数组，封面底部显示「北京 → 重庆 → …」 |
| `sources` | 否 | 资料来源，结尾页默认取它 |
| `max_hanzi` | 否 | 事件页汉字上限，默认 100（>100 提醒，>115 报错） |

### phases[]

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | 是 | 唯一标识，章节页用 `phase` 引用 |
| `name` | 是 | 阶段名，2~6 字，会出现在页头、封面色带和章节页 |
| `to` | 是 | 阶段结束时间；最后一个阶段的 `to` 必须 ≥ `meta.end` |
| `code` | 否 | 备用短字，默认取名字第一个字 |
| `color` | 否 | 阶段颜色（hex）；不写按主题调色板依次分配 |

`from` 自动推导：第一段从 `meta.birth` 开始，后面每段从上一段的 `to` 开始。

## 页面 `pages[]`

所有页面都能写 `type`。第一页必须是 `cover`，最后一页必须是 `ending`。

### 1. `cover` 封面

| 字段 | 说明 |
|---|---|
| `subtitle` | 一句话定位（默认「的一生」），显示在顶部：`{subtitle} · 1930—2021` |
| `hook` | 封面大字下面的一句话（默认取 `meta.life_line`） |
| `news` | 新闻由头 `{date, text}`，如 `{"date": "2021.05.22", "text": "袁隆平在长沙逝世，享年 91 岁"}` |
| `count` | 右侧大数字 `{value, unit, label}`；不写按生卒年差自动算 |
| `route` | 覆盖 `meta.route` 的地点路线 |
| `name` | 覆盖 `person` 的封面姓名 |
| `image` | 封面插画 `{src, alt?, height?, caption?, ai_generated?, ai_label?}`；`src` 为相对 spec 目录的图片路径，`height` 默认 420；`ai_generated: true` 时右上角显示「AI 生成」角标 |

### 2. `chapter` 章节页

| 字段 | 说明 |
|---|---|
| `phase` | 必填，对应 `phases[].id`；整页使用该阶段颜色 |
| `title` | 覆盖阶段名 |
| `kicker` | 顶部年代行，默认 `1930—1953 · 0—22 岁` |
| `lines` | 两行短句数组（每行 ≤22 字） |
| `cols` | 生命格子列数，默认 14 |
| `grid_note` | 格子下方说明，支持 `{n}`（这段年数）、`{from}`、`{to}` |

### 3. `event` 事件页

| 字段 | 必填 | 说明 |
|---|---|---|
| `at` | 是 | 这一页讲到哪一年，决定阶段颜色与年龄 |
| `title` | 是 | 事件标题，6~10 字最佳（>11 自动缩小） |
| `lead` | 否 | 标题下面一行导语（≤24 字） |
| `era` | 否 | 页头右侧的年代文字，默认按 `at` 取整 |
| `age` | 否 | 覆盖自动计算的年龄 |
| `blocks` | 是 | 内容块数组，至少 1 个 |

### 4. `quote` 整页引语

| 字段 | 说明 |
|---|---|
| `text` | 引语正文；≤24 字用 70px，≤44 字用 58px，更长用 48px |
| `by` | 署名，如「袁隆平」 |
| `note` | 补充出处或说明（可选） |
| `at` | 可选，影响强调色取哪个阶段 |

### 5. `ending` 结尾页

| 字段 | 说明 |
|---|---|
| `title` | 结尾标题（4~6 字） |
| `closing` | 一句话或数组（1~2 行） |
| `stats` | 3 个数字 `[{num, unit, label}]` |
| `facts` | 档案行 `[{label, value}]`（生于 / 逝于 / 身份 等，3~4 行） |
| `sources` | 资料来源，覆盖 `meta.sources` |

## 内容块 `blocks[]`

事件页里从上往下排列，间距 28px。每个块写 `type`。

| 块 | 用途 | 字段 |
|---|---|---|
| `stat` | 1~3 个大数字卡片 | `items[{num, unit?, label}]` |
| `timeline` | 带年份的事件条目 | `items[{year?, title, lines?}]` |
| `text` | 几行正文 | `lines[]` 或 `text` |
| `bullets` | 带方点的列表 | `items[]`（字符串） |
| `chips` | 一排标签 | `items[]`（字符串） |
| `quote` | 小引用块 | `text`、`by?` |
| `life_grid` | 一格一年的生命格子 | `from`、`to`、`start?`、`end?`、`cols?`、`label?`、`note?` |
| `calendar` | 逐格划掉的日子 | `total`、`done?`、`hot?`、`cols?`、`label?`、`note?` |
| `bars` | 竖柱图 | `items[{label, value, text?}]`、`title?`、`sub?`、`height?`（默认 300）、`max?`、`focus?` |
| `compare` | 横条对比 | `items[{label, value, text?}]`、`title?`、`sub?`、`max?`、`focus?` |
| `scale` | 数量级阶梯（对数条） | `items[{label, value, text?}]`、`title?`、`sub?`、`min?`、`max?`、`note?` |
| `curve` | 走势线图 | `points[[x, y]]`、`marks[{i, text, dy?}]`、`title?`、`sub?`、`height?`（默认 320）、`note?` |
| `people` | 几个人并排 | `items[{name, note?}]` |
| `icons` | 一排图标 | `items[{icon, label}]`（见下方图标清单） |
| `image` | 本地图片（自动转 base64） | `src`（相对 spec 目录）、`alt?`、`height?`（默认 380）、`caption?`、`ai_generated?`、`ai_label?` |
| `spacer` | 空一段 | `h`（像素，1~600） |

所有文本字段都支持 `**重点**` 标注加粗。

`image` 块和 `cover.image` 支持 AI 生成标识：写 `"ai_generated": true` 后，图片右上角会显示「AI 生成」角标（默认文案，可用 `ai_label` 改写）；`render.py` 会自动生成 `manifest.md` 逐页列出 AI 资产，并在 `publish.md` 末尾追加插画说明。AI 插画不要包含可辨认的真实人物肖像。

### 图标清单

`sprout`（新芽）· `grain`（稻穗）· `book`（书）· `flask`（烧瓶）· `medal`（奖章）· `globe`（地球）· `heart`（心）· `sun`（太阳）· `mountain`（山）· `users`（人群）· `music`（音符）· `star`（星）· `calendar`（日历）· `field`（田）· `award`（奖牌）· `drop`（水滴）· `flag`（旗）

## 发布文案 `publish`

| 字段 | 说明 |
|---|---|
| `title` | 小红书标题，≤20 字（超出报错） |
| `body` | 正文，≤1000 字 |
| `tags` | 话题标签数组，建议 4~6 个，如 `["#袁隆平", "#杂交水稻"]` |

`render.py` 会把它写成 `out/publish.md`。写法建议见 `publish.md`。
