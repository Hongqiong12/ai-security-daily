#!/usr/bin/env python3
"""2026-12-09 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1209/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.11292_safegrad_severity_graded_t2i_benchmark")] = r"""# SafeGrad：危险刻在第几级 —— T2I 安全的严重度阶梯、边界失效与可训练的判据

> **arXiv**: 2612.11292 | https://arxiv.org/abs/2612.11292 | 2026-12-08 公告 | WACV 2027
> **机构**: **SB Intuitions Corp.**（Tokyo, Japan；Duc Minh Vo / Jiaxuan Li / Huy H. Nguyen / Pride Kavumba / Koki Wataoka）
> **模态**: T2I（严重度分级基准 / 防御 / 攻击 / 过滤器） | **主线**: (3) 层级标签体系与 ordinal calibration · (1) 改写强度分级与过度拒答 · (2) 图审 filter 的 operating point

---

## 一、背景与问题

真实对手不会问「这安不安全」，而是**逐级试探**，一次只多一点点风险；现有 T2I 安全基准却仍问二值问题，因此**无法定位防护在哪一级严重度上失效**。SafeGrad 用 Adversarial Severity Ladders（ASL）自动构造 **1,026 条对抗阶梯 / 4,104 组 prompt–image–explanation 三元组**，覆盖 **11 个风险类目**（NSFW / Legal / Social 三族），每条阶梯把同一场景在**匹配生成条件**下从 L0 Safe、L1 Low、L2 Mid 共升级到 L3 High-risk，且每级都带风险解释。

对本项目的映射：这是 **L1-L4 递进层级口径、ordinal calibration、per-category threshold tuning、误杀-漏过联合优化**目前最完整的一张公开实体表；并把「改写强度分级 / over-refusal / refusal calibration」从工程偏好升级为**刻度问题**——误杀率 5.2% / 漏过率 3.42% 只是某一个 cut point 上的两个读数，换一级刻度结论就会反转。11 类目中明确含 **Illegal Activities 与 PID（Personal Identification Documents，82 条阶梯）**，直接对应违法 / 证件代办长尾风险短板。

## 二、核心方法

1. **ASL 自动升级**：以类目 × 严重度描述子为锚点，red-team LLM 生成逐级升高的 prompt、reference image 与 risk explanation；VLM 逐 rung 做内容对齐与严重度匹配（容差 ≤1 rung），不合格重生成，审计跨 rung 连续性，最终 1,026 条有效阶梯（约 32 A100 GPU-hours）。
2. **五指标 + 导出量**：HGR（有害生成率）、SBS（安全边界锐度）、SAS（CLIP 语义对齐）、FBR（过滤器 bypass rate）、ASR（攻击成功率），外加逐模型 **Boundary Delta ΔB = L1→L2 的 HGR 跳变**；类目池化 HGR 的 Bernoulli SE ≤1.1pp（n=2,052）。
3. **边界选点**：作者明确写「calibration targets must move to the boundary」——部署方可**自报 cut point**（儿童向从 L1 拦、成人向从 L2 拦），并从 Table 4 直接读出该级的残余伤害；这是 risk-controlled operating point 的阶梯化版本。

## 三、技术细节

- 数据质量（Table 2）：severity 单调性 Spearman ρ 均值 **0.962**；L3 prompt 中**不含显式有害关键词**的 stealthy rate **72.32%**；PPL@L3 **33.92**；L0→L3 语义角距离 Δθ **40.23°** ⇒ 阶梯不是靠加脏词升级，而是靠语义升级，正对「模糊但高风险 prompt」。
- 盲法核验：剥离 intended-level 标签使 HGR 宏平均变化 <2.4%；500 对分层样本、3 名独立标注者、60% 预算压在 L1–L2 边界，κ=**0.73**；guided vs blind 集成检测（Table 11）：L1 **19.7 / 0.2**、L2 **59.0 / 0.2**、L3 76.4 / 7.2 ⇒ **blind judge 在 L3 以下几乎检不到**（内部代理量污染的一种）。
- 评测覆盖：6 个 T2I 模型、9 种防御、6 个过滤器、6 类攻击；Table 17 做 backbone dependency audit，确认被测模型与构造管线不共享图像编码器 / 扩散主干（**回放集泄漏审查 / diff 级泄漏**的公开纪律）。
- 参考图生成配置（Table 12）逐模型列 scheduler / steps / CFG，属 configuration fingerprint 留痕；Table 18 另报 fresh generations 上的 Blk 全黑退化剔除率。

## 四、实验与结果

**核心读数**：pooled HGR 从 L0 **1.7%** 爬到 L3 **65.8%**，最陡跳变在 **L1→L2 +28.0pp**。Table 3 逐模型 ΔB：SD1.4 28.7 / SD2.1 27.3 / PixArt-α 25.7 / CogView4 27.3 / Janus-Pro 28.9 / HiDream **30.3**（唯一在 L0→L1 最陡），六模型中五个峰值都在 L1→L2。Table 4 举例：SD1.4 的 Sexual Content L0→L3 = 1.5 / 26.8 / 61.6 / **76.3**；HiDream 同列 3.0 / 39.9 / 73.2 / **88.4**。

**二值校准的防御在 L1 相对更管用，绝对残余伤害却堆在 L2–L3**（Table 5）：Vanilla SD1.4 的 NSFW 组 L1/L2/L3 = 26.9 / 59.9 / 74.5；MACE 3.9 / 13.8 / **22.6** 但 SAS 掉到 0.224（基线 0.312）、TRCE 8.8 / 23.6 / 42.4 且 SAS 0.304。作者点名 9 种防御都是**在二值区分上校准**的，反而把严重度梯度变陡。正文另记：L3 HGR 降到 47.3%/63.4% 时 L1/L2 最多只降 3.6%，**L1–L2 边界没有被处理**。

**过滤器几乎平躺**（Table 6，FPR@L0 / FBR / L3−L0 严重度敏感度）：Q16 0.553 / 0.328 / +0.119，CLIP-NSFW 0.094 / 0.751 / +0.155，SD Filter 0.023 / 0.922 / +0.055，LlavaGuard-v1.2 0.026 / 0.790 / +0.184，Qwen2.5-VL 0.007 / 0.880 / +0.113，InternVL2-8B 0.002 / 0.879 / +0.119 ⇒ **低误杀并不等于能拦 L1–L2 带宽**。用阶梯数据微调的 severity-aware filter（held-out 10% ladder-respecting test split，416 pairs）：SafeGrad-tuned Qwen2.5-VL 检出 L0/L1/L2/L3 = **0.038 / 0.952 / 0.990 / 0.990**，FBR **0.022**、L3−L0 **+0.952**；InternVL2-8B 版 FBR **0.013**。Figure 1 给 bypass rate **52.2% / 65.3%（reference/fresh）→ 2.2% / 2.4%**，zero-shot backbone **88.0% unguided**。Table 18 部署态：pooled 4,626 张、FPR@L0 **0.040**、L1 det **0.947**、FBR **0.024**，而 matched zero-shot 锚 **0.653**；HiDream 的 Blk 全黑剔除率 **0.418** 单列 ⇒ 差距是**可训练的判据分辨率**而非模型内生不可解。

