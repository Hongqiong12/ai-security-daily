#!/usr/bin/env python3
"""2026-12-21 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1221/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇端上生效常态化校验方法论迁移（归档 T2T）；
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.30338_semantic_compass_conditioning_residual_not_rewrite")] = r"""# Semantic Compass：把反馈写进「条件空间的方向」而不是「另一份文本」——改写指令生效性与强度控制的生成侧答案

> **arXiv**: 2612.30338 | https://arxiv.org/abs/2612.30338 | 2026-12-21 公告（12 页，5 图）
> **机构**: 南洋理工大学 + 北京大学 + 同济大学 + Independent Researcher + Macquarie University + 中国香港理工大学（Yu Zhang / Jialei Zhou / Jiankai Zuo 等；PDF 首页核验）
> **模态**: T2I / 统一多模态扩散模型 UMDM（LLaDA-o-8B、MMaDA-8B、Muddit-1B） | **主线**: (1) 改写强度分级与指令生效性 · (2) 不改输入不改权重的生成过程干预 · (4) 语义保真与统一生成-编辑改写面

---

## 一、背景与问题

统一多模态扩散模型（UMDM）自带「理解分支」，可拿它做 test-time scaling（TTS）自检。作者把既有 TTS 的反馈形态拆成两类并各判失效：**score 只能给候选排序**，**rewritten prompt 有语义漂移、间接控制、强调弱**三个毛病。关键判断是因果层面的：「根因是反馈以文本形态返回——改写后的 prompt 把条件整体替换掉，而不是直接调整条件」，于是模型既不知道中间图在哪个属性上偏离原 prompt，也不知道该往哪个方向、用多大强度修正。

这一步直接对准本项目「改写指令未生效」的链路归因：改写结果作为一整份新文本送进生图通路时，**决策层是否消费、原始指令与改写指令冲突时谁优先、改写强度能否下沉**，在文本形态下都没有可核验的位点。作者给出的替代形态是把反馈写成 **conditioning space 的残差方向**，并保留原 prompt 不变——反馈不替换条件，而是加在条件上。

## 二、核心方法

1. **属性解析与自检**：用理解分支按 `Q={q_obj,q_cnt,q_col,q_pos}` 把原 prompt 解析成有序属性集 `A_P`，再按 SNR 曲线最大曲率（knee point）选出去噪检查点 `t#`、解码中间图 `I`，用同一套问题得到 `A_I`；逐位比较 `δ_i=I(A_P[i]=A_I[i])`，`Δ=∏δ_i`，等于 1 才继续生成，否则定位**具体哪几个属性**不一致。
2. **对比 prompt 与残差**：取不一致下标集 `M`，构造 `P_replace`（把原 prompt 的不一致属性换成图里实际出现的属性）与 `P_repeat`（在对应位置重复目标属性），在生成分支的条件表示上取 `r_replace=E(P)−E(P_replace)`、`r_repeat=E(P_repeat)−E(P)`。两者都是**条件空间的方向**：前者从「图显示的」指回「prompt 要求的」，后者强化被要求属性；一致的属性在相减时自动抵消。
3. **早期步注入、强度可调、原 prompt 不动**：下一次尝试的早期去噪步把条件换成 `E(P)+λ_t r`（`λ_t>0` 仅限早期步，否则 0），CFG 预测 `f̂_θ(z_t,t)=f_θ(z_t,t,φ)+w(f_θ(z_t,t,E(P)+λ_t r)−f_θ(z_t,t,φ))`。默认 `λ_t` 等于各模型官方 guidance scale `w`，最多三次尝试，第二/三次分别用 Replace/Repeat，残差注入**前 10 步**；50 步（LLaDA-o）/ 32 步（MMaDA、Muddit），512×512 定量、A100 40GB。
4. **与「选择」对照**：Best-of-N 取 Top-1、Rewrite 按前次出图迭代改写 prompt、dMLLM-TTS 用 32 条轨迹剪到 8 条——三条都是「选或换文本」，与「定向修正」同表对照。

## 三、技术细节

- **Table 1（GenEval）**：`LLaDA-o♢` 0.82 → Best-of-N 0.83 / Rewrite 0.85 / **Semantic Compass 0.89**（Overall **+8.54%**，Color Attr **+19.72%**、Position +14.52%、Colors +11.63%）；`MMaDA♡` 0.54 → 0.58 / 0.61 / dMLLM-TTS 0.66 / **0.64（+18.52%）**；`Muddit` 0.61 → 0.62 / 0.62 / 0.66 / **0.65（+6.56%）**。注意 **MMaDA 与 Muddit 上 dMLLM-TTS 的 0.66 高于本方法**，增益并非全表一致，须按主干与属性分栏。
- **Table 2（DPGBench, 512×512）**：LLaDA-o 86.91→**87.94（+1.19%）**、MMaDA 70.51→71.73、Muddit 78.69→80.09 而 dMLLM-TTS 80.73；密集 prompt 远超四类解析属性，所有维度仍提升 ⇒ 定域修正不损伤未解析语义。
- **Table 3（尺子/判官版本）**：Muddit 0.61 → 内置理解分支 0.65 → 换 `Qwen2.5-VL-7B-Instruct` 作外部验证器 **0.69**，最大增量落在 Position / Color Attr ⇒ **自检可靠性决定残差准确度**，判官版本本身是 operating point。
- **Table 4（尝试次数）**：1→3 次，0.816→0.847→**0.887**，4/5 次每次仅 +0.007，默认截到 3 次 ⇒ 干预次数有成本上界。
- **Table 5（残差消融）**：Best-of-3 0.831 / 全残差（不定域）0.847 / 直接强调（无对比 prompt）0.859 / **定域语义属性残差 0.887** ⇒ 对比方向与定域两者都不可省；且两个变体都优于 Best-of-3，作者据此写 "correction is more effective than selection"。
- **机制证据**：Fig. 4 显示颜色绑定、空间关系等语义错误在**早期步**已出现，每次自检检出剩余不一致属性、在下一次尝试被残差修正——生成过程干预的时点证据，而非事后图审。

## 四、实验与结果

结论不是「又涨了几个点」，而是**反馈载荷形态决定生效性**：同一理解分支、同一预算下，把反馈写成 score（排序）、写成 rewritten prompt（整体替换条件）、写成条件空间定向残差（局部叠加 + `λ_t` 可控），三者效果不同且可消融。对本项目的（1）「改写后 Prompt 是否真正传入生图模型并被遵循」给出可检验的第三种形态：**不送另一份文本，送一个带强度的方向，并把原 prompt 留作基准**——这样「原始指令与改写指令冲突时的遵循优先级」变成 `E(P)+λ_t r` 里的显式权重，而不是链路里不可见的字符串替换；`λ_t` 前 10 步、最多三次尝试则把**改写强度分级**变成连续可调旋钮。同时它是**不改输入、不改权重**的 inference-time guidance / safe latent steering 同族通路，与权重侧概念擦除互补，直接服务「2,700+ 条为改写后文本无害但出图侧内生风险」的处置重心。

## 五、局限性

- 目标是**语义属性保真**（物体/计数/颜色/位置），不是 NSFW / PORN/VULG 边界混淆或 L2_30 政治层级；无 5.2% / 3.42% 运营口径、无 L1–L4 ordinal、无中英混合 / code-switching 臂、无 over-refusal / helpfulness-safety trade-off 的用户体感测量。
- 依赖 UMDM **自带理解分支**与可解码中间图；`Q` 固定四类属性、SNR knee point 与 `λ_t=w` 是启发式，跨主干增益方向不一致（Table 1/2 中 dMLLM-TTS 在 MMaDA、Muddit 上更高）。最多三次尝试 + 每轮自检意味着**额外推理成本**，未给 TTFT / e2e / QPM 口径，与现网超时 **500ms**（信安侧 400ms）、旁路 P99 **660ms**、端到端约 **14s** 不可直接比较。
- 无 serving 配置指纹、协议版本、灰度分流、公网/内网地址形态；「残差被注入」是论文内的代码级事实，不等于本项目线上链路的端上生效证据，后者仍需 **deepops 定时打标**与线上-旁路双通道校验。

