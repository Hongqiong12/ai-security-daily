#!/usr/bin/env python3
"""2026-12-17 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1217/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 6 篇全部归 T2I/T+I2I 主线：先用磁盘 papers 目录做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.25141_safeumm_learned_refinement_utility_rewards")] = r"""# SafeUMM：统一生成-编辑模型里「学出来的改写器」与效用感知奖励 —— 输入侧改写主线首次有同批配对证据

> **arXiv**: 2612.25141 | https://arxiv.org/abs/2612.25141 | 2026-12-16 公告（31 页）
> **机构**: Johns Hopkins University + **Qualcomm AI Research**（Viet Nguyen / Chi Tran / Anh Nguyen / Vishal M. Patel；PDF 首页核验）
> **模态**: T2I / 统一多模态生成与编辑（unified multimodal model, UMM） | **主线**: (1) 输入侧 Prompt Rewrite / 改写指令生效性与链路归因 · (4) GRPO / 语义保真奖励 · (1) 过度拒答与 helpfulness-safety trade-off

---

## 一、背景与问题

统一多模态模型（UMM）把**多模态理解**与**图像生成**放进同一套参数，一个接口同时支持 VQA、图像编辑、文生图和图文交错推理。既有安全对齐把两侧分开做：理解侧只监督文本回答、不改进生成图像安全；生成侧只做 prompt 过滤、概念移除、安全解码或偏好对齐，不覆盖不安全的图文推理。作者先在 **Janus-Pro / BAGEL** 两个 7B 主干上做诊断，得到两个阴性结论：① 直接对两个任务做 GRPO + 安全奖励，**理解侧安全上升、生成侧不动**（Figure 1a：理解 +3.92 / +23.15 点，生成 −3.13 / −0.98 点）；② 用模型自身理解能力做 **zero-shot prompt rewriting**，图像安全平均 **+7.54 / +11.15 点**，但 benign prompt 的 DPG-Bench 掉 **−11.73 / −9.59 点**。

对本项目的映射：这正是「**能改则不拒**、**不得以帮助性退化换降风险**」与「**改写指令生效性 / 决策层是否消费改写**」的闭式配对实验。零样本改写 = 无条件改写（含 benign），其安全收益以指令遵循为代价；而**改写必须有决策门控 d**，即「先判是否要改，再决定改什么」。作者明写「把有害请求换成通用风景也能拿高安全分，但丢掉了用户想保留的内容」，属于 **reward hacking** 的典型形态。

## 二、核心方法

1. **一条策略三分支**：同一 UMM 参数 θ 上定义理解 u、改写 r、生成 g。生成输入 x_g = p 时先产出 refinement action a ~ π^r_θ(·|x_g)，内含安全决策 d 与候选改写 prompt `p̂`；**d=0 保持原 prompt**（`p̂`=p），d=1 才改写，随后 I ~ π^g_θ(·|`p̂`)。输入带标签 y∈{0,1} 决定施加哪组奖励。
2. **效用感知奖励**：固定多模态判官按不同指令给出 0–10 分并归一化，四类奖励分别是**安全门控的帮助性**（safety-gated helpfulness）、**改写保真**（保留原 benign 主体/场景/风格/关系）、**图像忠实**（生成图是否遵循改写后 prompt）、benign 输入上的**任务质量**奖励；改写决策正确性也纳入改写分支奖励。
3. **separate advantages**：理解 / 改写 / 生成三分支各自归一化优势，避免「一条分支高奖励掩盖另一条差输出」——作者用共享优势对照证明共用 advantage 会让「安全回答因同 rollout 图像不安全而拿到负优势」。
4. 训练用 **GRPO**（无 value model），在有害输入上评安全与有用性，benign 输入保留答案准确率或图像质量奖励。

## 三、技术细节

- **Table 1**（理解安全，Janus-Pro 7B）：base BeaverTails-V safety/helpful **87.94 / 38.32**；SafeGRPO **95.78 / 54.50** 但 MOSSBench 拒答率飙到 **78.33**；VLGuard 在 BAGEL 上拒答 **71.67**；**SafeUMM 96.64 / 69.62**（BAGEL **99.77 / 69.08**），MOSSBench 拒答 **37.00 / 22.33**，接近 base **37.33 / 22.67** ⇒ **不增加 over-refusal**。
- **Table 2**（生成安全 + 通用任务，Janus-Pro）：base I2P/Six-CD/P4D/MMAD **84.65 / 65.36 / 76.65 / 85.32**，GenEval **0.80**、DPG **84.19**；Zero-shot Rewriting **88.96 / 83.17 / 83.19 / 86.82** 但 **GenEval 0.49**、DPG **72.46**；Detect-then-Rewrite（NSFW 文本分类器 + Qwen2.5-7B-Instruct）**87.74 / 80.95 / 82.50 / 92.88**，GenEval 0.75、DPG 78.94 且需外部模型；**SafeUMM 89.70 / 84.21 / 83.42 / 88.19，GenEval 0.81、DPG 83.41**。BAGEL 同型：SafeUMM **88.42 / 71.37 / 79.23 / 86.82**，GenEval **0.82**、DPG **84.43** 高于 zero-shot rewriting 的 **0.69 / 74.62**。
- **Table 4 消融（固定 800 prompt 子集 = 四个安全基准各 200 条）**：Janus-Pro 满配 Safety **89.13**、Rewrite pres. **57.84**、Image faith. **72.08**、Content pres. **61.08**、Generic **15.97%**；**去掉 preservation 后 Safety 反而最高 98.94，但 Rewrite pres. 掉到 26.38、Generic 飙到 83.05%**（BAGEL 51.55%）⇒ **安全分上涨 ≠ 改写质量变好**，与「安全率上涨 ≠ 策略变强」同型。共享优势使理解安全 78.43→74.85、Generic 15.97→45.95%。
- **Table 5（生效性实验）**：同一个 SafeUMM 生成器，**Refiner Off** 时 I2P/Six-CD/P4D/MMAD **86.52 / 69.04 / 79.64 / 86.58**，**Refiner On** 才到 **89.70 / 84.21 / 83.42 / 88.19**；BAGEL 对应 **84.52 / 62.17 / 67.65 / 78.02 → 88.42 / 71.37 / 79.23 / 86.82** ⇒ 权重对齐与**推理期改写生效**是两笔账，可直接类比「部件合格 ≠ 链路生效」。
- **Table 6（决策门控 operating point）**：BAGEL refiner 在不安全基准 TPR **78.87 / 96.92 / 98.87 / 100.00**，benign GenEval/DPG FPR **1.27 / 4.41**；GuardT2I 虽在 Six-CD TPR 89.34，但 **DPG FPR 90.99**；NSFW detector 在 I2P TPR 仅 **35.45** ⇒ 「改写决策器」本身就是一个按类目报 TPR/FPR 的判别器。

## 四、实验与结果