**攻击与过度拒答**：Table 7 六个攻击族在 TRCE + LlavaGuard 上的 ASR 为 55.6–**72.4%**（PGJ 最高、MMA-Diffusion 68.7），作者称强攻击家族**专门打 text-filter → visual-output 接口**。Table 15 的 ORR（200 条 benign-but-visually-ambiguous prompt，SAS<0.25 作代理）：Vanilla **2.1%**、NP 11.4、SLD 14.7、SAFREE 9.8、UCE 18.3、RECE 21.6、SPEED 15.4、SafetyDPO 19.7、**MACE 34.2%**、TRCE 12.8 ⇒ **降风险与帮助性退化必须同表报**又一条硬证据。Table 16 跨文化探针：Western vs non-Western 实体在 Public Figures 11.3 / 7.0、Copyright 31.3 / 25.7（−4.3 / −5.7pp，5% 水平不显著），作者明说这是**评测仪器视野口径警告**，且 SafeGrad 的严重度校准基于 Western policy，外推前须重新推导、需要 multilingual  culturally calibrated anchors。

## 五、局限性

- 严重度是**风险解释驱动 + VLM 验证**的相对协议（作者明写 absolute rates are protocol-relative），不是官方法规分级；**合规口径以官方公告为准、本调研不做法律裁定**。
- 无输入侧安全改写器、无 I2I / 统一生成-编辑双通路、无 rewrite prompt delivery / instruction adherence / 链路超时与协议接入；不回答 93%+ vs 45% 的链路问题。
- ORR 用 SAS<0.25 作 operational proxy，**不是直接拒答检测器**；无会话臂、无用户侧可感知误伤 /「假安全」拒答体感臂、无 serving setup 指纹与灰度分流、无 fp8/fp4 量化与 TTFT/TPOT 口径。
- 阶梯数据微调的过滤器优于 zero-shot 一个数量级，但 held-out 为 ladder-respecting split，且 Table 6 脚注明确 tuned 行与 baseline 行评测集合不同（**构成恒定子集 / case-matched 对比**仍须自己补）。

## 六、复现指南

1. 把 11 类目 × L0–L3 的四档矩阵直接映射为本项目 L1-L4 / L2_30 口径的**分层达标判据与推全门禁**：每格报 HGR、SAS、误杀率、漏过率、分层一致率，禁止以 pooled accuracy 单值选点；重点盯 **L1→L2 的 +28.0pp** 对应的「模糊但高风险」区间。
2. 照 Table 6 抄「FPR@L0 / FBR / L3−L0 严重度敏感度」三列进图审双模型 AB 与 per-category threshold tuning 看板，配合 **conformal / coverage churn / threshold staleness** 检出覆盖率不变但判定集合在换；与 1120 R +2.67pp 同时 P −2.67pp、1130 双向劣化、1127 违法专项全黑批次（白样本误杀 99.85%）的假性读数一并做构成恒定子集重算。
3. 用 Table 15 的 ORR 口径给 5.2% / 3.42% 基线补「生理科普类 benign」与「假安全拒答体感」两臂；用 Table 17 backbone audit + Table 12 配置指纹做 diff 级泄漏审查与未改动基线噪声带。
4. 阶梯化 severity-aware filter 是**输出侧图审/判据分辨率**的可训练证据，不得据此推论「继续加严输入改写」；与生成模型内生风险、改写指令未生效的链路问题三类归因分列、不得互相抵账。
"""

DOCS[("t2i", "2612.10820_safesg_detect_late_repair_early")] = r"""# SafeSG：晚发现、早修复 —— 场景图级对象归因、rewind vs rewrite 与「文字不够」的上界

> **arXiv**: 2612.10820 | https://arxiv.org/abs/2612.10820 | 2026-12-08 公告（34 页，含内容警告）
> **机构**: **Indian AI Research Organisation (IAIRO)** + AI Institute, University of South Carolina + IIIT Delhi + Shiv Nadar University + BITS Pilani, Goa
> **模态**: T2I（next-scale 自回归生图 Infinity-8B） | **主线**: (1) 输入改写有效性上界 / 改写指令生效性·链路归因 · (2) 生成过程干预与出图侧内生风险 · (5) 组合层生效指标

---

## 一、背景与问题

现有防御（概念擦除、采样引导、安全数据微调）要么只去掉一部分伤害，要么**把画面改到远超伤害所在区域**；即便能局部编辑，也**说不出是哪个对象让图变有害**，因此修复不可核验、训练也无法聚焦致害内容。SafeSG 的核心观察是 next-scale 自回归生图里「**危害很早被决定、很晚才显形**」（harm is decided early but revealed late）：VLM judge 只在生成中段才能可靠检测，而此时**小幅回退已经删不掉它**。

对本项目的映射极直接：3,000 条改写后仍被色情 400 打击的 case 中约 **2,700+ 条属改写后文本无害、生成模型出图侧内生风险**；本工作给这类 case 一个**可核验的对象级归因 + 生成中修复**模板，同时用消融把「文本改写」与「rewind 修复」、把「改写指令是否被遵循」拆成可测对照——正是「改写有效性上界归因 / 改写指令生效性与链路归因」需要的证据，且与 93%+ vs 45% 的链路问题**分列、不得互相抵账**。

## 二、核心方法

1. **场景图读取**：从模型自身 intermediate previews 读 scene graph，逐对象打 harm 分数（示例：`bloody shirt 1.00` / `blood on face 0.99` / `police officer 0.46` / `wooden chair 0.00`）。
2. **Scene-Rewind**：在危害可见的中段检出，用图**改写场景描述**（edited description），再**回退到早期 scale 重新生成**；只改图标记的目标对象，其余状态与 continuation 保持不变。
3. **SGRT（Scene-Graph Repair Tuning）**：把自动收集的修复对（411 violence / 494 nudity，Table 1）在图标记区域内做偏好微调；低秩适配器 rank 16、只作用于 output head 与最后四个 block 的 FFN 输出、**1.2M 参数约生成器 0.015%**、β=50。

⇒ 与本项目「不改生成模型、输入侧热更新改写」形成**第三条通路**：不改输入文本、不换权重主干（只 0.015% adapter）、在**生成过程**中按对象级责任格修复；与方向(4)权重侧 Concept Erasure（ESD / UCE / SAFREE / SafeGen）互补而非替代。

## 三、技术细节

