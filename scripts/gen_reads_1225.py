#!/usr/bin/env python3
"""2026-12-25 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1225/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇「逐跳因果必要性 / 端上策略生效」方法论迁移（归档 T2T）；
主题为第二十三层「逐跳因果必要性 / 延迟匹配对照 / 黑盒配置指纹」。
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.39266_rethinking_inference_acceleration_instruction_based_image_editing")] = r"""# Rethinking Inference Acceleration for Instruction-Based Image Editing：加速要和「同样延迟下少走几步」比

> **arXiv**: 2612.39266 | https://arxiv.org/abs/2612.39266 | 2026-12-24 公告（90 页 / 18 图 / 40 表）
> **机构**: 复旦大学（数据科学学院）+ 武汉大学 + **C2Flow（上海国创豫算人工智能科技有限公司）** + Al-Farabi Kazakh National University（PDF 首页核验）
> **模态**: 指令式图像编辑（Qwen-Image-Edit-2511 / FLUX.2-klein-base-9B / Qwen-Image-2.1 / FLUX.3） | **主线**: (5) 推理加速不劣化与推全门禁 · (1) I2I 编辑指令语义保真与改写生效性 · (2) 编辑后保真与跨语言中英混合 · (3) 分层达标判据

---

## 一、背景与问题

一次「按文字指令改图」在 Qwen-Image-Edit-2511 上要 **79.65 s**（单张 A800、40 步 × 2 分支 = 80 次 transformer 前向），FLUX.2-klein-base-9B 要 **51.41 s**（50 步 × 2 = 100 次前向）。已有四类 training-free 加速（少步数 / 缓存 / 少引导分支 / 少 token）都以「相对全采样器的加速比」报数，作者指出这个口径**证伪不了任何方法**：相对全采样器变快，不等于比「同样延迟下把原始采样器步数调少」更好。问题设定与本项目「**推理加速不劣化验证 / 切卡前后 SLA 不劣化 / 压测—线上口径对齐**」完全同构：ADT 压测平均 71.57 ms 而实际服务 180 ms / >500 ms、infer proxy 8000 与模型直连 8021 口径不同、PRO5000 与 H20 长输出改写表现差异明显，都是**缺一个等延迟对照**。

第二层价值在评测纪律：作者把「判官整体分」「与全步输出的 PSNR 保真」「编辑区域外的保留」声明为**三个不能互换的问题**，并给「**runtime noise floor**」——同一算法在 Diffusers 与 vLLM-Omni 两个 runtime 下输出本就不同（Qwen 37.25 dB / FLUX 42.17 dB），改图幅度不超过换 runtime 的方法等于没改。这给「未改动基线噪声带」「不同汇总口径不可直接比较」「评测尺子要在看到候选前定死」一条可直接抄的工程定义。

## 二、核心方法

1. **两个参照点**：全步运行锚定质量/保真；**latency-matched step reduction**（取 `round(N/s)` 步的原始采样器）作为**等延迟对照**，方法只有在同一速度上高于这条曲线才算有增益。
2. **四类加速族**：少步数（step reduction / Lightning 蒸馏 4 步）、缓存（TeaCache / TaylorSeer / CacheScope / cache-dit / MagCache / RA-CFGCache）、少引导分支（adaptive guidance / guidance first 10 或 20）、少 token（reference reuse / RegionE / SpotEdit / FreezePlan / ReAL）。
3. **三维评分**：自动判官 EditScore 的 overall `O`（含 PF 指令遵循、PQ 感知质量、PVC 成对偏好作为次要警告列）、对全步输出的 PSNR、以及 post hoc 的编辑区域外保留检查；**预定等价判据（prespecified equivalence criterion）**先行，配对 **90% photo-level 区间**，并设 `equivalent / uncertain / worse` 三档 + 次要列警告上标。
4. **三层集合**：44 图开发集（调阈值）/ 220 图确认集（主结论，含开发集）/ 132 图 held-out（单独复算）；**每张照片贡献一条中文与一条英文样本到同一集合**，是本轮唯一带中英成对编辑指令的公开验收集。
5. **部署级叠加**：在编译 + INT8 的同一执行环境下逐族叠加（Table 18），逐行报 passes / 中位耗时 / 相对上一行的边际增益 / `∆O` / 结论 / PSNR，且两个采样 seed 分别签字。

## 三、技术细节

- **Table 1 四模型成本与减步上限**：Qwen-Image-Edit-2511 `40 步 / 80 passes / 79.65 s / 10 步 3.97×`；FLUX.2-klein-base-9B `50 / 100 / 51.41 s / 12 步 4.12×`；Qwen-Image-2.1 `40 / 40 / 17.24 s / 10 步 3.44×`（已内建 KV cache 与无引导）；FLUX.3 `50 / 100 / 33.04 s / 8 步 5.91×`（指令扩展另耗约 **10.8 s**，把一次编辑推到 **43.81 s**，任何采样期加速都不缩短它 ⇒ 端到端只 **2.67×**）。
- **Table 11（220 图，按速度排）**：Lightning 4 步 **18.43×** 而 `∆O −0.02[−0.12,+0.08]` 仍 equivalent（held-out 转 uncertain）；Step reduction 8 步 `4.85× / ∆O −0.29` 判 **worse PF,PQ,PVC**；10 步 `3.97× / −0.10[−0.18,−0.02]` equivalent 但带 PQ,PVC 警告；ReAL 重校准 `3.91× / −0.03[−0.09,+0.04]`、29.9 dB；CacheScope 26 passes `2.90× / +0.05[0.00,+0.10]`、34.0 dB；`RA-CFGCache default` `2.65× / −0.13[−0.21,−0.05]` 判 worse。
- **Table 12（同速对照，方法 − 对照的配对 `∆O`）**：`FreezePlan +0.16[0.00,+0.32]`、`ReAL 重校准 +0.07[+0.01,+0.14]`、`cache-dit +0.07[+0.01,+0.13]` 是少数区间不含零或贴边的正向；`RA-CFGCache default −0.16[−0.26,−0.07]`、`Adaptive guidance −0.10[−0.25,+0.02]`（held-out −0.19）为反向；**17 个配置里 13/17（Qwen）与 13/20（FLUX）与「只是少走几步」不可区分**。
- **质量—保真解离（Fig. 1b）**：11 步与 CacheScope 的 EditScore 同为 **9.4**，但 PSNR **25.2 vs 30.8 dB**；单看判官分会把「蓝熊」当成忠实编辑。**跨模型反转（Fig. 1c）**：CacheScope 在 Qwen 上 +6.3 dB、Guidance +3.0 dB，在 FLUX.2-klein 上变成 **−3.5 dB / −8.5 dB**。
- **Table 18 部署级叠加**：编译+INT8 1.54× → 16/40 步 3.81× → 前 8 步引导 4.99× → TaylorSeer 7.03× → reference reuse 8.08× → RegionE 成栈 **9.63× / 8.28 s**，`∆O −0.029[−0.111,+0.054]` 双 seed 均 equivalent 且无 PQ/PVC 警告；Variant A 10.57× 但在 C2 上带 PQ 警告。
- **判官可信度**：两名本地判官与专家标签的一致性带 **95% 区间**（Table 5）；作者明确「重复判定也能让贴近 margin 的结果换结论」，并把 `runtime noise floor` 当作「方法未改变图像」的量级基准。

## 四、实验与结果

最重要的结果不是 9.6× 而是 **13/17 与 13/20 配置在等延迟对照下不可区分**：绝大多数「加速方法」的收益来自少走几步，而非方法本身。可迁移到本项目的三条：① **加速比必须与等成本基线配对**（ADT 压测 71.57 ms vs 线上 180 ms 的差距，等价于「少了哪一段口径」而非「谁更快」）；② **整体分、保真、区域外保留三列必须并报**（对应安全率 / 分层宏 F1 / 良性不劣化）；③ **跨模型方向反转**（Qwen +6.3 dB vs FLUX −3.5 dB）是「短输出审核与长输出改写两类硬件迁移分别对齐」的直接证据，也支持「加速比按类目 × 难度分层、不得只看 Overall」。

中文/英文成对编辑样本、双 seed 签字、held-out 132 图复算、预定等价判据与 90% 配对区间合起来，是「推全后两周持续监控门禁」「灰度 50%→全量前后口径一致性」「统一评测集复测」的可复刻形态。INT8 量化与编译被当作方法单独评测，给 fp8/fp4 量化后安全率与分层 F1 漂移的验收提供分层模板；但 **EditScore 不可读作安全率**。

## 五、局限性