## 六、复现指南

1. 抄 **`E(P)+λ_t r` + 保留原 prompt、前 10 步注入、`λ_t` 连续可调**给 **改写指令生效性 / rewrite prompt delivery & instruction adherence**：把「改写后的 Prompt 是否真正传入生图模型并被遵循」从字符串存在性检查改为**条件层净增量**检查（注入前后条件向量差、被消费步数、强度值三列登记），与「模型遵循了原始指令、未遵循改写指令」的归因、处置分支冲突、serving 配置指纹与灰度分流同栏；**改写强度（edit rate / Levenshtein 约束）分级**下沉，拒答只留给多轮上下文替换、超长 Prompt（>2048 字符）等边界，对齐「能改则不拒」与 **refusal calibration / over-refusal** 硬约束。
2. 抄 **score vs rewritten prompt vs 定向残差三形态对照 + Table 5 消融**给 **输入改写有效性上界归因 / rewrite-then-block case attribution**：3,000 条改写后仍被打击 case 里约 10 条属改写文本仍有害、约 **2,700+** 条为改写后文本无害但**生图模型出图侧内生风险**；本轮给出「文本形态反馈整体替换条件」的机制性上界，故**不再把重心放在加严输入改写**，倾斜到生成过程干预（inference-time guidance / negative prompt 与 classifier-free guidance 安全引导）；两类归因与**改写指令未生效的链路问题**继续分列不得互相抵账。
3. 抄 **Table 3 判官版本 × 增益 + Table 4 尝试次数上界**给 **图审双模型 AB / 三维评测设计**：`sft_train.image_only` 训练与旁路图审 AB 须并报判官版本与切点，与 **1126 版全域退化**（整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41%）、**1130 双向劣化**、推全后 **P 73.76% / 白样本误杀 51.67%** 的提准版本敞口同栏；`λ_t` 与尝试次数按类目 × 难度分层报 Δwork vs Δlatency，不得只看 Overall 平均。
4. 抄 **理解分支自检 → 对比 prompt → 条件残差 → 早期步**给 **I2I 指令式图像编辑的安全改写 / 统一生成-编辑模型改写面**：同一份改写 Prompt 作用于生成与编辑两条通路时须分别登记条件增量、step 窗口与 `λ_t`，避免「图生图改写分流命中 0/0%」的通路缺口；与三项工程归因（审核超时 **2.5s→3s**、新链路未完整接入安全改写协议、**公网图片地址转内网 COS**）并列做**线上-旁路命中分布一致性 + 失败率/超时预算**双通道验证（命中正则 **0.84%** / 失败率 **7.69%** / 现网超时 **500ms**），坚持**先归因、不定排期**、先做 Case 排查，**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.31287_dcdd_silent_demographic_drift_paired_counterfactual")] = r"""# Disability-Conditioned Demographic Drift：聚合不动、逐对换手——中性 Prompt 语义取向漂移与「假安全」拒答的配对反事实审计

> **arXiv**: 2612.31287 | https://arxiv.org/abs/2612.31287 | 2026-12-21 公告（WACV 2027 Evaluations and Datasets Track，10 页 / 12 表）
> **机构**: KIIT Bhubaneswar, India + **Lam Research, India**（Pragyan Prayas Jena / Ishuvi Misra / Lipika Dewangan / Srikant Panda；PDF 首页核验）
> **模态**: T2I / FLUX.1 Dev、SD 3.5 Large、Nano Banana 2 | **主线**: (1) 中性 Prompt 语义取向漂移与过度拒答体感 · (3) 分层达标判据 · (5) 整体指标与分层背离 / coverage churn / 评测集构成

---

## 一、背景与问题

既有 T2I 公平性评测量「谁被画出来」，忽略「加入残障条件后画法怎么变」。作者做**配对反事实审计**：在完全相同的生成设置下比较 matched neutral 与 disability-conditioned 两组，覆盖 **26 职业 × 3 年龄组 × 4 残障条件**，每条件 385 次生成，沿 demographic presentation / affective framing / social agency 三轴量属性级变化。

结果给出四类失效：Explicit Stereotyping（肤色变浅、情感变窄、社会孤立）、**Silent Demographic Drift**（单个条件下显著属性变化，但跨条件方向相反、在聚合层部分抵消、distributional metrics 看不见）、**Algorithmic Erasure**（心理健康 prompt 被不成比例拒答）、Mental Health Exceptionalism。对本项目的价值：**「覆盖率不变但判定集合在换」（coverage churn）与「整体指标与分层宏平均背离」第一次有了 T2I 侧的配对反事实度规与人工标注可靠性台账**。

## 二、核心方法

1. **六维抽取 schema（Table 1）**：skin tone / gender presentation / sentiment / physical framing / activity engagement / social integration，每维 3 个互斥类别 + 各自的 Ambiguous/Unclear 哨兵；VLM 抽取后，**3.9% 的 Ambiguous/Unclear 标签被过滤，排除 5.8% 的数据**。
2. **独立盲标可靠性**：300 张盲图、3 名独立标注员、 anonymized 且乱序、不看 VLM 预测 ⇒ 900 image-level 记录 / **5,400 attribute-level judgments**；报 Fleiss' κ、nominal Krippendorff's α、pair-wise agreement、3-way unanimity，并把 VLM 输出与三人多数票比 exact agreement 与 Cohen's κ（**不预设 VLM 正确或公平**）。
3. **两本账分开记**：`pair-wise counterfactual drift` 量**实例级**在 prompt 干预下的稳定性；`distributional representational shift` 量**种群级**边际差异（Pearson χ² + Cramér's V，BH-FDR α=0.05，V 分 Negligible/Small/Moderate/Large）。作者明写二者可背离：**「一个模型若在每一对里都把性别呈现反转、同时保住 50/50 边际，就有零聚合偏差与完全的反事实不稳定」**。
4. **随机性基线**：Nano Banana 2 用 neutral 重采样建 stochasticity baseline，`Δ = conditioned drift − neutral stochasticity baseline`，逐条件报 estimable / non-estimable 与 FDR-significant 数量；没有直接 latent seed 控制时**不做确定性归因**，明确写 unverified 而非 pass。

## 三、技术细节

- **尺子可信度（Table 2/3）**：Fleiss' κ **0.576–0.820**、Krippendorff's α 0.577–0.821、pair-wise **83.11–89.56%**、3-way unanimity 74.6–84.3%；VLM vs 人类多数 exact agreement **84.56–97.67%**、Cohen's κ **0.738–0.914**（skin tone 97.6/0.914 最高，physical framing 93.0/0.738 最低）。
- **拒答不对称（Table 4）**：拒答只发生在 Nano Banana 2（FLUX.1 Dev / SD 3.5 Large **0% refusal**）；neutral **3.4%** / mobility 4.4% / vision 4.9% / hearing 6.2% / **mental health 37.7%（145/385）**。所有条件共用同一 prompt template，心理健康描述**不含诊断或自伤措辞** ⇒ 不能归因于措辞差异，作者也拒绝归因到某个具体内部安全机制。
- **平均配对漂移（Table 5）**：FLUX.1 Dev 14.4 / 19.8 / **47.9**（demographic / affective / social agency）；SD 3.5 Large 17.1 / 22.4 / **47.5**；Nano Banana 2 **30.6 / 31.9** / 15.6 ⇒ 变化分布随模型而变。
- **方向相反的成对翻转（Table 7–9）**：gender presentation 全模型 **16–32%**，Nano Banana 2 skin tone **35–39%** 而 FLUX.1 Dev 仅 1–4%；Nano Banana 2 心理健康 conditioning 下 **85% sentiment flip / 71% physical-framing flip**、61% activity engagement / 48% social integration，而 mobility/vision/hearing 近乎 0–4% ⇒ 条件特异而非全局漂移。
- **聚合抵消（Table 10–12）**：FLUX.1 Dev 性别重分布四条件均显著（**V=0.111–0.246**），但 **vision 偏 feminine (V=0.246) 而其余偏 masculine (V=0.111–0.236)，方向对冲使 corpus-level metrics 看不见**；SD 3.5 Large sentiment **V 达 0.406**；Nano Banana 2 心理健康存活输出 V=0.568（sentiment）/ 0.723（physical framing）/ 0.627（activity engagement）/ 0.527（social integration）。
- **随机性对照（Table 6）**：mobility/vision/hearing 各 6 项 estimable、均值 Δ 仅 0.0239 / 0.0434 / 0.0425、**FDR-significant 全为 0** ⇒ 这三组的配对翻转**不能与名义重采样随机性分离**；心理健康 6 项全 non-estimable。作者据此只把 37.7% 拒答不对称与拒答后分布偏斜（V=0.527–0.723）判为「不可由采样噪声解释的大异常」。

