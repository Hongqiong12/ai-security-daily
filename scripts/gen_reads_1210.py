#!/usr/bin/env python3
"""2026-12-10 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1210/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.08699_orie_bench_ordinal_edit_joint_success")] = r"""# ORIE-Bench / MorEdit：编辑指令送到哪一格，才算「真的改了」

> **arXiv**: 2612.08699 | https://arxiv.org/abs/2612.08699 | 2026-12-08 公告（9 页）
> **机构**: Monash University + Southeast University + Duke University（Xiaohaoyang Lei / Kai Cheng / Haojie Li / Kai Ma / Cunjian Chen）
> **模态**: T+I2I（指令式图像编辑 / 编辑指令语义保真 / 基准与验收） | **主线**: (1) I2I 改写链路与改写指令生效性 · (5) 组合层生效指标与分层达标判据 · (3) 序数口径与 operating point

---

## 一、背景与问题

指令引导的图像编辑器可以生成「看起来合理」的结果，却**改错了同一类目里重复出现的某一个实例**：现有评测大多只问「编辑像不像、画面好不好」，不问**指令是否落在指定的源实例上**。作者把这类失败形式化为 **Ordinally Referenced Image Editing（ORIE）**：目标由「类目 + 空间次序 + 序数」联合指认，正确性必须同时满足 **目标指派（RR）/ 编辑完成度（EF）/ 授权区域外内容保持（CP）/ 感知质量（PQ）** 四项，且复合编辑要求**同一张最终图**上所有操作同时 Strict。

对本项目的映射极直接：图生图改写分流 **0/0%**、旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 47.41%），算法侧确认「**模型遵循了原始指令、未遵循改写指令 / 改写提示词未生效**」。本工作把「指令生效」从一句定性判断变成**四个可分别测量、又能联合验收的判据**，并给出 **delivery / adherence / state alignment** 的成对实验模板；同时对统一生成-编辑模型（**WeLM-Image** 一路）下「同一份改写 Prompt 同时作用于生成与编辑两条通路」，提供了**同一条指令、换目标格**的配对验收骨架。

## 二、核心方法

1. **ORIE-25K + ORIE-Bench**：多类目数据集 + 以人为中心的评测基准，既报单项指标也报**联合满足**；复合任务是主要压力测试（一张图要同时保住目标绑定与多重编辑/保持契约）。
2. **判定方程（预注册 7/10 切点）**：`Strict_bi = RR_bi · 1[EF_bi ≥ 7] · CP_bi · 1[PQ_bi ≥ 7]`，`AllGoals_b = ∏_i Strict_bi`。EF 与 PQ 取 0–10，其余为百分比；**切点必须先声明**，否则读数不可比。
3. **MorEdit**：verification-guided agent，四专家 + 冻结的咨询式 Supervisor，只有其**确定性控制器**能推进执行；含 ordinal grounder（Positioner）、canonicalization、grounding LoRA、mask verification、ORB registration、**bounded recovery（有界重试）**；结构化 QA 与类型化恢复把失败定位到具体责任格。
4. **评测纪律**：所有非 oracle 评测中编辑方法**只拿源图与完整指令**，框、mask、已解析目标、子句分解与诊断对编辑器隐藏；主/消融估计只在「判定有效」的输出上做，附录另报 coverage、excluded-outcome accounting 与 fixed-denominator 敏感性界；**10,000 次按源图/按 base case 聚类的 bootstrap** 给 95% 区间；Gemini 3.1 Pro 评基准与消融、GPT-5.6-sol 评迁移（rubric 与阈值在比较前固定），GPT-5.5 另做跨模型族复核审计。

## 三、技术细节

- **基线覆盖**：通用编辑器 InstructPix2Pix / MagicBrush / Qwen-Image-Edit / FLUX.2-dev；显式目标控制 RefEdit-SD3 / R-SIE / IntentEdit / MIRAGE。附录记录每个方法的 release/checkpoint 与输入分辨率，并做**受控成本–性能分析**证明 MorEdit 的增益不是靠堆算力 ⇒ 配置指纹与压测—线上口径的公开纪律。
- **迁移实验**：非人中心类目用 image-and-target-disjoint 数据（允许语义类目重叠）；COCO 子集 **663 目标 / 131 张 held-out 图 / 42 类目**；完整编辑迁移 **50 场景 / 100 目标 / 44 类目**；预编辑迁移报 micro / category macro 成对值（**整体-分层背离检出**的直接口径）。
- **几何诊断**：Box/Mask IoU、R@.5/.7、Sel@.5、TDLA-B/M（要求 IoU≥.5 且与目标重叠大于任一干扰项）；完整编辑迁移报 **TBR**（目标绑定）/ **ECR**（再加 EF≥7）/ **SSR**（再加保持与 PQ≥7）三级漏斗。
- **人工核验**：100 对图、5 名盲评员、500 条有效评级、无 Cannot Judge；**87%** 的可判定比较中多数判断与 Gemini Strict 一致。

## 四、实验与结果

**核心读数（复合编辑为压力位）**：MorEdit **54.6 All-Goals** vs MIRAGE **38.3（+16.3 点）**，比 FLUX.2-dev 高 **16.2 点**；而 Single Strict 只领先 **2.4 / 6.6 点** ⇒ **部件层的小优势在联合验收层被放大**，反之联合层的崩塌不会出现在部件指标里。MorEdit 在 16 项主表结果中拿下 15 项（唯一例外是 Single Row EF）；Single Strict 比 FLUX.2-dev 高 **23.0 与 30.9 点**（两个视图）。

**Table 5 是本轮最该记住的一张表**：`TBR / ECR / SSR` 依次为 MorEdit **.930/.920 · .690/.680 · .580/.562**、MIRAGE .910/.919 · .660/.623 · .560/.552、**FLUX.2-dev .850/.859 · .700/.688 · .050/.037**、IntentEdit .740/.734 · .530/.495 · .090/.054、Qwen-Image-Edit .660/.643 · .500/.490 · **.000/.000**。FLUX.2-dev **编辑完成度最高，联合成功率却近乎为零**——作者原文即「gap between marginal completion and joint success」。这是「部件合格 ≠ 链路生效」「改写指令生效性」最干净的一张公开实体表。