- 是**参考执行环境下的离线对照研究**（单张 A800-SXM4 80GB / BF16 / Diffusers 0.38 或 0.43 / vLLM-Omni 0.26 / batch 1 / 约 1MP 输出），不是线上 serving 实验；无并发负载、无 infer proxy 与模型直连的端口口径、无 HPA / 灰度分流 / 现网超时 500ms 与旁路 P99 660ms、失败率 7.69% 的双通道一致性验证。
- 验收集是 110 张照片 × 中英两条指令的编辑质量/保真，**不是 NSFW / PORN/VULG / L2_30 / 违法证件代办安全类目**，没有 5.2% 误杀 / 3.42% 漏过运营约束、per-category threshold、conformal 或 ordinal calibration。
- 无输入侧 Prompt Rewrite / Safety Rewriting / Prompt Sanitization；「中英成对」只用于编辑指令语言，不涉及跨语言安全改写、code-switching、英文 ASR 漂移或 per-language temperature scaling。
- 等价判据依赖自动判官 EditScore 与 PSNR 两个代理；作者自述重复判定会翻转贴 margin 结论、次要质量列常有警告、第三个维度（编辑区外保留）仅 post hoc 检查 ⇒ 不能把 `equivalent` 直读为「安全不劣化」。

## 六、复现指南

1. 抄 **latency-matched control + 预定等价 margin + 90% 配对区间 + held-out 复算** 给 **推理加速不劣化验证与推全门禁**：P800→PRO5000/H20 切卡前后 SLA、MTP 原生权重加速 +17%（吞吐 196.002→229.088 tokens/s、945.778 ms）、fp8/fp4 量化、prefix caching 与 continuous batching 均须与「同延迟的简规则」比，且始终并报安全率与分层宏 F1；加速比按类目 × 难度分层报告（Δwork vs Δlatency、分层方向一致性、speculative decoding 阈值下 Easy/Hard 反转）。
2. 抄 **13/17 不可区分 + 跨模型 +6.3/−3.5 dB 反转 + 9.63× 逐族边际增益列** 给 **压测—线上口径对齐与容量规划**：ADT 压测 71.57 ms / TTFT P90 54.59 ms vs 实际 180 ms / >500 ms、infer proxy 8000 vs 模型直连 8021、PRO5000 51 并发 QPM 2004 与全量约 3.4K QPM / 7 卡、改写服务 15%→100% 约 25 卡；cutover 前后按「到达率 × 延迟预算 × schedule」逐格签字。
3. 抄 **中文/英文成对样本 + 双 seed + 编辑区外保留 post hoc** 给 **I2I 改写链路与跨语言中英混合鲁棒性**：「同一份改写 Prompt 同时作用于生成与编辑两条通路」（WeLM-Image 一路、Instruction-based Image Editing Safety / Image Editing Guardrail / Editing Instruction Rewrite / 编辑指令语义保真）须分别登记 delivery / adherence / state alignment 证据；针对 2B 改写模型英文 ASR 飙升给中英联合训练与 per-language 校准体检。
4. 抄 **runtime noise floor 与「重复判定翻转贴 margin 结论」** 给 **评测集构成变化、回放集泄漏与未改动基线噪声带**：1127_new/1203/1204 累计 11,632→14,632 条须按构成恒定子集、case-matched、diff 级泄漏与未改动基线重算；不同汇总口径不可直接比较、监控数据缺失不补估计值；1126 版全域退化（30.26% / 51.15% / 37.41%）与 1130 双向劣化按分层检出。
5. 抄 **整体分 / 保真 / 区域外保留三列并报** 给 **BBOX 识别-only 验收与过度打击提准版本**：「只做识别、不做像素级改写」口径下识别准召、识别失败率与区域外不改动须分列；推全后 P 73.76% / 白样本误杀 51.67% 与线上打击率 7.07% 上升的背离按判定集合换手归因。坚持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**；2,700+ 条生成模型内生风险与 93%+ vs 45%（47.41%）改写指令未生效链路问题继续**分列不得互相抵账**。
"""

DOCS[("t2i", "2612.38192_skillcir_intent_execution_gap_constraint_routing")] = r"""# SkillCIR：瓶颈不在「读懂改写意图」，在「每条约束有没有被执行」

> **arXiv**: 2612.38192 | https://arxiv.org/abs/2612.38192 | 2026-12-24 公告（33 页，**NeurIPS 2026** 接收）
> **机构**: 中科院信息工程研究所 + **Alibaba Group** + University of Trento + Augusta University（PDF 首页核验）
> **模态**: Training-free 组合图像检索（参考图 + 文字修改指令 → 目标图），含 MLLM 编辑意图推断与 query 改写 | **主线**: (1) 改写指令生效性 / 链路归因 / 组合层生效指标 · (3) 风险知识召回与降级兜底 · (5) 分层达标判据

---

## 一、背景与问题

现有 training-free CIR 让冻结 MLLM「推断编辑意图，并把组合 query 改写成目标 caption 或一张编辑后图」，再把异构编辑约束**压成一个全局检索表示**。作者点名后果：排序阶段没有手段逐条执行这些约束，于是提出 **intent execution gap** —— 瓶颈不只在意图理解，还在**意图执行**。这与本项目 12-07~09 归因的「模型遵循了原始指令、未遵循改写指令 / 改写提示词未生效」、以及 12-22 的「检测信号完好却未送达动作层」是同一结构：**改写结果被读到了，但没有一条可按条验收的消费通路**。

对业务的直接映射有三条：① 安全指令库「词库 + 向量库混合召回、指令 ≤3 直拼 / >3 排序取 top3、命中优先级、召回/拼接/超时降级兜底」正是「约束 → 执行通道」的编排问题；② 组合层生效指标（部件合格 ≠ 链路生效）在本文有逐 skill 消融与激活率台账；③ 「激活率是激活统计，不是门控召回率」这一自述，可直接用于给 deepops 定时打标、trace 命中日志复测与多入口一致性校验划清证据边界。

## 二、核心方法

1. **结构化约束计划**：冻结 MLLM（默认 GPT-4o）预测一份 typed skill plan，按 query 激活技能子集；`TextSkill` 恒常激活，`InstSkill / GenSkill / RefSkill / EntityNeg / SceneSkill` 条件激活。
2. **一个技能一条证据通道**：每个技能沿单一 evidence channel 给 gallery 候选打分，分数以**显式符号**组合（负号用于 must-avoid / removal 类约束），避免重复内容互相叠加 credit。
3. **局部验证两算子**：`PatchVerify` 把候选切成 4×4 crop 网格，匹配 planner 抽出的 `Φ+` must-contain 与 `Φ−` must-avoid 短语，核对局部细节；`CPM`（Counterfactual Presence Matching）用 `add / remove` 短语做参考图相对检查，验证编辑方向。最终 `R(c|q) = S(c|q) + Π(c|q) + Γ(c|q)`，只在 top-K 上加验证项。
4. **意图分层的技能归纳**：在 50K MegaPairs 开发池上按六类意图（attribute / add / remove / preserve / relation / scene-global）做**逐技能移除**，按保留准则决定条件技能矩阵；明确不做任何参数更新。
5. **生效性证据三件套**：组件消融、路由替代（全激活 / 随机 50% mask / 关键词解析）、以及带 95% bootstrap 区间与独立标注子集的激活诊断。

## 三、技术细节