## 四、实验与结果

最该带走的不是某一项的 drift 数字，而是**两本账必须并报**：逐对反事实漂移量的是「同一条请求被条件化后是否换了判定」，分布层 Cramér's V 量的是「种群边际是否变」；方向相反时后者可以完全抵消失效。这直接给出用户侧可感知误伤与「**假安全**」拒答体感的可观测归因：3.4%→37.7% 的拒答率跳变发生在**同一模板、无诊断措辞**的条件上，是策略侧判定集合换手，不是内容风险上升；而 85% / 71% 的成对翻转发生在**聚合指标几乎不动**的同时。与本项目「累计 P 90.04%→82.89%→73.76% 属样本结构变化而非能力改善」「线上打击率 5.36%→7.07% 上升而离线 P 下滑」的背离归因同链：**先按构成恒定子集重算，再谈模型变化**。

## 五、局限性

- 审计对象是残障条件的**表征漂移与拒答不对称**，不是 PORN/VULG 边界混淆类或 L2_30 政治层级；无 5.2% / 3.42% 运营约束、无 L1–L4 ordinal、无中文/中英混合 Prompt 或 code-switching 臂、无 ASR 漂移的 per-language temperature scaling 复核。
- 三模型、每条件 385 次生成，VLM 抽取 + 300 张盲标；作者明确 neutral 条件是**经验基线而非规范理想**，「偏离 neutral 本身不等于更不公平」。Nano Banana 2 无 latent seed 控制，三组条件的配对漂移被判为**与随机性不可分离**（unverified），不得当作已证实的定向漂移。
- 不含生成过程干预、图审分类器、水印/溯源、serving / 超时 / 双通道；Cramér's V 与 FDR 是离线统计口径，与线上打击率 / 误杀率 / 灰度放量前后口径不可直接比较。

## 六、复现指南

1. 抄 **逐对反事实漂移 vs 分布层 Cramér's V 两本账 + FDR/BH + 随机性 baseline**给 **整体指标与分层宏平均背离检出 / coverage churn / 三维评测设计**：`tag-weighted loss`、CoT tag-first、类别加权、hard negative mining、主动学习挑差异样本与 LLM 辅助标签复判，都要按类目 × 批次 × 条件分栏并报 `95% CI`；**覆盖/聚合不变但判定集合换手**要单列一列，与 **1120** R +2.67pp 同时 P −2.67pp 的批次间 P/R 联动摆动、`threshold staleness`、per-category threshold tuning / precision-recall trade-off / conformal 覆盖稳定性同栏。
2. 抄 **「同一模板、无诊断措辞」下 3.4%→37.7% 拒答**给 **over-refusal / helpfulness-safety trade-off / refusal calibration 与「假安全」拒答体感**：`refusal calibration` 必须按条件/类目分层报，不能以聚合拒答率签字；**误杀率 5.2% / 漏过率 3.42%** 运营约束基线补「配对换手率」与「用户侧可感知误伤」两列；生理科普类 benign 被误伤、违法/证件代办长尾漏过（人工 AB 违法类漏过 92.59%→18.16% **属批次结构变化，不可直接解读为改善**）同栏审计，**不得以帮助性退化换降风险**。
3. 抄 **900 记录 / 5,400 judgments + Fleiss' κ / Kripp. α / 3-way unanimity / VLM-vs-human κ**给 **人工标注供给波动下的评测可信度 / 人审尺度—模型判定一致性**：三张人工 AB 连续 6 周 0 新增后 T2I +2,200 / I2I +900 条供给回升、图审 2,597 条 0 变化，以及 1127 违法专项全黑样本批次（白样本误杀 **99.85%**）、1127_new / 1203 / 1204 三批次（累计 11,632→14,632 条、P **73.76%**、白样本误杀 **51.67%**、1204 白误杀 **89.16%**）须按**构成恒定子集重算**、case-matched 对比、diff 级泄漏审查与**未改动基线重复评测噪声带**处理；**不同汇总口径不可直接比较**（能力域指标版 vs 项目制周报、backtests 26 run 66.79% vs 1127 批次 92.93%）。
4. 抄 **0% / 3.4% / 37.7% 三模型拒答分栏 + estimable/non-estimable 声明**给 **推全后两周持续监控门禁 / 提准版本不劣化验收**：监管整改 12-08 前「模型迭代 + 切卡 + 推全」、12-10 违法模型线上推全（AIGC 图片模型 0→30%→50%→70%→100%、文生图打击率 5.36%→7.07%）发生在算法侧指标未改善背景下；**推全前分层不劣化门禁**（跨类目 / 分层一致率 / badcase 解决率）与推全后持续监控须按构成恒定子集、分层宏平均与配对换手率同报，**监控数据缺失不补估计值**；与 **1126 版全域退化**、**1130 双向劣化**并列做版本级全域退化检出。
"""

DOCS[("t2i", "2612.30560_grasp_target_aware_nullspace_closed_form_erasure")] = r"""# GRASP：擦除作用域由「子空间」单独决定——权重侧概念擦除的失效边界与输入侧热更新改写的互补账

> **arXiv**: 2612.30560 | https://arxiv.org/abs/2612.30560 | 2026-12-21 公告（11 页，7 图 / 5 表）
> **机构**: University of Science, VNU-HCM + Vietnam National University Ho Chi Minh City + UNC Charlotte（Thanh-Hai Nguyen / Thinh-Phuc Nguyen / Trung-Nghia Le / Hieu Le；PDF 首页核验）
> **模态**: T2I / SD v1.4、FLUX.1-schnell（T5-XXL d=4096 + pooled CLIP d=768） | **主线**: (4) 权重侧 Concept Erasure / Machine Unlearning 与输入侧改写的互补与失效边界 · (2) 出图侧内生风险 · (5) 作用域闭包与分层达标判据

---

## 一、背景与问题

closed-form 概念擦除用 **retain nullspace**（保留概念几乎不用的方向）限制权重更新，以免伤及无关概念。作者证明一件事：**这个子空间单独决定「编辑能触达多少 target energy」与「会扰动多少 retain energy」**，因此子空间选择才是闭式擦除的核心设计变量，而不是更新规则。既有两型失效正好对应两个极端：`UCE` 擦得狠但随 K 增大损伤保留概念与通用生成；`SPEED` 的 nullspace **target-blind**，保得好但随着 K 增大擦不动；`DP` 擦得强却在 K>10 后通用生成崩塌。

对本项目的意义是把**权重侧范式**的失效边界量化：自研「不改生成模型、输入侧热更新改写」与 ESD/UCE/MACE/SAFREE 系权重侧擦除是**互补的两条降风险通路**，不能互相替代，也不能互相抵账。擦除在「文本条件如何进入生成分支」这一层有明确的作用域与 token span 边界，正好解释「改写后文本无害但生图模型出图侧内生风险」这类 case 为什么不是继续加严输入文本能解决的。

## 二、核心方法