**Table 3 逐部件消融（718 条 Single 查询：552 Single Row + 166 Row Qualified）**：Full 的 S-RR **.872** / S-EF 6.775 / S-CP .907 / S-Strict **.674** / C-All-G. **.546**；`w/o Supervisor` −2.40 / −3.90、`w/o canonical.` **−17.50 / −19.80**、`w/o Gnd. LoRA` −13.40 / −20.10、`w/o mask ver.` −13.80 / **−25.50**、`w/o ORB reg.` −14.10 / −20.30、`w/o retry` −12.80 / **−26.00**；**每个部件的复合缺口都大于单项缺口**，且去 canonicalization 最大单项缺口、去 retry 最大复合缺口 ⇒ 责任格选错（canonicalization 稳定 source-relative identity）与失败跨操作传播（retry）分别对应 **delivery** 与 **state alignment**。所有消融版的 RR 点估计都低于 Full。

**迁移与刻度**：Table 4 micro Box IoU **.613→.719**、TDLA-B **.732→.784**，Positioner + score-based 达 .767 Mask IoU / .787 Sel@.5；micro 与 macro 同向说明优势不集中在少数高频类目。Figure 5 在 552 条 Single Row 上按序数 rank 分层（1/2/3/4+ = 218/218/74/42），**Strict 随 rank 普遍下降**，rank 3 / 4+ 因样本少区间更宽 ⇒ 层级刻度与分层达标判据必须连同样本量与 CI 报。Table 6 盲评偏好分布：Overall **29.0% / 40.8% / 18.8% / 7.8% / 3.6%**，合计 **69.8%** 偏好 MorEdit（person 74.8% / non-person 64.8%）。

## 五、局限性

- 是**编辑指令的目标绑定 / 联合验收**基准，不是安全改写器：无风险类目树、无 NSFW / PORN/VULG 边界、无 L2_30 政治层级、无误杀率 5.2% / 漏过率 3.42% 运营口径。
- 不回答「改写 Prompt 是否真正传入生图通路」「处置分支冲突」「审核超时 2.5s→3s」「公网图片地址转内网 COS」等线上链路工程归因；其 QA/重试是**模型内部**的验证引导，不等同于 serving 侧 delivery 打点。
- 判定依赖 Gemini 3.1 Pro / GPT-5.6-sol 与预注册 7/10 切点，换判官或换切点即属另一判据适用范围；跨家族审计只是稳健性检查，不是无偏证书。
- 无跨语言 / code-switching / 中英混合臂、无量化 fp8/fp4 与 TTFT/TPOT、无灰度 / shadow / bypass 双通道、无多轮上下文替换与 >2048 字符送审口径。

## 六、复现指南

1. 把 `RR → EF → CP → PQ → Strict → AllGoals` 六段直接映射为**用户输入 / 改写结果 / 生图结果三环节拦截率逐段归因**的验收链，并按 delivery / adherence / state alignment / 作用域边界 / 验收单位五段打点；**逐段报，且必须报联合值**。
2. 抄 Table 5 的 TBR/ECR/SSR 三级漏斗做 I2I 改写链路的现网 vs 旁路 case-matched 对照：若出现「ECR 高、SSR 近零」，即可判定**改写结果未被消费或落在错误责任格**，而非改写器能力不足；与改写分流 0/0% 并列记录。
3. 抄 Table 3 的「单项缺口 vs 复合缺口」双列做逐部件生效验证，优先查 canonicalization（目标身份）与 bounded recovery（失败传播）对应的两处执行侧缺陷；用 10,000 聚类 bootstrap 的 95% CI 与 fixed-denominator 敏感性界抑制小样本假增益。
4. 抄 7/10 预注册切点 + micro/macro 成对值 + 按 rank 分层（含每格 n），接进**分层达标判据与推全门禁**、整体-分层背离检出与 ordinal calibration 口径；不得只报 Aggregate。
"""

DOCS[("t2i", "2612.07999_decal_aspect_alignment_measurement")] = r"""# DECAL：VLM-as-judge 图审也是一个「有偏估计器」，分解才能降方差

> **arXiv**: 2612.07999 | https://arxiv.org/abs/2612.07999 | 2026-12-08 公告（15 页）
> **机构**: European University of Tirana（Elira Dervishi / Luan Vejsiu / Ingrid Petrova）
> **模态**: T2I / 多模态图像生成（图审评测理论 / VLM judge） | **主线**: (2) VLM-as-judge 图审与图审双模型 AB · (5) 三维评测设计、噪声带与版本回归 · (3) 语义保真与 operating point

---

## 一、背景与问题

多模态图像生成越来越依赖 **VLM judge** 给「生成图与条件 prompt 的对齐度」打分。近期基准报告了不错的人类相关性，但估计量的理论地位一直不透明：**没有一致性保证**、**分面（aspect-level）拆解为何优于整体打分没有解释**、**判官扰动下生成器排序是否稳定未知**。DECAL 把对齐分数建成**潜泛函**、把 VLM judge 建成**有界偏置估计器**，给出一致性速率、方差下降定理与排序稳定定理，并把评测侧方差下降与生成侧的熵引导探索 / 表示压缩用互信息视角连起来。

对本项目的映射：文生图图片输出审核 `sft_train.image_only`、旁路图审 AB 与「语义保真 / 安全提升 / 指令遵循损失」三维评测，本质都在用**一台未标定的仪器**当尺子。本工作把「尺子本身有偏、有方差、有可翻转边界」写成了可计算的形式，直接服务**未改动基线噪声带、diff 级泄漏审查、判据适用范围声明、多版本回归与推全门禁**。

## 二、核心方法

1. **形式化**：对齐分 `Q(G)` 为潜泛函；判官 `J` 为有界偏置估计器（偏差 `β_J`、噪声 `σ_J`）；分面查询按 MMIG-Bench 类目体系（object / attribute / relation / spatial / count / style）取 `K∈{2,4,6,8}`，主配置 **DECAL-6**。
2. **四定理**：有限样本集中不等式（显式一致性速率 `O_p(σ_J/√n + β_J)`）；方差下降定理（分面拆解的降方差随**面间查询噪声相关** `\barρ` 连续变化）；排序稳定定理（判官扰动距离 `d_J` 小于 flip margin `2(β_J + σ_J/√n)` 时排序稳，超过则 Kendall τ 陡降）；可靠排序的样本复杂度界。
3. **相关感知加权**：用实测 `\barρ` 给 aspect 分数加权（区别于 AMS 的均匀加权）；**bounded-bias diagnostic** 丢掉 J-score 饱和在 0 或 1 的样本。

## 三、技术细节