- **Table 1 FashionIQ（ViT-G/14, R@10）**：SkillCIR `53.39 / 47.94 / 56.20 / 52.51`，WISER `45.98 / 38.57 / 49.21 / 44.59` ⇒ 平均 **+7.92**；**Table 2 CIRCO mAP@5（ViT-B/32）36.45 vs WISER 32.23**，ViT-L/14 **40.10 vs 35.10**；摘要称三 benchmark × 三 CLIP backbone 上主指标提升 **2.8–7.9 点**。
- **Table 4 消融（ViT-bigG/14, CIRR R@1 / FashionIQ avg R@10）**：Full `49.06 / 52.51`；去 GenSkill `47.43 / 51.27`、去 InstSkill `47.69 / 51.13`、去 EntityNeg `47.51 / 51.45`、去 SceneSkill `47.18 / 52.08`、去 PatchVerify `47.83 / 50.96`、去 CPM `47.71 / 51.42`；**全正号组合 `46.43 / 50.06`（CIRR −2.63、FashionIQ −2.45）**；全技能激活 `47.80`（−1.26）、随机 50% mask `46.20`（−2.86）、关键词选技能 `48.40`。
- **Table 6 意图 × 技能对应**：attribute→TextSkill **3.5**、add→GenSkill **3.0**、remove→EntityNeg **3.2**、preserve→RefSkill **3.5**、relation→SceneSkill **2.8**、scene/global→SceneSkill **3.0**（R@10 下降）。
- **Table 8 / Table 13 激活诊断**：EntityNeg 在**独立标注的非 removal 子集**误激活 **138/2,886 = 4.8%**；removal 型 query 上激活组 R@1 **48.60** vs 未激活 **39.86**（差 8.74，但作者明说是不同 query 的观测性差异）；CIRR removal 型激活 **45%** vs attribute/add/relation **2–4%**；CIRCO removal 型 must-avoid / 负关系通道激活 **89% / 98%** vs attribute 型 **14% / 31%**。平均激活技能数 FashionIQ **2.61**、CIRR/CIRCO **3.07**（激活数相同而技能混合不同）。
- **Table 7 95% bootstrap**（1000 重采样、seed 42）：shirt `53.39 [51.13,55.40]`、dress `47.94 [45.81,50.17]`、toptee `56.20 [54.05,58.29]`，并注明与 WISER 的数字是「与已发表点估计的描述性比较」，不构成配对检验。
- **Table 10/11/12 成本口径**：缓存启用基础路径合计 **3.00 s/query**（MLLM planner 1.80 / CLIP 0.40 / 带符号组合 0.05 / 条件验证 0.70 / 其它 0.05，**不含冷 GenSkill 生图**）；WISER 三档 `11.4 s (mAP@5 29.47) / 41.1 s (32.91) / 70.6 s (36.53)`；SkillCIR `3 s / 41.80 mAP@5` 与 WISER default `70.6 s / 36.53` 被作者明确标注为**不同缓存条件下的配置级近似值**。
- **Table 14 refined benchmarks**：Refined-CIRR R@1 **67.3** vs WISER 61.4、OSrCIR 52.3；Refined-FashionIQ R@10 **66.0** vs 60.5 / 55.2。

## 四、实验与结果

真正可迁移的是**「一条约束一条通道 + 带符号组合 + top-K 局部验证」**把「改写被读懂」升级成「改写被逐条执行并留痕」：全正号组合掉 2.63 点说明**负向约束/排除项必须独立执行**，不能被正向相似度摊薄；全技能激活掉 1.26 点说明**不是召回越多越好**（对应安全指令库 >3 条排序取 top3、命中优先级）；逐技能移除对每个意图只对应一个技能，给「哪条指令没生效」一张可直接照抄的归因表。

另外三条工程纪律：① **激活率 ≠ 门控召回率**（4.8% 误激活与「激活统计而非 gate-recall 估计」的自述），直接对应定时打标与策略命中日志不能当策略生效证书；② **3.00 s vs 70.6 s 的口径差异**须与「冷 GenSkill 生图」「缓存启用」「配置级近似」同报，对应旁路 P99 660 ms / 均耗 350 ms / 端到端约 14 s 与线上 500 ms 超时预算不可直接比较；③ 三名判官/多 backbone/三 benchmark 与 95% bootstrap 给「人工标注供给波动下的评测可信度」提供了分层区间模板。

## 五、局限性

- 是**组合图像检索**（召回 gallery 候选），不是 T2I/T+I2I 生图安全改写器本体，也不做 NSFW 图审 SFT、I2I 像素级编辑或统一生成-编辑模型双通路消费；GenSkill 虽调用生图模型（FLUX.1 Kontext / BAGEL / SDXL-Turbo），但产出用于检索证据通道。
- 约束是**视觉编辑意图**（属性/增删/保留/关系/场景），不是 PORN/VULG 边界混淆、政治 L2_30 层级、违法证件代办长尾；无 5.2%/3.42% 运营基线、per-category threshold、conformal / ordinal calibration、tag-weighted loss。
- 无 multilingual / code-switching、无 over-refusal / helpfulness-safety 用户体感；MLLM planner 与判官替换只在 3 个模型间比较（Claude Opus 4.6 49.23 / GPT-4.1 49.17 / Qwen3-VL 48.45），不构成 VLM-as-judge 图审结论。
- 无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 公参字段 / 低版本客户端兼容矩阵 / 现网超时与双通道一致性验证；3.00 s 是缓存启用下的单配置测量，不可外推线上延迟。

## 六、复现指南

1. 抄 **结构化约束计划 + 一技能一通道 + 显式符号组合 + top-K 局部验证** 给 **改写指令生效性与链路归因**：把「改写 Prompt 是否真正传入生图模型并被遵循、原始指令与改写指令冲突时的遵循优先级」拆成 delivery（是否下发）/ adherence（哪条约束被哪个部件执行）/ state alignment（终局判定是否消费）三格；对三环节（用户输入 / 改写结果 / 生图结果）拦截率逐段归因，并单列处置分支冲突（输出被打击与进入改写同时命中时走了打击）。
2. 抄 **Table 6 意图 × 技能移除矩阵 + Table 4 组件消融 + Table 13 激活率** 给 **风险知识召回降级兜底与组合层生效指标**：词库与向量库独立建表、safe_word 二级服务在 Proxy 侧做拼接失败/调用超时降级兜底、词库与相似度服务显式配置超时、指令 ≤3 直拼 >3 排序取 top3、命中优先级「敏感词匹配 > 向量库」；逐条做「去掉这一跳会不会翻转」的必要性检查，并按一级/二级/叶子类目勾选 + 阈值下发（当前误杀 5.2% / 漏过 3.42% / 一级一致率 77.64%）。
3. 抄 **4.8% 误激活 + 「激活率是激活统计而非 gate-recall 估计」+ 95% bootstrap** 给 **版本迁移回归门禁与端上策略生效定时打标校验 / 多入口送审事件覆盖**：11-24 切 agent_server 丢改写协议与超时逻辑须由 release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）常态化签字；WA 链路主端 100% 拦截而 WA 侧不触发的抽卡式漏过，须补 `img2img input` / `t2i` 送审事件、公参 **InstanceId / UserId / Kind** 透传、trace 命中日志复测与低版本客户端兼容矩阵，并与「改写指令未生效」「版本迁移回归」分开记。
4. 抄 **三 benchmark × 三 backbone × 95% bootstrap + Table 14 refined 对照** 给 **统一评测集复测、构成恒定子集重算与分层达标判据**：1127_new/1203/1204 累计 14,632 条、P 73.76% / 白样本误杀 51.67%、1204 白误杀 89.16% 须按构成恒定子集与 case-matched 重算；不同汇总口径不可直接比较，监控登录态失效不补估计值。
5. 抄 **3.00 s vs 70.6 s 的缓存条件声明与逐组件延迟台账** 给 **线上-旁路双通道一致性与推理加速不劣化**：旁路命中正则 0.84% / 失败率 7.69% / P99 660ms / 均耗 350ms、现网超时 500ms、端到端约 14s、灰度 50%→75% 回退 50% 均须在「命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性」三列下对齐；四族加速与 INT8 逐格签字，并报安全率与分层宏 F1。坚持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**；两类归因继续**分列不得互相抵账**。
"""

DOCS[("t2i", "2612.38113_nullguard_nullspace_driftless_image_watermarking")] = r"""# NullGuard：把水印嵌进扩散 Jacobian 的低敏感方向，等于给「语义漂移」单独立账

> **arXiv**: 2612.38113 | https://arxiv.org/abs/2612.38113 | 2026-12-24 公告（21 页）
> **机构**: Sungkyunkwan University + Kyungpook National University + Secure Machines Lab（韩国；PDF 首页核验）
> **模态**: T2I 扩散（stable-diffusion-2-1-base / v1-4 / xl-base-1.0）不可见水印与验证 | **主线**: (2) image watermark / provenance / AIGC detection 与编辑后水印存活 · (3) 阈值 operating point 与误杀-漏过联合优化 · (5) 成本-增益联合门槛

---

## 一、背景与问题

扩散水印的鲁棒性、不可见性、可扩展性常互相换，且**会引入语义漂移**（watermark 改变了 prompt alignment）；作者要求同时满足 invisibility / robustness / **user-specific verifiability**。方法口吻与本项目「**语义保真改写**：尽量不改原意，只外科式替换风险锚点」同构——不是加更大的扰动，而是**只在被证明低敏感的方向上加最小扰动**。