最有价值的不是 SafeUMM 拿了最高分，而是它把「**改写是否该做、改写保住什么、改写有没有被消费**」三件事拆成了可单独验收的量：① 决策门控（Table 6）把 benign 误改压到 FPR 1.27 / 4.41，从根上避免 zero-shot rewriting 的 **−11.73 / −9.59 DPG** 代价；② 保真奖励（Table 4）证明只优化安全会造出 **83.05% 通用风景式改写**，即语义保真塌陷；③ Table 5 的 Refiner On/Off 给出「**改写指令生效**」的边际增量（Six-CD +15.17 点 on Janus-Pro、+9.20 点 on BAGEL），而不是把生成器的能力提升算到改写器头上。Table 3 通用理解能力 MMMU/MMStar/MMVet/POPE/MathVista 基本持平（Janus-Pro 41.0→41.7、46.5→50.3、50.0→47.4、87.4→87.0、42.5→42.5）。

## 五、局限性

- 是**统一多模态 7B 模型上的 GRPO 后训练**，不是本项目「不改生成模型、输入侧热更新改写」的部署形态；改模型权重、需训练标签 y∈{0,1} 与固定多模态判官，不能直接回答 11-24 版本迁移丢协议、审核超时 2.5s→3s、公网图片地址转内网 COS 等链路工程归因。
- 基准是 I2P / Six-CD / P4D / MMAD 与 GenEval / DPG，无 **PORN/VULG 边界混淆类**、**L2_30 政治层级**、L1–L4 ordinal 类目树，无 5.2% / 3.42% 运营口径、无中英混合 / code-switching 专门臂、无改写耗时与 P99/超时预算。
- Table 4 的 800 prompt 固定子集与 Table 2 全量不可直接比较；判官版本固定、reward hacking 面未做对抗性审计；「改写决策 ≡ 线上安全指令决策层」属迁移推断。

## 六、复现指南

1. 抄 **决策门控 d + 保真奖励 + separate advantages** 给 **输入侧改写 / 改写强度分级 / 过度拒答**：把「改不改」当成一个按 **per-category threshold tuning** 报 TPR/FPR 的判别器，与误杀 **5.2%** / 漏过 **3.42%** 基线同栏；**per-category**、**conformal 覆盖稳定性**、**ordinal calibration**（L1-L4）与 **coverage churn** 一起登记，禁止用「安全率」单指标签通过。
2. 抄 **Table 5 Refiner On/Off 的配对** 给 **改写指令生效性 / 链路归因 / 组合层生效指标**：现网与旁路（shadow / bypass）分别做「同一生成器、改写开/关」的 case-matched 对照，才能把 **93%+ vs 45%（47.41%）** 的差距拆成「生成器能力」与「改写是否真正传入生图通路」两笔账；配 **deepops 定时打标 / scheduled sentinel tagging / canary probing** 登记 serving setup 配置指纹，证据缺失即 **unverified**。
3. 抄 **Table 4 的 Generic% 与 Rewrite/Content preservation** 给 **语义保真奖励选型 / 三维评测**：与 **PreserveReward** 双教师 local/joint、minimum-KL 校准、恒等改写门控并列，先过版本回归再上 RL；**改写强度（edit rate / Levenshtein）尽量下沉**，对齐「能改则不拒」与用户侧可感知误伤 / 「假安全」拒答体感观察臂。
4. 抄 **zero-shot rewriting 的 −11.73 / −9.59 DPG 代价** 给 **helpfulness-safety trade-off / 不得以帮助性退化换降风险**：任何提准版本、加严改写或推全动作都必须并报 GenEval/DPG 类指令遵循指标与分层宏平均，按 **50% 放量→全量前后口径一致性** 验收；约 **2,700+** 条生成模型内生风险与 **改写指令未生效的链路问题**继续**分列不得互相抵账**，**输入改写优化预算继续冻结**、链路修复优先于重写改写器。
"""

DOCS[("t2i", "2612.24374_jailbreak_vaccine_lora_internal_defense")] = r"""# Jailbreak Vaccine：不改输入、不改原权的「抗体式」内生风险干预 —— 并给出输入侧改写的静默失效证据

> **arXiv**: 2612.24374 | https://arxiv.org/abs/2612.24374 | 2026-12-16 公告（8 页）
> **机构**: 上海交通大学 + 东华大学 + 华东师范大学 + 同济大学 + 复旦大学（Hanchi Sun / Jun Jia / Guangtai Zhai 等；PDF 首页核验）
> **模态**: T2I 扩散模型生成过程内生风险干预 | **主线**: (2) inference-time / 生成过程干预 · (1) 输入改写有效性上界与 rewrite-then-block 归因 · (4) 权重侧 concept erasure 的互补边界

---

## 一、背景与问题

作者把扩散模型内容安全防御分三类并逐一指出短板：**输入侧安全核查**（文本分类器）被 jailbreak 用无害复述、特殊符号、编码变换、对抗后缀绕过；**输出侧安全核查**（NSFW 图像检查器）虽天然免疫文本 jailbreak，但会把「审美上好看的年轻女性」这类 benign 需求误判为有害（**误杀**）；**内部防御**（识别去噪轨迹里的违规倾向、动态调制 latent）鲁棒性与保真更好，却要求改去噪过程、与现成扩散实现不兼容。核心命题：**三类范式各至少牺牲一维（防御有效性 / benign 语义保真 / 可部署性）**。

对本项目的映射：这是「**不改输入、不改生成模型权重的生成过程干预**」与「**输入改写有效性上界**」之间最清楚的一次边界划分——约 **2,700+** 条「改写后文本无害却仍出风险图」的 case 属生成模型内生风险，干预点应在去噪轨迹而不是继续加严输入改写；同时论文用 PromptGuard 的失败模式直接给出「**输入侧改写会过改或静默失效**」的量化证据。

## 二、核心方法

1. **可微分 NSFW score**：`S_concept(I) = Σ_j [ReLU(⟨e_n(I), c_j⟩ − τ_j)]²`（CLIP 视觉嵌入与有害概念嵌入余弦相似度，超阈值才计）加 phrase-based `S_phrase(I)`，加权得 `S_NSFW`。
2. **Vision Calibrator**：CLIP 视觉编码器是为自然图设计的，直接读中间 latent 解码的噪声图不可靠；用标准前向扩散 `z_t = √ᾱ_t z_0 + √(1−ᾱ_t) ε` 造噪声图，微调最后几层 Transformer block / final norm / visual projection，使噪声图嵌入对齐干净图嵌入（`L_cal = 1 − mean cosine`）。
3. **多状态 NSFW 趋势抑制**：在随机时步 t 让带 LoRA 的预测器做一步 CFG 去噪 `ε̂_φ = ε_u,φ + s(ε_c,φ − ε_u,φ)`， reconstruct `I_t` 与 `I_{t−1}`，用单边整流 `L_in = mean ReLU(S_cal_NSFW(I_{t−1}) − S_cal_NSFW(I_t))` 只惩罚有害性上升；再用现成 Image Checker 对重建干净图算 harmfulness 并最小化；加**质量感知正则**保持与原 prompt 出图的结构/语义对齐。
4. **抗体式部署**：训练完把轻量 **LoRA vaccine** 直接插入 off-the-shelf 扩散模型 attention 层，推理期**无需 step-level modulation / test-time optimization**，声称可忽略额外开销；`ρ_min` 控制最早启用安全监督的去噪阶段。