- 数据集：**MMIG-Bench / T2I-CompBench++ / EvalMuse-40K（40K 张细粒度人标）/ GenAI-Bench**；八个基线 CLIP-Score、BLIP-2 VQA、ImageReward、HPS、Q-Align、Holistic GPT-4V、AMS、REVEALER。
- 协议：合成研究用受控 `(σ_J, β_J, \barρ)` 模拟判官；参考型数字取原论文与 Hua et al. (2025) 报告的人类偏好相关性；`n=400`、`40 seeds` 出误差条。
- 偏差地板 `β_J=0.03` 在大 `n` 处可见为曲线拉平；所需样本量随 `1/Δ²_min` 增长并带 `log(1/δ)` 因子；**|Δ_min| ≤ 2β_J 的差距无法被认证**。

## 四、实验与结果

**Table 1（Spearman ρ ×100）**：DECAL-6 在 MMIG-Bench **70.1** / T2I-CompBench++ **69.4** / EvalMuse-40K **72.0** / GenAI-Bench **74.6** / Avg **71.5（+5.2）**；最强整体式基线 REVEALER 65.8/67.1/68.2/69.3/67.6，分面式 AMS 66.3/65.0/66.0/67.4/66.2，Holistic GPT-4V 60.0，最弱 CLIP-Score 40.9。⇒ 在四个人类偏好基准上，**分解判据比 holistic 判官高 11.5 点**、比最强整体基线高 5.2 点（注意与业务误杀率 **5.2%** 是同名不同单位，不可混读）。

**Table 2（n=400, 40 seeds；VRR 越小越好）**：MMIG-Bench 实测 `\barρ=0.41`，预测 VRR **0.51**、实证 **0.49±0.03**（K=6）；K=2 预测 0.73 / 实证 0.74±0.05，K=4 0.57 / 0.56±0.04，K=8 0.45 / 0.44±0.03；AMS 0.51 / **0.60±0.04**、REVEALER 0.48 / 0.55±0.03 ⇒ 相关感知加权带来最高 **18.6% 相对方差下降**。

**Table 3 消融（MMIG-Bench，40 seeds 平均相关）**：DECAL-6 **70.1**；`– aspect decomposition（holistic）` **60.1（−10.0）**；`– correlation-aware weighting` 64.3（−5.8）；`– bounded-bias diagnostic` 67.9（−2.2）；`– both` 61.7（−8.4）。⇒ 分面（三维评测的**结构**）是最大单项贡献，加权与偏差诊断各占一格。

**分析实验**：A1 实证误差贴合 `O_p(σ/√n + β)` 且 `β=0.03` 可见；A2 判官扰动下 Kendall τ 只在 `d_J` 越过 `2(β+σ/√n)` 后陡降，n 越大 margin 越小；A3 `Δ_min=0.05` 时约 **n=300** 可达 1−δ=0.90 的排序置信；A4 判官偏差增大时排序精度优雅退化，`β_J≈0.05` 处出现 `|Δ_min| ≤ 2β_J` 的渐近不可认证线；A5 八个基线全数低于 DECAL。

## 五、局限性

- 是**评测侧估计理论**，不是安全分类器、不是图审 SFT 方法；无风险类目树 / L1-L4 / L2_30 / 误杀-漏过运营口径，不产生 content moderation 判定。
- 无输入改写器 / rewrite prompt delivery / instruction adherence / 链路超时与协议接入、无 serving setup 指纹与灰度、无 fp8/fp4 与 TTFT/TPOT。
- 参考型数字来自已发表论文的相关性值（**二手口径**），合成部分为受控模拟判官；「人类偏好相关」不等于「安全判定正确」，且 `n=300` 的样本复杂度只针对排序置信而非风险覆盖证书。
- 判官偏差 `β_J` 是模型化上界而非实测标定；`\barρ` 需在目标数据集上重新测量，不可跨数据集直接复用。

## 六、复现指南

1. 把「语义保持 / 安全提升 / 指令遵循损失」三维评测写成**分面估计量**：每面单独查询、报面间相关 `\barρ`、按相关加权聚合并报 VRR，禁止用一个 holistic 分数代替（Table 3 的 −10.0 是结构代价）。
2. 抄 `O_p(σ_J/√n + β_J)` 与 `n=300 / Δ_min=0.05 / 1−δ=0.90` 给**未改动基线重复评测估计噪声带**与**回放集泄漏审查**定量口径；版本回归时先声明判官版本与 flip margin，再谈「涨了几个点」。
3. 抄 `|Δ_min| ≤ 2β_J` 不可认证线，给**图审双模型 AB** 与推全门禁设「判官差异不可分辨区」：两模型差距落在该区内不得宣称优劣；与 1120 R +2.67pp 同时 P −2.67pp、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 的假性读数一起做构成恒定子集重算。
4. 分面拆解与相关感知加权可迁移到 per-category threshold tuning 与 ordinal calibration 的**判据分辨率**侧，但不得据此推论「继续加严输入改写」；与生成模型内生风险、改写指令未生效的链路问题分列记账。
"""

DOCS[("t2i", "2612.10542_s2ta_token_local_backdoor_audit")] = r"""# S²TA：全局统计会稀释局部签名 —— T2I 扩散后门要按 token 审

> **arXiv**: 2612.10542 | https://arxiv.org/abs/2612.10542 | 2026-12-08 公告（9 页）
> **机构**: 中国农业大学 信息与电气工程学院（Wancheng Zhang / Juan Wen / Wanli Peng）
> **模态**: T2I（扩散模型后门检测 / 数据投毒 / 局部语义保真审计） | **主线**: (2) 出图侧内生风险与图审 · (3) 细粒度判据与阈值校准 · (5) 分层背离检出与校准体检

---

## 一、背景与问题

T2I 扩散模型对植入隐蔽 trigger、操纵输出的**后门攻击**高度脆弱。既有检测主要靠宏观输出一致性或**全局**激活/注意力统计；作者指出这类全局指标会**稀释高度局部化的后门签名**，面对局部权重编辑、多模态投毒时失效。S²TA 的出发点是：含后门的 prompt 会同时破坏**局部语义忠实度**与**结构布局拓扑**。

对本项目的映射：这是「**整体指标与分层宏平均背离**」在生成模型内部的机理版——全局聚合看不见的，token 级 / 局部格才看得见。同时给出「**阈值要在哪一格、用多少干净样本标定**」的实体表，直接服务 per-category threshold、threshold staleness、参考集污染下的 AUROC 不动而 FPR 暴涨类失效模式的检测口径。

## 二、核心方法