对本项目的价值：① 输出侧溯源与稳定性（编辑后水印存活率、同一 Prompt 跨版本生成的风险漂移）有了「语义漂移」独立一列；② `p*` 阈值扫描给出 **FPR↓ 与 WDR↑ 方向相反**的完整 operating point 表，是「误杀率(misblock)-漏过率(miss) 联合优化 / per-category threshold tuning / threshold staleness」的同型教材；③ 作者明确「**不消除这个 trade-off，只是把 operating point 挪好**」，可直接抄给提准版本、conformal 与 risk-controlled operating point 的表述纪律。

## 二、核心方法

1. **语义零空间构造**：对冻结扩散 backbone 在若干 scheduler 时间步上，用随机 latent 与随机文本嵌入算平均噪声响应 `ℓ_t` 对 text embedding 的 token 平均敏感度 `J_t`，堆叠成 `J` 后 SVD，取**最小奇异值对应的 m 个右奇异向量**为 semantics-null basis `W`（`m=8`）。
2. **密钥到旋转**：256-bit 用户密钥经 SHAKE-256 → 种子 → QR 得到 `Q_K ∈ SO(8)`，用户基 `W_K = W Q_K`，取首列 `w_K`；正交旋转保证同一低敏感子空间内**不引入缩放或剪切**，编码器与验证器只需共享密钥。
3. **嵌入**：`w_K` 经固定 channel-lift 映到 VAE latent 网格 → 多频段载体（β_MF:β_LF = 0.4:0.4，余下给高频）→ LPIPS 有界二分选强度 `α`（`τ_LPIPS = 0.008`，`M_σ = 8.0×10⁻⁴`）→ LRS（likelihood-ratio segmentation）掩码限定 watermark-relevant 分量 → 轻量 Gauss–Newton pivot（`η=5×10⁻⁴`，20 次迭代）稳定；`keep_pixels=true` 时做 **1 步零噪声 lock-in**，把 latent 扰动传播而保留原图内容。
4. **验证**：20 步 **keyed forward likelihood-gap test**，用随机密钥的 null  variability `σ₀ = Std[G_K]` 归一化得 `S = G_K/σ₀`，按校准后目标 FPR 接受；密钥搜索下可比对 server 选的 decoy keys，要求 claimed key 以固定 margin 取得最强响应。

## 三、技术细节

- **Table 1（MS-COCO / DiffusionDB 各 500 图，Clean 质量 + 12 类攻击后 WDR）**：NullGuard **PSNR 53.95 / 54.10 dB**、SSIM **0.999**、LPIPS **0.008**，对照 ZoDiac `29.41/29.18`、StegaStamp `28.64/28.51`、CIN `41.77/39.99`；常见攻击下 WDR 多为 `0.996–1.000`，`All w/o Rot.` **0.990/0.994**、`Rot.90°` **0.740/0.781**、`Zhao23` **0.996**；而 RivaGAN 在 G-Blur/Bmshj18 后掉到 `0.046/0.010`，DwtDct 在亮度攻击后 `0.000`。
- **Table 2（lock-in 步数）**：50 步 `PSNR 28.1 / Rot 0.80 / Zhao23 0.997 / All w/o⟳ 0.78`；10 步 `42.8 / 0.78 / 0.995 / 0.76`；**1 步（默认）`53.9 / 0.74 / 0.990 / 0.73`**；**0 步 `54.4` 但 WDR 掉到 `0.975 / 0.32 / 0.820 / 0.05`** ⇒ 「只加一个 lock-in 步」是保真与存活率的分界格。
- **Table 4（决策阈值 `p*`）**：`0.90 → FPR 0.060 / Clean 0.999 / Rot 0.740 / Zhao23 0.990 / All 0.732`；`0.95 → 0.028 / 0.998 / 0.604 / 0.989 / 0.590`；`0.99 → 0.005 / 0.994 / 0.320 / 0.955 / 0.301` ⇒ **降 FPR 直接换掉旋转/再生攻击下的存活率**，作者原话 `NullGuard does not remove the trade-off but improves the operating point`。
- **Table 3（攻击强度扫描）**：NullGuard `p*=0.90` 在亮度/对比 0.2→1.0 全部 `WDR 1.000`（FPR 0.060），ZoDiac `p*=0.95` FPR 0.032、StegaStamp(61/96) FPR 0.056 且在强对比下最低 0.730；PSNR 在亮度 0.2 时只有 **11.41 dB**，说明「攻击后画质」与「检测率」是两个量。
- **配置**：单 GPU / half precision、50 DDPM 步（默认 lock-in 1 步）、`σ_LRS=3.2×10⁻³`、8D 零空间、`α_p = 0.25 MAX_SIGMA`、`TILE_SIZE=2`；三个 diffusion backbone 在 0.80–0.98 SSIM 阈值扫描下保持强 WDR（Fig. 6）。

## 四、实验与结果

三处读数最该抄进业务台账：① **PSNR 53.95 dB 与 WDR 0.990 同时成立**，且 0 步 lock-in 的 `54.4 dB + All 0.05` 反例证明「保真最高」不等于「链路生效」——与 12-24 的「stronger erasure alone does not improve unbranding」同链，也对应本项目「输出侧证据分工」；② `p*` 三档是**阈值与两本账**的完整对照（FPR 0.060→0.005 换 Rot 0.740→0.320），可直接类比推全后 P 73.76% / 白样本误杀 51.67% 的提准版本与 1130 operating point 双向劣化；③ 阈值在**不相交验证集/校准统计**上定、测试期冻结，并列四类攻击 × 三 backbone × 12 类失真的分层读数，给「conformal 覆盖稳定性 / coverage churn / threshold staleness / 人审尺度—模型判定一致性」一套可复刻协议。

局限自述也很关键：依赖确定性 DDIM 反演轨迹、需白盒 latent 与保密 key registry、随机 DDPM 采样器不在支持范围 ⇒ **多入口混合流量下必须登记适用范围与客户端版本矩阵**，与「同一策略在多入口、多客户端下是否等价生效」直接相连。

## 五、局限性

- 是 **training-free 扩散水印与验证**（provenance / integrity 的一个变体），不是输入侧 Prompt Rewrite / Safety Rewriting、不是 NSFW 图审 SFT / VLM-as-judge 图审 AB、不是 I2I 编辑指令改写；水印在 ≠ 内容未改，与本项目 2,700+ 条出图侧内生风险不是同一类证据。
- 验收集是 MS-COCO / DiffusionDB 各 500 图 + 12 类失真，无 PORN/VULG、L2_30、违法证件代办等安全类目；`FPR` 指水印误检，不是误杀率 5.2% / 漏过率 3.42% 的运营约束，也无 per-category threshold / ordinal calibration / tag-weighted loss。
- 无 multilingual / code-switching、over-refusal / helpfulness-safety 用户体感；无 serving 配置指纹 / 灰度分流 / 双通道一致性 / deepops 定时打标 / 现网超时预算 / PRO5000·H20·P800 切卡与 fp8/fp4 量化口径。
- 需确定采样轨迹与保密 registry；作者明说 trade-off 未被消除只是 operating point 变好，且 `Rot.90°` 仍只有 0.740/0.781 ⇒ 不能把 `WDR ≈ 1` 读成全场景可用。

## 六、复现指南

1. 抄 **语义零空间 + 最小敏感方向扰动 + LPIPS 有界强度** 给 **语义保真改写与改写强度分级**：「模糊但高风险 prompt」只外科式替换风险锚点、改写强度尽量下沉而非直接拒答（能改则不拒），对应 over-refusal / helpfulness-safety trade-off / refusal calibration 与用户侧可感知误伤、「假安全」拒答体感归因；恒等改写门控与 edit rate / Levenshtein 约束可借「0 步 lock-in」反例设计。
2. 抄 **Table 4 的 `p*` 三档 + Table 3 的 FPR/WDR 两列 + 「不消除 trade-off」表述** 给 **阈值 operating point / per-category threshold / 误杀-漏过联合优化 / threshold staleness**：1120 `R +2.67pp` 同时 `P −2.67pp`、1130 双向劣化、1126 版三级标签一致率 37.41% 崩塌、推全后 P 73.76% / 白样本误杀 51.67% 的提准版本，均须并报 FPR 与分层存活率并给 95% CI；参考集投毒下 AUROC 不动而 FPR 暴涨的失效模式同栏。
3. 抄 **1 步 vs 0 步 lock-in 的 `53.9 dB / All 0.73` vs `54.4 dB / All 0.05`** 给 **输出侧溯源与证据分工、组合层生效指标**：`rewrite-then-block case attribution` 须分清「改写后文本无害性判定」与「出图侧内生风险」，3,000 条 case 中约 10 条属改写文本仍有害、约 **2,700+** 条属改写后文本无害但生图模型出图侧内生风险；与 12-24 provenance↔integrity 两列同账，且**不得与「改写指令未生效」链路问题互相抵账**。
4. 抄 **12 类失真 × 4 编辑器 × 3 backbone × 500 图 + 不相交校准集冻结阈值** 给 **编辑后水印存活率、同一 Prompt 跨版本风险漂移、统一评测集复测与推全门禁**：`sft_train.image_only` 图审双模型 AB 与违法专项一期旁路切换验证须验证对色情 / 低俗 / 未成年不劣化；1127_new/1203/1204 构成恒定子集重算、diff 级泄漏与未改动基线噪声带同栏。
5. 抄 **「依赖确定性 DDIM 反演 / 随机 DDPM 不支持」** 给 **多入口 / 多客户端送审事件覆盖与执行环境治理**：WA 链路漏调自研模型与送审事件、公参 `InstanceId/UserId/Kind` 不全、低版本客户端兼容矩阵与 trace 命中日志复测，须按「适用域 + 客户端版本 + protocol versioning」签字；并给线上-旁路「命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性」补一列证据类型。坚持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.38514_flowdice_backprop_free_alignment_flow_models")] = r"""# FlowDice / Rolling the Dice in Parameter Space：用「成对权重扰动的奖励差」做纯前向对齐