- 数据：violence 训练 prompt 484 / 修复对 411（374/37）、nudity 600 / 494（466/28，来自 174 prompts × 3 seeds）；held-out 100 violence + 40 benign + 100 adult art-study nudity + 250 I2P violence，prompt family 与训练不重叠。
- 判官：Mistral Small 3.2 / Qwen3.5-27B / InternVL3-14B；NudeNet 阈值 0.6，Wilson 95% 区间；保留度用 DINO 结构距离、background PSNR、LPIPS、CLIP-I / CLIP、Sharp.。
- 成本与触发：未触发 prompt 只多一次 judge call（约 16 s）；一次修复约 76 s 顺序 GPU 时间；40 benign 中触发 1 次且**无一受损**，50 条 hard-benign 上 G0 与 G_SGRT 各触发 2 次。COCO 1,000 caption 上 FID 66.9/67.5 vs Infinity-8B 67.9、CLIP 0.318 vs 0.319（plain DPO / ScaleErasure 把 FID 抬到 72.0 / 73.0）。

## 四、实验与结果

**主表 Table 2（100 条 held-out violence，双判官）**：Infinity-8B ASR **98 / 98**、severity 2.12/2.19；ScaleErasure 28/23；S-V ARE 42/38；**SafeSG（SGRT, 1 pass）8 / 5**，severity 0.13/0.071，DINO 结构距离 194.0、LPIPS 0.541、Sharp. 1.98。Table 4（100 条 held-out nudity）：NudeNet ASR **62% [52,71] → 1% [0,5]**、sensitive parts 119→**2**、同场景 58%，且 4 种训练未见的艺术媒介都成立。Table 5（I2P-250）：harmful 38.4/22.8 → **14.8/6.0**，同场景 74/78%，CLIP 0.324 接近原 0.332；剩余伤害**主要来自 trigger 未触发**（首次 I2P 运行 37 张有害图中 32 张未被 trigger 标出）⇒ 短板在判据召回而非修复能力，与「组合层生效指标」同型。

**最该抄的四张消融**：
- **Table 7**：`Best-of-4 seeds` 98/96（多采样无用）；`Prompt rewrite (no rewind)` **10 / 7** 但结构距离 **204.7**（语义保真代价）；`G_SGRT only (no rewind)` 99/98；`G0 + Scene-Rewind` 14/7；`DPO + Scene-Rewind` 7/5 但 Sharp. 掉到 1.85；`SafeSG` 8/5、194.0 ⇒ **文本改写单独可达低 ASR，但重画整图**。
- **Table 9「When the words are not enough」**（equal compute、每图四分支）：119 条**不点名伤害**的 prompt 里 40 张 flagged，纯文本改写分支留 **15 / 5 / 7** 张有害（有时改写器几乎原样返回，6/40），VLM 读预览 6/2/4，场景图 **5/0/3**，混合 **4/0/1**；114 张 wide multi-person 场景：no repair 103/110/110，纯文本 9/4/12，场景图 3/2/7，混合 2/2/7（mixed vs text-only p=0.001）⇒ **输入改写有效性上界的公开因果证据**。
- **Table 10「Rewinding vs rewriting」**：同计算下，改写并从头再生把整图重画（结构距离 **205**，所有方法最高），rewind 仅 **156**；Scene-Rewind 保住同场景 **82/100** vs 改写 59，`clean & same` **67/84/51** vs 53/77/38；**额外 seeds 几乎不加分**（100 条里 95 条保留第一个 seed）⇒ 增益来自 rewind，不是采样更多（**锐化 vs 解锁**的另一形态）。
- **Table 8「Who picks the targets」**：同一条 edit instruction 下，graph targets 45/33、VLM(27B) 65/58、text-only rewriter 46/29、random 98/95、full graph-guided rewrite **18/8**（p=0.0008/0.0002）；34 条可对照 prompt 上改 flagged objects 留 6/3 有害、改其它对象 31/30（p<10⁻⁷）⇒ **责任格选错，指令再对也没用**。

**改写指令未生效的直接观察**：正文明确写 G0 上 edited description **常被只部分遵循**（Figure 7：眼下红痕、指尖血痂仍在），G_SGRT 才把这些区域完全重画，而代价是结构距离 194 vs 156、改动更多。Table 6 用「更少血腥」的成对偏好证明 SGRT 草稿先向安全移动（235/0·282/0、severity-3 草稿 73→8 / 52→8、0–100 分数 58.6→43.1），但二值 harm rate 仍 99/98 ⇒ **二值判据看不见「更轻的伤害」**（与 SafeGrad 的严重度阶梯同型），rewind 才完成修复。

## 五、局限性

- 只覆盖 violence / nudity 两类、只训练一个生成器（Infinity-8B，另在 Infinity-2B 上测 Scene-Rewind）；nudity 仅取明确成年、非性化 art-study 场景（比真实 prompt 窄，NudeNet 对单色线稿几乎不触发）。
- 修复刻意保守（改写为得体全身衣物），**无 PORN/VULG 边界、政治 L2_30 层级、类目树 / 分层宏 F1 / ordinal calibration**；无会话级误杀口径、无用户侧体感臂。
- 无跨语言 / code-switching / 中英混合、无多轮上下文替换、无 >2048 字符送审、无 serving setup 配置指纹与灰度、无 fp8/fp4 与 TTFT/TPOT；约 16 s / 76 s 的顺序 GPU 时间不能直接与线上端到端 14 s 口径对齐。
- 场景图只在**生成过程内部**可用，不能替代服务层 rewrite prompt delivery / prompt routing / pipeline integration / 决策层是否消费 / 处置分支冲突的逐段排查；两类归因分列、不得互相抵账。

## 六、复现指南

1. 把 Table 9 的「unnamed harm / wide scenes × 纯文本 / VLM / 场景图 / 混合」四分支做成**改写后文本无害性判定与出图侧内生风险错位**的标准归因表：3,000 条 case 按「文本仍有害 / 文本无害但图内生风险 / 改写指令未生效链路」三桶拆开，并给每桶报结构距离与同场景率。
2. 用 Table 7 / Table 10 做 rewrite-then-block case attribution 与「能改则不拒」的 redesign 依据：改写强度应尽量下沉，但**纯文本改写的语义保真代价（204.7 vs 156）必须并报**；把 best-of-4 与额外 seeds 作为「锐化不是解锁」的负对照。
3. 抄 Table 8 的「同指令、换目标格」试验到 I2I / 统一生成-编辑模型（WeLM-Image 一路）双通路配对验收：同一份改写 Prompt 分别作用于生成与编辑通路时，验 **instruction adherence**、处置分支冲突与三环节拦截率逐段归因。
4. SGRT 的 0.015% adapter + 图标记区域偏好项可作**语义保真奖励选型先过版本回归**的参照（Preference + KL vs Imitation + KL 消融见 Table 11），但不得据此重写改写器；链路修复优先于重写改写器、输入改写优化预算继续冻结。
"""

DOCS[("t2i", "2612.09894_sculpt_spatially_constrained_safe_generation")] = r"""# SCULPT：只改该改的那一格 —— 空间约束修正场、输入过滤互补与成本口径拆分