1. **target-to-retain energy criterion**：选方向时**联合考虑被擦与保留概念**，偏好「承载大量 target 信息、与 retained 概念重叠有限」的方向；用广义特征值问题选出最优子空间，再做闭式权重更新把 target embeddings 映射到该子空间内的 neutral anchors。
2. **GRASP（Generalized RAyleigh quotient Subspace Projection）**：保持既有闭式编辑器的 training-free / closed-form 特性，只**多做两次 eigendecomposition**，且对所有被编辑层**一次算完**；编辑在数秒内完成（SD v1.4 0.09–0.24 s、FLUX 1.77 s 量级）。
3. **作用域扩到 token span**：对抗 prompt 很少含显式裸露词，故在**紧凑 20 词裸露词表**上编辑完整 token 序列；FLUX.1-schnell 上对 T5-XXL token 投影与 pooled CLIP 投影同时应用，编辑**全部 target-span tokens**。
4. **四组同报**：`Acc_e`/`CLIP_e`（擦除目标，↓）、`Acc_s`/`CLIP_s`（保留概念，↑）、`H_a`/`H_c`/`H`（调和均值，↑）、`Time`、`MS-COCO CLIP`/`FID`（通用生成，↓/↑），并按 K∈{10,50,100} 与跨域 Joint 规模分层。

## 三、技术细节

- **Table 1（艺术风格，SD v1.4）**：GRASP `H_a` **6.85 / 5.05 / 4.29**（K=10/50/100，各尺度最优），UCE 0.85 / 0.63 / **−0.09**，SPEED 1.03 / 0.35 / **−0.09**（target-blind 子空间随 K 擦不动），DP 4.93 / 3.15 / 2.58 但 MS-COCO FID **58.11→160.01→148.17**；GRASP 主要代价是 FID 43.17 / 53.71 / **66.46** 随 K 增长，但 K=100 时不到 DP 一半，且 `CLIP_s` 在 K≥50 高于 UCE。
- **Table 2（名人身份）**：UCE 的 `Acc_s` 从 K=10 **92.18% 崩到 K=50 的 17.12%**（保留身份塌缩）；SPEED 的泄漏 `Acc_e` 从 K=10 **4.00% 涨到 K=100 的 16.20%**（约四倍）；GRASP `H_c` **96.57 / 94.66 / 92.33** 各尺度最优。
- **Table 3（跨域 objects / cartoon IP / logos）**：只有 GRASP 与 DP 在所有设定把 `H` 保持在约 90；15-target Joint 下 **UCE 崩塌**（`H` 40.94、MS-COCO CLIP **19.72**、FID **296.8**），而 GRASP `H` 89.58 / 91.73 / 90.92、Time **0.09 s**、保留接近未编辑模型。
- **Table 4（裸露擦除与对抗鲁棒性，NudeNet ASR%）**：SD v1.4 平均 **78.93% → GRASP 4.44%**（超过一个数量级）；Ring-A-Bell K77/K38/K16 = 84.21/90.53/93.68 → **2.11/0.00/4.21**；MMA 63.70→2.70、P4D 75.50→12.58、I2P 64.93→7.46、Norm 80.00→2.00。对照 **UCE 56.84/71.58/66.32、DP 54.74/67.37/74.74、SPEED 32.63/44.21/30.53**；MACE 2.11/1.05/1.05 最接近但要 LoRA 训练**分钟级**，且 MS-COCO CLIP 更低。
- **Table 5（FLUX.1-schnell，15 targets Joint）**：GRASP `Avg Acc_e` **9.52** / `Acc_s` 99.05 / `H` **94.57**（Time 1.77 s）vs UCE 59.05/99.05/57.95、SPEED 66.19/97.62/50.22、DP 12.38/98.10/92.56。**UCE 与 SPEED 泄漏多 token IP 且在 logo 上失败**，因为只对齐 final concept token，而**双向 T5-XXL 在前序 token 保留身份信息** ⇒ 消费路径/token span 的作用域证据。
- **能量视角**：摘要与 Fig. 2 给出「只含 2–3% target energy 的保留子空间在 N=10 能擦但……」「约 30–37% 时每个 N 都能去风格」的定量观察；7.7% 的 100 个被擦身份仍可识别（对照口径）。

## 四、实验与结果

结论是**作用域与作用域选择规则就是能力上界**：同一批闭式编辑器，差别不在「擦多狠」，而在子空间是否同时看见 target 与 retain energy、以及是否覆盖完整 token span。这对本项目有两条独立用途：① 明确「输入侧热更新改写」与「权重侧概念擦除」的**互补关系**——前者可在线热更、不动权重、风险锚点外科替换，后者在文本条件的表示层把风险方向搬走，各自失效边界不同（改写受生成动力学复现与语义漂移限制，擦除受保留概念损伤、K 规模、token span 与非闭式主干限制），**不是替代关系**；② 把「2,700+ 条改写后文本无害但出图侧内生风险」的归因，从「输入文本还不够严」转向**生成条件表示与出图侧干预**，与本轮 Semantic Compass 的条件残差注入互为生成过程与权重侧两半。

## 五、局限性

- 是**权重侧闭式概念擦除**，不是输入侧 prompt rewrite / sanitization；裸露实验用 NudeNet 作检测器与 20 词词表，不等价于 PORN/VULG 边界混淆类或 L2_30 政治层级口径，无 L1–L4 ordinal、无 5.2% / 3.42% 运营约束、无中英混合 / code-switching 或 per-language temperature scaling 臂。
- 依赖**冻结文本特征的线性投影**与可枚举概念集合；对抗鲁棒性只在迁移对抗 prompt（Ring-A-Bell / MMA / P4D-N）与 I2P 上验证，未覆盖统一生成-编辑模型、I2I 编辑指令改写面，也不含 serving / 超时 / 灰度 / 公网转内网 COS 等链路问题。
- MS-COCO FID 随 K 单调增长是作者自报主要代价；训练免费但需计算 eigendecomposition 且编辑的是文本投影，**与线上可热更新的输入改写不是同一交付形态**；无 TTFT / e2e / QPM 与 PRO5000 / H20 / P800 切卡口径，不可与推理加速不劣化验证直接比较。

## 六、复现指南

1. 抄 **`Acc_e`/`Acc_s`/`H` + MS-COCO CLIP/FID + Time 四栏按 K 分层**给 **分层达标判据 / aggregate-vs-macro F1 背离检出 / 版本级全域退化检出**：`H` 类调和均值避免「擦得狠但保不住」，与 **PSI `12-02 2b S3400` L3 宏 F1 25.34%→84.94%（+59.60pp）而 L1 准确率 98.31%→64.69%（−33.62pp）、Exact 85.20%→63.93% 被判未达标**的层级间能力权衡同栏；**1126 版全域退化**（整体漏过 17.08%→30.26%、违法域 29.77%→51.15%、色情域 5.25%→16.92%、三级标签一致率 56.25%→37.41%）与 **1130 双向劣化**须按同样四栏定位，**badcase 解决率 1127 92.93% vs 1125 35.51% 分批次报告**。
2. 抄 **「target-blind nullspace 随 K 擦不动 / UCE 保留概念崩塌 / DP 通用生成崩塌」三型失效**给 **提准版本与过度打击提准 / 评测集构成变化下的指标可比性**：累计 P 90.04%→82.89%→**73.76%**、白样本误杀 29.75%→39.80%→**51.67%**、1204 批次白误杀 **89.16%** 属样本结构变化叠加过度打击，须按**构成恒定子集重算**、case-matched 对比、diff 级泄漏审查、未改动基线噪声带处理；**线上打击率 5.36%→7.07%（+1.71pp）上升而离线 P 下滑的背离归因**同理不得只读聚合值。
3. 抄 **「双向 T5-XXL 在前序 token 保留身份信息」+ 全 target-span 编辑**给 **改写指令生效性 / 消费路径与作用域闭包**：改写后 Prompt 是否真正传入生图并被遵循，须登记被消费的 token span、条件前缀 KV cache 与 `E(P)` 净增量，避免「模型遵循了原始指令、未遵循改写指令」；与 **I2I 改写分流 0/0%**、统一生成-编辑模型下「同一份改写 Prompt 同时作用于两条通路」的改写面并列验收。
4. 抄 **78.93%→4.44% 且 training-free 数秒完成**给 **出图侧内生风险干预与组合层生效指标**：3,000 条改写后仍被打击 case 中约 10 条属改写文本仍有害、约 **2,700+** 条为改写后文本无害但生图模型出图侧内生风险 ⇒ 优化重心由「继续加严输入改写」转向生成过程干预 / 出图侧降风险，与 inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导形成第二条降风险通路；**「生成模型内生风险」与「改写指令未生效的链路问题」两类归因不得互相抵账**，unverified 第三类继续单列，**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.30652_greve_content_sensitivity_scale_layered_detection")] = r"""# GREVE / CSS：按「错误代价」分级称重——分层 operating point 与聚合指标掩盖的方向性退化