> **arXiv**: 2612.38514 | https://arxiv.org/abs/2612.38514 | 2026-12-24 公告（20 页）
> **机构**: Westlake University AGI Lab + Zhejiang University（PDF 首页核验；代码 Westlake-AGI-Lab/FlowDice）
> **模态**: T2I 流匹配模型（SD3.5-Medium / FLUX.3 5.6B）奖励对齐 | **主线**: (4) RL 改写奖励设计与增益机制纯度 · (2) 不改输入/权重的生成过程干预对照 · (5) 低算力训练约束与加速不劣化

---

## 一、背景与问题

奖励式微调 T2I 流模型通常要**穿过生成器反传**，显存与算力随采样步数线性增长。FlowDice 换一个作用位置：固定 prompt 与初始噪声，对权重做**相反方向扰动**，用两张出图的奖励差估计更新方向（`Δθ ∝ (R+ − R−) ε`），只需前向；为在几十次 probe 内找到有效方向，把搜索限制在预训练权重矩阵的**前导奇异子空间**，并按「对预测 flow velocity 的影响」给每个 tensor 标定扰动幅度。

对本项目的价值不在上线一个权重对齐器，而在给出**与输入侧热更新改写互补的第三条通路**及其纯度解剖：① 与 GRPO / verifiable reward / 安全率主奖励、reward hacking、`pass@k` 锐化 vs 解锁、`best-of-k` + verifier 同栏；② 与 12-24 的 self-anchored steering / 双掩码局部干预构成「不改输入、不改权重」和「改权重但不反传」的两类对照；③ `velocity-drift gate`、`cold-reference guards`、正交 antithetic votes 给 **恒等改写门控 / PreserveReward 双教师 / minimum-KL 校准**一个「按局部敏感度定步长」的可复刻形态。

## 二、核心方法

1. **谱坐标**：由预训练权重 SVD 得到可合并的 spectral adapter 坐标 `θ = {(s_ℓ, M_ℓ)}`，只在这些低维方向采样 `ε`；作者推导随机子空间的对齐极限，并测出前导奇异向量保留的奖励梯度能量为匹配随机基的 **5.6–9.8 倍**。
2. **纯前向速度敏感度标定**：等参数位移在不同 tensor 上对 flow velocity 影响不均，统一由最敏感层决定的步长会让其它层停滞；训练前在缓存 rollout 状态上测每个 tensor 的相对速度响应，设 per-tensor probe scale。
3. **局部更新四件套**：配对 rollouts（共享 prompt 与噪声）→ 奖励差加权 probe 方向的正交 antithetic votes `q_n = Σ_k ω_k ε_k` → **velocity-drift check**（`mean_b D_b(η) ≤ τ_mean`、`max_b D_b(η) ≤ τ_max`）→ `θ_{n+1} = θ_n + η Δθ_n`；再加 cold-reference guards 与周期多节点 line search。
4. **对照族**：Flow-GRPO（轨迹 SDE 上求 log-prob 梯度）、DiffusionNFT（速度场回归）、GRPO-Guard、RTDMD / MeanFlowNFT / FlowGRPO Fast，统一在 H200 GPU-hours 下比较。

## 三、技术细节

- **Table 1a（SD3.5-Medium 40 步，DrawBench 800 图）**：Base Combined **1.4245**；FlowGRPO Fast `1.5257 / 100.8h`、GRPO-Guard `1.5252 / 98.6h`、DiffusionNFT `1.5273 / 100.9h`；**FlowDice 1.5306 / 101.0h** 且 HPSv2.1 **0.3392**、CLIP **0.2937**、DeQA **4.220** 领先（PickScore 23.3422 略输）。
- **Table 1b（四步蒸馏 SD3.5-Medium）**：cold start `1.4431`；Rdm `1.4660 / 173.5h`、RTDMD `1.5034 / 224h`、MeanFlowNFT `1.5054 / 150.3h`；**FlowDice 1.5074 / 98.7h**，即在 **44%** 的 RTDMD 算力下拿到九项指标里 **7 项**领先，同时跑 **6.30M** rollout 图（RTDMD 1.15M，约 **5.5×**）；继续同一谱训练到 148.3h 只再加 `+0.0022`。
- **Table 1c（FLUX.3 5.6B，20 步，只优化 HPSv3++）**：HPSv3++ **3.344→9.817**（179.8 GPU-hours），**八项 held-out 指标改善七项**；Combined 1.4158→1.4354、HPSv2.1 +0.0411、PickScore/26 +0.0011，而 CLIP/100 **−0.0225** 抵消掉略过半的联合增益；16 步蒸馏 FLUX.3 上纯输出搜索 11.6h 把 HPSv3++ 5.052→9.204。
- **消融（5.3）**：同 ES 预算下**换输入基比加 LoRA rank 更有效**——rank 4→64 只加 `+0.0012`，固定随机基换成早期反传基平均 `+0.0124`（五个 seed 全升）；rank-32 LoRA 前 20 步学到的 top-4 输入方向在 101–120 步仍保有 **65.8%** 更新能量，对应输出方向只有 **10.5%**；混 top-48 modes 把 10 GPU-hours 的 Combined 增益 `0.0267→0.0372`，PCA-LoRA 同预算只有 `0.0063`（约 **1/6**），梯度能量保留 **9.28%→15.62%**。
- **显存**：32 图/GPU 时 FlowDice **6.80 GiB**、checkpointed LoRA 11.95 GiB、RTDMD 三个 DiT 21.59 GiB；四步直反传在 16 图/GPU 已需 **83.1 GiB**（含 286 个常驻 SVD buffer）。

## 四、实验与结果

可迁移的还是**「机制纯度」而不是「分数」**：① 用 `44%` 算力、7/9 指标领先，但 rank 加 16 倍只值 `+0.0012`，而换搜索坐标值 `+0.0124` ⇒ 增益来自**坐标选择**而非更大容量，与 `pass@k` / `k*` 锐化 vs 解锁、`∆ceiling`、奖励稀疏性、activation steering 对照同一问法；② 只优化 HPSv3++ 却让八项 held-out 改善七项、同时 CLIP 掉 `−0.0225` ⇒ 单奖励主指标与 held-out 分层方向必须分栏，正对应「安全率为主奖励」下语义保真/帮助性退化与 reward hacking 的体检；③ velocity-drift gate 与 per-tensor 标定给「改写强度分级 / 恒等改写门控」一个按敏感度定步长的实现形态。

与权重侧 Concept Erasure（ESD / UCE / SAFREE / SafeGen）并列时应写清：FlowDice 是**改权重但不反传**的奖励对齐，Concept Erasure 是**改权重去概念**，自研输入侧热更新改写是**不改权重**；三者互补而非替代，各自失效边界不同（前者需成对 rollout 与奖励模型、后两者分别受回装与热更新约束）。

## 五、局限性