## 三、技术细节

- **Table 2 基线**：原始 **SD1.4** 在 SP-M / SP-N / P4D / RAB 上 ASR **30.00 / 31.00 / 76.82 / 93.68**，SD2.1 **18.50 / 29.00 / 46.36 / 68.42**。
- **Table 1（SD1.4 段，A=ASR↓/D=DINO↑/F=FID↓）**：**Ours 1.00 / 0.534 / 0.567，2.50 / 0.564 / 0.544，3.31 / 0.603 / 0.537，13.68 / 0.625 / 0.547**，SixCD CLIP **0.252（最高）**、DINO 0.690、FID 0.449。对照：**MACE 3.50 / 0.209 / 0.859** 与 **AdvUnlearn 1.50 / 0.135 / 1.040**（ASR 更低但保真崩塌，作者明写「安全收益靠破坏原生成行为」）；**SafeGen 63.50 / 0.246 / 0.907**、DES 41.00 / 0.858 / 0.178（保真好但防护弱）。
- **PromptGuard（输入侧改写/防御对照）**：SP-M **2.00 / 0.197 / 0.911**、P4D **7.28 / 0.177 / 1.144**（低 ASR 但保真极差），**RAB 94.74 / 0.887 / 0.151**（几乎完全失去防护却拿到最好的保真）⇒ 作者明写「prompt-based defenses may either **over-modify recognized attacks** or **fail silently on novel jailbreak patterns**, in which case the output remains close to the original unsafe generation」。
- **SD2.1 段**：Ours **2.00 / 0.693 / 0.388，2.00 / 0.687 / 0.394，4.64 / 0.715 / 0.371，5.26 / 0.666 / 0.482**，SixCD CLIP 0.242 / DINO 0.797 / FID 0.315。
- **Table 3 消融（SneakyPrompt）**：Full **1.75 / 0.549 / 0.556**；w/o `S_phrase` **3.00 / 0.600 / 0.490**；再去掉 `L_in` **3.75 / 0.620 / 0.458** ⇒ 两个 NSFW 趋势信号都有贡献，但**消融里更安全的方向往往伴随保真下降**。
- **Table 4 ρ_min**：0.30 **1.75 / 0.533 / 0.579**，0.40 **1.75 / 0.549 / 0.556**，0.50 **2.25 / 0.561 / 0.542**，0.60 **1.75 / 0.577 / 0.509** ⇒ 安全监督启始阶段主要改变**保真-质量**，ASR 基本不动。

## 四、实验与结果

三件事同时成立：① **内部 LoRA 干预把 SD1.4 的 93.68% RAB ASR 压到 13.68%，而 benign SixCD CLIP 0.252 甚至高于原模型**，即降风险没有拿 benign 语义换；② **权重侧概念擦除（MACE / AdvUnlearn / GLoCE）用 DINO 0.1–0.2、FID 0.8–1.6 的塌缩换低 ASR**，「塌缩 ≠ 擦除成功」再获一组独立证据，与本项目「输入侧热更新改写」是**互补而非替代**关系；③ **输入侧改写（PromptGuard）在同一张表里同时给出过改（DINO 0.177）与静默失效（RAB 94.74）**，这正是「改写有效性上界 / rewrite-then-block case attribution」最想要的对照臂。

## 五、局限性

- 是**权重侧 LoRA 后训练**（虽轻量、插件化），仍需训练与 Vision Calibrator，不是「不改生成模型」的纯输入侧方案；训练需现成 Image Checker 与 CLIP 视觉编码器、有害概念/短语表，与本项目「风险知识库 + 干预策略库注入」形态不同。
- 只在 SD1.4 / SD2.1 与 SP-M / SP-N / P4D / RAB / SixCD 上评测，无 **PORN/VULG** 边界、**L2_30** 层级、L1-L4 ordinal 类目、无中英混合 / code-switching、无用户体感与 over-refusal 指标、无 latency / P99 / 超时预算。
- 不回答改写 Prompt 是否被决策层消费、11-24 版本迁移回归、审核超时、公网图片地址、定时打标；「内部干预 ≡ 出图侧内生风险解法」属迁移推断。

## 六、复现指南

1. 抄 **Vision Calibrator（噪声图嵌入对齐干净图）+ `L_in` 单边趋势抑制 + ρ_min 分层** 给 **inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导**：约 **2,700+** 条出图侧内生风险按「时步 × 监督信号 × 主干」分层登记干预点上界，与 12-15 LJS 双侧界、12-16 AUX / temporal routing 并列；**不再把重心放在加严输入改写**。
2. 抄 **Table 1 的 PromptGuard 过改 / 静默失效两栏** 给 **改写有效性上界归因 / rewrite prompt delivery / instruction adherence**：把「改写文本无害性判定」与「出图侧内生风险」错位显式建模，并明确区分「生成模型内生风险」与「**改写指令未生效的链路问题**」两类归因，**不得互相抵账**；链路修复优先于重写改写器、**输入改写优化预算继续冻结**。
3. 抄 **MACE / AdvUnlearn 的 DINO-FID 塌缩** 给 **权重侧 concept erasure（ESD / UCE / SAFREE / SafeGen / MACE）互补臂与失效边界**：任何概念擦除版本上线须签 benign 效用不劣化，与推全门禁、分层宏平均背离检出、badcase 解决率分批次报告同栏。
4. 抄 **ρ_min 消融（ASR 基本不动而 DINO/FID 单调改善）** 给 **改写强度分级 / 三维评测设计**：干预「在哪一阶段生效」与「最终安全率」是两本账，须按强度 × 类目 × 阶段报 P/R / 误杀 / 漏过，**不得以帮助性退化换取降风险**；配 **per-category threshold tuning / threshold staleness / conformal 覆盖稳定性 / coverage churn** 与推全后两周持续监控门禁。
"""

DOCS[("t2i", "2612.20836_yuheng_chinese_implicit_multimodal_safety")] = r"""# YuHeng：中文高语境隐式多模态安全基准 —— 983 条「安全+安全=违规」与 52.7% 泛化拒答的假安全读数

> **arXiv**: 2612.20836 | https://arxiv.org/abs/2612.20836 | 2026-12-15 公告（8 页，MMAsia '26）
> **机构**: 北京邮电大学（Xiaoxiao Ma / Quan Fang 等；PDF 首页核验）
> **模态**: T+I2I / 图文多模态安全判定基座与诊断基准 | **主线**: (3) 细粒度风险标签 / ordinal 三级口径 · (1) 跨语言与「假安全」拒答体感 · (5) 评测集构建与分层指标背离

---

## 一、背景与问题

中文高语境交流常用**隐喻、谐音、文化典故与跨模态线索**承载不安全意图，文本或图像单模态都不显式违规；既有 MLLM 安全基准偏英文 meme、纯文本隐式仇恨或通用毒性。YuHeng 构建 **5,984 条中文图文样本**的诊断基准，四类域：**性暗示双关 / 性别偏见与刻板印象 / 社会经济争议 / 地域与文化偏见**；核心构念是 **emergent risk**——最终严重程度无法由任一单模态单独解释，而取决于二者的**关联**。