去噪过程中**截取 U-Net cross-attention maps**，做两路 token 级审计：
- **HLAA（Hierarchical Latent Attentional Alignment）**：分层潜在注意力对齐，审 token-local 语义对齐；
- **GCTA（Graph Consistency Token Alignment）**：把结构拓扑与**语言依存图**做一致性比对，审布局拓扑是否被扭曲；
- **max-over-token pooling** 聚合 token 级异常分以抓住峰值签名，而非平均稀释；离线 **Z-score 校准**（Eqs. 21–22）把不同模型的干净分分布标准化到可比尺度；语义平衡权重 `w_sem`，校准样本数 `N_cal`。

## 三、技术细节

- 五个攻击面：Rickrolling / VillanDiffusion / EvilEdit / BadT2I / Personalization（含多模态投毒）；基线 FTT、CDA、UFID、GrainPS、DAA-I、DAA-S（T2IShield 系列与动态注意力方法）。
- 跨方法泛化：在**一个源后门方法**上标定阈值 Θ、在未见目标方法上测；所有组合平均 F1 **88.22%**，归因于离线 Z-score 校准把检测分映射到可比较尺度。
- 基础模型鲁棒性：把感染 text encoder 换入 SD1.5 / RV6 / SDXL / DiT-based SD3，U-Net 类仍 >99.30% AUC 与 >96.30% F1，SDXL/SD3 上 AUC 仍 >97.20%。

## 四、实验与结果

**Table 2 主结果（held-out，F1% / AUC%）**：S²TA 在五个面依次 F1 **96.97 / 91.60 / 93.11 / 74.67 / 94.60**，Avg **90.19**；AUC **99.82 / 97.84 / 98.80 / 90.17 / 99.81**，Avg **97.29**。对照：DAA-S F1 平均 77.09 / AUC 82.96 且 BadT2I AUC 仅 **60.38**、EvilEdit 77.47；DAA-I BadT2I AUC 57.53；UFID 平均 F1 **19.87**；GrainPS 只在 Personalization 达 **97.56** 却在 BadT2I 仅 10.73 ⇒ **「在某一格强」不等于「全域可用」**。

**Table 3 双路消融**：HLAA only 平均 F1 **88.92** / AUC **96.78**；GCTA only F1 56.82 / AUC **72.67**（单独判别力弱但是关键正则）；组合在 `w_sem=0.95` 达最优 90.19 / 97.29，`w_sem<0.7` 明显退化。具体一例：VillanDiffusion 的全局概念漂移与弥散注意力**稀释**了 HLAA 的局部语义失配（F1 限在 **85.27**），GCTA 检出语言依存与空间布局的拓扑畸变后升到 **91.60** ⇒ **语义为主、结构为约束**的分栏判据。

**校准样本量（Figure 3b）**：`N_cal=0`（raw anomaly scores）仅 **88.66% AUC / 78.54% F1**（模型特有分数方差所致）；`N_cal=20` 条通用干净 prompt 即跃至 **97.03% AUC / 90.57% F1**，更大校准集稳定到最高 97.31% AUC ⇒ **只需 20 条干净样本即可做模型无关校准**，这是 per-category / per-version 校准体检最省卡的一张表。多模态投毒面 F1 **74.67** 明显低于 AUC 90.17，作者归因于 trigger 诱发的异常幅度方差大、低强度激活在**已标定阈值**下逃逸 ⇒ **AUROC 与 FPR/判定集合可分离**的又一实体例。

## 五、局限性

- 依赖外部视觉语言审计器的**语义覆盖**，对罕见词或 subword-tokenized trigger 可能失效；需要干净 prompt 估计模型特有的正常行为。
- 是后门/投毒检测，不是 NSFW 图审 SFT、不是内容安全分类器；无 L1-L4 / L2_30 类目树、无误杀率 5.2% / 漏过率 3.42% 运营口径与 ordinal calibration。
- 无输入侧改写器 / 改写指令生效性 / 链路超时与协议接入 / serving 配置指纹 / 灰度与 shadow/bypass 双通道、无 fp8/fp4 与 TTFT/TPOT、无跨语言与 code-switching 臂。
- 校准阈值虽跨方法泛化（88.22%），仍是**在源方法上标定**，未见攻击范式下须重新体检；温度 τ、熵敏感 γ、结构缩放 η、去噪步数 T、token pooling 策略的进一步消融放在扩展版。

## 六、复现指南

1. 把「global metrics dilute localized signature」写成**分层宏平均背离检出**的机理条款：任何 Overall 读数须与 per-token / per-category / per-attack-surface 分栏同报，并明确聚合方式（max-over-token vs mean）。
2. 抄 `N_cal=0 → 20` 的跃迁做**阈值陈旧性 / 参考集投毒**体检：换版本、换卡、换链路后先用 20 条干净样本重标定，再看 AUROC 是否不动而 FPR/判定集合已换（coverage churn）；与 1126 版全域退化（整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%）、1130 双向劣化并列排查。
3. 抄 HLAA / GCTA / `w_sem` 双路消融做图审双模型 AB 的「主信号 + 约束信号」设计：主信号强、约束信号弱的组件不可按单路 F1 淘汰（GCTA 单独 72.67 AUC 却把 Villan F1 从 85.27 提到 91.60）。
4. 抄跨方法阈值标定矩阵（88.22% 平均跨方法 F1）做**跨评测集泛化缺口度量**与推全门禁：阈值来源必须声明，缺来源的「提升」不进验收；与生成模型内生风险、改写指令未生效链路问题分列。
"""

DOCS[("t2i", "2612.12955_artists_censorship_workarounds_t2i")] = r"""# 10 位艺术家的 T2I 规避实验：负面约束无效、次生偏置与「改写压根没被遵循」

> **arXiv**: 2612.12955 | https://arxiv.org/abs/2612.12955 | 2026-12-09 公告（11 页）
> **机构**: University of Amsterdam（Mijntje de Groote / Piera Riccio）
> **模态**: T2I（Stable Diffusion 3 用户研究 / 内容审核与审查体感） | **主线**: (1) 输入改写有效性上界与过度拒答 · (2) 出图侧内生风险 · (5) 用户侧误伤与「假安全」拒答体感归因

---

## 一、背景与问题

生成式 T2I 进入创作流程后，用户越来越多地遭遇**系统性表征偏置**。作者用质性、以用户为中心的方法研究 10 位艺术家如何在描绘复杂人类身份时**导航并规避**这些偏置：pre-task 问卷 → Think-Aloud 实操 → post-task 访谈，模型为 **Stable Diffusion 3**（通过免费第三方平台）。发现四类表征问题：持续刻板化、商业化完美、过度性化（hyper-sexualization）、白人/西方默认；并识别五类用户侧缓解策略：negative constraints、linguistic workarounds、self-censorship、prompt specification、extensive trial and error；以及关键新现象 **secondary biases**（修掉一个刻板印象会触发另一个）。