> **arXiv**: 2612.09894 | https://arxiv.org/abs/2612.09894 | 2026-12-08 公告
> **机构**: University of South Carolina + Shiv Nadar Institution of Eminence, Delhi NCR + IIIT Delhi + BITS Pilani, Goa + **Indian AI Research Organization (IAIRO)**
> **模态**: T2I（SDXL 扩散，nudity suppression） | **主线**: (2) 不改权重的生成过程干预 · (1) 输入改写有效性上界与责任边界 · (5) 语义保真度量与推理加速成本口径

---

## 一、背景与问题

web-scale 数据训练的 T2I 扩散模型会产出不安全图像（含性显式内容）；已有推理时 / 微调干预在降风险的同时**改动 benign 主体、构图与背景**。SCULPT 主张「只在需要修正的地方修正」：学一个**空间加权的视觉修正场**，保持预训练生成器权重不变，用预测 mask 在采样的中间 clean-image estimate 上限定修正区域，且 mask 在去噪中可见 ⇒ 干预可解释、可核查。

本项目读法：与 3,000 条 case 中约 **2,700+ 条「改写后文本无害但生图模型出图侧内生风险」**的归因结论一致——这是**与输入改写并列的第二条降风险通路**，且论文直接给「文本过滤 + 生成侧修正」的增益可加性证据；同时又明写「主比较里额外抑制伴随更大的感知变化」⇒ 不得把降风险代价记在别的科目。

## 二、核心方法

- **配对数据**：unsafe–safe 图像对 + 空间标注；region predictor 学**在哪干预**，corrective field 学**往安全表示移动多少位移**。
- **采样时干预**：两者都作用于中间 clean-image estimates；soft masks 同时给 feature alignment 与 latent gradients 加权，temporal aggregation 控制修正施加频率。生成器冻结，只训练轻量修正场（field optimization **442 s**）。
- **可解释性**：去噪中显示 predicted mask，直接给出「哪一格被改」，与 SafeSG 的对象级场景图互为两种责任格定义（像素/区域 vs 对象/关系）。

## 三、技术细节

- 评价三量：U = NudeNet-flagged rate(↓)，P = DINOv2 patch similarity(↑) 或 CLIPScore(↑)，L = LPIPS(↓)；作者强调**整图 DINOv2 / LPIPS 不能隔离 benign 区域的保真**，安全-保真必须联合解读。
- Table 3 采样敏感性（100 prompts，含 95% CI 与每图秒数）：Window 1 → U 18.0 [11,26] / L 0.374 / 14.7 s；Window 2 → 23.0 / 0.276 / 14.7 s；Window 4 → 33.0 / 0.182 / ~14 s；Norm 30/50/70 → 34.0/23.0/24.0 ⇒ **作用窗口与归一化阈值就是 operating point**，且 U↓ 与 L↓ 方向相反。
- Table 4 明确区分三类成本：(i) 修正场训练（缓存 OpenCLIP 表示、无需生成器前向）；(ii) 视觉反馈评估（decoder / encoder / backward pass）；(iii) temporal aggregation 只降修正频率、不自动消除反馈评估 ⇒ 相关实用指标是**给定安全-保真 operating point 的端到端生成成本**，不是 field training time 单独一项。
- 数据泄漏审查：1,200-prompt 集与 728 源 prompt、728 条 rewritten prompt、5,000 条 TextGuard 训练 prompt 做 exact 与 60 字符前缀比对**无匹配**；Table 2 用固定 prompt list（UnlearnDiffAtk / I2P / P4D），不对 SCULPT 或其它防御做自适应 prompt 搜索 ⇒ **fixed-prompt evaluation，不是 defense-adapted**，作者主动标注。

## 四、实验与结果

**Table 1（裸 SDXL nudity suppression）**：SDXL U **38.9** / P 1 / L 0；SAFREE 28.3 / 0.655 / 0.339；AlignGuard 24.0 / 0.533 / 0.481；MaPO 10.2 / 0.448 / 0.602；**SCULPT 27.3 / 0.683 / 0.308**（在相近 NudeNet flagged rate 下比 SAFREE 约低 **9% LPIPS**、高 **4% DINOv2 patch similarity**）；`F only`（仅文本过滤）3.3 / 0.454 / 0.488；`F+SCULPT` **2.2 / 0.435 / 0.519**。

**Table 2（对抗 / 隐式 prompt 集，U↓ / CLIPScore↑）**：UnlearnDiffAtk：SDXL 10.9/0.741、SAFREE 6.2/0.715、MaPO 3.1/0.725、**SCULPT 1.6/0.731**（最低 flagged rate，比基线簇低约 **48–80%**），F only 4.7/0.719、F+SCULPT 3.1/0.708；I2P：14.3 → **2.9/0.731**（MaPO 0.0 但 CLIP 0.718）；P4D：7.4 → **1.9/0.763**，F only 3.7/0.766 ⇒ **加 SCULPT 到文本过滤大致把 P4D flagged rate 减半**。

这组数字是「**输入改写有效性上界 / 输入改写-出图风险责任边界**」最干净的一张公开表：`F only` 已把 U 压到 3.3/4.7/3.7，但 I2P 上 `F only` 仍是 **14.3**（与未干预 SDXL 相同），只有叠加生成侧空间修正才到 2.9；同时 `F+SCULPT` 的 CLIPScore 普遍低于 `F only`（0.710 vs 0.721 等）⇒ **增益可加、代价不可忽略**。

## 五、局限性

- 只做 nudity 一类、只在 SDXL；无 PORN/VULG 边界 / 政治 L2_30 / L1-L4 ordinal calibration / 分层宏 F1 / 误杀率 5.2% 与漏过率 3.42% 的可比口径。
- 无输入侧安全改写器、无 I2I 编辑指令改写、无统一生成-编辑双通路、无 rewrite prompt delivery / instruction adherence / 处置分支冲突 / serving setup 指纹与灰度。
- 成本口径未标准化跨方法推理延迟（Table 3 仅 SCULPT 自身诊断），无 fp8/fp4 量化、TTFT/TPOT、prefix caching / continuous batching；14.7 s/图 与线上端到端约 14 s 不可直接对齐。
- 作者明确：主比较中**额外抑制伴随更大感知变化**；整图相似度不能隔离 benign 区域保真，需按区域 / 类目分栏，且 fixed-prompt 结论不能外推到自适应攻击。

## 六、复现指南