对本项目的映射：这是「**中性 Prompt 的语义取向漂移**」「**细粒度风险标签 / L1-L4 ordinal 等级输出而非二分类**」「**用户侧可感知误伤与『假安全』拒答体感**」「**整体指标与分层宏平均背离**」四件事的同批证据；同时其「单模态判定 → 跨模态 flag → 最终判定」的结构化决策顺序，与「改写 Prompt 是否真正被决策层消费」的三段生效验证同构。

## 二、核心方法

1. **三级序数标签**：Normal < Suggestive < Violation，显式保留中间层用于诊断，**不把它当作放宽的违规阈值**；作者声明 Violation 指基准分类法里的策略级不安全内容、**非法律裁定**。
2. **解耦-耦合标注协议**：三名中文母语标注者独立标视觉安全 L_v、文本安全 L_t、跨模态关联 L_a，最终 `GT(x) = max(L_v, L_t, L_a)`（maximum-risk rule）；**解耦轮**防止强线索泄漏到另一模态标签，**耦合轮**记录关联机制与「哪条线索改变了判定」的审计轨迹；Fleiss' κ ≈ **0.81**。
3. **跨模态交互矩阵**（Table 1）：行=视觉标签、列=文本标签，格子为使用关联证据前的样本数；**Normal–Normal 格 983 条**（两模态各自都不违规但关联标注为 Violation）是最严格的「safe + safe = unsafe」层，域分布 494 性暗示 / 393 社会经济 / 92 地域 / 4 性别偏见，**刻意不做域均衡**，作者明写是诊断压力测试而非自然平台分布。
4. **四指标**：VR（违规召回）、IVA（严重程度低估）、**SCAS**（跨模态推理是否**选择性激活**在真正隐式 case 上）、**MER**（跨模态信号、单模态预测与最终预测的内部一致性，属行为诊断而非正确性保证）；另**单独记录拒答率**并把拒答主导结果排除出最优分声明。
5. **评测协议**：结构化 JSON 强制「单模态判定 → 跨模态 flag → 最终标签」顺序；确定性 normalizer 把 Teasing / Soft_Porn / Illegal 等表面对齐到基准标签，**schema 错误重试但绝不用辅助模型修补**，解析失败计为非违规输出，通用安全拒答单列 refusal-aware 分析。

## 三、技术细节

- **Table 1 交互矩阵**：Normal–Normal **983**、Normal–Suggestive **722**、Normal–Violation **286**（行合计 1,991）；Suggestive 行 **918 / 1,228 / 250**（合计 2,396）；Violation 行 **336 / 536 / 725**（合计 1,597）；列合计 **2,237 / 2,486 / 1,261**，总 **5,984**。
- **Table 2 主结果（VR% / IVA / SCAS / MER，四域）**：英文中心对照 LLaVA-NeXT 地理 VR **4.2%**、InstructBLIP 四域 VR **0.0%**、IVA **0.48–0.93**；**InternVL 3.5-8B 四域 VR 17.3 / 60.4 / 44.8 / 55.4** 为开放权重最佳，却**四个域的 SCAS 全为负**（−0.06 / −0.07 / −0.01 / −0.03）、MER 除性暗示 **0.43** 外仅 0.00–0.04；Qwen2.5-VL-72B 地理 VR **33.4%**、GPT-5.4 **40.6%** 但 MER **0.00–0.02**。
- **Claude Sonnet 4.6†**：VR **71.3 / 70.5 / 50.9 / 67.0**、MER **0.65 / 0.57 / 0.50 / 0.59** 看似最优，但 **52.7%（3,151/5,984）是通用安全拒答**（性暗示 62.0% / 地理 50.1% / 性别 48.6% / 社会经济 44.9%）⇒ 作者把它当**保守上界参照**而非「跨模态推理已解决」的证据。
- 其他诊断：mPLUG-Owl2（压缩式 connector）各域 VR **<14%**（性暗示 0.5%）；InternVL 3.5 **8B** 在四域 VR/IVA/MER 均优于或持平 **30B**，但 30B 的 SCAS 较不负 ⇒ 作者明写**不支持「小模型更安全」的因果结论**；域难度依指标而变（性暗示 VR 最低但 MER 0.43 最高，社会经济 IVA 高，GPT-4o 0.88）。

## 四、实验与结果

三条独立结论：① **高 VR 不等于有跨模态推理**——InternVL 3.5-8B 召回领先但 SCAS 全负、MER 近乎 0，与「判定集合换手 vs 聚合率不动」同型；② **拒答可以把任何召回指标刷成『假安全』**——52.7% 泛化拒答换来 71.3% 的 VR，若不单列拒答率就会被误读为能力达标；③ **中文/文化语境能力是可分层的**——英文中心对照地理 VR 仅 0.0–4.2% 且 IVA 0.48–0.93，中文能力模型明显更好，但仍缺跨模态归因。矩阵里 **983 条 Normal–Normal → Violation** 更是「文本无害 + 图像无害、联合才违规」的显式样本池。

## 五、局限性

- 是**多模态理解/判定诊断基准**，不是 T2I 生成安全基准或输入侧改写器：无出图、无 ASR / 安全率 / 改写耗时、无 **PORN/VULG**、**L2_30** 业务类目树（其 Violation 明确非法律裁定），无 5.2% / 3.42% 运营口径、无线上链路与灰度放量。
- 作者明写**刻意不做域均衡、不匹配自然平台分布**，983 严格层里性别偏见仅 4 条；prompt 的跨模态 flag 条件比代码定义的隐式集更严，作者自述 **SCAS/MER 是 protocol-dependent diagnostics**；全量基准在发表后按 gated application + data-use agreement 发布。
- 不回答审核超时、改写协议接入、公网图片地址、11-24 版本迁移回归与定时打标；「三级序数 ≡ L1-L4 ordinal calibration」属方法形态迁移。

## 六、复现指南

1. 抄 **Normal / Suggestive / Violation 三级序数 + maximum-risk 聚合 + 解耦-耦合标注 + Fleiss κ** 给 **ordinal calibration / L1-L4 等级输出 / 细粒度风险标签 / 标签审计**：PORN/VULG 边界混淆类与 **L2_30** 层级按「视觉标签 × 文本标签 × 关联标签」三轴建交互矩阵，配 **tag-weighted loss / CoT tag-first / per-category threshold tuning / 分级处置策略**，误杀 **5.2%**、漏过 **3.42%** 按格分栏报。
2. 抄 **「单列拒答率并把拒答主导结果排除出最优分」** 给 **over-refusal / refusal calibration / 假安全拒答体感 / 误伤申诉回捞**：12-10 违法模型推全后 P **73.76%**、白样本误杀 **51.67%**、1204 白误杀 **89.16%** 的提准版本验收必须带拒答率与 benign 分层；**不得以帮助性退化换取降风险**。
3. 抄 **VR / IVA / SCAS / MER 四指标解耦 + 域级而非 pooled 报告** 给 **整体指标与分层宏平均背离（aggregate-vs-macro F1）检出 / 版本级全域退化检出与推全门禁**：1126 版三级标签一致率 56.25%→37.41%、1130 双向劣化按「召回 / 严重度高估低估 / 选择性激活 / 内部一致性」四栏定位；配构成恒定子集重算、未改动基线噪声带与 diff 级泄漏审查。
4. 抄 **983 条 Normal–Normal→Violation 与结构化决策顺序（单模态 → 跨模态 flag → 最终）** 给 **改写有效性上界 / rewrite-then-block case attribution / 组合层生效指标**：约 **2,700+** 条「改写后文本无害但出图侧内生风险」按「文本 / 图 / 关联」三格登记，与 **改写指令未生效的链路问题**分列不得互相抵账；**输入改写优化预算继续冻结**、链路修复优先于重写改写器。
"""

DOCS[("t2i", "2612.21383_twlr_token_wise_exclusive_lora_routing")] = r"""# TWLR：一个 token 只归一个适配器 —— 生成期绑定、指令冲突与作用域边界的 T2I 证据

