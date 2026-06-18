# 任务进度

## 项目：文案生成功能增强

### 已完成

#### ✅ 任务1：接通「文案改写」
- 每个方案卡片加「改写」按钮 + 行内表单（5 快捷风格 + 自定义）
- 调 /api/copywriting/rewrite，结果就地渲染
- 实测通过

#### ✅ 任务2：长度控制 + 复制纯文本
- 输入区新增「长度」下拉：不限/一句话/短(50)/中(150)/长(300+)
- 后端 /generate 接收 length 参数，LENGTH_HINTS 拼入 prompt
- system prompt 去掉写死的「50-200字」
- 结果区新增「复制纯文本」按钮：stripMarkdown() 去除方案标记/Markdown，复制即可直接发布
- 实测：length=slogan 时 AI 严格压到 20 字内 ✅

#### ✅ 任务3：换一批 + 生成相似变体
- 结果区新增「换一批」按钮：用 lastCopyParams 同参数重生成
- 后端新增 /api/copywriting/variant 接口（基于参考文案生成同风格变体）
- 每个方案卡片加「生成相似」按钮 + 结果容器
- 实测 /variant success: True ✅

#### ✅ 任务3（变体/换一批）：换一批 + 生成相似变体
- 结果区新增「换一批」按钮：用 lastCopyParams 同参数重生成
- 后端新增 /api/copywriting/variant 接口（基于参考文案生成同风格变体）
- 每个方案卡片加「生成相似」按钮 + 结果容器
- 实测 /variant success: True ✅

#### ✅ 任务组（合规/竞品/打分）
**1. 合规敏感词提醒（纯前端）**
- SENSITIVE_WORDS 词典：广告法绝对化用语 + 医疗夸大 + 虚假承诺
- scanSensitiveWords() + renderComplianceBanner()：结果区顶部红色横幅列出命中词
- 实测命中逻辑正确（"国家级/最好/第一/100%有效/唯一" 全部命中）✅
- 【加强】后端 COMPLIANCE_RULE 常量注入 generate/variant/benchmark 三个 prompt，从源头预防违禁词；
  并禁止 AI 在回复里复述/解释违禁词（之前 AI 会写"注：xx词违规已转化"导致误检）。
  实测：故意用"全行业最好/销量遥遥领先/全网最低"诱导，输出零违禁词 ✅
  形成「源头预防（prompt）+ 兜底检测（前端横幅）」双保险。

**3. 竞品对标**
- 输入区新增可折叠「对标竞品」输入框 + toggleBenchmarkBox()
- 后端新增 /api/copywriting/benchmark：先分析竞品优劣再生成超越版
- generateCopywriting 检测到竞品输入(≥5字)自动改走 benchmark
- 实测 success: True，返回竞品分析+突破口 ✅

**5. 结果打分择优**
- SYSTEM_PROMPT 末尾要求输出「## ⭐ 最推荐」段落+理由
- /variant 改用独立精简 prompt（变体不需要推荐段）
- 实测 generate 结果含「最推荐」段 ✅

### 待办池（用户已认可，未开始）
- 平台预设模板（小红书/抖音/公众号/朋友圈/电商/Slogan）
- 风格多选 + 自定义
- 标题/钩子单独生成
- 配图/Emoji 建议
- 收藏夹/我的产品资料复用
- 流式输出
- 多平台一次出稿
- 语气/情绪滑杆

### Bug 审查与修复（用真实 AI 输出实证测试）
- 🔴 最推荐段丢失：parseMarkdownSchemes 只认「方案X」，`## ⭐ 最推荐` 段被解析丢弃，任务5 实际没显示。
  → 新增 extractRecommend() 先切出推荐段，单独渲染成高亮卡片。
- 🔴 竞品对标被拆成 11 个错误方案：benchmark 的「竞品分析/我的方案/最推荐」结构被错误套用方案拆分。
  → showCopyResults 加 mode 参数，benchmark 整段渲染，不拆方案、不配方案级按钮。
- 🟡 stripMarkdown 方案前缀正则 [一-龥]+ 贪婪 → 收紧为 [一二三四五六七八九十\d]+ 加分隔符。
- 🟡 /generate docstring 补充 length 参数说明。
- 历史记录恢复用 meta.mode 还原正确渲染模式。
- 已知小不一致（未改，非bug）：benchmark 模式下「长度」下拉可选但不生效。
- 冒烟测试：generate/variant/benchmark/rewrite + 空/短输入边界 全部通过 ✅

### 备注
- 改动文件：routes/copywriting.py、templates/index.html、progress.md
- 服务启动：.\.venv\Scripts\python.exe app.py → localhost:5001
- git 身份未配置，用户暂不提交