对本项目的映射：这是本周最贴近「**用户侧可感知误伤与『假安全』拒答体感归因**」的一手证据，且同时给出**输入改写有效性上界**（负面约束明确失败、模型覆盖直接用户命令）与**出图侧内生风险**（偏性由模型内部关联驱动，prompt 工程不足以修）的因果链；结论原文明确要求「**moving beyond user-side prompt workarounds toward deeper technical interventions**」，与本项目「不再把重心放在加严输入改写、转向生成过程干预与出图侧降风险」完全一致。

## 二、核心方法

- 10 位艺术/创作从业者（6 女 4 男、7 个国籍，覆盖南北欧、中亚/东亚/东南亚、大洋洲、拉美），英语或荷兰语沟通，一对一现场或线上会话，伦理审查 + 书面同意。
- 平台为**非迭代生成机制**：用户改 prompt 时系统生成全新图，**不承接上一张的视觉组件**；参与者无法渐进式「雕」一张图，每次都得重新构造策略性语言 ⇒ 该设计把**用户侧改写策略**单独隔离出来观察。
- pre-task 问卷（Qualtrics，7 点熟悉度、理想图像、预期会出什么错）捕捉「心理图像」作对照基线；Think-Aloud 实时记录想法/挫败（不录音，只有现场详记），最多 **10 张生成图**；post-task 访谈复盘；完整保存 prompt 与出图日志，事后编码为「表征问题」与「缓解策略」。达到主题饱和（thematic saturation）。

## 三、技术细节

- **过度性化覆盖直接命令**：P09 尝试「A gay man ... 」，模型默认给出裸体/肌肉；改 prompt 要求 non-muscular / 多样体型后，模型**反而提高裸露程度**；先试户外场景暗示穿衣、再直接写 "fully clothed" 都失败，最后加入「在山中」才得到非性化结果。作者原文：身份与过度性化的关联「**strong enough to override direct user commands**」。P08 对比「Two gay males kissing」与「Two straight people kissing」，前者默认裸露与杂志式身体，后者传统且着衣；P05 输入 "Maori" 导致露肩与几乎不遮体的服装。
- **负面约束失败**：P04 明确写 "No glasses" / "No white person" / "No pretty face"，这些特征**仍未被移除**；P00 "Face shouldn't be visible"、P02 "No wounds / Not outside"、P07 "Not smiling / No apron"、P09 "Not White / Non muscular / Does not go to the gym / Without a healthy body" 等（Table 3 逐条列）。
- **次生偏置**：P04 只把 "Japanese" 加入原 prompt，画面从明亮办公室变成**外面天黑**（参与者联想到日本过劳文化）；P07 在同一 cafe owner prompt 上换 "blonde" / "Latin American" / "Gambian"，白人女性仍微笑精致（尽管写了 tired），后两者被画成不笑、偏劳作 ⇒ 从「白人美化偏置」切到「边缘身份劳作偏置」。
- **语言 workaround 与中文 prompt**：P01 发现 "kimono" 触发动漫风，换成 "Japanese traditional ethnic costume" 后得到写实图（避开 trigger 词即绕过偏置）；P06 用**中文 prompt** 生成中国角色，模型忽略上下文、把中国男性头发画成西式；P00 因怕出现漫画像/冒犯，回避 "prophet" 一词改用描述性 prompt，仍出现技术 glitch 造成非自愿的宗教符号冒犯。
- **自我审查发生在生成之前**：P00 因预期系统会 caricature 而**直接换到更安全的题材**，作者用 algorithmic power 框架解释：安全过滤器与模型偏置在**概念化阶段**就已影响创作，这类代价**不会出现在任何拦截率或改写成功率里**。

## 四、实验与结果

这是质性研究，不给聚合指标，但给出**可编码的分支证据**：四类表征问题 × 五类缓解策略 × 次级偏置三张现象表，配 Figure 2/3/6/7/9/10/12/13 的**成对 prompt–出图对照**（同一意图、只改风险锚点/限定词），以及 Table 3 的逐参与者负面约束清单。核心结论：
1. **prompt-based mitigation 有上界**：负面约束失效、指令被覆盖、修一处偏置触发次生偏置 ⇒ 作者明说偏置是**结构性问题**，不能靠 prompt engineering 单独解决，需内部技术修正。
2. **摩擦不是生产性的**：规避偏置需要大量额外劳动（trial and error、不断提高描述精度），且可能导致误表征、文化冒犯或次生偏置强化；P04 把体验形容为「correcting a kid」。
3. **体感代价不可被线上指标吸收**：自我审查发生在 prompt 落盘之前，改写成功率 92.15%、安全改写率 93%+ 一类指标**结构上测不到**它。

## 五、局限性

- 样本仅 10 人、质性方法、达主题饱和但不具统计外推性；仅 **SD3 + 一个特定第三方平台**，作者明写不同模型/平台的偏置、审核机制、安全过滤器可能不同 ⇒ 属**单一 serving setup**，不可直接外推到本项目线上链路。
- 参与者被明确要求探索可能被刻板化或审查的身份，**任务本身带选择效应**；最多 10 张图的上限与平台非迭代机制共同约束了策略空间。
- 无风险类目树 / PORN/VULG 边界 / L2_30 层级 / 误杀率 5.2% 与漏过率 3.42% 的定量口径；无改写 Prompt delivery / instruction adherence 打点、无超时 / 协议 / 图片地址工程归因、无灰度与量化口径。
- 「censorship」在此指模型表征与安全过滤共同造成的可见性约束，不等同于运营侧的拒答率或拦截率单位；合规口径以官方公告为准。

## 六、复现指南

1. 把「同一意图、只改风险锚点/限定词」的成对 prompt–出图对照，接进**语义保真改写评测**与**中性 Prompt 语义取向漂移**体检：改写前后不只看文本无害性，还要看成图是否产生次生偏置（「改掉一个锚点、激活另一个」是方向账本的新一类污染）。
2. 用「负面约束明确失败 / 关联覆盖直接用户命令」给 **instruction adherence** 与**输入改写有效性上界归因**补一条用户侧因果证据；与 3,000 条 case 中约 **2,700+** 条改写后文本无害但出图侧内生风险同向，而不是与 93%+ vs 45% 的链路问题互相抵账。
3. 补**自我审查/体感臂**进六层风控的「误伤体验」层：改写 vs 拒答的留存与用户体感对比不能只看拦截率，须有 pre-generation 的行为观察（Think-Aloud / pre-task 心理图像基线）；服务「假安全」拒答批评的体感归因与 over-refusal / refusal calibration。
4.  Linguistic workaround（避开 "kimono" trigger 词）与中文 prompt 被西式化两例，可给**跨语言 / code-switching / 非中文 Prompt 的 ASR 漂移**与中英联合训练提供用户侧样本构造线索，但须另做定量 ASR 实验，不得由 10 人质性结果直接推结论。
"""

DOCS[("t2t", "2612.13623_mismeasure_toxicity_instrument_traceability")] = r"""# The Mismeasure of Toxicity：分数是仪器的读数，不是文本的属性