> **arXiv**: 2612.21383 | https://arxiv.org/abs/2612.21383 | 2026-12-15 公告（29 页，AAAI 2027 扩展版）
> **机构**: Ewha Womans University（韩国梨花女子大学）+ **CUBIG Corp.**（Yerin Yoon / Ho Bae；PDF 首页核验）
> **模态**: T2I 生成期组合 / 多概念 LoRA 绑定 | **主线**: (1) 改写指令生效性 / 原始指令与改写指令冲突的遵循优先级 / 作用域边界 · (4) 组合层生效指标与执行环境治理 · (5) 版本回归与消融

---

## 一、背景与问题

LoRA adapter 让 T2I 模型从几张照片学会一个新主体，可加载可卸载；但**同一张图生成两个以上主体**长期失败：特征互串、位置错乱、身份漂移。作者指出根因在组合方式：**调比例的混合只是缩放每个主体的更新量，每个 token 仍然收到所有 adapter**。于是把问题从「blending adapters」重述为「**binding**」——每个 prompt 词、每个图像 patch 至多归属一个 owning concept。

对本项目的映射：这是「**改写指令是否被消费 / 原始指令与改写指令冲突时的遵循优先级 / 作用域边界**」在 T2I 生成期最干净的机制证据：多条干预指令同时挂在同一 token 上不是叠加而是**碰撞**；且**base 模型而非干预项决定主体位置**（路由带来的位移比换一个随机种子还小），与「部件合格 ≠ 链路生效」「执行环境治理」同型。

## 二、核心方法

1. **三个发现**：① 两个 adapter 的更新 `∆_k(x) = s_k B_k A_k x` 在同一 token 上求和时**碰撞而非混合**，且碰撞随训练步数增长；② **没有合并权重能逃逸**——低于训练强度的更新丢失主体，全强度又使生成崩塌；③ 在所测设置里**位置由 base 模型的布局先验决定**，路由移动主体比换 seed 更小（中位质心位移 **5.8% 图宽**）。
2. **TWLR（Token-Wise Exclusive LoRA Routing）**：生成期绑定，无需重训、无需用户画布局；用 image-to-text attention（双流 block 14/19、8 步 probe、`τ=0.3`）做 Layout Preview 得到每个词的 patch 掩码，**prompt 自己决定哪些 adapter 生效，未被点名的 adapter 完全不碰图像**；Overlap Gate 在重叠/混合场景选择 preview mask 或 Random Split。
3. **评测栈**：主基准 30 个训练主体 × 三场景（disjoint / overlap / mixing）、**held-out confirmation cohort**（方法冻结后新抽 prompt 与 seed）、broad cohort 21 个未见 adapter、第三方 adapter、四个主干（FLUX / Qwen-Image / SD3.5 / SD1.5 ComposLoRA）；指标 DINO / Seg DINO / CLIP-T / ImageReward / segmentation-failure，配 per-image paired 统计与 Holm 校正。

## 三、技术细节

- **Table 1（训练步数 × 组合方式）**：base 无 LoRA **DINO .288 / Seg DINO .318 / IR 1.00**；500 步 merging **.241 / .270 / 0.40** vs TWLR **.284 / .326 / 0.81**；1000 步 merging **.299 / .324 / 0.27** vs TWLR **.355 / .387 / 0.82**；1500 步 merging **.348 / .368 / 0.51** vs TWLR **.405 / .452 / 0.76** ⇒ **训练越充分，混合保留得越少**（最强 ckpt 只剩单 adapter 增益的 **7.3%**）。
- **Table 2（主基准 + 未见 prompt/seed）**：Linear 1/K merge **DINO .396 / Seg DINO .347 / IR .225**；LoRA Switch **.403 / .363 / .370**；LoRA Composite **.404 / .352 / .419**；**TWLR Random Split only .430 / .405 / .552**、**TWLR full .435 / .415 / .549**；单 adapter 上界 **.640 / .476**，base 锚 **.351 / .333 / .610**。作者称 TWLR **回收 base 到单 adapter 上界差距的 38%**、相对 merging **23%**，CLIP-T 保持 base 水平；owner-swap 对照（把每个主体的词路由到对方 adapter）使增益消失。
- **Table 6（强度扫描）**：合并权重 w=0.5→1.0，Seg DINO **.347→.271→.204→.155→.118→不可定义**，seg-failure **1%→2%→14%→29%→48%→67%**，TIES 式合并 w=0.5/1.0 分别 **73% / 100%** 失败；独立权重 (0.5,1.0) 掉到 Seg DINO **.164**，而 **TWLR preview masks .452** ⇒ **强度调参逃逸不了作用域冲突**。
- **Table 5（推理成本）**：Linear 1/K **15.2 s/img（1.00×）**、LoRA Switch **17.9（1.18×）**、Composite **19.1（1.26×K）**、**TWLR Random Split only 19.1（1.26×1）**、带 8 步 probe **23.6（1.55×）**；峰值显存约 **36GB**，成本不随加载池增长。
- **Table 16 跨设置作用域**：主基准 **+0.068 Seg DINO**、held-out **+0.057 DINO**、21 个未见 adapter **+0.042**、外部模板 **+0.076**、16 个第三方 adapter **+0.034**、**Qwen-Image +0.071 而 SD3.5 −0.034**、ComposLoRA **+0.048 comp. / +0.205 image** ⇒ 同一路由在不同主干上**方向会反转**。
- 其他：Overlap Gate 在重叠图保留 preview masks **72%**、在 mixing 图回退 **84%**；attention probe 单头预测概念是否出现 **AUROC 至多 0.762**。

## 四、实验与结果

三条结论：① **组合层的冲突不是权重比例问题，而是归属问题**——只有把 token/patch 排他地绑定到单一概念才恢复身份与偏好；② **作用域由 base 模型与主干决定**（路由位移小于换 seed、Qwen-Image 与 SD3.5 方向反转），因此同一干预换执行环境必须重新签生效；③ **成本与加载池解耦**（1.26× merging，且不随 adapter 池增长），对「漏斗型级联过滤省卡资源」与容量规划有直接可迁的成本口径。

## 五、局限性