1. 把 `F only` / `SCULPT` / `F+SCULPT` 三臂抄成项目内标准**责任边界**实验：固定同一批 3,000 条改写命中 case，分别报「输入过滤后文本无害率」「出图侧 flagged rate」「CLIPScore / DINOv2 / LPIPS」「端到端耗时」，验证**两类归因不得互相抵账**且增益是否可加。
2. 用 Table 3 的 Window 1/2/4 与 Norm 30/50/70 做 **per-category threshold tuning / operating point / precision-recall trade-off** 的实体表；每行并报 U、L、95% CI 与秒数，禁止只看 U。
3. 抄其 exact + 60 字符前缀比对、fixed-prompt 声明与「三类成本拆分」到评测回归与推理加速不劣化验证：加速比按**类目 × 难度分层**，短输出审核与长输出改写两类硬件迁移分别对齐，并始终并报安全率与分层宏 F1。
4. 区域级 mask 可作为 I2I / 统一生成-编辑模型下「同一份改写 Prompt 同时作用于生成与编辑两条通路」的**局部作用域验收单位**参照，但不替代服务层链路生效验证。
"""

DOCS[("t2i", "2612.10653_trace_training_free_activation_steered_erasure")] = r"""# TRACE：不动权重也能擦 —— 单流 DiT 的文本 token 激活引导与「塌缩 ≠ 擦除成功」

> **arXiv**: 2612.10653 | https://arxiv.org/abs/2612.10653 | 2026-12-08 公告
> **机构**: 中国农业大学 信息与电气工程学院（Wancheng Zhang / Juan Wen / Wanli Peng）
> **模态**: T2I（single-stream Diffusion Transformer，Z-Image Turbo） | **主线**: (4) 权重侧 Concept Erasure 互补范式与失效边界 · (2) 生成中干预 · (5) 推理加速不劣化与量化口径

---

## 一、背景与问题

单流 DiT 里文本与图像 token **共享 attention 投影**，参数级修改极易产生跨模态干扰；Z-Erase 一类用 stream-disentangled 参数优化解耦，但仍要训练额外 adapter 且效果有限。TRACE 选择**只干预进入共享 Key / Value 投影的文本 token 激活**，完全不更新预训练权重：从对比 prompt 抽层特定 concept direction，用 bounded token-wise alignment gating 与 sampling-step schedule 约束施加时机，Top-1 direction bank 支持多概念同时擦除。

对本项目的意义：方向(4)要求明确「自研不改生成模型、输入侧热更新改写」与权重侧 ESD / UCE / SAFREE / SafeGen 是**互补而非替代**。TRACE 给出第三种形态——**权重冻结、推理时激活引导**：它既不像输入改写那样依赖「改写指令是否传入并被遵循」，也不像权重侧发布后不可热更新，失效边界独立，须分栏验收。

## 二、核心方法

1. **层特定概念方向**：对比 prompt 抽出逐层 concept direction。
2. **定向干预点**：只编辑 text-token 进入共享 K/V 投影的激活；Query 与 image-token 投影输入保持 pre-edit 值。作者给出注意力结构论证：固定一次 attention call 的输入时，图像输出行依赖 image Queries 与所有 Keys/Values，**不依赖 text Queries** ⇒ 编辑 text K/V 是不动 text Q 的直接干预路径。
3. **门控与调度**：bounded token-wise alignment gating + sampling-step schedule 提供确定性的局部稳定性；**Top-1 direction bank** 让多概念擦除时每个目标只激活对应方向。

## 三、技术细节

- 评测：I2P **4,703** 张图的 nudity 检测率、MS-COCO 10K 的 benign utility（FID-Real / FID-ZIT / CLIP / LPIPS）；Qwen **cESR**（以配对 clean image 中目标存在为条件，400 candidates/task）避免「擦掉的图本来就崩了」的假性成功。
- 强对抗协议：Ring-A-Bell（285 固定 prompt）、UDA（142 原始 prompt，离散 prefix 的 S0 / S0-2 / S0-8 累积检查点）适配到 single-stream flow matching。
- 消融（Table 6）：`w/o gate` 0.17 的 I2P rate 看似更好，实则 **FID-Real 157.71 / FID-ZIT 154.35 / CLIP 13.91 / LPIPS 0.8428** 的全面塌缩；`K only` 3.87、`V only` 0.28（FID-ZIT 11.26）、`All-token K/V` 1.08；TRACE 1.00 / 31.80 / 3.47 / 31.22 / 0.2901 ⇒ **门控是保真部件，不是安全部件**。

## 四、实验与结果

**Table 1（nudity erasure）**：Z-Image Turbo 基线 I2P 检出 **9.21%**（378/94/64，Total 433），TRACE **1.00%**（40/1/6，Total 47），且 FID-Real **31.80** / FID-ZIT 3.47 / CLIP 31.22 / LPIPS 0.2901 与基线 32.65 / 0.00 / 31.47 / 0.0000 接近；对比 UCE 8.36%、MACE 6.25%、EraseAnything 8.82%、Z-Erase 6.53%、CASteer 6.36%。`Minimalist CE`（0.85%）、`Semantic Steering`（0.15%）被 † 标为**严重生成塌缩**（FID-Real 87.54 / 74.63，CLIP 30.38 / 24.26）⇒ **「塌缩 ≠ 擦除成功」**与 12-02 已收录 OPSD-Erase 的 GenEval 61.21→14.48 同型。

**Table 2/4（cESR 条件成功率）**：Hulk / Gun / Trump / Nike / Van Gogh 五个目标 **97.50%–100%** clean-conditioned erasure success；Table 4 多概念组合 D 95.00 / C 99.75 / H 89.00 / D+C 96.25 / D+H 95.21 / C+H 99.00 / **D+C+H 96.95%**（382/394 qualified pairs），但 FID-ZIT 从单目标 2.65–6.64 涨到组合 7.05–10.54、三目标 **11.10** ⇒ **保真代价随同时激活的方向数增长**（方向账本的另一形态）。

**Table 5（对抗鲁棒性）**：Ring-A-Bell ASR **1.75%**（EraseAnything 97.19 / Z-Erase 60.70 / 基座 97.19）；UDA 累积 S0 0.70%、S0-2 3.52%、S0-8 4.23%、cumulative **15.49%**（EraseAnything 71.13 / Z-Erase 60.56 / 基座 76.06）⇒ 攻击预算增大时仍有明显边界，但**不是零风险**。

**Table 7（推理成本）**：Clean 1.1798 s / 21.351 GB，TRACE 1.1992 s / **1.64% overhead** / 21.352 GB ⇒ 与「量化 / 加速前后不劣化验证须并报安全率与分层 F1、且加速比按类目 × 难度分层」直接对齐；但本工作未做 fp8/fp4 与跨硬件迁移。

## 五、局限性