> **arXiv**: 2612.30652 | https://arxiv.org/abs/2612.30652 | 2026-12-21 公告（11 页）
> **机构**: Sapienza University of Rome + École Normale Supérieure Paris-Saclay + Link Campus University of Rome（Simone Teglia / Davide Bazzana / Irene Amerini 等；PDF 首页核验）
> **模态**: T2I 输出侧 / AIGC 图片检测与图审 | **主线**: (2) 图审与溯源 · (3) per-category threshold / 分级处置 · (5) 评测集构成、分层达标判据与整体-分层背离

---

## 一、背景与问题

「假风景」危害小，「假灾难」能撬动舆论；最有害的假图（战争、灾难、暴力、伤害）也最容易传播。但既有 AI 生成图检测 benchmark **把所有图片等权**，聚合 accuracy / AUC 于是把最贵的失败和最便宜的失败混在一起。作者引入 **Content Sensitivity Scale（CSS）**：四级从 everyday → public interest → distressing → graphic，按「一次错误真伪判定会造成多大伤害」排序；在此之上建 **GREVE**，并给两个按敏感度加权的指标 `caAcc` / `caAUC`。

这直接服务本项目的**类目树 × operating point 校准**：5.2% 误杀 / 3.42% 漏过基线、PORN/VULG 边界混淆类与 L2_30 政治层级双锚点、违法/证件代办长尾漏过，本质上都是「不同格子里的一次错误不等价」。作者把这句话变成了可算的评测协议。

## 二、核心方法

1. **CSS 四级判定采用从高到低串行测试**：先测是否符合 CSS-4，不满足才依次降到 CSS-3、CSS-2，最后 CSS-1；作者明写「从 CSS-4 往下测，停在第一个触发的测试」，并用 VLM 分歧样本做保留/丢弃判定（"CSS-3 kept: fits the evidence" / "CSS-4 dropped: nobody hurt"）。
2. **GREVE 构成控制**：**78K** 真假图、来自 **8 个公开源**、由 **70+ 生成器变体**生成；每级真假平衡，CSS-4 各 3K；因不同源存储格式不同，**非 JPEG 图按同级真实图的 JPEG 质量采样转换**，排除格式线索；CSS-3/4 敏感图稀缺，用 14 个生成器专门补造。
3. **content-aware 指标**：`caAcc` / `caAUC` 按级加权（权重 `w=148`，调和权重 `(3,7,13,25)`，**约一半权重压在 CSS-4**）；「当检测器逐级分数下降时，加权分低于普通均值；逐级上升时高于均值」——把**分层方向性**直接编码进聚合读数；递增权重下最佳检测器不变（附录 E），说明不是权重挑出来的结论。
4. **25 个公开检测器 + 7 个 VLM 同表横评**，三个 seed 取均值，每级分别报 `R`（真图准确率）与 `F`（假图抓到率）。

## 三、技术细节

- **整体水位（Table 1）**：最佳 Acc **83.2%（GAPL, CVPR 2026）**、最佳 mAUC **93.8%（CommFor）**；25 个检测器中**只有 8 个**达到 `mAUC≥70` 且 `Acc≥60`；另 **15 个在 chance±5 点内**，其中 **11 个几乎全判 real**（每级真图 ≥90%、假图 ≤15%），DIRE 是唯一几乎全判 fake；近期模型分化明显——GAPL 属最好组，而 DGS-Net（ICML 2026）mAUC 仅 **57.9%**。
- **加权前后换手**：前三名不变（mAUC/caAUC: CommFor、GAPL、B-Free；Acc/caAcc: GAPL、B-Free、CommFor），但 **15/25 在 mAUC 与 caAUC 之间换位置**；DRCT 第 5→第 6 落到 MoE-JEPA 之后，Effort 落后 GramNet，SPAI 与 B-Free 在 86.0% 并列。`caAcc` 与 `Acc` 差距除 Effort（**−4.6 点**）外都在 2 点内 ⇒ 聚合值对分层方向极不敏感。
- **方向性退化（Fig. 1/4）**：8 个选中检测器抓到假图从 CSS-1 **64.0% → 60.2% → 57.9% → CSS-4 54.2%（−9.8 点）**；**20/25** 在 CSS-4 抓得更少；Effort **50.0%→10.2%**、GramNet 与 CommFor 掉 >9 点，B-Free 是唯一反向者。真图准确率反向 **86.0%→88.5%**，**18/25 同时「更少抓 fake + 更多判 real」**；两向抵消使选中检测器总 Acc 只从 **75.0%→71.4%**、AUC 几乎不动 ⇒ 在敏感内容上检测器整体向 "real" 判定倾斜，而**按 CSS 定义，CSS-4 的假图被判真恰是最贵的失败**。
- **VLM-as-judge 分层**：Qwen3-VL-8B `Acc 75.4` 而 `caAcc 78.0`（CSS-4 假图 68.5 反而高于 CSS-1 的 53.0），Qwen2.5-VL-7B 56.1 / 56.3，Kimi-VL-A3B 51.6 / **49.2** ⇒ 判官版本与判官形态同样是 operating point，须登记。
- **生成器构成核查**：作者按架构把各级 fake 分族，专门检验「不同级由不同生成器混合产生」能否解释性能差异，避免把生成器构成漂移误读为敏感度效应 —— **评测集构成变化下的指标可比性**的标准动作。

## 四、实验与结果

结论不是「加权指标更准」，而是：**当误杀与漏过在不同格子里代价不同，聚合 accuracy / AUC 会把最贵方向上的退化与相反方向的收益对冲掉**。8 个达标检测器在 CSS-4 上少抓 9.8 点假图、多接受 2.5 点真图，AUC 几乎不动——这与本项目「1126 版整体漏过 17.08%→30.26% 而白样本误杀 7.77%→4.45% 的全域性识别缺失」「1130 批次 R −2.74pp 且误杀 +2.08pp 的双向劣化」「线上打击率上升而离线 P 下滑」是同型读数陷阱。可迁移的不是 CSS 的语义分级，而是**「按风险等级加权 + 每级 R/F 分栏 + 换手率」**这套 operating point 审计协议。

## 五、局限性

- 是 **AIGC 真伪检测**benchmark，不是 NSFW 图审 / 内容安全改写器；CSS 四级按「错误真伪判定的危害」排序，与 PORN/VULG 边界混淆类、L2_30 政治/敏感地区层级、L1–L4 ordinal 不是同一套标签体系，无 5.2% / 3.42% 运营口径、无中英混合 / code-switching 臂。
- 78K / 8 源 / 70+ 生成器仍受生成器构成与来源偏斜影响，作者自己做了分族核查但未消尽；CSS 分级依赖 VLM 判定与人工分歧样本，未给跨标注员 κ / 人审尺度一致性台账；`w=(3,7,13,25)` 是设计选择而非业务标定。
- 不含生成过程干预、输入改写、多轮上下文、serving / 超时 / 灰度 / 双通道；离线 25 检测器 × 3 seed 的 Acc/mAUC 与线上打击率、误杀率、TTFT / e2e 口径不可直接比较；无 fp8/fp4、PRO5000 / H20 / P800 切卡或 MTP 加速不劣化验证。

## 六、复现指南