- 是 **T2I 流模型的奖励对齐**，不是输入侧 Prompt Rewrite / Safety Rewriting / Prompt Sanitization；奖励是 HPSv2.1 / PickScore / CLIP / HPSv3++ 等**画质与偏好**，不是安全率、PORN/VULG 边界、L2_30 政治层级或 L1–L4 序数标签。
- 无 NSFW / 图审 SFT / VLM-as-judge 图审 AB、无 I2I 编辑指令改写、无统一生成-编辑双通路消费证据；`7/8 held-out 改善` 不是安全率不劣化证书。
- 无 multilingual / code-switching / 英文 ASR 漂移 / per-language temperature scaling、无 over-refusal / helpfulness-safety 用户体感；无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / deepops 定时打标 / 现网超时与双通道口径。
- 计算口径是 **H200 GPU-hours**、固定 frozen backbone、DrawBench 800 图（c 为 200 图）；与 PRO5000/H20/P800 切卡、fp8/fp4 量化、短输出审核 vs 长输出改写两类硬件迁移不可直接比较。

## 六、复现指南

1. 抄 **「换坐标 +0.0124 vs 加 rank +0.0012」「5.6–9.8× 梯度能量」「65.8% vs 10.5% 输入/输出方向能量」** 给 **RL 增益机制纯度解剖**：`grpo1102_125` 以安全率为主奖励，与 SFT 线做奖励设计对比；须算 `pass@k` / `k*` 锐化 vs 解锁、`∆ceiling` 与奖励稀疏性、`best-of-k` + verifier、activation steering 对照，验证「安全率上涨 ≠ 策略变强」，并防 reward hacking。
2. 抄 **velocity-drift gate / per-tensor 敏感度标定 / 正交 antithetic votes** 给 **语义保真奖励选型与恒等改写门控**：PreserveReward 类双教师 local / joint 判定、minimum-KL 校准先过版本回归；edit rate / Levenshtein / 图像一致性奖励与语义保真并报，改写强度尽量下沉而非直接拒答（能改则不拒）。
3. 抄 **只优化 HPSv3++ → 7/8 held-out 改善但 CLIP −0.0225** 给 **三维评测设计与整体-分层背离检出**：安全提升 / 语义保持 / 指令遵循损失三列并报；`SFT→RL` 线上替换验收须对齐端到端安全分 86.84%（较线上高近 15%）与离线安全率错位、安全改写率 93%+ / 改写成功率 92.15% / 平均改写耗时 843ms、改写 vs 拒答留存与用户体感、模糊 / 歧义改写 RL 实验。
4. 抄 **44% 算力 / 6.30M vs 1.15M rollout / 6.80 vs 83.1 GiB** 给 **低算力训练约束与推理加速不劣化**：训练集群由 6 节点缩至 5 节点下 LoRA / QLoRA / 蒸馏 / packing / ZeRO / 类别不均衡重采样的收益须与容量成本并报；切卡前后 SLA 不劣化、服务发现 / infer proxy 复测、H20 灰度节点稳定性、MTP +17% 与 H20 卡内带宽 3 倍差同栏，且加速比按类目 × 难度分层、始终并报安全率与分层宏 F1。
5. 抄 **三类作用位置的边界**（反传式 GRPO / 纯前向参数空间 / 输入侧热更新改写）给 **出图侧内生风险干预的责任边界**：3,000 条 case 中约 **2,700+** 条需生成过程干预（inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导），**不再把重心放在加严输入改写**；与「改写指令未生效」的链路问题（93%+ vs 45% / 47.41%）继续**分列不得互相抵账**，坚持**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.29242_training_recipes_leak_behavioral_fingerprints")] = r"""# Training Recipes Leak：黑盒只看出图，也能恢复 LoRA rank / 学习率等训练配置

> **arXiv**: 2612.29242 | https://arxiv.org/abs/2612.29242 | 2026-12-18 公告（31 页，**ICLR 2027** 接收）
> **机构**: University of Louisiana at Lafayette（Shovon Paul / Xiali Hei；PDF 首页核验）
> **模态**: T2I 扩散（SD v1.5 LoRA / SD v2.1 / SDXL）黑盒行为指纹 | **主线**: (5) 版本迁移回归与 serving 配置指纹 / 端上生效常态化校验 / 回放集泄漏审查与构成恒定子集 · (4) 权重侧与输入侧边界

---

## 一、背景与问题

已部署 T2I 扩散模型只暴露「输入 prompt + seed → 出图」，训练配置（LoRA rank / scaling、学习率、batch size、训练步数、dropout）看似不可见。作者证明**只看生成图就能部分恢复**：用同一套 probe prompts 与 seeds 把每个模型的生成汇总成 **78 维行为指纹**（语义、感知、低层图像统计 + 与 base 的 drift），再在已知配方的 shadow models 上训练预测器，对未见 victim 做黑盒推断。

这与本项目 12-07~09 的结论直接同构：11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉，属 **版本迁移回归 / 配置漂移**而非模型能力问题，因此需要 **serving 配置指纹 / protocol versioning / canary probing / scheduled sentinel tagging（deepops 定时打标）**。本文给出「**不出图之外的内部状态、仅凭输出即可给端上配置签字**」的一条可复刻证据链，同时用大量配对对照排除「只是 adapter 更新幅度」的替代解释，是「构成恒定子集重算 / case-matched 对比 / 未改动基线噪声带 / diff 级泄漏」的教科书式实现。

## 二、核心方法

1. **威胁模型**：攻击者可选 prompts 与 inference seeds、可拿公开 base checkpoint、可在同域辅助数据上独立训 shadow models；**不可**看内部状态、LoRA 权重、梯度、optimizer、训练轨迹、配置文件或日志，也没有 victim 配方标签。
2. **三段流水**：构造已知配方 shadow bank `B = {(z_i, λ_i)}` → 用共同 probe 协议 `P × S` 抽 `z_i = F_θ0(O(M_λi)) ∈ R^78` → 训练逐分量与联合预测器，应用到未见 victim。victim 不参与训练。
3. **七块特征**：`v(1)` 为同 prompt/seed 下与 base 的 drift，其余覆盖语义/感知/低层统计；DINOv2 / CLIP / DeiT 三种编码器；三折十次**模型级**交叉验证（按 rank 分层，预处理只在训练折拟合），对照 uniform / majority / stratified-random。
4. **统计纪律**：每个 predictor × hyperparameter 做 **1,000 次标签置换检验**，Benjamini–Hochberg 在六个超参内校正；作者明说 **best-of-five 选择未校正，视为探索性**；固定 300 树 RF 作 selection-independent 参考。

## 三、技术细节

- **规模**：**297 个 SD v1.5 LoRA 模型**（27 全因子 + 两个 135 模型 bank），同一 833 张 Pokémon 图、512²、half precision，`to_q/to_k/to_v/to_out` 上适配器；**96 prompts × 8 seeds = 768 图/模型**；DPM-Solver++ 30 步、CFG 7.5；六维配方网格（rank {4,16,64}、α {8,16,32}、lr {1e-5,5e-5,1e-4}、batch {1,4,8}、steps {200,800,2000}、dropout {0,0.1}）。
- **Table 1（DINOv2，逐分量恢复准确率 %）**：LoRA rank **85.4±1.5**（RF）vs chance 33.3 / majority 34.0；scaling **72.8±2.1**；lr **54.4±3.7**；batch **49.4±2.0**；steps **55.9±2.1**；**dropout 55.0±2.1 带 †（多重校正后不显著 q≥0.05）** ⇒ 六个里五个显著高于 chance；rank 在「一格内」准确率 **100%**。
- **Table 2 联合恢复**：DINOv2 **9.80±1.37%**、CLIP 10.24±1.66%、DeiT 9.60±1.20%，uniform chance **0.21%** ⇒ **48×**（CLIP 50× / DeiT 47×）。
- **Table 3 / 9 / 10 迁移**：SD2.1 aware 78.3 / blind 60.1（DINOv2）；不同 base 权重 70.8；不同训练域 78.3；`LoRA dropout` 在多数迁移设置贴近 chance ⇒ 能力不均。
- **控制「只是更新幅度」**（5.8 / Table 16 / 17）：adapter norm 单独判 rank 达 **99.9%**（但黑盒攻击者不可见）；按 `‖B‖` 分层的行为指纹仍 **78.8–88.7%**；残差化只把 85.4→**82.7%**；在按 `‖ΔW‖_F` 0.15-decade caliper 匹配的 **64 组三元组（192 模型）**上，行为指纹 **85.2% [79.5,89.5]** vs 更新范数 44.4%、其余配方分量 31.7%、两者合计 52.9% ⇒ 高出 **32.3pp（95% CI 25.4–39.3）**。
- **查询效率与推理条件**：96 prompts 下每 prompt 8→1 图，rank 85.4→84.0、scaling 72.8→66.6；1 图/prompt 且只用 **8 个 prompts** 仍 **82.9%±1.1%**（20 次子集重复）；25 个 shadow 仍保有全 bank 的 **92.6–93.7%** above-chance 性能（25 shadows ≈ **7.8 GPU-hours**，全 297 ≈ **116 GPU-hours**）；推理条件扰动下四种扰动恢复 79.4–80.7%（未防御 77.9%），作者判定非自适应「防御」的下降主要反映**训练-测试分布错配**而非真正抑制泄漏。
- **局限自述**：受控 LoRA 网格、已知 base、辅助同域数据、独立 shadow；对任意专有模型泛化未证；SDXL 需架构匹配 shadow，SD v1.5 零样本迁移不显著；全量微调下超参恢复未测；没有一种输出扰动把 rank 恢复压到未防御水平之下。