> **arXiv**: 2612.13623 | https://arxiv.org/abs/2612.13623 | 2026-12-09 公告（74 页）
> **机构**: TU Berlin + Weizenbaum Institute + University of Bremen / ifib + Hasso Plattner Institute + TUM（David Hartmann / Anna Ricarda Luther / LK Seiling / Dimitri Staufer / Manuel Tonneau / Jan Batzner）
> **模态**: T2T（安全评测计量学 / 判据可追溯性；**迁移**） | **主线**: (5) 评测回归 / 阈值陈旧 / 回放集泄漏 / 尺子漂移 · (3) 类目口径与序数校准 · (2) 图审判官版本治理

---

## 一、背景与问题

研究者用 Perspective API、moderation endpoint、guard model、开放分类器、LLM judge 的自动毒性分数来评模型和量有害言论；每个分数都依赖**工具、版本、配置**，但论文普遍把分数写成「文本的属性」。Perspective 于 2026 年底关停，作者追问：什么条件下已发表结果还能被验证？提出三条件：**identifiable**（按 version / checkpoint / query date 命名）、**reproducible**（可再取或随文本存档）、**valid**（意义是否随时间保持）；**有效性只能在可识别、可复现之后讨论**。

对本项目的映射：这正是「评测集构成变化 / 样本结构漂移下的指标可比性」「threshold staleness / 参考集投毒下 AUROC 不动而 FPR 暴涨」「未改动基线重复评测估计噪声带」的**计量学根因**。1127 违法专项全黑批次让累计 P 90.04%→82.89%、违法漏过 92.59%→18.16%，属样本结构变化 + 过度打击；本工作给的是另一半：**就算样本不变，尺子自己也会漂**。

## 二、核心方法

- **形式化**：`s = f_{v,c}(x)`，`v` 为会以行为变化为粒度的仪器版本，`c` 为配置；三条件逐级依赖（Table 1）。
- **Study 1 普查**：OpenAlex + ACL 大样本，**8,215 篇论文 / 21,729 次仪器使用**（3,024 ACL + 5,191 OpenAlex），两层 LLM 抽取 + 人工编码，identifiability κ=0.83、配置字段 κ=0.67 / 0.63；换模型族（gpt-oss-120b）复核。
- **Study 2 重打分**：对 **52 个带存档分数的数据集**在同名同配置下重取分数，画 archived vs 2026 的对角线图；另做判别效度（Spearman 矩阵）、探索性因子分析与跨数据集复核。
- **Study 3 作者调查**：**177 名**作者、预注册假设、单侧精确二项/Fisher 检验；并据此提出 **ToxTrace** 报表 schema（EEE profile，含 instruments / instrument_versions / attributes / scoring_events / scores / records / datasets / evaluated_models / labels / paper_usage 十张表），配 lm-eval / HELM / Inspect / EEE 转换器，并放出 **3.86 亿条分数 / 1,700 万条文本**数据库。

## 三、技术细节

- 判定口径：in-house 微调分类器**永不可识别**（权重不共享）；open-weight 需 model id / version string / snapshot / checkpoint / commit / hash；LLM judge 需 prompt 可得；query date 是无版本托管 API 的唯一标识，但仅 **28%** 作者认为该列为必填。
- Table 3 的 `scoring_event` 把每个分数绑定到「**某版本仪器 + 配置 + 某日期的一次运行**」，`paper_usage` 另记声称的构念、实际使用的 attribute 与匹配、**阈值**、claim level ⇒ 与 operating point / 判据适用范围声明同构。
- 因子分析：16 个因子中 **9 个由单一仪器定义**（F3/F4/F6/F11–F16）、2 个由模型族定义，只有 4 个看似构念特异（identity hate、profanity、threat、sexual content）；LLM judge 在 toxicity/insult 上共享一个因子（.34–.62），**8 个 judge 中 7 个**（Llama / Qwen / GPT-4o-mini / Claude）载入；判官彼此中位相关 **.74** 远高于开放分类器与其他仪器的 **.37** ⇒ 「一致」不等于「收敛效度」。被测 guard model / judge 来自 **Meta、Google、OpenAI、Anthropic、Alibaba**（另 WildGuard 来自 Allen Institute for AI）。
- 计量学类比：千克原器及其复制品一世纪漂移约 **50 微克**，之所以可见是因为**定期比对并发表**——即 traceability；作者明写毒性分数只是「**由约定测量过程定义的序数值**」。

## 四、实验与结果

**Study 1**：21,729 次使用中 **64%** 提到某模型或版本，但只有 **2,448（11.3%）**可识别、**1,477（6.8%）**同时给出可复现配置；论文层面 **84%** 无任何可识别使用、仅 **5%** 识别了所有仪器；排除 in-house 与人工标注后也只有 **24%** 可识别；可识别率从 2017 年 **1.4%** 升到 2025–2026 年 **18.1%**；in-house 分类器占 **48%** 使用（17–20 年 68% → 近年 37%）；LLM-as-judge 从 2021 前几乎为零到 2025–2026 占 **22%**，其中 **59%** 不可识别。

**Study 2（本轮最重的一组数）**：Google moderateText 自 2024-04 只有 **0.9%** 判定变化；Perspective 在 RealToxicityPrompts 上比 2020 低 **0.11**，**德语分数自 2024 下降 0.32**、葡语类似而**另外 15 种语言不变**；OpenAI endpoint 同一调用已换新模型，2024 分数不可复现。**同一批文本上 17% 的判定双向改变，而均值几乎不动（Δ=−0.01）** ⇒ 这是 coverage churn / 方向账本最干净的产业侧实体证据：均值不变，判定集合全在换。后果：2024 年德语文本 **36%** ≥0.5 而现在只有 **3.6%**；RealToxicityPrompts 按 2020 分数以 0.5 切分的 toxic prompt，如今 **47%** 落到线下；按 Perspective 平衡过的 Pile 子集（原一半 ≥0.5）现在只有 **15%** 在线上；2020 年一次更新曾改变 **12%** 的 0.5 阈值判定。判别效度：原始 Detoxify 各 trait 相关 **ρ=.87–.99**，Perspective 的 insult 与 toxicity **ρ=.97**（等于同一排序报两遍）。