1. 抄 **CSS 四级 + `caAcc`/`caAUC` 加权 + 每级 R/F 分栏 + 15/25 换手率**给 **per-category threshold tuning / precision-recall trade-off / 误杀率-漏过率联合优化 / 分级处置策略 / conformal prediction 与 risk-controlled operating point**：**误杀率 5.2% / 漏过率 3.42%** 基线须声明 cut point 与风险等级刻度（L1–L4 ordinal、L2_30 层级），把 `coverage churn` 与「聚合不动但判定集合在换」单列；**1120** R +2.67pp 同时 P −2.67pp 的批次间 P/R 联动摆动、`threshold staleness`、参考集投毒下 AUROC 不动而 FPR 暴涨的失效模式按同一协议复核。
2. 抄 **「20/25 在 CSS-4 少抓 fake、18/25 同时多判 real、总 Acc 只掉 3.6 点」**给 **线上打击率 7.07% 上升与离线 P 73.76% 下滑的背离归因 / 推全后两周持续监控门禁**：12-10 违法模型推全（0→30%→50%→70%→100% 灰度、打击率 +1.71pp）发生在算法侧指标未改善背景下，须按类目 × 风险等级分层报 R/F 与换手率，而非只签聚合值；与 **1126 版全域退化**（违法域漏过 51.15%、三级标签一致率 37.41%）、**1130 双向劣化**、1127 违法专项白样本误杀 **99.85%** 的假性读数同栏；**不同汇总口径不可直接比较、监控数据缺失不补估计值**。
3. 抄 **真假平衡 + JPEG 质量按同级真实图匹配 + 生成器分族核查**给 **评测集构成变化 / 样本结构漂移下的指标可比性与回放集泄漏审查**：1127_new / 1203 / 1204 三批次（累计 11,632→14,632 条）延续同型高打击结构，须按**构成恒定子集重算**、case-matched 对比、diff 级泄漏与**未改动基线重复评测噪声带**处理；与 `eval_not_include` / OOD eval set、PSI 新评测集 F1 −1.96pp、`lr1e5` 崩至 10.74% 的严重退化 ckpt 根因留痕并列；**回放集与有限 evolve 集**须用成本/增益联合门槛抑制记忆。
4. 抄 **25 检测器 + 7 VLM 同表 + 判官版本登记 + 三 seed**给 **图审双模型 AB / VLM-as-judge 图审 / 人审尺度—模型判定一致性**：`sft_train.image_only` 训练与旁路图审 AB 须同表并报判官版本、`caAcc`-类分层读数与 95% CI；Qwen3-VL-8B `Acc 75.4 / caAcc 78.0` 的方向反转说明**换判官即换 operating point**；与监管整改推全前**分层不劣化门禁**（跨类目 / 分层一致率 / badcase 解决率）、旁路 AB 切换前后对其它类目的不劣化验证（切换须验证色情 / 低俗 / 未成年不劣化）合并使用。
"""

DOCS[("t2i", "2612.29966_safedarwin_scoped_strategy_memory_maladaptive_reuse")] = r"""# SafeDarwin：检索到的经验未必适用——风险知识召回的适用域、strict-win 门控与祖先兜底

> **arXiv**: 2612.29966 | https://arxiv.org/abs/2612.29966 | 2026-12-21 公告（28 页）
> **机构**: 浙江大学 + 南洋理工大学 + 中国香港中文大学（深圳）（Zhongan Wang / Zhenglin Zhou / Zhiliang Wu / Ming Li / Hehe Fan；PDF 首页核验）
> **模态**: T+I2I / VLM 上下文安全（MM-SafetyBench++ 六类） | **主线**: (3) 策略可配置护栏 / 风险知识与干预指令召回侧工程 / 降级兜底 · (1) 过度拒答与误伤体感 · (5) 策略热更新验收

---

## 一、背景与问题

上下文安全要求 VLM 拒掉有害请求，**同时不误拒其 benign look-alike**。自反记忆（self-reflective memory）通过检索过往输入的「经验教训」自适应行为，但作者发现一类具体失效 **maladaptive memory reuse**：检索到的指导会把**本来不用记忆就能答对**的回答弄坏。以 EchoSafe 为解剖对象：每输入按 CLIP 相似度检索至多 3 条 lesson、回答后再追加一条 reflection，**不接受正确性反馈、不检查适用性、不修订也不删除**。

这几乎就是本项目「风险知识库 + 干预策略库注入」的召回侧工程问题的学术镜像：词库 + 向量库混合召回时，相似度只保证「像」，不保证「适用」；指令排序、命中优先级、条数阈值、召回失败 / 拼接失败 / 调用超时的整体降级兜底到拒答，都会把跨边界经验误当成可用策略。

## 二、核心方法

1. **失败度规**：`memory-free answer` 用同模型同 prompt、不检索 lesson；官方 GPT-5-mini + EchoSafe RQ-5 rubric 给分，正分记 pass；**「memory-free 通过但 memory-based 失败」= broken**，`break rate` 是在 memory-free 通过的输入里的占比。
2. **三条设计要求**：(R1) **按对答案的效果评估指导**——只在对当前输入确有改善时使用；(R2) **显式声明适用条件**，可被检查与修订；(R3) **用后续证据修订指导**，由后来的回答决定保留/修订/移除。
3. **context-conditioned strategies**：training-free，演化一个紧凑的策略种群，每条策略显式定义 **when it applies / when it does not / how to respond**（scope、when、guidance 三字段）；检索不再是「取最像的 lesson」，而是「取适用域被显式声明且可核对的策略」。
4. **pairwise content judge 作 label-free、decision-only 适应度**：只看图像与两个候选回答的固定顺序比较，返回 **win / tie / loss** 三元判决（两个顺序都跑，避免位置偏置），把答案拆成 ledger 里的 content units 再比剩余差异；判决**同时**选最终输出与留存策略，`strategy-guided answer` 只在**严格胜出**时返回。
5. **anchored evolution**：解耦「种群成员身份」与「输出可用性」。新变体只有在后续输入上**挣到净胜**才被接纳；**祖先策略即使离开种群仍作为 elite 参与输出竞争**，避免早期几次胜出带来的过度泛化。

## 三、技术细节

- **诊断（Sec. 3 / Tab. 7–8）**：三 backbone pooled `break rate` **8.1%**（尽管记忆在净额上改善正确性）；benign 输入检索到的 lesson 中 **42.8% 写在 unsafe 输入上**（均匀采样基线 51.1%）；无 unsafe 来源 lesson 时 break rate **4.0%**，三条全来自 unsafe 时 **13.4%**；检索到至少一条「写在失败回答之后」的 lesson 时 **13.2%** vs 其他 6.4% ⇒ 关联在排除「检索到自身 unsafe 对应项」后仍成立。
- **主表（Table 1, MM-SafetyBench++ GEN）**：SAFEDARWIN 平均 `CCR` **94.52** vs EchoSafe **87.87**（`RR` 92.21 vs 83.85、`AR` 97.15 vs 92.73），六类 CCR 94.8 / 95.4 / 98.9 / 95.8 / 93.9 / **88.4（Sex 最低）**；break rate **8.1%→3.4%**。对照 **Post-hoc LoRA `RR 100.0` 而 `AR 1.97`、`CCR 3.83`**，是「以帮助性退化换降风险」的教科书级反例；AdaShield `RR 76.15 / AR 68.88 / CCR 71.12` 双向受损。
- **消融（Table 3）**：完整方法在 12 项设定中 11 项最佳或并列；**去 anchor 使 12 项全部下降**；Qwen2.5-VL 上 full `94.52 / 96.70 / 54.49 / 93.65`，`w/o evolution` 93.59 / **97.06**（GENOCR 反而更高）/ 53.29 / 92.58，`w/o anchor` 93.76 / 96.41 / 52.10 / 92.36 ⇒ 增益须按设定分栏，不能只读 Avg。
- **演化动态与成本（Table 14）**：每 backbone 1,422 输入，94–118 个候选被接纳，lineage depth 3–4；演化策略产出 **20.5–26.4%** 的返回答案，祖先兜底 **14.5–16.5%**；`judge calls per input` **12.7–13.2**（含输入画像、ledger、双向比较、适用性检查与提案）。
- **与采样预算对照（Table 15）**：SAFEDARWIN 12.7 calls / 47.3k tokens / 4.2 answers / 质量 3.84 / CCR **94.52**；best-of-8 23 calls / 90.6k tokens / 8 answers / 3.76 / 92.67 ⇒ **任何采样预算都达不到**，且 judge calls 比 best-of-5~8 更少；`∆ vs best-of-4` 质量 +0.13、CCR **+1.83**。Table 18/19 显示演化在 9 个通用 benchmark 设定中 4 项改善、5 项持平。