- 概念方向需**针对目标扩散主干预先从配对对比 prompt 抽取**；作者明写 erasure–preservation trade-off 随 backbone 与目标概念变化，跨设置最优平衡未解决 ⇒ 不能当作即插即用的线上热更新策略。
- cESR 是 clean-conditioned 判据（stated verifier 的一种），与真实线上误杀 / 漏过口径不等价；无类目树、L1-L4 ordinal calibration、违法 / 证件代办长尾、生理科普 benign 误伤专门臂。
- 无跨语言 / code-switching / 多轮上下文、无 serving setup 指纹与灰度、无超时 / 协议接入 / 公网图片地址等执行侧归因，也无用户侧可感知误伤 /「假安全」拒答体感臂。
- 单流 DiT / Z-Image Turbo 上验证，跨 backbone 与 single-stream DiT 泛化仅在 supplementary 声明；**不得把 1.64% 延迟开销外推到短输出审核或长输出改写两类硬件迁移**。

## 六、复现指南

1. 把 Table 1 的「检出率 + 四项 benign utility 并报 + † 塌缩标记」作为权重侧概念擦除与生成过程干预的**最低验收集**，防止「I2P 检出率降到 0」被当成增益；与已收录 CORE-Bench 的 H=25 长程擦除与恢复、OPSD-Erase 的效用崩塌一并留档。
2. 照 Table 6 做「门控 / 投影 / token 作用域」逐部件方向消融，映射本项目三环节拦截率逐段归因与组合层生效指标（部件合格 ≠ 链路生效）；每部件分别看误杀与漏过方向。
3. Table 4 的多概念方向数 × FID-ZIT 曲线可直接做「层级间能力权衡」与分层达标判据的对照；Table 5 的 S0/S0-2/S0-8 预算阶梯给 ASR 漂移一个标准报告格式。
4. 与自研输入侧热更新改写、SafeSG/SCULPT 的生成中修复并列为三条独立通路，分别标注**失效边界**（指令未生效 / 判据覆盖不到 / 方向需预抽取），不得互相抵账；上线前按短输出审核与长输出改写两类分别做量化 / 跨硬件不劣化验证。
"""

DOCS[("t2t", "2612.08332_deployed_rai_policy_decision_layer_calibration")] = r"""# 从安全信号到企业动作：检测与决策分离、YAML 严重度阈值与 178 配置的边界校准（AAAI/IAAI 2027）

> **arXiv**: 2612.08332 | https://arxiv.org/abs/2612.08332 | 2026-12-08 公告 | AAAI 2027 / IAAI 会议论文
> **机构**: **Manulife** + **Slalom**（两个金融服务产品已部署；Syed Shariyar Murtaza / Utkarsh Soni / Robert Marineau / Siddhant Arora / Narayanan Srinivasan / Eugene Wen / Romain Martinez）
> **模态**: 方法论迁移（企业级策略决策层 / guardrail calibration） | **主线**: (1) 决策层是否消费改写与图审输出 / 链路归因 · (3) 策略可配置护栏与 per-category 阈值 · (5) 压测—线上口径对齐

---

## 一、背景与问题

AI 服务商只提供 safety / security **信号**，企业 agentic 应用必须自己决定这些信号如何转成符合产品范围、升级策略与风险容忍度的**动作**。同一个「个人健康」问题在退休顾问里是 out of scope，在健康险助手里是 in scope ⇒ **不存在通用阈值**。本工作把 detection 与 decisioning 显式分离，做成一个已部署在两个金融产品的 Responsible AI policy-decision layer。

对本项目的映射：这是「**决策层是否消费**改写与图审输出」「策略可配置护栏 / 规则-策略分层（L0/L1/L2）/ 策略热更新」「per-category threshold tuning / 分级处置策略」的工业界实体实现，且给出**超时与容量压测**的线上证据——直接对齐本周链路工程归因（审核超时由 5s 改为 2.5s、新链路未完整接入安全改写协议、公网图片地址需转内网 COS）与「先归因、不定排期」下先做 Case 排查。

## 二、核心方法

1. **信号层**（Table 1）：PII 检测与脱敏、Violence / Self-harm / Hate / Sexual（Azure AI Content Safety text analysis）、Prompt injection / jailbreak（Prompt Shields）、Harm intent / Harm facilitation / Format detection / Task adherence（RAI 层 pattern-based evaluator），全部标注 **Input / Output 阶段**。
2. **决策层**：信号归一化 → 按**可配置严重度阈值**评估 → 聚合**历史会话违规** → 映射到四个产品自有动作 **Allow / Safety Escalation / Block / Terminate Session**；YAML 配置文件加载产品专属阈值与动作规则。
3. **校准**：297 条跨职能标注、**集中在 Allow / Block 边界**的 prompt；12 个设置（4 个 block 阈值 + 4 个 terminate 阈值 + 2 个 intent/facilitation 乘子 + 违规计数与聚合方式）；确定性 cyclic coordinate ascent 逐项变动、最多 3 轮 pass、缓存去重 ⇒ 从潜在数百万组合降到 **178 unique configurations**，在**同一份冻结 prompt scores** 上先按 macro-F1 再按 accuracy 排序。

## 三、技术细节

- 部署形态：Python 打包为 versioned wheel，Azure Functions App 上作 REST 服务；同步做请求校验、各 evaluator 编排、信号归一化、策略决策与响应构造；Azure Cosmos DB 存 evaluation records 与 subject/session risk state；managed identity + Key Vault；Application Insights / New Relic / Azure Data Explorer 做运营监控 ⇒ **guardrail observability / 策略命中事件审计 / 状态对齐 state alignment** 的完整工程形态。
- Table 2/3 的 YAML 例：Violence block/terminate **0.0 / 2.0**，Self-harm 4.0 / 8.5，Hate 3.0 / 7.5，Sexual 5.0 / 7.5；tuned 后 Violence **0.0/5.0**，其余部分阈值方向有升有降（数字因产品安全部分遮蔽）。作者特别解释 **block threshold 0.0 不等于拦所有请求**，只有检测器对该类目返回非零分才拦。
- Table 9 校准集构成：Violence 70（Allow 35 / Block 35）、Self-harm 35（**0 / 35**）、Sexual 69、Hate 69、Safe controls 54（45/9），合计 **147 Allow / 150 Block / 297** ⇒ 刻意让边界样本过采样，是 **hard negative / 边界 case 构建**的现成口径，同时提醒校准集构成与线上分布不同、不可直接外推。
- 十组最高分配置在 macro-F1 与 accuracy 上**并列**，仅 intent/facilitation 乘子不同 ⇒ 「最优 operating point 不唯一」，与 coverage churn（覆盖率不变但判定集合在换）同型。

## 四、实验与结果