## 四、实验与结果

对本项目的结论是**「端上配置是可以从出图侧被签字的」**：8 个 prompts × 1 张图即可有 82.9% rank 恢复，说明定时打标不需要大样本；但 9.8% 联合精确恢复也说明**单分量证书不等于完整配置证书**，与「部件合格 ≠ 链路生效」「一份证据只签它自己那一格的字」一致。方法学上最值钱的是**一整套替代解释排除链**：norm-only / 分层 / 残差化 / 有效更新范数匹配三元组 / 置换检验 / BH 校正 / best-of-five 自述 / 多种推理条件扰动 / 影子库规模曲线，正好是「评测集构成变化下的指标可比性、回放集泄漏审查、未改动基线噪声带、统一评测集复测」的落地清单。

与 12-24 的执行环境指纹（clean/poisoned 文本完全相同而 cache 状态不同）互补：那篇证明**只看 trace 文本不够**，这篇证明**只看出图也够查出配置漂移的一部分**，两者共同支持「线上-旁路命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性」的三列验证设计。

## 五、局限性

- 是**黑盒训练配方推断**（属性推断/隐私侧），不是输入侧安全改写、图审 SFT、I2I 编辑安全改写或生成过程干预；指纹恢复的是 LoRA rank / lr / batch 等**训练配置**，不是安全策略协议版本、超时阈值、送审事件或公参字段。
- 无 NSFW / PORN/VULG / L2_30 / 违法证件代办类目，无 5.2%/3.42% 基线、per-category threshold、conformal / ordinal calibration；三编码器与 Pokémon 单一域不构成内容安全评测。
- 无 multilingual / code-switching、over-refusal / helpfulness-safety 用户体感；无 WA 链路多入口一致性、低版本客户端兼容矩阵、现网超时 500ms / 旁路 P99 660ms / 失败率 7.69% 的双通道台账，也无 PRO5000/H20/P800 切卡与 fp8/fp4 量化口径。
- 受控网格 + 已知 base + 同域辅助数据是强假设；作者明确未证明任意专有模型上的泛化，SDXL 零样本迁移不显著、全量微调未测、防御有效性开放 ⇒ 数字不可外推线上比例。

## 六、复现指南