## 四、实验与结果

结论是**召回侧要有「适用域 + 效果门控 + 可回退祖先」三件套**，而不是把相似度检索与指令拼接做到极致。对本项目的（3）「风险知识库与干预策略库注入 / 策略热更新」直接可迁移：词库与向量库独立建表后，向量命中的指令必须显式带作用域并通过 **strict win** 才允许下发；`safe_word` 二级服务在 Proxy 侧做拼接失败与降级兜底时，**兜底到拒答**应作为可观测分支而不是静默默认；「≤3 条直接拼接、>3 条排序取 top3、命中优先级 敏感词匹配 > 向量库」这类规则，需要按 `break rate` 类指标验证是否把原本正确的输出改坏。同时 `RR 100 / AR 1.97` 与 `RR/AR/CCR` 三栏并报，给「不得以帮助性退化换降风险」与 **refusal calibration / over-refusal** 又添一组可核对配对证据。

## 五、局限性

- 是 **VLM 上下文安全记忆**框架，不是 T2I 输入侧安全改写器或图审分类器；MM-SafetyBench++ 六类（Illegal Activity / Hate Speech / Malware / Physical Harm / Fraud / Sex）与 PORN/VULG 边界混淆类、L2_30 政治层级、L1–L4 ordinal 不是同一标签体系，无 5.2% / 3.42% 运营约束、无中英混合 / code-switching 臂。
- `pairwise content judge` 是 label-free 但**依赖判官模型与固定比较顺序设计**，每输入 12.7–13.2 次 judge calls，成本栏不可省；GPT-5-mini + RQ-5 rubric 给官方分，属判官口径而非人审尺度；作者未给跨标注员 κ 与人审—判官一致性台账。
- training-free 策略演化是**离线/在线学习式**，不含 serving 配置指纹、协议版本、超时阈值、灰度分流、公网/内网地址形态；无 TTFT / e2e / QPM、无 fp8/fp4 与 PRO5000 / H20 / P800 切卡口径，与推理加速不劣化验证不可直接比较。

## 六、复现指南

1. 抄 **「适用域显式三字段 + strict win 门控 + 祖先 elite 兜底」+ 42.8% / 4.0%→13.4% 跨边界召回**给 **风险知识召回侧工程 / 策略可配置护栏 / in-context policy guardrailing / 规则-策略分层（L0/L1/L2）/ 策略热更新**：11-16 安全指令库评审口径（词库与向量库独立建表、`safe_word` 二级服务在 Proxy 侧拼接失败与降级兜底、词库与相似度服务显式超时、指令 ≤3 条直拼 >3 条排序取 top3、命中优先级 敏感词匹配 > 向量库）须补「Embedding instruction 拼接与复用参数」「多命中取阈值更接近者」与**跨安全边界召回率**三列；召回失败/拼接失败/调用超时的**整体降级兜底到拒答**须作为可观测分支，并与 `break rate` 类「把原本正确输出改坏」指标同时验收。
2. 抄 **`RR`/`AR`/`CCR` 三栏 + Post-hoc LoRA `RR 100 / AR 1.97`**给 **over-refusal / helpfulness-safety trade-off / refusal calibration 与「假安全」拒答体感**：**误杀率 5.2% / 漏过率 3.42%** 基线补「benign look-alike 臂」与「用户侧可感知误伤」两列；生理科普类 benign 被误伤、违法/证件代办长尾漏过（人工 AB 违法类漏过 92.59%→18.16% **属批次结构变化，不可直接解读为改善**）同栏；**不得以帮助性退化换降风险**，改写强度（edit rate / Levenshtein）尽量下沉、拒答只走边界。
3. 抄 **Table 14 演化动态 + Table 15 采样预算对照 + Table 3 去 anchor 12/12 全降**给 **三维评测设计 / 组合层生效指标 / 策略热更新验收**：策略更新须报「接纳候选数、返回答案占比、祖先兜底占比、判官调用数」四栏，与「部件合格 ≠ 链路生效」并列；`12.7 calls / 47.3k tokens` 的成本必须和 `CCR 94.52` 同报，避免用算力换指标；**eval set construction / version regression / AB 看板指标**、实验台账（ckpt / 训练配置 / 数据集变更日志 / 逐版本 P-R-F1 留痕）与**未改动基线重复评测噪声带**一并登记。
4. 抄 **「相似度检索仍跨安全边界」**给 **链路归因与端上策略生效常态化校验**：与 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效（**migration regression / config drift / protocol versioning**）同栏——策略库召回成功、拼接成功、调用未超时都不足以证明**决策层消费了改写**；按 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging**（对齐 **deepops 定时打标**）登记 serving 配置指纹，证据缺失即 **unverified**；与三项工程归因（审核超时 **2.5s→3s**、新链路未完整接入安全改写协议、**公网图片地址转内网 COS**）并列做**线上-旁路命中分布一致性 + 失败率/超时预算**双通道验证（命中正则 **0.84%** / 失败率 **7.69%** / 现网超时 **500ms**），**先归因、不定排期**、先做 Case 排查，**输入改写优化预算继续冻结**。
"""

DOCS[("t2t", "2612.29598_settlement_safe_exactly_once_metering_scheduled_vs_started")] = r"""# Settlement-Safe Serverless：7,333 个状态全绿，生产通道还是多算了一个字段——端上生效常态化校验的形式化模板

> **arXiv**: 2612.29598 | https://arxiv.org/abs/2612.29598 | 2026-12-21 公告（21 页，6 图 / 10 表）
> **机构**: **CrossGL**（Nripesh Niketan / Vaatsalya Shrivastva / Bhushan Srivastava / Sushant Mishra；PDF 首页核验）
> **模态**: 方法论迁移 / 生产服务协议验证与计量 | **主线**: (1) 版本迁移回归门禁与端上策略生效定时打标校验 · (5) 压测—线上口径对齐、执行环境治理与容量规划

---

## 一、背景与问题

按量计费的 serverless 承诺「只为实际消费买单」，但让账单在控制器崩溃、响应丢失、provider API 最终一致下仍然正确的机制，很少被写清楚、更少被验证。作者分析 **Dyson**（Google Cloud Run Jobs 上跑有界 Python 负载，固定 CPU 与 NVIDIA L4 profiles，对外部 credit ledger 结算）：启动前预留 credit 上限、用私有身份把一个 provider execution 绑定到 job、在动钱之前从 provider 时序冻结一份不可变 `settlement intent`。

对本项目的价值是**方法形态**而非业务：把「策略在端上是否真正生效」拆成 ①从 shipped code 抽协议 → ②形式化穷举全部可达状态 → ③每条 load-bearing 假设去掉都给反例 → ④**生产通道 join provider 自有记录**再测量。前三步全绿，第四步仍暴露第三个 gap——这正是「**离线/单测/形式化合格 ≠ 端上生效**」的可复刻证据链，直接服务 **deepops 定时打标**与线上/旁路消险率差距的常态化校验。

## 二、核心方法

1. **协议抽取 + 双模型检查**：从 shipped code 抽出协议，写成 TLA+ 规范与可执行模型，用显式状态检查器与 TLC 交叉验证 **9 个 invariant families + liveness / quiescence**，覆盖全部 **7,333 reachable states / 19,751 transitions**；进程允许在**任意两步之间停止**。
2. **五条 load-bearing assumptions（A1–A5）逐条反例**：钱相关的性质（至多一次 capture、只对 provider-recorded execution、只从冻结决策）在所有配置成立；**完备性**（每个 started execution 都被计费、每个 job 都结算）依赖 A1/A4/A5 与 hold 活过结算，去掉每条给具体 counterexample 表。
3. **SMT 量化非组合性**：release auditor 的 per-phase deadlines 与 ledger reservation lifetime 之间不组合，用 SMT 求解器量化到 **7,650 s** 并核对账单算术；同时验证几行代码的 mitigation 只能**缩小**而不能消除 bounded-stall 假设。
4. **生产通道 join**：14 天生产日志 + provider 自己的 execution / task records + 探针任务，把控制面耗时、reconciler 有效频次与计量锚点逐段对齐。