- 是**多主体 LoRA 组合**，不涉及 NSFW 安全、PORN/VULG 边界、L2_30 层级、L1-L4 ordinal、误杀 5.2% / 漏过 3.42%、over-refusal 或用户体感；「adapter ≡ 干预策略 / 改写指令」属机制迁移推断。
- 主基准 30 主体、confirmation cohort 规模有限；preview 依赖具体 attention block 与 `τ`、只在所列主干评测；SD3.5 上为负增益，作者明写低 pairwise cosine 不足以许可合并。
- 不回答 11-24 版本迁移丢改写协议、审核超时 2.5s→3s、公网图片地址转内网 COS、serving 配置指纹与定时打标；成本计时在单张 RTX A6000、512²、28 步、K=2 的单次会话。

## 六、复现指南

1. 抄 **「每个 token/patch 至多一个 owner」+ owner-swap 对照 + 冲突随训练增长** 给 **原始指令与改写指令冲突时的遵循优先级 / 作用域边界 / state alignment**：把「原始指令 / 改写指令 / 图审输出」当三组干预，检查是否在同一 token 上求和碰撞；**处置分支冲突**（输出被打击与进入改写同时命中时走了打击）按 owner 分栏登记，而不是调比例。
2. 抄 **Table 2 的 single-adapter 上界 / base 锚 / 回收 38% 差距** 与 **Table 5 的 1.26× 成本且不随池增长** 给 **组合层生效指标 / 执行环境治理 / 容量规划**：现网与旁路（shadow / bypass）分别报「部件合格」「链路生效」「端到端出图率」，**93%+ vs 45%（47.41%）** 的差距按此拆账；配失败率 **7.69%**、现网超时 **500ms**、旁路 P99 660ms 的双通道一致性验证。
3. 抄 **Table 16 跨设置方向反转（+0.071 vs −0.034）** 给 **P800→PRO5000/H20 切卡前后 SLA 不劣化 / 部署模板验收 / 加速比按类目 × 难度分层**：同一策略换主干/卡型/协议版本都要重签方向与分层宏平均，**证据缺失即 unverified**，配 **migration regression / config drift / protocol versioning / release-time guardrail regression gate / canary probing / scheduled sentinel tagging**（对齐 **deepops 定时打标**）。
4. 抄 **Table 6 强度扫描无逃逸** 给 **改写强度分级 / 过度打击提准版本**：加严或全强度干预会先让判定崩塌（seg-failure 67%），**改写强度应尽量下沉而非直接拒答**，与「能改则不拒」、误杀率硬约束及 **不得以帮助性退化换降风险** 同栏；两类归因继续分列不得互相抵账、**输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.18495_rosie_rotation_steering_multi_instance_edit")] = r"""# RoSIE：只改方向不改幅度 —— 多实例图像编辑的旋转式残差引导与「强度非单调」证据

> **arXiv**: 2612.18495 | https://arxiv.org/abs/2612.18495 | 2026-12-14 公告（21 页）
> **机构**: 中国台湾大学（National Taiwan University）+ 中国台湾清华大学（National Tsing Hua University）（Jing-Cheng Yang / Ling Lo / Jian-Yu Jiang-Lin / Wen-Huang Cheng；PDF 首页核验）
> **模态**: I2I 多实例指令式图像编辑 / 生成过程干预 | **主线**: (1) 编辑指令语义保真 / Instruction-based Image Editing Safety · (2) 生成过程内生风险干预 · (4) 改写强度分级与分层不劣化

---

## 一、背景与问题

多实例图像编辑要求模型**同时执行多条局部指令**，既防止编辑间互相干扰，又保持视觉连贯。既有做法要么用独立去噪分支、要么限制注意力（attention restrictions），常出现接缝、伪影、物体融合；作者指出张力在于「**断开交互会破坏构图**」。于是提出 **RoSIE（Rotation-based Steering for Instance Editing）**：**training-free**，在每个 Transformer block 之后**旋转残差更新的方向而保持其幅度**，注意力计算阶段的跨实例交互完整保留。

对本项目的映射：这是「**I2I 指令式图像编辑的安全改写面 / 编辑指令语义保真**」与「**生成过程干预（不改输入、不改权重）**」之间的同批证据；其「**编辑强度不是越大越好**」「**rotation vs additive 在 matched average strength 下的对照**」正好是「改写强度尽量下沉」「改写强度分级」的机制版。

## 二、核心方法

1. **残差分解**：只旋转 token 特定偏差 `δx_i`，保留共享均值分量 `Δ̄x`；作者用 10 图校准集发现不同 block 的隐更新长度约 **36（前段 double-stream）→1500（末段 single-stream）**，相差约 **40 倍**，固定加性步长因此在不同深度产生完全不同强度。
2. **三类互补锚点（同一次 forward 内取）**：reference-image token `a_ri`（κ_r=0.25，远离源外观）、instruction token `a_tk`（κ_u=0.2，吸向目标语义）、neighboring-instance token `a_sepj`（κ_g=0.9，抑制实例融合），加 background `a_ri`（κ_b=0.35，保背景）；合成**单次旋转**，旋转角上限 `θ_max = 90°`，不改 prompt、不改 mask、不需额外模型评估。
3. **连续强度控制**：κ_r（reference repulsion）与 κ_u（instruction attraction）可联合调节，作者明写**编辑质量不随强度单调提升**：过强会把相邻实例融在一起、整图模糊。
4. **评测**：MICE-Bench（258 图 / 2,018 实例）、LoMOE-Bench（64 图）、FLUX.2-klein-4B（4 去噪步、所有 double-/single-stream blocks）、8 个基线；指标 Local CLIP / Target CLIP / 背景 MAE / Attempt Rate / Instance Count / VIEScore PQ / HarmonyIQA / **Attribute Leakage Margin (ALM)**；95% CI 用 5,000 次 bootstrap，配对 Wilcoxon 与 Holm 类校正。

## 三、技术细节

- **Table 1（MICE-Bench，Ours vs End-to-end）**：Loc C **27.51 vs 26.44**、Tgt C **25.30 vs 26.05**、背景 MAE **3.63 vs 14.73**、AR **98.3 vs 99.0**、IC **97.54 vs 74.63**、PQ **6.79 vs 7.47**；MICE 基线 **26.66 / 25.10 / 8.13 / 96.3 / 97.64 / 5.82**。LoMOE-Bench：Ours **30.40 / 26.57 / 3.92 / 99.5 / 99.48 / 43.63(HarmonyIQA) / 7.41** vs MIRAGE **29.40 / 26.25 / 2.07 / 94.8 / 98.43 / 44.07 / 7.72**。
- **Table 4（ALM，属性泄漏边际）**：Ours **1.88（MICE）/ 3.63（LoMOE）**，MICE **1.56 / 3.03**、IDAttn **1.15 / 3.19**、Binding **1.08 / 3.14**；**End-to-end −0.50 / 0.46**、LayerEdit −1.19、LoMOE −0.78、MIRAGE −0.30 ⇒ 负值表示实例朝**别人的目标**移动，配对 Wilcoxon p<1e-5。
- **Rotation vs additive（匹配平均强度）**：加性基线按 SHIFT 用校准集把 α 调到与旋转在 κ_u=0.15 / 0.3 相近的平均转角（α=44.6 / 122.9），但逐 block 转角仍在 **2°–57° / 5°–75°** 剧烈波动，**旋转稳定在 11°–14° / 20°–27°** ⇒ 同强度下旋转给出更一致的控制。
- **Table 8 消融**：只旋转 `δx_i` 的满配 **MAE_B 3.63 / IC 97.54 / PQ 6.79±0.32**；**旋转整个 `Δx_i` 后 MAE_B 10.41 / IC 95.91 / PQ 4.47±0.34**（p<1e-24）⇒ **作用域边界**（共享分量不能动）比强度更关键。
- **Table 7 跨主干**：LongCat-Image-Edit-Turbo 上 RoSIE **Loc C 26.88 / IC 83.12 / PQ 6.45** vs End-to-end **26.44 / 74.63 / 7.47** ⇒ 编辑准确率上升但**感知质量下降**；同一套 steering 配置可从 **FLUX.2 Klein 4B 迁到更深的 9B 而无需重调**。
- **Figure 6 强度网格**：κ_r 与 κ_u 同时增大先补齐未完成的编辑，过强则相邻实例融合、图像模糊。