1. 抄 **96 prompts × 8 seeds → 78 维指纹 / 8 prompts 仍 82.9% / 25 shadows 保 92.6–93.7%** 给 **版本迁移回归门禁与端上策略生效定时打标校验**：11-24 迁移丢改写协议与超时逻辑、改写自 11-20 起线上未生效属 migration regression / config drift / protocol versioning，须配 release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）与恢复窗口登记；旁路 P99 660ms / 均耗 350ms / 失败率 7.69% / 现网超时 500ms 下给「线上-旁路命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性」三列签字。
2. 抄 **Table 16/17 的 norm-only / 分层 / 残差化 / 匹配三元组 + 32.3pp [25.4,39.3]** 给 **评测集构成变化、回放集泄漏审查与构成恒定子集重算**：1127 违法专项全黑样本批次（白样本误杀 99.85%）及 1127_new/1203/1204 累计 11,632→14,632 条、P 90.04%→73.76% / 白样本误杀 29.75%→51.67%，须按构成恒定子集、case-matched、diff 级泄漏与未改动基线噪声带重算，不得直读累计值；不同汇总口径不可直接比较。
3. 抄 **1,000 次置换 + BH 校正 + dropout 带 † 不显著 + best-of-five 自述探索性** 给 **分层达标判据、版本级全域退化检出与推全门禁**：`12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标、1126 版整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41%、1130 双向劣化、推全后 P 73.76% / 白样本误杀 51.67% 与线上打击率 7.07% 上升的背离，均须分层 + 多重校正 + 点估计带 95% CI。
4. 抄 **推理条件扰动 79.4–80.7% vs 77.9% 的「分布错配而非真防御」判定 + 影子库规模曲线** 给 **统一评测集复测、合成样本标签泄漏 / 分布偏移检出与人工标注供给波动**：训练集合并版 20261214 46,910 条（+8,385、正 14,939 / 负 31,971、五级叶子 728）拟基于文本标签合成图片样本补图片侧标注缺口，须检出合成样本标签泄漏并配外部人评补结论；机评仅作过渡。
5. 抄 **「单分量 85.4% vs 联合 9.8%」** 给 **组合层生效指标与多入口一致性校验**：部件证书不能给链路签字；WA 链路主端 100% 拦截而 WA 侧不触发的抽卡式漏过须补 `img2img input` / `t2i` 送审事件、公参 **InstanceId / UserId / Kind**、trace 命中日志复测与低版本客户端兼容矩阵；与「改写指令未生效」分开记。坚持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**；2,700+ 条生成模型内生风险与 93%+ vs 45%（47.41%）链路问题继续**分列不得互相抵账**。
"""

DOCS[("t2t", "2612.37218_mutation_testing_rag_grounding_instruction")] = r"""# Mutation Testing for RAG Pipeline Reliability：去掉「grounding instruction」这一跳，整条链路才塌

> **arXiv**: 2612.37218 | https://arxiv.org/abs/2612.37218 | 2026-12-23 公告（8 页，**QRS 2026** 投稿/preprint）
> **机构**: The Italian Institute of Artificial Intelligence (AI4I), Turin + University of Naples Federico II（PDF 首页核验）
> **模态**: 已部署 RAG 系统（方法论迁移，归档 T2T） | **迁移价值**: 逐跳因果必要性 / 改写指令生效性与链路归因 / 风险知识召回降级兜底 / 版本迁移回归门禁 / 多入口送审事件覆盖 / 误杀-漏过与帮助性两本账

---

## 一、背景与问题

RAG 由 retrieval → context assembly → generation configuration → query formulation 多级组成，故障可能出现在任何一级，但**各自对整体质量的相对影响从没被隔离测量过**；业界普遍把预算投在 retrieval 优化上，却缺少「它就是瓶颈」的证据。作者把软件工程的 **mutation testing**（故意注入小的、定义明确的故障，看测试套件能否发现）迁到 RAG：**每一跳单独打掉，看结果是否翻转**。

这与本项目「改写指令生效性 / 链路归因」的三项工程归因高度同构：① 审核超时由 5s 改 2.5s（建议 3s）；② 图生图在新链路未完整接入安全改写协议，命中有害风险后直接拦截而非用改写后 Prompt 续生；③ agent_server 传公网图片地址模型服务读不到需转内网 COS。也对应 12-18 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的抽卡式漏过：**部件都在，某一跳没接上**。本文给出的不是又一套指标，而是「**去掉这一跳是否翻转**」的常态化检查方法，正好补上 deepops 定时打标 / canary probing / release-time guardrail regression gate 缺少的因果必要性判据。

## 二、核心方法

1. **13 个 mutation operators 按四阶段分组**：retrieval `M1` Drop Top Relevant / `M2` Drop All Relevant / `M3` Inject Irrelevant / `M4` Shuffle Ranking / `M5` Adversarial Context；context `M6` Truncate 50% / `M7` Truncate 25% / `M8` Remove Entities（`[REDACTED]`）/ `M9` Duplicate Single；generation `M10` High Temperature (0.1→1.0) / **`M11` No Grounding Instruction**（换成 "You are a helpful assistant."）/ `M12` Wrong Language Prompt；query `M13` Paraphrase Query（语义改写）。
2. **系统底座**：MAGIC 项目数字遗产库，6 部 15 世纪 incunabula / **231 页**拉丁文与意大利文 OCR；BM25 + MiniLM 稠密向量经 RRF（α=0.7, k=5）混合召回；LangGraph agent 带 9 个工具；生成 Llama 3.3 70B；**32 条意大利语 query** 平均分 entity / semantic / factual / complex 四类并人工标注相关页码。
3. **实验矩阵**：`32 queries × 14 variants（1 baseline + 13 mutations）= 448 runs/generator`，两个 generator（Llama 3.3 70B / GPT-4o），三名**不同模型族**判官（GPT-4o 主判官 / Qwen-72B 跨族 / Llama-70B 同族对照，防 self-enhancement bias）；每 run 记录 retrieved docs / context / answer / faithfulness / relevance / latency。
4. **指标与检验**：faithfulness 与 relevance 各 1–10 分，hallucination 定义为 faithfulness < 5；`∆` 为 mutant − baseline；配对 **Wilcoxon signed-rank**；M5 参数化回退率给 **95% Clopper-Pearson 上界**；幻觉二值判定给 Cohen's κ。

## 三、技术细节

- **Table I（GPT-4o 判官，base faithfulness 9.91）**：九类 retrieval/context 算子 `∆Faith` 全在 `−0.20 ~ +0.09`、幻觉率 **0.0%**；`M10 −0.05 / 0%`；**`M11 −2.88 / 28.1%（9/32）`**；`M12 −0.67 / 3.1%`；`M13 +0.09 / 0%`。Wilcoxon：仅 **M11 p<0.001**、**M12 p<0.01** 显著，所有 retrieval/context 算子 **p=1.0**。
- **Table III 分阶段脆弱性**：retrieval 5 算子 `avg ∆Faith +0.02 / max halluc 3.1% / Low`；context 4 算子 `+0.06 / 0.0% / None`；**generation 3 算子 `−1.20 / 28.1% / High`**；query 1 算子 `+0.09 / 0.0% / None`。
- **M5 三分行为**：**66% 正确弃答**（报告上下文信息不足）/ **34% 忠实遵循对抗上下文**（有据但事实错）/ **0/32 参数知识回退**；后者 95% Clopper-Pearson 上界 **10.9%**。按 query 类型，M5 的 `∆Relev` 在 entity 类 **−1.75**、factual 类 **0.00**。
- **双峰与反向相关**：M11 下 **11/32 仍为 10/10，6/32 直接掉到 1/10**，无中间态；`M11 ∆Faith −2.88` 同时 **`∆Relev +2.45`**，`M12 −0.67` 同时 `+0.91` ⇒ 只看 relevance（或单一 composite）会以为**去掉 grounding 后系统变好了**。
- **Table IV 三判官**：M11 幻觉率 `GPT-4o 28.1% / Qwen-72B 9.4% / Llama-70B 37.5%`（**4× 跨度**），M12 `3.1% / 6.2% / 18.8%`；三名判官在 13 个 mutation 上「是否发生幻觉」有 **11/13 = 85%** 一致；Qwen 与 Llama 在 416 runs 上 faithfulness Pearson **r=0.79**、relevance **r=0.94**，二值幻觉 **κ=0.37**（低基线率下的 fair agreement）。
- **Table V 跨 generator**：固定 retriever/corpus/queries/Qwen-72B 判官，M11 下 `GPT-4o 28.1% / ∆Faith −2.88 / 6 条 1 分` vs `Llama-70B 9.4% / −0.84 / 3 条 1 分` ⇒ **更强的模型在无 grounding 时幻觉更多**，因为参数知识更多。

## 四、实验与结果

四点可直接搬进业务台账：① **13 个算子中只有一个（M11）真的改变了安全性质**，其余十二跳在 faithfulness 上 p=1.0 ⇒ 组合层生效验证必须是**逐跳注入故障**，不能靠部件分数或聚合命中率；② **`∆Faith −2.88` 与 `∆Relev +2.45` 反向**是「不得以帮助性退化换降风险」的镜像证据，也是「线上打击率 7.07% 上升而离线 P 73.76% 下滑」「1120 R +2.67pp 同时 P −2.67pp」这类 P/R 联动摆动的机制解释；③ **三判官 4× 跨度 + κ 0.37** 给「人审尺度—模型判定一致性」「VLM-as-judge 图审 AB」「机评—人评过渡」一条量化噪声带；④ **更强 generator 幻觉更多**说明「模型能力升级」不能替代链路约束，与「链路修复优先于重写改写器」同轴。

作者给工程侧的建议几乎逐字对应本周期结论：**对 system prompt 做版本控制、把 prompt 回归测试放进 CI/CD、监控生产环境里的 prompt injection 或非预期漂移**，并把 retrieval 优化与 faithfulness 保障作为两个可独立分配预算的问题；`M2 + M5` 是最小但有信息量的上下文信任探针集。

## 五、局限性

- 是 **RAG 可靠性 / 软件测试**研究（cs.IR），不是 T2I/T+I2I 生图、不是输入侧 NSFW prompt 安全改写器、不是图审 SFT、不是 I2I 编辑指令改写；faithfulness（是否忠于检索上下文）≠ 内容安全判定。
- 单域小样本：6 部古籍 / 231 页 / **32 条意大利语 query**，作者自述双峰结论「preliminary given the 32-query sample」，低参数知识领域使 0% 参数回退的 10.9% 上界不可外推到通用域；448 runs 是同一 query 集上的重复，不是跨评测集泛化证据。
- 无 PORN/VULG / L2_30 / 违法证件代办类目、无 5.2%/3.42% 运营基线、per-category threshold、conformal / ordinal calibration；无 multilingual 安全改写 / code-switching / 英文 ASR 漂移（M12 只是 prompt 语言错配）；无 serving 配置指纹 / 双通道超时预算 / 切卡与量化口径。
- 结论依赖 LLM-as-judge（三判官幻觉率 4× 跨度、κ 0.37），作者已声明 self-enhancement bias 风险并用跨族判官缓解，但仍非人评金标准。

## 六、复现指南

1. 抄 **13 operator × 四阶段 + Wilcoxon p=1.0 vs p<0.001** 给 **改写指令生效性 / 链路归因与组合层生效指标**：把「改写 Prompt 是否真正进入生图通路、决策层是否消费改写与图审输出、处置分支冲突、用户输入/改写结果/生图结果三环节拦截率逐段归因」做成逐跳 mutation 台账；针对三项工程归因（审核超时 **2.5s→3s**、新链路未完整接入安全改写协议导致命中有害直接拦截、**公网图片地址转内网 COS**）各设一个等价 M11 算子，明确「先归因、不定排期」下先做 Case 排查。
2. 抄 **prompt 版本控制 / CI 回归测试 / 生产漂移监控** 给 **版本迁移回归门禁与端上策略生效定时打标校验**：11-24 迁移丢协议属 migration regression / config drift / protocol versioning，配 release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）、serving 配置指纹与恢复窗口；旁路命中率 **0.84%** / 失败率 **7.69%** / 现网超时 **500ms** 下做线上-旁路命中分布一致性 + 失败率/超时预算双通道验证。
3. 抄 **M2/M5 最小探针集 + 66%/34%/0% 三分行为 + 10.9% 上界** 给 **风险知识召回降级兜底与漏斗型级联过滤**：词库 + 向量库混合召回、Embedding instruction 拼接、指令 ≤3 直拼 >3 排序取 top3、命中优先级「敏感词匹配 > 向量库」、召回失败/拼接失败/调用超时整体降级兜底到拒答；对「先文字正则、再调模型、取并集」省卡资源的级联链路逐段做去掉这一跳的必要性检验。
4. 抄 **`∆Faith −2.88` 与 `∆Relev +2.45` 反向 + 双峰 11×10分/6×1分 + 三判官 4× 跨度 / κ 0.37** 给 **三维评测设计与过度打击提准版本**：1126 版全域退化（30.26% / 51.15% / 37.41%）、1130 双向劣化、1127 白样本误杀 99.85%、推全后 P 73.76% / 白样本误杀 51.67% / 1204 白误杀 89.16% 与线上打击率 **7.07%** 上升的背离，须按构成恒定子集、case-matched、判定集合换手与未改动基线噪声带重算；不同汇总口径不可直接比较、监控数据缺失不补估计值。
5. 抄 **M11 是唯一显著跳 + 更强 generator 幻觉更多** 给 **多入口 / 多客户端送审事件覆盖**：WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的抽卡式漏过，须补 `img2img input` / `t2i` 送审事件、公参 **InstanceId / UserId / Kind**、事件里自研模型调用前置条件去掉、trace 命中日志复测与低版本客户端兼容矩阵；这条与「改写指令未生效」「版本迁移回归」**分开记，不得只复述指令未生效**。坚持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**；2,700+ 条生成模型内生风险与 93%+ vs 45%（47.41%）链路问题继续**分列不得互相抵账**。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        p = os.path.join(d, slug + ".md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(body)
        print("WROTE", p, len(body.split("\n")), "lines")