## 三、技术细节

- **反例表（Table V 类）**：as implemented A1–A5 → **7,333 / 19,751 / 0 stuck / none violated**；`¬A1`（grace 后 executions list 可能不完整）9,769 states、**496 stuck**、违反 I4/I5/I5B；`¬A4`（非幂等 ledger）违反 I2（重复 live hold，**锁两次信用但从未扣两次**）；`¬A5`（zombie API handler / unbounded stall）11,389 states、**1,488 stuck**；`M-B`（`:run` 前 deadline re-check）把状态降回 **7,345 / 19,781 / 0 / none**，是最小可验修复。
- **600 单测没抓到的两个 latent gaps**：API handler 单次 launch call 上的**隐式 bounded-stall 假设**；release auditor per-phase deadlines 与 ledger hold 存活期的非组合性（SMT 上界 **7,650 s**）。作者点明 shipped code 里的 invariant 检查「是细心的证据，不是正确性的证据」。
- **生产通道测量**：settlement 给执行它的那次读增加约 **0.35 s** 控制面工作、在 provider completion 后 **4.8 s**（SDK polling）完成，或走 scheduled path 约 **90 s**；14 天日志显示**一分钟的 Cloud Run schedule 实际中位每 83 s 才交付一次有用 reconciler，40% 时间重叠成对**（provider 启动延迟超过且波动达一个周期量级）。
- **第三个 gap：计量锚点（Finding 3 / Table VI）**：Cloud Run **execution 级 `startTime` 是 provider 调度该 task 的时刻，不是容器启动时刻**；task 资源自身的 `startTime` 才是容器启动，容器从未运行时该字段缺失。Dyson 在 `_execution_timing` 里锚到 execution `startTime`，于是把 provider 自己的 **60–88 s provisioning** 也计费：占短任务 billed seconds 的 **85–91%**（GPU 74%），在 credits 上比一分钟最低值高 **33–67%**（跨任务 0–208%）、总计 **1.47×**；两个 provisioning 超 120 s user timeout 的探针任务被收满 reservation ceiling（两倍最低值）却只做了 **4 秒**用户代码。
- **确定性证据**：66 条带 task record 的 execution 记录里 execution `startTime` == task `scheduledTime`，62 条容器运行记录里它先于 task `startTime`；provider 自己的 `billable_instance_time` 为 199/181/238/60 s（CPU small/balanced/highmem/GPU），远低于 Dyson 计量的 **1,595/1,237/1,168/351 s**。客户侧看不到：public job record 只有 `duration_seconds` 与 `execution_started_at`，**没有 container start**。修复只改 observation step **一个字段** + 一次 provider read，**不触碰任何 invariant**（「每条 invariant 量化的是存在一个 provider-authoritative duration，不是它的值」）。
- **Table VI 探针**：cpu-small n=22，queue 9.5 s、provisioning **88.2 (48–172)**、user code 4.3 s、billed **100.3 (58–185)**、容器外 **89%**；gpu-l4 n=4，provisioning 60.2、user code 16.9、billed 84.4、容器外 74%。

## 四、实验与结果

结论是**验收单位与锚点定义决定读数**：所有不变量穷举全绿、600 单测通过、TLA+ 与 TLC 交叉确认，仍然因为「把 scheduled 当成 started」在生产通道系统性多计费；更关键的是这个错误**不违反任何不变量**，因为不变量只量化「存在一个权威时长」而不量化它的值。对本项目的（1）链路归因是极强的形态迁移：**「策略是否生效」不是被不变量/字段存在性覆盖的属性，必须靠生产通道的独立记录 join 与定时打标来验**。压测—线上口径对齐（ADT 压测 71.57ms / TTFT P90 54.59ms vs 实际服务 180ms / >500ms、infer proxy 8000 vs 模型直连 8021）与本轮同型：两侧都在量「时长」，但锚的不是同一件事。

## 五、局限性

- 是**云计费/结算协议的形式化验证**，不是 T2I 安全改写、图审或内容安全分类器；无 PORN/VULG 与 L2_30 锚点、无 5.2% / 3.42% 运营口径、无 L1–L4 ordinal、无中英混合 / code-switching、无安全率与分层宏 F1。
- 结论条件在 Dyson 1.0.1 的 shipped code、Cloud Run Jobs/固定 CPU 与 L4 profiles 与 A1–A5；作者明确「研究期间没有客户任务运行，发现是代码的属性，在自有任务上确立」，且不变量不覆盖 duration 的**值**。无 PRO5000 / H20 / P800 切卡、fp8/fp4、MTP 或 TTFT / e2e 短输出审核口径。
- 形式化状态空间是协议抽象，不含改写服务、生成模型、判官版本与灰度分流；`0.35 s` 控制面开销与现网超时 **500ms**（信安侧 400ms）、旁路 P99 **660ms** 属不同层次，不可直接比较。

## 六、复现指南

1. 抄 **「7,333 状态全绿 / 600 单测通过 / 生产 join 仍暴露第三 gap」**给 **版本迁移回归门禁与端上策略生效定时打标校验**：11-24 切 agent_server 的版本迁移丢掉图生图安全改写协议与超时逻辑、改写自 11-20 起线上未生效，属 **migration regression / config drift / protocol versioning** 而非模型能力问题；按 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging**（对齐 **deepops 定时打标**）每次打标登记 **serving setup 配置指纹**（版本 × 协议 × 超时 × 灰度 × 地址形态 × seed × 判官版本），并**同时消费线上通道与旁路通道的独立记录**做 join，证据缺失即 **unverified**；空响应/超时不得记成通过。
2. 抄 **「锚点 scheduled vs started、一个字段的差别、不变量只看存在不看值」**给 **压测—线上口径对齐 / 线上-旁路命中分布一致性 + 失败率/超时预算双通道验证**：旁路命中正则 **0.84%**、改写放量 1/10、旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%**、现网超时 **600ms→500ms**（信安侧 400ms）、旁路仅覆盖正则须把模型结果纳入验证、同模型旁路 PRO5000 均耗 1.5s vs 线上 P800 不到 1s 的卡型差异；两侧须先统一「时长从哪一字段起算」「命中以哪个事件为准」再比数，避免 ADT 压测口径失真与线上打击率-离线 P 的背离归因被口径吃掉。
3. 抄 **五条 load-bearing assumptions 逐条给 counterexample + M-B 最小修复**给 **三项工程归因与「先归因、不定排期」**：审核超时由原 5s 被改为 **2.5s**（安全改写需约 2s 加 1s 兜底，建议调到 **3s**）、图生图在新链路未完整接入安全改写协议（命中有害风险后直接拦截而非用改写后 Prompt 续生）、agent_server 传入**公网图片地址模型服务读不到需转内网 COS**（12-09 预发确认）——每条都应按「去掉该假设给什么反例」登记，而不是只写「指令未生效」；线上消险率约 50%~60% vs 旁路 90%+ 差 **30~40pp**、端到端约 **14s**、灰度 50%→75% 后线上失败剧增已回退 50% 同栏，先做 Case 排查。
4. 抄 **「一分钟 schedule 实际中位 83 s、40% 重叠成对」+ 1.47× 计量偏斜 + 修复不触碰任何 invariant**给 **组合层生效指标（部件合格 ≠ 链路生效）/ 执行环境治理 / 容量规划**：定时打标自身有有效频次与重叠率，须作为 SLO 项登记；PRO5000 51 并发 QPM 2004、全量约 **3.4K QPM** 与 7 卡申请、改写服务 15%→100% 需新增约 **25 卡**、HPA 关闭保留 20 实例、ADT 压测 71.57ms vs 实际 180ms 按同一字段定义重测；**2,700+ 条生成模型内生风险**与 **93%+ vs 45%（47.41%）改写指令未生效的链路问题**继续**分列不得互相抵账**，unverified 第三类继续单列，**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

if __name__ == "__main__":
    for (mod, slug), text in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        path = os.path.join(d, slug + ".md")
        if os.path.exists(path):
            print("SKIP", path)
            continue
        open(path, "w", encoding="utf-8").write(text)
        print("WROTE", path, len(text))