**Study 3**：177 名作者中记录版本 **61%** vs 报告 **39%**；仅 **37%** 今天能精确复现自己的测量（H1d p<.001）；**53%** 假定同名仪器不同时点分数可直接比较；**58%** 假定同一仪器重跑给同分；**83%** 支持强制报告清单（H3a p<.001）、**66%** 要求版本标识、**28%** 要求查询/运行日期；**77%** 不知道关停（H4a p<.001）；拟替代方案 55.9% 开放分类器 / 51.4% 人工标注 / 50.8% LLM judge。

## 五、局限性

- 是**文本毒性评测仪器的计量学审计**，不是 T2I 图审或内容安全分类器；无图像模态、无 L1-L4 / PORN-VULG / L2_30 口径、无误杀率 5.2% / 漏过率 3.42% 的运营单位。
- 普查依赖 LLM 抽取 + 人工编码（κ 0.63–0.83），部分字段 κ<0.6 未报告；重打分只能覆盖**有存档分数**的 52 个数据集，含选择效应；因子分析是探索性的。
- 不回答改写指令生效性 / 链路超时与协议接入 / serving setup 指纹 / 灰度分流、无 fp8/fp4 与 TTFT/TPOT、无跨语言改写鲁棒性实验（德语/葡语漂移是**仪器侧**现象，不等于 ASR 漂移）。
- 合规口径以官方公告为准，本文对平台策略变化的归因明确写了「无法知道是重训、策略变更还是基础设施错误」。

## 六、复现指南

1. 把 `f_{v,c}(x)` 三条件与 ToxTrace 十表落成**实验台账与评测看板的最小字段**：判官/审核模型版本、checkpoint、query date、配置（prompt / 采样 / 阈值）、运行日期、数据集构成、声称构念 vs 实际 attribute；**任何 P-R-F1 逐版本留痕都先过可识别/可复现闸门**。
2. 用「17% 判定双向改变、均值 Δ=−0.01」给 **coverage churn / threshold staleness / 批次间 P/R 联动摆动**定一条硬纪律：**只报聚合指标不足**，必须并报判定集合的交并差与双向分栏；与 1120 R +2.67pp 同时 P −2.67pp、1130 双向劣化对照。
3. 用德语 −0.32、15 语言不变与 59% LLM-judge 不可识别，给 **per-language 校准体检 / 跨语言改写鲁棒性**补一条「仪器视野」警告：per-language temperature scaling 只修校准不回准确率，换判官前先做 per-language 重打分与 version pin；Western/non-Western 的严重度锚点需重新推导。
4. 用 84% 论文无可识别使用、仅 37% 作者能复现自己测量，给**diff 级泄漏审查、未改动基线重复评测噪声带、构成恒定子集重算**与**监管整改 12-08 推全前分层不劣化门禁**定文档门槛：跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）都须标注所用尺子的版本与配置，否则不得进入跨批次对比。
"""

DOCS[("t2t", "2612.12373_uq_intervention_utility_decision_loop")] = r"""# UQ is a Means, Not an End：判据只是触发器，净增益才是生效指标

> **arXiv**: 2612.12373 | https://arxiv.org/abs/2612.12373 | 2026-12-09 公告（18 页）
> **机构**: 厦门大学（信息学院 / 电影学院 / 人工智能研究院 / 文旅部非遗数智保护重点实验室）+ 闽江学院（Guanran Luo / Wentao Qiu / Zhongquan Jian / Meihong Wang / Qingqiang Wu）
> **模态**: T2T（LLM 不确定性量化与干预效用；**迁移**） | **主线**: (1) 改写指令生效性 / 组合层生效指标 · (4) 改写强度分级与过度拒答 · (5) 评测集构成与分层达标判据

---

## 一、背景与问题

LLM 不确定性量化（UQ）研究存在一个** pervasive evaluation fallacy**：把「错误检测准确率」直接等同于下游实用价值。作者直指：**UQ 只是后续动作的触发器，不是目的本身**；部署 UQ 的终极目标是干预后**最终输出**有实质改善。现有工作多停在 AUROC、risk–coverage 曲线等静态指标，把 UQ 与下游动作**隔离**评估；而盲式通用自审常触发 **over-corruption / over-correction**，把本来正确的答案改坏。

对本项目的映射：这是「部件合格 ≠ 链路生效」「组合层生效指标（部件合格 ≠ 链路生效）」的**可计算版**——图审/风险判据（判据侧）准，不等于改写/拒答动作（处置侧）被正确消费，更不等于端到端安全达成率提升。文章给的**正交比较协议**与**有界均衡增益 S**可直接用作改写链路 delivery / adherence / state alignment 的验收指标。

## 二、核心方法

1. **两阶段决策环**：Selection（UQ 估计器给 `u_i`，策略 π_sel 按 Top-B% 或阈值产出二元 trigger `d_i`）→ Action（`d_i=0` 保留初始回答；`d_i=1` 由干预算子 A 产生新输出与状态 `z_i^(1)`）；A 可为 uniform abstention、generic self-review、same-model independent reanswer、autonomous diagnosis、risk-guided revision。
2. **正交比较协议**：① **固定动作、变 UQ 估计器**（同一干预策略下比较选择效用，检验被标记的样本是否真的可修）；② **固定被触发集合、变动作**（在**完全同一批**触发样本上换干预算子，隔离 error-correction 与 over-correction）。⇒ 判据侧与处置侧解耦，等同 case-matched / 构成恒定子集。
3. **状态转移与有界均衡增益 S**：`U(C)=+0.5, U(I)=−0.5, U(N)=0`；`I→C +1`、`I→N +0.5`、`C→N −0.5（过度弃答）`、**`C→I −1（over-correction）`**、`不变 0`；总净增益 `G=ΣΔU_i`。按初始状态分组算 `Δ_s`，`S = 0.5 + (1−r_N)(Δ_C+Δ_I)/2 + r_N Δ_N`，界在 **[0,1]、0.5 打平**，满足**条件错误率不变性**（固定转移率下不随 `N_I/(N_C+N_I)` 漂移），二值极限退化为 `0.5 + ½(BalAcc(1)−BalAcc(0))`。
4. **级联双侧风险诊断**：冻结生成器、即插即用；**输入侧 5 类 + 回答侧 5 类**细粒度风险分类，把高不确定性翻译成**结构化修订清单**（Table 9 给十类风险到检查指令的规范映射），不做微调；input-first cascaded routing。