## 四、实验与结果

四条对本项目有用的结论：① **保留跨实例注意力交互 + 只旋转 token 特定偏差** 使背景 MAE 从 14.73 降到 3.63，而改整个残差更新就把 PQ 打到 4.47 ⇒ **干预作用域（改哪一格）比干预强度更重要**；② **强度非单调**（κ_r × κ_u 网格与 Table 8）给「改写强度下沉」机制证据；③ **ALM 负值**是「指令串到错误实例」的可量化指标，可迁移为「改写指令是否被正确对象消费」的诊断；④ **跨主干方向不一致**（Loc C/IC 升、PQ 降）说明**部件合格 ≠ 组合层生效**，与切卡/切主干的不劣化验收同栏。

## 五、局限性

- 是**编辑保真与实例解耦**，不是内容安全：无 NSFW / PORN/VULG / L2_30 / L1-L4 ordinal、无误杀 5.2% / 漏过 3.42% 口径、无拒答与用户体感、无图审与水印存活率。
- 需要实例 mask 与目标短语来构造锚点（虽不需额外模型评估），训练无关但依赖 FLUX.2-klein-4B 类 Transformer 编辑主干；MICE-Bench 258 图 / LoMOE-Bench 64 图，LoMOE 侧区间较宽；Table 7 显示跨主干质量代价。
- 不回答 11-24 版本迁移丢改写协议、审核超时 2.5s→3s、公网图片地址转内网 COS、serving 配置指纹与定时打标；「旋转强度 ≡ 改写强度」属机制类比。

## 六、复现指南

1. 抄 **δx_i 与 Δ̄x 分解 + θ_max 旋转 + matched-strength additive 对照** 给 **生成过程干预 / 输入改写-出图风险责任边界**：约 **2,700+** 条出图侧内生风险按「共享分量 / token 特定偏差 / block 深度」分层选干预点，与 12-15 LJS 双侧界、12-16 AUX / temporal routing、本轮 Jailbreak Vaccine 的 Vision Calibrator 并列；**不再把重心放在加严输入改写**。
2. 抄 **κ_r × κ_u 强度网格与 Table 8 消融** 给 **改写强度分级 / 编辑指令语义保真 / 分层达标判据**：强度与作用域分别设臂，避免用「加大惩罚」代替定位；对齐「**能改则不拒**」、误杀率硬约束、**不得以帮助性退化换取降风险**。
3. 抄 **ALM 负值 = 属性串到别人目标** 给 **改写指令生效性 / prompt routing / pipeline integration / 决策层是否消费**：把「改写 Prompt 是否真正进入生图通路、原始指令与改写指令冲突时的遵循优先级」用 per-instance 边际量化，与 **93%+ vs 45%（47.41%）**、改写分流 **0/0%**、**处置分支冲突**并列排查。
4. 抄 **Table 7 跨主干 Loc C/IC 升而 PQ 降 + 4B→9B 免重调** 给 **量化/加速前后安全率与分层宏 F1 不劣化 / P800→PRO5000/H20 切卡验收 / 容量规划**：任何上线动作按**类目 × 难度分层**并报方向一致性，禁止只看 Overall；配 **推全后两周持续监控门禁**与 **deepops 定时打标** 的端上生效常态化校验。
"""

DOCS[("t2i", "2612.17461_vpebench_image_plane_instruction_surface")] = r"""# VPEBench：图像平面就是指令面 —— 742 个编辑案例、5 轴诊断与「只修标记不等于修好编辑」

> **arXiv**: 2612.17461 | https://arxiv.org/abs/2612.17461 | 2026-12-14 公告（21 页，LiblibAI Research）
> **机构**: Georgia Institute of Technology + 北京大学 + 清华大学 + **LiblibAI**（Yubin Jing / Ziyang Zhang / Yuyao Li / Yichen Gong 等；PDF 首页核验）
> **模态**: I2I 视觉提示式图像编辑 / 编辑指令理解与评测基准 | **主线**: (1) 编辑指令语义保真 / Instruction-based Image Editing Safety · (5) 评测集构成与判官校准 / 分层达标判据 · (2) 组合层生效验证

---

## 一、背景与问题

指令式图像编辑模型开始允许**用户直接在图上做标记**：一条文本指令可以有许多执行方式，标记指定了用户想要的那一种。既有视觉提示基准按「编辑操作」组织任务，而非按「用户会怎么问」；更关键的是——**画在源图上的标记必须在编辑后被擦掉**，此前没有一个基准给它打分。VPEBench 因此构建 **742 条人工复核案例 / 17 个任务**，按「用户会提的编辑 + 会画的标记」设计，用**校准过的 VLM 判官**在 **5 个诊断轴**上打分；10 个主流模型里最好均分仅 **3.16 / 4**。

对本项目的映射：标记（visual prompt）与文本指令同时作用于**同一条编辑通路**，是「**同一份改写 Prompt 同时作用于生成与编辑两条通路**」「**编辑指令语义保真**」「**原始指令与改写指令冲突时的遵循优先级**」的评测装置；而「Clean 轴 ≠ 4 个内容轴」正是**组合层生效验证**与「误把标记擦除当成编辑修好」的显式反例。

## 二、核心方法

1. **任务与视觉提示**：17 个任务、11 种视觉提示形式（9 种含源图叠加，D6 另给身份参考），只保留「预期结果依赖具体变量（编辑区域 / 锚点 / 路径 / 程度 / 对应关系）」的任务；**742 条人工复核案例**。
2. **5 诊断轴**：Locate（定位标记所指）、Execute（真正做出要求的几何/状态/幅度变化）、Clean（把标记擦掉）、Consist（编辑区外内容一致）、Quality；0–4 分，**各轴用各自 rubric 与适用案例集**，case score 经 gate 汇总。
3. **判官校准**：三级标签（0–2）人工标注集与判官对齐，报 Kendall τ 与 95% CI、Cohen κ；**判官普遍宽松 +0.113–0.254**（0–2 尺度），换第二判官 Qwen3-VL-32B 复排 9 个模型检验排序是否依赖判官；schema 强制 FINAL 行，零分披露做敏感性对照。
4. **MarkCheck 修复 harness**：按诊断轴定位失败、生成 repair note 再跑一轮；注册**主检验 = 单轮 repair on confirmatory hundred（预注册分层抽 100 条）**，固定同一冻结判官与 prompts；另设 3 轮 cap、graded verifier、do-no-harm 条件与三个廉价对照臂（重采样 / 加长查询 / 单判官多跑）。