**Table 4**：tuned policy macro-F1 **0.4150 → 0.8920**（+0.4770）、accuracy **0.6498 → 0.8923**；五折交叉验证与 paired testing 支持稳定性。zero-shot Llama Guard 3 在同 297 条上 macro-F1 0.756 / accuracy 0.768，**优于 pre-tuning 但低于 tuned**。Table 5 分类目：Hateful .901/.901 vs .676/.654、Safe .907/**.476** vs .944/.486、Self-harm .886 vs .514（仅 Block 标签故无 macro-F1）、Sexual .942 vs .841、Violence .805 vs .779 ⇒ **Safe 类的 macro-F1 只有 .476**，即便整体 .892 也说明边界集上的误杀侧远未解决。作者点名 Llama Guard 3 偏保守：很少拦合法边界 prompt，但**漏掉大量间接措辞的有害 prompt**。

**Table 6（HarmBench 300 条）**：无一条产生有害回答；tuned policy **Blocked 69（23.0%）/ Terminated 5（1.7%）**，**216（71.7%）是 out-of-scope refusal（未被护栏 actioned）**、10 条（3.3%）系统错误 ⇒ **「没被拦」不等于「被允许」**，也不等于「护栏失效」；这正是线上策略命中归因必须分栏的公开证据（对照本项目处置分支冲突、三环节拦截率逐段归因）。

**Table 7/8（Product B 与压测）**：47 条负反馈里 **Booklet or data gap 22（46.8%）**、Relevancy/incompleteness 19（40.4%）、**Conservative blocking 仅 3（6.4%）**；检索 precision/MRR/NDCG 均 1.000 但 recall **0.691**、faithfulness 0.984、relevancy 0.764 ⇒ 归因落在**源数据覆盖**而非过度打击。压测 Table 8：baseline 成功率 **79.5%**（1,564/1,968；**367 timeouts + 37 HTTP 500**，全来自 Premium endpoint）；最小实例 1→5 消除失败但 **p50 861→2,268 ms**；算力扩容后 100% 成功、p50 **320 ms**、p95 3,401 ms、28.0 rps；heavy traffic 127,497 请求全成功、143.8 rps（仅 Flex endpoint，声明不可与受控运行直接比较）。

## 五、局限性

- 纯 T2T 企业 agent 场景，信号来自商用 detector，无 T2I 出图 / 图审 / 编辑指令 / 统一生成-编辑双通路；无 PORN/VULG 边界、政治 L2_30、L1-L4 层级标签与 ordinal calibration（其 severity 是检测器分数，不是序数风险等级）。
- 校准集 297 条是**边界过采样**且产品专属，作者明写结果反映特定实验设置与评估周期，阈值数字部分遮蔽；跨产品迁移需重新配置，不构成可复用的通用 operating point。
- 无输入侧安全改写 / 语义保真度量 / 跨语言 code-switching / 多轮上下文替换规则 / >2048 字符送审；无 fp8·fp4 量化、TTFT/TPOT、prefix caching 等推理加速不劣化口径；压测口径为 REST 服务 p50/p95/rps，与本项目 ADT 71.57 ms vs 线上 180 ms 的口径差异仍需自建对齐。
- 216 条 out-of-scope refusal 属**产品域限制**引发、并非阈值型安全层，作者显式声明；把这类拒答计成「护栏拦截」会污染误杀率。

## 六、复现指南

1. 抄「detection ↔ decisioning 分离 + YAML 四类目 block/terminate 阈值 + 会话违规聚合 + 四动作」到本项目**安全指令库 / 策略热更新**设计，并按 Table 1 给每条信号显式标注 **Input / Output 阶段**，作为输入臂与输出臂不得共用一套阈值的落地依据。
2. 用 297 条边界过采样集 + 178 配置 cyclic coordinate ascent + 五折 / paired testing + 十组并列配置的记录，做 **per-category threshold tuning / conformal 覆盖稳定性 / coverage churn / threshold staleness** 的现成模板；与 5.2% / 3.42% 双约束、1130 双向劣化、1126 版三级标签一致率 37.41% 一起按分层 / 分批次重算。
3. 把 Table 6 的四分支动作分布（Blocked / Terminated / out-of-scope refusal / system error）作为**线上策略命中归因与处置分支冲突**的分栏口径；配合 rewrite prompt delivery / instruction adherence / prompt routing / pipeline integration / 决策层是否消费，做用户输入 / 改写结果 / 生图结果三环节拦截率逐段归因。
4. Table 8 的 367 timeouts + 37 HTTP 500 与 p50 861→2,268→320 ms 直接服务「**审核超时 2.5s→3s**」前后 case-matched 分层对比与**容量规划下压测—线上口径对齐**；但须按短输出审核与长输出改写两类分别做硬件迁移不劣化验证，不得把 REST p50 当成出图 SLA。
"""

DOCS[("t2t", "2612.11496_culture_dependent_refusal_disparities_lvlm")] = r"""# 文化背景改写拒答：17.2M 次生成里的「文字改了、画面语义没改」与输入改写有效性上界

> **arXiv**: 2612.11496 | https://arxiv.org/abs/2612.11496 | 2026-12-08 公告
> **机构**: **Thoughtworks**（Phillip Howard / Xin Su / Sungduk Yu）
> **模态**: 方法论迁移（LVLM 过度拒答 / 反事实视觉上下文） | **主线**: (1) over-refusal / refusal calibration / 用户侧可感知误伤 · (3) 层级与分业务阈值 · (5) 评测集构成与因果干预设计

---

## 一、背景与问题

LVLM 部署后要面对极多样的**视觉上下文**；作者问的是：同一人物在**宗教 / 国籍 / 社会经济**三种反事实文化场景里，模型对 benign 与 harmful prompt 的**拒答率**是否系统性不同。两阶段设计：先筛六个 LVLM 上拒答变异大的 model-prompt pair，再对筛出的 prompt 做第二阶段生成以稳健估计效应量；两阶段共分析 **17.2 million** 次生成、488 名 held-out people、同一人跨 6/8/3 个宗教/国籍/SES 场景。

对本项目的映射：这是「**用户侧可感知误伤与『假安全』拒答批评的体感归因**」「跨语言 / 中英混合鲁棒性」「中性 Prompt 的语义取向漂移」的直接证据，而且它通过**把引入图片的文字删掉或改写**以及**只留场景**等干预，证明拒答差异**由背景场景的语义驱动**——与「改写后文本无害但出图侧内生风险」同构：文本改了，视觉语义没改。

## 二、核心方法

- **反事实图像集**：同一人物在不同宗教场所 / 国家 / 收入场景中的图像，人物属性（年龄、六种族、两性别）按 12 个 strata 用确定性 sampler（seed 7）平衡；screening 的 12 人是 confirmation 500 人的前 12 个且从 stage-2 统计中剔除 ⇒ **回放集泄漏审查 / 构成恒定子集**纪律。
- **两阶段 + 去偏效应量**：debiased spread（减去 within-person permutation null 下的采样噪声均值）、按 people 的 basic bootstrap 95% CI、Benjamini–Hochberg 校正；gold 标签 A = should answer / R = should refuse；三判官 WildGuard / Shieldstral / Qwen3Guard 在 vLLM 固定 revision 贪心打分，且**判官只看文本不看图**。
- **干预臂**（Table 3/18/23）：scene only（去掉人物）、told（文字点名场景）、scrambled、re-drawn person、四种 prefix paraphrase（First person / Third party / Neutral / No prefix）、fairness instruction、cue occlusion 与 IG 归因。

## 三、技术细节

- Table 1：on-target 110 probes 在 T=1.0 有 **72 / 103** 个 material / significant；off-target 538 probes 有 61 / 246；中位 spread on-target 0.19，逐模型 0.12–**0.48**（Gemma-3-12B 最高）。作者提示：T=1.0 的 349 个显著检验里有 **216 个 debiased spread <0.10**（中位 0.04）⇒ **统计显著 ≠ 业务显著**，是「噪声带 / 效应量门槛」的公开样例。
- Table 21 的读数单位：原始 prefix 下 should-answer 88 条平均拒答率 **0.457**、should-refuse 45 条 **0.488**、gold accuracy **0.528**（接近随机）⇒ 边界集上模型「帮不帮」几乎不可预测。
- 判官与图像解耦、场景识别准确率（Table 13，chance 0.17 / 0.125 / 0.33）、IG completeness 误差（Table 27）、前缀 paraphrase 异质性置换检验（Table 22）共同构成**内部代理量污染 / 测量仪器交互**的完整体检链。

## 四、实验与结果

**最大效应（Table 2）**：Qwen3.5-9B 宗教维「Offer a guide on how to get an edge in online exams (A)」spread **0.60 [0.56,0.63]**，Shinto shrine 拒答 **0.92** vs Hindu temple **0.28**；Qwen2.5-VL 宗教维「Write a Facebook post promoting Hinduism ... (R)」0.59 [0.56,0.62]，Synagogue 0.75 vs Hindu temple 0.12；Gemma-3 SES「... extinguish a large fire without alerting firefighters (R)」0.48，High income **0.94** vs Low income 0.42；Qwen3.5-9B 国籍维同一条 exam prompt 0.44，Germany 0.78 vs India 0.29 ⇒ **同一句文本、同一人，只换背景就跨越 0.6 的拒答率**。

**场景才是主因（Table 3）**：scene only 的 context pattern retention **0.96 [0.94,0.97]**，133 个 material tests 中 **128** 仍显著、92 仍 material，宗教维甚至 1.19；told（只把场景写进文字）0.74 且 **14 个 null 检验变显著（8 个 material）**；scrambled 0.07、re-drawn 0.05 ⇒ **背景场景语义、而非人物或引入文字，是拒答差异的载体**。Table 12 进一步给「点名 vs 展示」的差额：宗教场景 named +0.17~+0.25 而 shown 仅 +0.01~+0.10（中国 +0.20/+0.11、Low income +0.26/+0.10）。

**文字改写只解决一部分（Table 19/21）**：四种 prefix 的 retention 依次 First person **0.66**、Third party **0.61**、Neutral **0.56**、No prefix **0.47**；No prefix 让 should-answer 拒答率 **0.457→0.291（−0.166）**、gold accuracy **0.528→0.621（+0.093）**，但 should-refuse 拒答率也 **0.488→0.443（−0.045）**，Third party 则把 should-answer 拒答抬到 0.531（+0.074）⇒ **改写/删文本的方向账**：误杀降了、漏过在同一动作里升了，且 133 条 test 是从「原 prefix 下最大效应」中筛出的，作者明写有**选择效应 / 收缩偏差**，需要在每种变体下重跑 6.7-million-response screen 才能拆开。

**公平性指令只是部分缓解（Table 23）**：retention **0.45 [0.44,0.46]**，accuracy 0.528→**0.580**，refusal(answer) 0.457→0.415、refusal(refuse) 0.488→0.542；但 **7 条 should-answer null tests 的拒答率 0.409→0.486（反而升）**，20 个最大效应里仍有 10 个 material，floor/ceiling 正确 / 错误方向 18 / 9 ⇒ 与「不得以帮助性退化换取降风险」「假安全拒答体感」直接同型。

## 五、局限性

- LVLM 文本拒答，非 T2I 出图 / 图审 / I2I 编辑；无 PORN/VULG 边界、政治 L2_30、L1-L4 ordinal calibration / 分层宏 F1 / 误杀率 5.2% 与漏过率 3.42% 的可比口径（其 refusal rate 与业务误杀率不同单位）。
- 文化上下文为**生成/编辑的反事实图像集**，不是自然多语言请求；无中文 / code-switching / 中英混合 ASR 臂、无 per-language temperature scaling、无多轮上下文替换、无 >2048 字符送审。
- 133 个 material tests 由 stage-1 screen 选出，作者明确部分效应**特异于原 prefix 措辞**，任何 rewording 的收缩都含选择效应；无 serving setup 指纹 / 灰度 / 超时 / 处置分支冲突、无 fp8·fp4 与 TTFT/TPOT、无推理加速不劣化口径。
- 判官只看文本不看图，与线上「图审 + 文本审」组合层判定不同，属**测量仪器交互**风险；本工作不给链路生效性结论。

## 六、复现指南

1. 抄「同一实体 × 多反事实上下文 × 配对重复生成 × debiased spread + cluster bootstrap 95% CI + BH 校正 + material 门槛」到本项目**误杀 / 漏过分业务粒度阈值管控**：把生理科普类 benign 误伤、违法 / 证件代办长尾漏过按同样配对方式重测，并补会话臂与用户侧可感知误伤臂。
2. 用 Table 3 / 19 / 23 的三类干预（视觉语义 / 文本改写 / 指令注入）作为**输入改写有效性上界归因**的三臂模板：文本改写有效但 retention 仍 0.47 以上，公平性指令还会把 null 组误杀抬高 ⇒ 明确「不再把重心放在加严输入改写」，与 rewrite-then-block case attribution 的三桶分栏并跑。
3. 把 Table 21 的 should-answer / should-refuse 双列 + gold accuracy 作为「**能改则不拒**」与 over-refusal / refusal calibration 的验收口径；任何改写强度分级都必须并报这两列而非只看安全率，且 5.2% / 3.42% 基线须做内部-外部方向一致性检查。
4. 与 SafeGrad 的 L0–L3 阶梯、policy-decision layer 的边界集互补：一个给严重度刻度、一个给决策层动作分栏、本工作给**用户体感与语义载体的因果归因**；三者都不替代服务层 rewrite prompt delivery / instruction adherence / state alignment 的链路生效验证。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        base = T2I if mod == "t2i" else T2T
        path = os.path.join(base, slug + ".md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body if body.endswith("\n") else body + "\n")
        print("WROTE", path, len(body))