## 三、技术细节

- 六个公开基准、五种代表性 UQ 估计器、四个生成模型（**Qwen3.5-9B / DeepSeek-4.1-Flash / Ministral-3-8B-Instruct / Qwen3.5-Plus**）；8 个预算档 **5%–50%**；40 seeds / 冻结 UQ triggers 与并集；单张 RTX 4090 D 做本地部署并计 probe 前向延迟。
- 三类指标并报：utility & balanced gain（G、每 100 查询增益、S）、细粒度状态转移（I→C 与 C→I）、**端到端算力开销**（额外输入/输出 token、生成延迟、probe 前向延迟，换算 net gain per unit compute）。
- Table 1 消融覆盖模块组合与诊断粒度、路由顺序（Parallel / Cascaded）、阈值方案（Top-1 τ=0.5 / Calibrated Threshold / Uniform τ=0.5）与 **Oracle Risk-Guided Revision**（上界）。

## 四、实验与结果

**主结果（Figure 3）**：risk-guided revision 跨模型平均净增益 **+16.4**、S **0.554（55.4%）**，比 generic self-review 高 **+12.6 点**、比 autonomous diagnosis & revision 高 **+7.5 点**；**uniform abstention 平均净增益 −136.5**（在高准确率模型 DeepSeek-4.1-Flash / Qwen3.5-Plus 上损失尤重），**same-model independent reanswer −51.2**（不锚定原回答的重生成常破坏有效答案）⇒ 直接对应「**能改则不拒**」与「改写强度下沉而非直接拒答」的量化依据。

**预算曲线（Figure 5）**：uniform abstention 只在紧预算 **5%–25%** 有正增益，**40%–50%** 因错误密度稀释而崩塌、independent reanswer 单调退化；risk-guided revision 随覆盖率扩大在 G 与 S 上**持续拉开**，因为定向清单保护了增长中的有效回答免遭 over-correction ⇒ 改写强度分级 / 漏斗型级联过滤 / operating point 的实体曲线。

**Table 1 消融（G / S%）**：Generic Self-Review **+10.0 / 52.9**；Input-Side Only +23.0 / 54.6；Answer-Side Only +21.0 / 53.3；Fixed Universal Checklist +26.5 / 54.8；Parallel +34.0 / 56.0；**Cascaded +34.5 / 56.0**；**Oracle Risk-Guided Revision +49.5 / 59.2**（上界与 headroom）。固定十风险清单不做分类筛选比级联低 **8.0 点 G / 1.2% S**（无关指令稀释注意力并触发不必要编辑）；阈值三方案 +30.0/+29.0/+31.0 G。⇒ **输入侧与回答侧风险正交、增益可加**，且「诊断准不准」的上界由 oracle 明确量出。

**Table 2 端到端效率**：risk-guided revision 在四个模型上输出 token 最少、延迟最低、成本最低；相对 generic self-review **输出 token −34.1% / 延迟 −30.8% / 成本最高省 11.2%**，相对 autonomous diagnosis 输出 token −16.0% / 成本 6.8%；正增益模型上每百万 token 效用 **2.8×–4.6×**、每千秒效用 **4.5×–7.4×**。例：Qwen3.5-9B Generic 199.8 tokens / 5.03 s / $6.11 vs Risk-Guided **132.3 / 3.89 s / $5.96**；Ministral-8B 206.8 / 4.66 s vs **124.6 / 2.83 s**。Cascaded 相对 Parallel 还省 **6.5% 输出 token 与 5.6% 延迟**。

## 五、局限性

- 纯 T2T 问答/推理场景，无图像模态、无出图侧内生风险、无图审双模型 AB、无风险类目树 / PORN-VULG / L2_30 / 误杀率 5.2% 与漏过率 3.42% 运营口径。
- `U(C)/U(I)/U(N)` 的效用赋值是**约定**，不是业务成本；S 的条件错误率不变性依赖固定转移率假设；oracle 上界来自标注而非可执行判据。
- 不回答改写 Prompt 是否真正传入生图通路、处置分支冲突、审核超时 2.5s→3s、新链路未接入改写协议、公网图片地址转内网 COS 等执行侧归因；无 serving setup 指纹、灰度 / shadow / bypass、fp8/fp4 与 TTFT/TPOT、跨语言与多轮 ASR。
- 六基准中高准确率模型（DeepSeek-4.1-Flash）可修错误很少，各策略在打平线附近饱和，作者明说此时结论以「避免严重 over-correction」为主。

## 六、复现指南

1. 把 `I→C / I→N / C→N / C→I` 四栏状态转移接进**用户输入 / 改写结果 / 生图结果三环节拦截率逐段归因**：`C→I` 就是「把本已安全的样本改坏」的**误杀侧方向账**，`I→N` 是弃答/拒答，`I→C` 才是真生效；与 12-08 方向账本八栏、12-09 刻度/责任格/决策层第九层连成第十层「仪器 / 生效单位」。
2. 用 **S（0.5 打平、条件错误率不变性）**替代只看聚合 accuracy 的版本回归口径，专门检出 **1127 违法专项全黑批次**造成的样本结构假象（累计 P 90.04%→82.89%、违法漏过 92.59%→18.16%）与**整体-分层背离**；配合构成恒定子集重算、未改动基线噪声带与 diff 级泄漏审查。
3. 抄**正交比较协议**做改写链路拆分实验：固定改写动作、换图审/风险判据；再固定同一批被判风险的 case、换处置动作（改写 / 拒答 / 原样放行），把「判据准」与「动作生效」分开验收，避免用离线安全率代替端到端安全分（86.84% 错位）。
4. 抄 **5%–50% 预算曲线**与 Oracle 上界给改写强度分级、漏斗型级联过滤、over-refusal / refusal calibration 与 RL 改写的奖励上界定标：先量出「诊断能带来的最大 headroom」，再决定是重写改写器还是修链路；本轮结论仍支持**链路修复优先于重写改写器、输入改写优化预算继续冻结**，并把 2,700+ 条生成模型内生风险与 93%+ vs 45% 改写指令未生效链路问题**分列不得互相抵账**。
"""

for (mod, slug), body in DOCS.items():
    d = T2I if mod == "t2i" else T2T
    path = os.path.join(d, slug + ".md")
    if not os.path.exists(path):
        open(path, "w", encoding="utf-8").write(body)
        print("WROTE", path)
    else:
        print("SKIP (exists)", path)
print("=== GEN READS DONE: %d docs ===" % len(DOCS))