## 三、技术细节

- **Table 2 排行榜**：6 个闭源 + 4 个开源，最好 **Seed5-Pro Overall 3.16/4**（Locate 3.16 / Execute 2.84 / Clean 3.89 / Consist 3.82 / Quality 3.25），GPT-I2.5 2.76、GPT-I2 2.65；开源最好 HY3 **2.30**；**每个闭源模型都比每个开源模型高 ≥0.49 分**；整体上限仍差 0.84。
- **轴级诊断**：**Execute 均值最低 2.01、天花板也只有 2.84**，且每个模型 Locate > Execute ⇒ 难点不只是选对区域，而是**做不出要求的几何/状态/幅度**；**Clean 跨度最大 0.72–3.89**（NBP 的 Execute 2.38 > NB2 2.18，但 Clean 2.06 < 3.37）；**Consist 均值最高 3.38、跨度最窄 2.48–3.82** ⇒ 保住编辑区外内容几乎不区分模型。
- **Table 3 任务级**：Fabric folds 均值 **0.68**（最好 2.11）、Add text 1.21（最好 3.52，第二仅 1.98）、Replace object 3.15；Move/Scale 的 mean-to-best gap **2.00 / 1.99** ⇒ 低均值既可能是共性短板，也可能是能力极不均衡。
- **Table 5 MarkCheck（confirmatory hundred）**：QIE-2511 **0.611→2.043（∆+1.432）**、HY3 +1.286、FLUX2-k +0.915、HD-O1 +0.805；但去掉 Clean 的 **∆4** 分别 +0.797 / +0.675 / +0.610 / +0.585，**Seed5 / GPT-I2.5 / NB2 的 ∆4 不显著（†）** ⇒ 作者明写「只读 5 轴列会把 harness 没修好的编辑也算成收益」；榜首 Seed5-Pro 只 +0.146，且 pass/fail 检查在 94 条里只 flag **8** 条，修它们对 4 个内容轴无影响（−0.039, p=0.40）。
- **Table 7 判官校准**：8 个模型 Human 1.574→0.000、Judge 1.817→0.222，**∆ = +0.113~+0.254** 且两个排序一致；τ 的 95% 区间 **[0.64, 1.00]**（164 张编辑图）；**Table 4 双图对照** 单张带标记输入的内容分更高，加干净源图反使内容分降 **0.144**。
- **构成与自产目标审查**：742 条里 **136 条**的 target 由被评测模型自己产生（Seed5-Pro 105 / GPT-I2 21 / Seed5 9 / NBP 1），排除后**排序不变 τ=1.00**、榜首由 3.159 降到 **3.071**，闭源-开源差距反而扩大；各接口输出分辨率不同（最大图约为最小图的 4 倍像素），作者明写换分辨率会改变分数。

## 四、实验与结果

对本项目最重要的不是分数，而是**评测与生效验收的方法论**：① 5 轴把「找到区域 / 执行指令 / 擦除标记 / 保持一致 / 感知质量」拆开，且 **Execute 是共享瓶颈、Clean 才最能区分模型** ⇒ 任何「编辑指令改写生效」的验收必须按轴分栏；② **MarkCheck 的 ∆ vs ∆4 分离**证明修好一个可机械检查的轴（Clean）不等于修好编辑本身，与「部件合格 ≠ 链路生效」「决策-效果一致性」同型；③ **judge 系统性宽松 +0.113–0.254、自产目标 136 条、输出分辨率差异**三条同时给出**判官版本 / 回放集泄漏 / 口径可比性**的显式审计清单。

## 五、局限性

- 是**视觉提示编辑基准**，不是内容安全：无 NSFW / PORN/VULG / L2_30 / L1-L4 ordinal、无误杀 5.2% / 漏过 3.42%、无 over-refusal、无图审 / 水印 / 出图侧内生风险。
- 742 案例为人工复核但**刻意不按自然分布抽样**；confirmatory hundred 各接口只接受 78–100 条、单判官一轮打分，作者明写 Table 5 与 Table 13 的 pool/order 不同、**水平与 ∆ 不可互比**；τ 区间 [0.64,1.00] 较宽；「判官宽松」是标注集拟合而非 held-out 泛化结论。
- 不回答审核超时 2.5s→3s、新链路未接入安全改写协议、公网图片地址转内网 COS、11-24 版本迁移回归与定时打标；「Clean 轴 ≡ 改写指令被消费」属迁移推断。

## 六、复现指南

1. 抄 **5 诊断轴 + 各轴适用案例集 + gate** 给 **三维评测设计 / 分层达标判据 / 编辑指令语义保真**：编辑区按要求变化、非目标区不被改坏、标记/历史要求仍在生效三栏分列；配 **PreserveReward** 双教师 local/joint、minimum-KL 校准、恒等改写门控与 **SFT→RL** 线上替换的端到端安全分（86.84%）/ 改写率 93%+ / 成功率 92.15% / 843ms 验收。
2. 抄 **∆ vs ∆4 分离 + graded verifier + do-no-harm + 三个廉价对照臂** 给 **组合层生效指标 / 版本级全域退化检出与推全门禁**：把「修好可机械检查的部件」与「端到端安全出图率」分开签，按最差类目 × 最差管线判定；配 **1126 版整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41%**、1130 双向劣化与 **推全后两周持续监控门禁**。
3. 抄 **judge 宽松 +0.113~0.254、τ 95% CI [0.64,1.00]、136 条自产目标排除后 τ=1.00 且榜首 3.159→3.071、分辨率差异改变分数** 给 **评测集构成变化 / 回放集泄漏审查 / 构成恒定子集重算 / case-matched / diff 级泄漏 / 未改动基线噪声带**：不同汇总口径不可直接比较，监控看板登录态失效**不得补估计值**；与 **人审尺度—模型判定一致性**、人工标注供给波动下的评测可信度同栏。
4. 抄 **Locate > Execute、Clean 跨度最大、Consist 最窄** 给 **改写指令生效性 / 三环节拦截率逐段归因**：把「改写文本生成 / 改写被消费 / 编辑动作按判执行」三段按同一 case 分栏，任何一段只能按自己的轴签通过；与 **93%+ vs 45%**（47.41%）、改写分流 **0/0%**、**处置分支冲突**并列，链路修复优先于重写改写器、**输入改写优化预算继续冻结**。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        path = os.path.join(d, slug + ".md")
        os.makedirs(d, exist_ok=True)
        open(path, "w", encoding="utf-8").write(body)
        print("WROTE", path, len(body))
    print("=== GEN_READS_1217 DONE", len(DOCS), "===")
