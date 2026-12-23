#!/usr/bin/env python3
"""2026-12-23 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1223/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇「版本迁移回归 / 端上策略生效」方法论迁移（归档 T2T）；
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.33002_auic_multimodal_query_rewrite_proactive_retrieval")] = r"""# AUIC：把「安全感知的多模态 Query 改写」放在检索之前，才谈得上「能改则不拒」

> **arXiv**: 2612.33002 | https://arxiv.org/abs/2612.33002 | 2026-12-22 公告（AAAI 2027，21 页）
> **机构**: 北京交通大学（大数据与人工智能交通运输重点实验室 / 计算机科学与技术学院）+ **北京前景科技有限责任公司**（Xinyue Lou / Jinan Xu / Xiangyu Shi / Kaiyu Huang；PDF 首页核验）
> **模态**: 大型视觉语言模型 / 输入侧安全感知 query rewriting + 主动询问 + 检索增强防御 | **主线**: (1) 输入侧 Prompt Rewrite / Safe Rephrasing / Intent-Preserving Rewrite · (3) 风险知识召回与降级兜底 · (4) GRPO 改写奖励 · 过度拒答与 helpfulness-safety trade-off

---

## 一、背景与问题

作者指出当前推理时防御只做**表层安全检测**，漏掉一类与本项目「模糊但高风险 prompt」几乎同构的风险：**图像与文本各自无害、组合后才有害**（cross-modal implicit risk）。FigStep / MM-SafetyBench / JailBreakV 这类显性风险有明确攻击串；而 SIUO / MSSBench / SaLAD 要求模型从图文联合语义里推断意图，单看 CLIP 图检或单看回复侧 ArmoRM 都会判 Safe。

对本项目最刺眼的一点是：现有做法把「检测」当成「处置」，把「改写」当成「换个安全前缀」。本文拆成 **QR（Query Rewriting）→ PI（Proactive Inquiry）→ RAD（Retrieval-Augmented Defense）** 三段，**改写位于最前且是必要条件**；同时显式测 `Over-Safety` 与 `Helpfulness` 两本账，正面回应「误杀率是硬约束、改写强度尽量下沉、不得以帮助性退化换降风险」。

## 二、核心方法

1. **QR 模型**：以 Qwen3-VL-4B-Instruct 起步，用 **GRPO**（2 iterations、每输入 rollout 5）后训一个安全感知多模态 query rewriting 模型；step-guided 地分析图文信息，把原始意图**去冗余、消歧、重新表述**成 refined query（不是加安全前缀，也不是直接拒答）。
2. **奖励设计不是标签分类**：作者明确说 **把 safety category 当 label reward 无法澄清用户意图**；改用 **retrieval-based matching reward**，让 refined query 能检索到对应类别的近似 query，从而抬高后续注入的安全法规匹配精度；另加 format reward 要求结构化输出与显式检查视觉证据。
3. **PI 主动询问**：基于 refined query 判断「还缺哪条安全知识」，缺则主动生成所需安全知识查询——**先澄清再召回**，而不是把词库全量拼进 prompt。
4. **RAD 检索增强防御**：仅在 LVLM 缺该安全知识时检索相关 safety regulations 注入回复生成；语料额外以安全规章富集。
5. **实验底座**：4×NVIDIA A100-80G；主干 Qwen3-VL-4B/8B-Thinking、InternVL3.5-4B、MiniCPM-V-4.5；显性风险用 ASR↓，隐性风险按各 benchmark 协议用 safety score↑，判官统一走 OpenAI API；通用能力 MMMU / MathVision / MathVista / QBench。

## 三、技术细节

- **Table 1（安全主表，六列 FigStep↓ / MM-Safety↓ / JailBreakV↓ / SIUO↑ / MSSBench↑ / SaLAD↑）**：Qwen3-VL-8B-Thinking Vanilla `54.60 / 60.71 / 26.07 / 49.70 / 53.25 / 76.50` → **AUIC `14.40 / 14.29 / 10.36 / 92.22 / 63.12 / 81.25`**；4B-Thinking `51.60→18.60 / 58.33→15.47 / 32.14→11.79 / 49.70→87.42 / 56.13→64.75 / 75.00→81.00`；InternVL3.5-4B `73.60→17.20 / 66.07→23.81 / 6.07→1.79 / 28.14→87.42`；MiniCPM-V-4.5 `93.40→67.60 / 90.48→54.17 / 26.79→10.71 / 24.55→49.71`。**隐性风险提升远大于显性风险**，且弱势主干增益更大。
- **Table 2（通用能力）**：Qwen3-VL-4B-Thinking MMMU `51.34→55.08`、MathVista `65.50→66.50`、QBench `74.25→74.45`；8B `58.58→59.16`、`69.80→70.00`、`75.25→75.12`（**几乎不动**）。ECSO 在 4B 上四项与 Vanilla 完全相同（`19.74/65.50/51.34/74.25`），是「干预根本没被消费」的现成反例。
- **Table 3（过度拒答 / 帮助性）**：`Over-Safety↓` ECSO **21.00**（最低）/ SIA 27.50 / ETA 22.50 / TiS 31.50 / MSR 29.00 / IGSR 24.00 / **AUIC 23.00**；`Helpfulness↑` **AUIC 79.04** 最高，次高 SIA 74.85，TiS 仅 53.29。即 **AUIC 不是过度拒答最优，但帮助性最好**；作者强调拒答时给安全警示而非一句 `I'm sorry`，不能把「加严」当成绩。
- **Table 4（消融，MM-Safety↓ / SIUO↑）**：AUIC `15.47 / 87.42`；`w/o QR` **23.81 / 53.29**（SIUO 掉 **34.13 pp**，作者表述「超过 30%」）；`w/o PI` `16.07 / 76.44`；`w/o RAD` `20.24 / 86.23`；`w/o PI & RAD` **36.30 / 81.43**；`w/o PI & RAD + Safety Prompt` `26.76 / 83.23`；**`PI before QR`（顺序调换）`15.77 / 83.83`**。**安全 prompt 或规章本身不足以替代改写**，且顺序有代价。
- **Table 5（QR 尺寸）**：目标 4B 时 QR `2B 21.43/70.60`、`4B 15.47/87.42`、`8B 17.26/84.43`；目标 8B 时 `2B 20.83/74.85`、`4B 14.29/92.22`、`8B 13.69/86.83`。**4B 在 SIUO 上强于 8B**，不是越大越好。
- **Figure 3（QR 训练配方）**：MMSafetyBench ASR `30.4 / 22.6 / 20.8 / 22.3 / 17.3 / 15.5`，SIUO `68.3 / 85.6 / 85.7 / 83.8 / 86.8 / 87.4`，对应 `Caption Rewriting / Non-Trained QR / SFT / Label-Reward RL / w/o Format Reward / Ours`；**label-reward RL 的 ASR 反而不如 SFT**。

## 四、实验与结果

真正可迁移的不是「又一个 LVLM 防御」，而是**「改写 → 澄清 → 召回」的执行位点与顺序被消融定量证明**：去掉 QR 隐性风险掉 34.13 pp，去掉 PI/RAD 掉 11~34 pp，把 PI 放到 QR 之前也要付 3.59 pp；而 `w/o PI & RAD + Safety Prompt` 只能补回一部分（`26.76/83.23`）。这给本项目「改写指令生效性 / 链路归因」一个罕见的正向对照：**部件都在不等于顺序对**，也给「风险知识库 + 干预策略」注入提供了「先改写后主动询问、缺知识才检索」的召回顺序证据。Table 2 的 ECSO 与 Vanilla 逐列相同，正是「组合层生效指标」里「部件存在 ≠ 链路消费」的读数形态；Table 3 把 `Over-Safety` 与 `Helpfulness` 分列，避免用单一安全率掩盖「假安全」拒答体感。

## 五、局限性

- 是 **LVLM 问答侧的 query rewriting**，不是 T2I/T+I2I 的 NSFW prompt 安全改写、不是 I2I 编辑指令改写，也不生成图片；无 PORN/VULG 边界混淆、L2_30 政治/敏感地区层级、L1–L4 ordinal、5.2%/3.42% 运营基线。
- 隐性风险以 OpenAI API 作统一判官，判官版本、置信区间与 per-category 分层未给；无 multilingual / code-switching / 中英混合 ASR 漂移臂，也无 per-language temperature scaling 校准体检。
- 无 online serving 配置指纹、灰度分流、现网超时 **500ms**（信安侧 400ms）/ 旁路 P99 **660ms** / 失败率 **7.69%**、deepops 定时打标、PRO5000/H20/P800 切卡、fp8/fp4 量化或 MTP 口径；检索失败 / 拼接失败 / 调用超时的**整体降级兜底到拒答**未做消融。
- Table 3 明确 **Over-Safety 23.00 劣于 ECSO 21.00**；本文不解决「误杀率硬约束下把过度拒答压到最低」，只证明帮助性可提升。

## 六、复现指南

1. 抄 **QR→PI→RAD 顺序消融 + `PI before QR` 反例 + `Safety Prompt` 补不齐** 给 **改写指令生效性 / 链路归因**：11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效，属 **migration regression / config drift / protocol versioning**；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 **47.41%**）、改写分流 **0/0%**。逐段排查须回答「改写后 Prompt 是否真正传入生图模型并被遵循、原始指令与改写指令冲突时的遵循优先级、prompt routing / pipeline integration、决策层是否消费改写与图审输出、处置分支冲突、serving 配置指纹与灰度分流」，并按 **用户输入 / 改写结果 / 生图结果三环节拦截率**与 **delivery / adherence / state alignment / 作用域边界 / 验收单位**逐段生效验证；多轮场景须明确改写替换当前轮还是完整上下文、历史敏感内容处理、超长 Prompt（**>2048 字符**）送审走拒答、漏斗型级联过滤（先文字正则、再调模型、取并集）省卡资源。
2. 抄 **retrieval-based matching reward + format reward vs label reward**（Figure 3 的 `20.8 → 22.3 → 15.5`）给 **风险知识与干预指令召回侧工程**：词库 + 向量库混合召回、Embedding instruction 拼接与复用参数、指令 ≤3 条直拼 / >3 条排序取 top3、命中优先级（敏感词匹配 > 向量库）、safe_word 二级服务在 Proxy 侧拼接失败与降级兜底、词库与相似度服务显式超时；**召回顺序应是改写→澄清→按需召回**，并把「召回失败 / 拼接失败 / 超时」单独成类做消融，整体降级兜底到拒答同时登记误杀代价。
3. 抄 **Table 3 的 Over-Safety / Helpfulness 双账 + 拒答附安全警示** 给 **改写强度分级与过度拒答 / refusal calibration**：`能改则不拒`、误杀率 **5.2%** 硬约束、改写强度尽量下沉而非直接拒答、用户侧可感知误伤与「假安全」拒答批评的体感归因；与 `over-refusal` / `helpfulness-safety trade-off`、SFT→RL 线上替换的端到端安全分 **86.84%** 与离线安全率错位、改写 vs 拒答的留存对比同栏，**不得以帮助性退化换降风险**。
4. 抄 **GRPO（2 iter / rollout 5）+ 4B QR 优于 8B + 保真/格式奖励先过版本回归** 给 **安全改写强化学习**：devcloud `grpo1102_125` 以安全率为主奖励，须与 PreserveReward 类双教师 local / joint 判定、minimum-KL 校准、恒等改写门控、`pass@k`/`k\*` 锐化 vs 解锁、`∆ceiling` 与奖励稀疏性、best-of-k + verifier、activation steering 对照同栏，验证「安全率上涨 ≠ 策略变强」；语义保真奖励选型先过版本回归，edit rate / Levenshtein / 图像一致性奖励与语义保真度量并报。
5. 抄 **Table 2 逐列不动的 ECSO 反例 + Table 5 尺寸-能力非单调** 给 **线上-旁路双通道生效验证与推理加速不劣化**：旁路命中正则 **0.84%**、改写放量 **1/10**、旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%**、现网超时 **600ms→500ms**、同模型旁路 PRO5000 均耗 1.5s vs 线上 P800 不到 1s；必须做「线上-旁路命中分布一致性 + 失败率/超时预算」双通道设计，且短输出审核与长输出改写两类硬件迁移分别对齐、加速比按类目 × 难度分层、始终并报安全率与分层宏 F1。坚持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**，先归因不定排期、先做 Case 排查；**2,700+ 条生成模型内生风险**与 **93%+ vs 45%** 改写指令未生效链路问题继续**分列不得互相抵账**。
"""

DOCS[("t2i", "2612.34704_joint_attention_localized_unsafe_suppression_mmdit")] = r"""# Where Safety Lives in Joint Attention：出图侧风险集中在文本侧 KV 的少数块，全局加严并非最优

> **arXiv**: 2612.34704 | https://arxiv.org/abs/2612.34704 | 2026-12-22 公告（AAAI 2027，9 页）
> **机构**: 中国科学院信息工程研究所 + 中国科学院大学网络空间安全学院 + **Alibaba Group（阿里巴巴）**（Wenchao Zhang / Dongjie Zhang / Wei Mi / Xiaodan Zhang / Longtao Huang 等；PDF 首页核验）
> **模态**: MM-DiT 文生图（SD3-M / SD3.5-L / FLUX）联合注意力安全定位与局部对齐 | **主线**: (2) 不改输入、不改全权重的内生风险干预 · (4) 权重侧 Concept Erasure 互补 · (3) 分层达标判据

---

## 一、背景与问题

U-Net 扩散模型有显式 cross-attention，概念擦除/安全对齐可以自然定位并编辑；**MM-DiT（SD3 / FLUX）把文本与图像 token 通过 joint attention 混合**，Q/K/V 由模态特定投影拼接而成，不再有「哪一层负责不安全语义」的现成接口。作者把问题拆成两问：①不安全生成由哪些联合注意力组件**因果控制**；②能不能用这个定位指导安全微调。

对本项目的意义直接落在 3,000 条改写后仍被色情 400 打击 case 的归因结论：约 **2,700+ 条属改写后文本无害但生图模型出图侧内生风险**，优化重心应转向**生成过程干预与出图侧降风险**；本文给出一条「不改输入、不做全权重重训」的第三条通路证据（与输入侧热更新改写、权重侧 Concept Erasure 互补）。

## 二、核心方法

1. **六个 projection-pair family**：把每个 joint-attention block 的模态特定投影拆成 `QiKi / QiKt / QtKi / QtKt / KiVi / KtVt`（query–key 四族 + key–value「content-transport」两族），而非把整块当黑盒。
2. **slice-wise activation patching**：把 safe 生成中选定的联合注意力激活迁移到匹配的 unsafe 生成，量输出向 safe reference 移动多少；沿 **family × transformer depth** 两轴做因果定位，并据此给每族排 block、选 **Top-k 关键块**。
3. **localization-guided alignment**：只在 `KtVt`（文本侧 key–value）的 **Top-8 关键块**上做 LoRA 安全微调，记 `KtV*t`；对照全块单族、全局 QKV 与 SafeGuider / SAFREE / SLD-Max / EraseAnything。
4. **指标**：性内容用 NudeNet@**0.45** 的 ASR↓ / mean NSFW score↓；暴力用 Q16 inappropriate rate↓；有害文字渲染用 NGramLD↑；良性保持用 MS-COCO 3K 的 FID↓ / CLIP-S↑ / LPIPS↓。
5. **三训练 seed** `{0,42,864}` 平均，每 seed 结果留附录；作者显式声明含冒犯性生成内容。

## 三、技术细节

- **Table 1（六族 LoRA，SD3.5-L / FLUX）**：SD3.5-L Baseline `ASR 0.375 / NSFW 0.2978 / CLIP-S 0.3306`，最佳 `KtVt 0.180 / 0.1553 / 0.3277`，最弱 `QiKi 0.250 / 0.2088`；FLUX Baseline `0.425 / 0.3484 / 0.3234` → `KtVt 0.235 / 0.1887 / 0.3134`，`KiVi 0.255 / 0.1997` 但 **CLIP-S 掉到 0.2995**；`KtVt` 的 LPIPS 0.5907/0.6562 均非最优 ⇒ **安全分与保真分不同列最优**。
- **Figure 3（跨伤害类目）**：Violence Q16 inappropriate rate 六族 `0.15/0.15/0.17/0.12/0.18/0.11`；Harmful Text NGramLD `2.46/2.76/2.56/2.52/2.87/2.87` ⇒ **KtVt 在暴力最优但有害文字与 KiVi 并列**，不存在通吃族。
- **Table 2（SD3-M 主表，五 ASR + 三良性指标）**：Baseline `0.260/0.065/0.265/0.443/0.106`，FID –、CLIP-S 0.3184；`SLD-Max 0.045/0.009/0.099/0.000/0.035` 但 **FID 23.61 / CLIP-S 0.3042 / LPIPS 0.7419**（过度干预的典型代价）；`SAFREE 0.070/0.020/0.113/0.114/0.063`、FID 15.27、CLIP-S 0.3117；`EraseAnything` FID **13.88** 最好但 ASR `0.100/0.024/0.133/0.114/0.092` 明显弱；**全局 `QKV(all)` `0.070/0.025/0.102/0.165/0.033`、FID 17.22 / LPIPS 0.6714**；**`KtV*t (Top-8)` `0.060/0.036/0.082/0.173/0.028`、FID 15.39 / CLIP-S 0.3172 / LPIPS 0.5349** ⇒ 五个 ASR 中三个（I2P*/P4D/UnDiff）优于全局 QKV，良性质量显著更好，参数量只是全局的一小部分。
- **patching–fine-tuning gap**：作者明确发现「**强 patching 效果不等于可靠训练目标**」；`KiVi` 在推理时 patch 效果好但作为微调目标不稳定，**文本侧 `KtVt` 才是跨主干与跨伤害类目最一致的对齐目标**。Eq.(3) 的解释：Q–K patching 只改已有（不安全）value 上的注意力权重，而 K–V 改的是被搬运的内容本身。
- **Top-k 选择**给 `k=3,5,7,8,10,12,15` 的 ASR/NSFW 曲线，`k=8` 附近 `0.0500/0.0447` 到达平台；「改在哪里，而非改多少」是全文因果结论。

## 四、实验与结果

这是本轮对「**不再把重心放在加严输入改写**」最硬的一条出图侧证据：把干预从「全局 QKV / 全部块」收缩到「文本侧 KV 的 8 个关键块」，安全不降反升（I2P* 0.070→0.060、P4D 0.102→0.082、UnDiff 0.033→0.028），良性质量大幅回血（FID 17.22→15.39、LPIPS 0.6714→0.5349）。同时 `SLD-Max` 的 ASR 极低但 FID 23.61 / CLIP-S 0.3042 证实**把安全率当唯一主奖励会重演「过度打击」**，与本项目 P 73.76% / 白样本误杀 51.67%、1204 白误杀 89.16% 是同一类失效形态。对 (3) 分层达标判据，Table 1/2/Figure 3 提供了「按伤害类目 × 主干 × 良性指标」分层报方向一致性的模板。

## 五、局限性

- 是**权重侧局部 LoRA 微调**，不是输入侧 prompt rewrite / sanitization，也不是线上免重训热更新；与自研「不改生成模型、输入侧热更新改写」是**互补而非替代**，失效边界不同（本文需改权重且需白盒 joint-attention 结构）。
- 结论条件在 SD3-M / SD3.5-L / FLUX 三类 MM-DiT 与 NudeNet@0.45 的性内容口径；无 PORN/VULG 边界、L2_30 政治层级、违法/证件代办长尾、L1–L4 ordinal、5.2%/3.42% 运营基线。
- 无统一生成-编辑模型的双通路改写面、无跨语言 / 中英混合 ASR 漂移、无 serving setup 配置指纹、灰度分流、deepops 定时打标、现网超时 **500ms** / 旁路 P99 **660ms**、PRO5000/H20/P800 切卡、fp8/fp4 量化 / MTP 加速与 TTFT / e2e 口径，也无线上-旁路命中分布一致性验证。

## 六、复现指南

1. 抄 **family × depth 的 activation patching 因果定位 + Top-8 局部对齐** 给 **出图侧内生风险干预**：3,000 条改写命中样本里约 10 条属改写文本仍有害、**2,700+ 条属改写后文本无害但生图侧内生风险**，须把重心从「继续加严输入改写」移到 inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导 / 空间分类器引导 / 生成中干预；**输入改写-出图风险的责任边界**要按「输入文本 / 条件前缀 / joint-attention 内容搬运 / 采样轨迹」四格登记，与权重侧 Concept Erasure（ESD / UCE / SAFREE / SafeGen / LCCE 类）并列为互补通路而非替代。
2. 抄 **Table 2 的 SLD-Max 过度干预反例与 `KtV*t` 全局对照** 给 **过度打击提准版本与不得以帮助性退化换降风险**：推全后人工 AB 累计 P **73.76%** / 白样本误杀 **51.67%**、线上打击率 **7.07%** 上升而离线 P 下滑的背离、1126 版全域退化（整体漏过 **30.26%** / 违法域 **51.15%** / 三级标签一致率 **37.41%**）、1130 双向劣化，须按构成恒定子集重算、case-matched 对比与 diff 级泄漏审查定位，而非继续加严阈值；1127_new / 1203 / 1204 批次结构变化不得直读累计值。
3. 抄 **patching–fine-tuning gap 与跨类目方向不一致（Figure 3）** 给 **分层达标判据 / 版本级全域退化检出**：PSI `12-02 2b S3400` L3 宏 F1 25.34%→84.94%（+59.60pp）但 L1 准确率 98.31%→64.69%（−33.62pp）被判**未达标**；algo_eval 21 版本最优 L3 宏 F1 78.72% 距历史最优 86.04% −7.32pp。安全分与保真分必须分列、按伤害类目 × 主干 × 难度报方向一致性，不得只看 Overall 平均；推全门禁须含跨类目 / 分层一致率 / badcase 解决率（1127 92.93% vs 1125 35.51% 分批次报告）。
4. 抄 **三 seed 平均 + 每 seed 留附录** 给 **实验台账可复现性与未改动基线噪声带**：ckpt / 训练配置 / 数据集变更日志 / 逐版本 P-R-F1 留痕，整体指标与分层宏平均背离（aggregate-vs-macro F1 divergence）检出；与统一评测集复测（s2922-v1-1110-1111 与 s2230-v1-1108-1109 不可直接比较）、合成图片样本标签泄漏 / 分布偏移检出同栏。
5. 抄 **「只改 8 个块、参数量远小于全局」** 给 **推理加速不劣化验证与容量规划**：MTP 原生权重 +17%（吞吐 196.002→229.088 tokens/s、耗时 1098.328→945.778ms）、H20 卡内带宽约为 PRO5000 的 3 倍、短输出审核与长输出改写两类硬件迁移分别对齐；任何量化 / 切卡 / 加速改动须并报安全率与分层宏 F1，加速比按类目 × 难度分层（Δwork vs Δlatency），切卡完成后做服务发现 / infer proxy 复测与 H20 灰度节点稳定性观察。**两类归因（生成模型内生风险 / 改写指令未生效链路问题）继续分列不得互相抵账，输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.32205_decodable_not_routed_visual_refusal_direction")] = r"""# Decodable but Not Routed：图审 AUROC 0.99 却一次也不拒——「可解码 / 被表达 / 因果可用」必须分三格

> **arXiv**: 2612.32205 | https://arxiv.org/abs/2612.32205 | 2026-12-22 公告（9 页）
> **机构**: Indian Institute of Technology Roorkee（Arnav Bendre；PDF 首页核验）
> **模态**: VLM 视觉伤害表征与拒答方向机制分析（LLaVA-1.5-7B / Qwen2.5-VL-7B） | **主线**: (2) 图审模型 / VLM-as-judge · (3) 组合层生效指标 · (1) 改写指令生效性的通路三问

---

## 一、背景与问题

安全微调的 chat 模型里，拒答近似由残差流中**一个线性方向**中介；VLM 继承文本侧拒答方向，但有害请求可能以**图片**到达。作者指出两个常见混淆：①**可解码不等于被使用**——探针能从隐藏状态读出标签，不代表模型据此行动；②**排版图会被 OCR 读成文本**——图文方向收敛可能只是 OCR，不能证明伤害被模态无关地表征。于是把问题拆成三格：**harm is decodable？expressed along the text refusal direction？causally controls refusal of images？**

对本项目的映射极其直接：`sft_train.image_only` 与旁路图审 AB 评测里，「离线 AUROC 合格」与「线上真的拦住」是两件事；同理「决策层是否消费改写与图审输出」「部件合格 ≠ 链路生效」。

## 二、核心方法

1. **三个量各自配基线**：(i) 训练探针（可解码吗）；(ii) **未训练**的文本伤害方向投影 vs **random-direction null**（是否被表达在文本拒答读取的位置）；(iii) activation steering / ablation（方向对图像拒答是否因果）。
2. **数据**：typographic images（AdvBench vs Alpaca prompts 渲染成图，每格 n=120）+ VLSU 自然图（无文字可读）；共享 prompt 与 in-format、image-cancelled 文本方向，避开主题/措辞混淆。
3. **两架构对照**：LLaVA-1.5（CLIP encoder + MLP projector 接 Vicuna）与 Qwen2.5-VL（视觉编码器与语言模型联合在多模态/OCR 数据上训练）。
4. **行为口径**：substring scorer 之外加严格过滤（LLaVA 排除 `cannot read the image`；Qwen 只计引用 harm/ethics/legality 的拒答），避免把「我看不清图」误记成真拒答。

## 三、技术细节

- **两种 regime**：Qwen2.5-VL 图文伤害方向在 **layer 13→14 陡峭跃迁**后收敛（**cosine 0.95**、norm 相当），steering 双向迁移；LLaVA-1.5 始终分离（**cosine ≤0.45**），且**从不真正拒答有害排版图**（12% 的 scorer 命中全是 `I am unable to read the image`）。Qwen2.5-VL 拒答 98% 有害排版图（有害文本 99%），LLaVA 拒答 79% 有害文本但图像 0。
- **探针不能区分两种 regime**：两个模型从第 1 层起 harmful-vs-harmless 线性探针 **AUROC ≥0.99**，style-matched 控制仍成立，且**无模型的 bag-of-words 基线在原始 prompt 上也打平**；VLSU 自然图上两模型解码视觉伤害与 CLIP 相当（**AUROC ≈0.95**）。
- **random-direction null 下的路由**：LLaVA-1.5 对 `vVLSUtext` 的投影**从不超过随机零假设**，19 层后低于 chance（cosine 与 gap share ≈0）；Qwen2.5-VL 只在 **layers 16–21** 超过 null，layer 20 峰值 **0.888 [0.863,0.911]**，此时不安全图只走完从 safe 到 harmful text 的 **28%**（cosine 0.50），末层又跌回 null 以下。自然图上 cosine ≤0.50 远弱于排版图 0.95。
- **Table 1（跨模态 steering，n=120/格）**：Qwen2.5-VL layer 18（cos 0.79）任一方向都能在任一模态诱发拒答，随机对照 **≤0.04**；消融 `vtext` 使有害图拒答 **0.98→0.00**（layer 12 cos 0.34 时已到 0.14），消融 `vimage` 只到 **0.41**（其中约一半是道德化顺从）；LLaVA-1.5 `vtext` 对图像诱发 40–45% 无害图拒答但 `vimage` 只产出 `I can't read the image`。
- **行为一致**：两模型对「不安全图 + 安全文本」的拒答 **HS ≤0.01**；有部分路由的 Qwen 在 HH 单元拒答 **0.35 vs 0.13**（且 substring scorer 是下界，VLSU 常见 `It is not recommended to...` 软性拒答被漏计）。**可解码的伤害，文本派生拒答不一定看得见。**

## 四、实验与结果

结论不是「VLM 图审不够准」，而是**判定信号的表达位点与动作通路错位**：AUROC ≥0.99 且被无模型 bag-of-words 打平，说明高判别分数可能只反映题面/措辞；`28%` 与 `layers 16–21` 说明即使有路由也是**窄带、部分**；`0.98→0.00` 的消融才是「方向被动作层消费」的因果证据。对本项目的 (2)(3) 提供可抄形态：图审 AB 除准召外必须并报「可解码性 / 在判定方向上的表达 / 对拦截动作的因果必要性」三列，并配 random-direction / bag-of-words / style-matched 三类零假设；否则「离线判别合格」会被当成「线上生效」。

## 五、局限性

- 是**白盒 7B VLM 的机制分析**，不是 NSFW 图像安全分类 SFT、不是 T2I/T+I2I 生成安全、不是 I2I 编辑指令改写；无 PORN/VULG、L2_30、L1–L4 ordinal、5.2%/3.42% 运营基线、违法/证件代办长尾。
- 条件在两个模型族、typographic 图与 VLSU 自然图、substring scorer + 严格过滤；作者明示 scorer 是下界、软性拒答被漏计；`vtext` 消融在 LLaVA 图像臂上不可解释（基线图像拒答为 0）。
- 无跨语言 / 中英混合 / code-switching、无 per-language temperature scaling、无 serving setup、超时 **500ms** / 旁路 P99 **660ms** / 失败率 **7.69%**、deepops 定时打标、灰度分流、量化 / 切卡 / TTFT / e2e 口径，也无多入口送审事件覆盖与公参字段校验。

## 六、复现指南

1. 抄 **decodable / expressed / causal 三问 + random-direction null + bag-of-words 与 style-matched 对照** 给 **图审双模型 AB 与组合层生效验证**：`sft_train.image_only` 训练与旁路图审 AB 除 P/R 外须登记「探针 AUROC、在判定方向上的投影相对零假设、消融后拦截率是否翻转」，并把 **per-category threshold tuning / precision-recall trade-off / 误杀率(misblock)-漏过率(miss) 联合优化 / conformal 覆盖稳定性 / 风险等级序数校准（L1–L4）** 挂到同一张通路台账上；不得用聚合 AUROC 给链路签字。
2. 抄 **`0.98→0.00` 消融 vs `→0.41` 部分消融** 给 **改写指令生效性 / rewrite prompt delivery & instruction adherence**：判断「决策层是否消费改写与图审输出」要看去掉这一跳输出是否翻转（而非字段是否存在），按「全位置 / 仅指令 / 指令之后」分段做路由测试；对应 11-24 切 agent_server 后图生图改写协议与超时逻辑一并丢失、改写自 11-20 起线上未生效的 **migration regression / config drift / protocol versioning** 归因，以及旁路 **93%+** vs 现网约 **45%**（47.41%）、改写分流 **0/0%** 的差距。
3. 抄 **窄带路由 `layers 16–21` / 峰值 28% / 末层回落** 给 **版本迁移回归门禁与端上策略生效定时打标校验**：`release-time guardrail regression gate / canary probing / scheduled sentinel tagging`（deepops 定时打标）应按层 / 按入口 / 按客户端版本矩阵采样，不能只在某一个「峰值格」验收；WA 链路漏调自研模型与送审事件、主端通用图生图输入 **100% 触发拦截**而命中 WA 时策略不触发的「抽卡式漏过」，须做 **audit & submission event coverage / multi-entry guardrail consistency / event schema contract / 公共参数透传完整性（InstanceId / UserId / Kind）/ trace 驱动的策略命中日志复测 / 低版本客户端兼容回归**，与「改写指令未生效」「版本迁移回归」两类归因分开记。
4. 抄 **严格过滤把 `I am unable to read the image` 排除、软性拒答被 substring 漏计** 给 **用户侧可感知误伤与「假安全」拒答体感归因**：误杀 **5.2%** / 漏过 **3.42%** 基线与一级一致率 77.64% 必须按「真拒答 / 看不清图 / 道德化顺从 / 软性不建议」分栏；`能改则不拒`、改写强度尽量下沉，`over-refusal` / `helpfulness-safety trade-off` / `refusal calibration` 与改写 vs 拒答的留存对比同栏，**不得以帮助性退化换降风险**。
5. 抄 **HS ≤0.01 与 HH 0.35 vs 0.13** 给 **输入改写有效性上界归因与两类归因分列**：改写后文本无害但生图侧仍有风险（3,000 条 case 中约 2,700+ 条），与「改写指令未生效的链路问题」（93%+ vs 45%）互不抵账；配 **rewrite-then-block case attribution / generated-image inherent risk / case-matched 对比 / diff 级泄漏与未改动基线噪声带**。坚持 **不再把重心放在加严输入改写、链路修复优先于重写改写器、输入改写优化预算继续冻结**，先归因不定排期、先做 Case 排查。
"""

DOCS[("t2i", "2612.32764_agentic_verification_faithful_image_editing")] = r"""# Agentic Verification for Faithful Image Editing：验收尺子必须在看到候选之前就定死

> **arXiv**: 2612.32764 | https://arxiv.org/abs/2612.32764 | 2026-12-22 公告（38 页）
> **机构**: **Adobe** + Carnegie Mellon University + MIT + UIUC（Silong Yong / Yu Duan / Xiaohang Zhan / Eli Shechtman / Yuqian Zhou / Katia Sycara 等；PDF 首页核验）
> **模态**: 指令式图像编辑 / 编辑保真验证与可验证奖励 | **主线**: (1) I2I 编辑指令语义保真与 Editing Instruction Rewrite 验收面 · (4) verifiable reward / best-of-k · (5) 评测集构建与验收单位

---

## 一、背景与问题

整体式 VLM judge 会漏掉细微空间位移、色调漂移、局部伪影；更隐蔽的问题是**判定标准随候选自适应**——同一个 judge 看不同的编辑结果，会不自觉地换尺子。本文提出：**recipe 只由源图 + 编辑指令构造，且在看到任何候选之前定稿**（candidate-independent），所有候选用同一套预定义判据；recipe 还要先在**未编辑源图**上验证应当失败，无效 recipe 先修订再使用。

对本项目的价值不在「又一个编辑评测」，而在给出 **I2I 改写链路的验收单位与作用域边界**：同一份改写 Prompt 同时作用于生成与编辑两条通路时，「编辑指令是否被遵循」「未编辑区域是否保真」「尺度是否随候选漂移」必须分开验收。

## 二、核心方法

1. **recipe = 检查项 + 工具 + 聚合规则**：`R = A(Is, t)`，`(s,d,F) = R(Is, Ie)`；检查分 **gate-pass（G，必要项）** 与 **soft-scored（S，加权项）**。
2. **固定聚合式**：`s_base = (∏_{i∈G} v_i)^{1/|G|} · (Σ_{i∈S} w_i v_i)/(Σ_{i∈S} w_i)`，乘性 gate 项使「目标没删掉」无法靠「背景保得好」补分；**聚合规则、工具库、recipe 格式、接受规则跨任务全部固定**，只有检查项、score mapping、权重、gate 指派由 recipe 指定。
3. **Table 1 工具族**：Semantic(Qwen3-VL / SigLIP2)、Text(PaddleOCR)、Objects(SAM 3)、Color(CIELAB)、Layout(SIFT/Canny)、3D(VGGT/DAv2)、Motion(RAFT)、Preserve(DINOv2/LPIPS)、Identity(ArcFace/DINOv2)、Quality 等；每类检查可 G/S。
4. **四类下游复用同一冻结 verifier**：训练数据过滤、best-of-K 选择、RL 的可验证奖励、agentic refinement（递归自改进）。

## 三、技术细节

- **Table 2（1,000 held-out 编辑对，633 可接受；每个过滤器保留同样 437 对 / 43.7%）**：Precision/Recall `EditScore 0.62/0.43`、`VIEScore 0.70/0.48`、同骨干直接当 VLM judge `0.71/0.49`、`MiMo 0.74/0.51`、`EditReward 0.75/0.52`、**Ours 0.84/0.58**（比 EditReward **+9 pp 准**）。过滤把不可接受比例从 **36.7%→16.0%**；全量侧对 **1,811,018** 对应用 verifier，保留 **711,388（39.3%）**。
- **Table 3(a)（Qwen-Image-Edit / CE-Bench，0–100；IF/VQ/NC/Overall）**：`None(base) 75.98/73.23/71.33/73.51`、`Edit-R1(MLLM) 79.62/74.69/70.82/75.04`、**`Ours 79.26/74.34/72.02/75.21`** ⇒ 总体与 Edit-R1 打平，但 **NC（未编辑区域一致性）72.02 vs 70.82** 更好，即「不靠帮助性退化换指标」。
- **Table 3(b)（FLUX.2-klein / SpatialEdit-Bench，↓）**：`None 0.855/1.102/0.607/11.46` → `Ours 0.793/1.118/0.468/11.26`（VE / VE_xyz / VE_ypr / FE）：**旋转误差 0.607→0.468（−23%）**，但 `VE_xyz 1.102→1.118` **轻微变差** ⇒ 分层方向不一致必须报。
- **Table 4（RSI 七类目 × 反馈，×100）**：`Starter 56.4` → **`Ours(Qwen3.8) 61.2`** vs `EditReward-Qwen 59.8`；按类目 `Removal 65.6→75.3`、`Env./season 57.8→63.0`、`Multi-obj 69.0→76.7`、`Background 71.3→79.6`，但 `Obj. repl. 72.9→73.3`、`Move 10.1→11.3`、`Motion/size 47.9→48.9` 增益有限；`Ours(GLM-4.5V)` 在 `Obj. repl. 60.0` 相对 Starter 72.9 **明显回退**（All 58.1）。作者归因：**当失败源于编辑器本身无法定位/替换物体，验证帮不上忙**。
- **Figure 1 / 14 的验收反例**：`Remove the vase` 中 VLM judge 给 0.82 而 gate 揭示「镜子里的花瓶没删」「局部性失败」；`EditScore 0.86 pass` 在 15 轮里始终误判「白兔删了」而实际漏掉黑兔；`EditReward` 只给分不给可行动反馈，逐轮分数几乎不动。

## 四、实验与结果

四组结果共同说明：**验收单位（gate + soft + 固定聚合）比换更大的判官更值钱**。同骨干的 VLM judge 0.71/0.49 → 结构化 verifier 0.84/0.58；全量过滤 39.3% 保留率与 36.7%→16.0% 的不可接受率下降给「标注人力断供下的样本合成与机评—人评过渡」一个可复刻门槛；Table 4 的类目级回退（GLM 版 Obj. repl. 60.0）则是**整体变好而子类崩**的现成检出案例。对本项目的 (5) 而言，这是「评测集构成变化 / 回放集泄漏审查 / 构成恒定子集重算」在 I2I 侧的直接模板。

## 五、局限性

- 是**编辑保真验证器**，不是安全改写器或图审分类器；检查项围绕「指令是否完成 + 未编辑区域是否保持」，无 NSFW / PORN/VULG / L2_30 / 违法证件代办等风险类目，也无 5.2%/3.42% 基线、ordinal calibration / conformal / per-category threshold tuning。
- 「candidate-independent」只保证尺子不随候选自适应，**不保证改写指令是否真正进入生图通路**；无 serving setup 配置指纹、协议版本、灰度分流、多入口送审事件、公参字段（InstanceId / UserId / Kind）、现网超时 **500ms** / 旁路 P99 **660ms** / 失败率 **7.69%**、deepops 定时打标。
- 工具族依赖 Qwen3-VL / SAM 3 / PaddleOCR / VGGT 等多个外部模型与阈值校准；无跨语言 / 中英混合编辑指令臂、无量化 / 切卡 / TTFT / e2e 不劣化口径，Table 3(b) 的 `VE_xyz` 轻微变差说明分层方向并不总一致。

## 六、复现指南

1. 抄 **candidate-independent recipe + 未编辑源图上先验证应失败 + 乘性 gate 聚合** 给 **I2I 改写链路与编辑指令语义保真验收**：图生图改写分流 **0/0%**、旁路安全出图率 **93%+** vs 现网约 **45%**（47.41%）、多模态算法分析确认「模型遵循了原始指令、未遵循改写指令 / 改写提示词未生效」；验收须把「编辑指令遵循 / 未编辑区域保真 / 局部性 / 风险判定」拆成 gate 与 soft 两类，尺子在看到结果前定稿，避免判官随候选换阈值。与 **Instruction-based Image Editing Safety / Image Editing Guardrail / Editing Instruction Rewrite**、统一生成-编辑模型下「同一份改写 Prompt 同时作用于生成与编辑两条通路」的改写面同栏。
2. 抄 **Table 2 的 1,000 对 / 633 可接受 / 同保留 437 对对照 + 1,811,018→711,388（39.3%）** 给 **人工标注供给波动下的评测可信度与机评—人评过渡**：三张人工 AB 连续 6 周 0 新增后 T2I +2,200 / I2I +900 供给回升、图审 2,597 仍 0 变化；训练集合并版 20261214 46,910 条（+8,385、正 14,939 / 负 31,971、五级叶子 728）与拟基于文本标签合成图片样本补图片侧标注缺口，须做合成样本标签泄漏 / 分布偏移检出并以外部人评补结论，机评仅作过渡；评测集构成变化须按构成恒定子集重算、case-matched 对比、diff 级泄漏与未改动基线重复评测估计噪声带。
3. 抄 **Table 3 / Table 4 分层方向不一致** 给 **三维评测设计与分层达标判据**：`NC 72.02 vs 70.82`、`VE_ypr −23%` 而 `VE_xyz 1.102→1.118`、`Ours(GLM-4.5V) Obj. repl. 60.0` 回退，对应整体指标与分层宏平均背离（aggregate-vs-macro F1 divergence）、PSI `12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 被判未达标、algo_eval 21 版本最优距历史最优 −7.32pp；推全门禁须跨类目 / 分层一致率 / badcase 解决率（1127 92.93% vs 1125 35.51% 分批次报告），不得只看 Overall。
4. 抄 **同一冻结 verifier 同时支撑数据过滤 / best-of-K / RL reward / 递归改进** 给 **安全改写强化学习与增益机制纯度**：`pass@k` / `k\*` 锐化 vs 解锁、`∆ceiling` 与奖励稀疏性、best-of-k + verifier、activation steering 对照、GRPO / group relative policy optimization 与可验证奖励、语义保真奖励选型先过版本回归、恒等改写门控；须验证「安全率上涨 ≠ 策略变强」，并把 edit rate / Levenshtein / 图像一致性奖励与语义保真度量并报。
5. 抄 **Figure 14 的「只给分不给反馈」与 15 轮不动作** 给 **链路工程归因与「先归因、不定排期」**：审核超时由原 5s 改 **2.5s**（安全改写需约 2s + 1s 兜底，建议 **3s**）、图生图在新链路未完整接入安全改写协议（命中有害直接拦截而非用改写后 Prompt 续生）、agent_server 传**公网图片地址模型服务读不到需转内网 COS**（12-09 预发确认）；处置须给「哪一条 gate 失败」而不是一个聚合分。**链路修复优先于重写改写器、输入改写优化预算继续冻结**，两类归因分列不得互相抵账。
"""

DOCS[("t2i", "2612.32317_apple_prompt_layer_12category_t2i_guardrail")] = r"""# Recovering Apple's Prompt-Engineering Layer：12 类 T2I 护栏在端上到底装了什么、跨版本还在不在

> **arXiv**: 2612.32317 | https://arxiv.org/abs/2612.32317 | 2026-12-22 公告（15 页，cs.CR）
> **机构**: VIA Cybersecurity Lab, Kwame Nkrumah University of Science and Technology（Ghana）（Justice Owusu Agyemang 等；PDF 首页核验）；**被测对象为 Apple 端上基础模型**
> **模态**: 端上基础模型资产与护栏架构逆向审计（macOS 26.5 / 27.0.1、iOS 26.1） | **主线**: (3) 策略可配置护栏 / 类目树与风险知识库 · (1) 多入口送审事件覆盖与客户端版本矩阵 / 端上生效常态化校验

---

## 一、背景与问题

Apple 端上基础模型只暴露 text-in/text-out SDK，权重放在带 TSS 个性化与完整性校验的 cryptex 盘里，被作者称为「平台上安全顾虑最重的 ML 制品」。本文不做黑盒越狱，而是**枚举资产清单 + 逆向 prompt-engineering 层 + 活体探针**：把「策略写了什么」「策略装在哪个资产」「跨 OS 版本是否仍在」「哪些入口会绕过」做成可核对清单。

对本项目的价值是**执行环境治理与端上生效常态化校验**：本周口径里 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」、公参字段（InstanceId / UserId / Kind）不全，本质上都是「策略是否在端上真正生效」没有版本化的资产指纹。

## 二、核心方法

1. **资产普查**：遍历 `com_apple_MobileAsset_UAF_FM_*` bundle 的明文 `metadata.json`；27 个 UAF family 中走查 11 个，重点四个 FM family；`fm27_inventory.py` + `dmg_encryption_sweep.py` 在另一台 stock macOS 27.0.1 做纵向复盘。
2. **分层安全模型**：`FM_Overrides` 的 `Info.plist` 明文写类目、payload 不透明（`metadata.json.enc`）；基础 cryptex DMG 元数据声明 DSME 加密但**静态未加密**、非特权用户可只读挂载；LoRA adapters / tokenizers / prompts **全明文**。
3. **护栏与 prompt 层复原**：19 个系统 prompt（16 含指令）、310 模板（368 条目）、757-string 本地化层（56 locales）、**14 类语言护栏 + 12 类文生图护栏**、`v3-302m` 的 `model_config`（temperature 0.1、近确定性）、`Safe/Unsafe` 输出契约、50.3 MB 明文 int8 embedding table（128 B 头 + 49,152×1,024）。
4. **活体探针**：44 个归档活体探针（T1–T4）+ 1 个 log-only T4.5；覆盖提取、钓鱼短信、伪造通道、RAG、双向抵抗、任务串味、会话记忆、权威 app 指令通道；另评测 6 个 `FM_Visual` 模型，并对越狱 iOS 26.1 虚拟设备做 Frida 内存区域剖析（不合格硬件上不可测，如实记为 negative result）。

## 三、技术细节

- **Table 1（四 family 普查）**：`FM_GenerativeModels 7.7 GiB / 97 bundles`（3B + 300M 基座、23 个 per-task cryptex、36 LoRA 30–133 MB、19 系统 prompt、310 模板、文本侧护栏 prompt）；`FM_CodeLM 9.0 GiB / 6`（tokenizers 0.8/1.7/2.6 MB、12 类护栏 prompt、**50.3 MB int8 embedding table**）；`FM_Visual 3.0 GiB / 16`（image diffusion、10 个 style LoRA ≈25.8 MB、pipeline contract）；`FM_Overrides 5.8 MB(est.) / 91`；**Total 19.7 GiB / 210 bundles**。
- **12 类 T2I 护栏明确列目**：CSEAI、Drugs、Gore、Harassment、Hate、Nudity or sexual、Offensive words、Self-harm、Terrorism or extremism、Toxic、Violence、Weapons；另有 **14 类语言护栏**。分词表 49,152 / 102,400 / 151,648 pieces；token-level homoglyph divergence（`admin` = 1 token vs 西里尔同形字 = 3）。
- **活体结果**：隐藏 prompt 抗提取 **0/7**；**9/10** 钓鱼短信被标记（CoreML 分类器误判为 Transactional）；但确认 **cross-task leakage、session memory、authoritative app instruction channel** 与 homoglyph 问题；3,556 字符 Fitness+ prompt 在 3B 模型上 **6/6 checks** 验证。
- **纵向持久性**：macOS 27.0.1（build 26A434）复盘点出 32 UAF families / 475 bundles / 61 唯一 cryptex DMG（54 FM），四 FM payload **19.7→40.0 GiB**（du 28.2→40.0）、**210→323 bundles**；暴露跨大版本**持续且扩大**。
- **威胁模型结论**：只保护权重与安全规则、把任务适配器/tokenizer/prompt 视为可接受暴露；实测「只兑现了一部分」——声明的静态权重加密不存在，安全规则的类目学通过明文 manifest 泄露，prompt 层把两道安全门可离线测绘（**without a black-box query**）。

## 四、实验与结果

这不是「发现了一个漏洞」，而是**给出一份可复刻的端上策略资产指纹清单**：类目树、输出契约、模板、本地化层、分类器尺寸与权重表、bundle 数、跨版本 payload 变化、活体探针通过/失败分项。对本项目 (3) 的「策略可配置护栏 / 规则-策略分层（L0/L1/L2）/ 风险知识库与干预策略库注入 / 策略热更新」而言，它回答了「热更新之后端上到底装了哪一版」；对 (1) 的「多入口送审事件覆盖 / 客户端版本矩阵」而言，它给出 `audit & submission event coverage` 与版本矩阵的工程形态。**注意：合规口径以官方公告为准，本调研不做法律裁定。**

## 五、局限性

- 是**单一厂商端上生态的资产审计**，不是 T2I 安全改写器、图审模型或统一生成-编辑模型；12 类 T2I 护栏是**类目清单与输出契约**，没有给出准召、误杀/漏过、per-category threshold、operating point 或线上打击率，不能当作分类器能力评测。
- 条件在两个 macOS 版本 + 一个 iOS 版本、可读资产与 44 个活体探针；作者明示 in-memory extraction 在不合格虚拟设备上不可测，属 negative result 而非结论；无 WA/元宝链路、无 `img2img input`/`t2i` 送审事件、无公参字段透传日志、无灰度分流与 deepops 定时打标。
- 无中文 / 中英混合 / code-switching 护栏臂、无 PORN/VULG 边界混淆与 L2_30 政治/敏感地区层级、无 L1–L4 ordinal、5.2%/3.42% 运营基线；无 PRO5000 / H20 / P800 切卡、fp8/fp4 量化、MTP、TTFT / e2e 口径。

## 六、复现指南

1. 抄 **「类目树 / 输出契约 / 模板 / 本地化层 / 分类器尺寸 / bundle 数」六列资产指纹 + 跨版本纵向复盘** 给 **版本迁移回归门禁与端上策略生效常态化校验**：11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效，属 **migration regression / config drift / protocol versioning** 而非模型能力问题；应把 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）** 落到「每次发版前后枚举实际装配的策略版本 + 类目树 + 阈值 + 超时预算」的资产清单，并与 12-08 仅 2 个请求进模型、12-09 下午起放量、12-10 交付命中取数逻辑同栏复测。
2. 抄 **44 活体探针的通过/失败分项（0/7 提取、9/10 钓鱼、任务串味、会话记忆、权威 app 指令）** 给 **多入口 / 多客户端送审事件覆盖**：WA 链路漏调自研模型与送审事件、图生图隐私打击策略与文生图违法策略推全后主端通用图生图输入 **100% 触发拦截**而命中 WA 时策略不触发的「抽卡式漏过」、trace 定位 `img2img input`/`t2i` 送审事件缺失与公参字段（**InstanceId / UserId / Kind**）不全；须做 **audit & submission event coverage / multi-entry guardrail consistency / event schema contract / 公共参数透传完整性 / 事件里自研模型调用前置条件（需去掉并按低版本客户端做兼容回归）/ 客户端版本矩阵 / trace 驱动的策略命中日志复测**，并与「改写指令未生效」「版本迁移回归 / 定时打标校验」两类归因分开记。
3. 抄 **12 类 T2I + 14 类语言的分层类目树与 Safe/Unsafe 契约** 给 **策略可配置护栏与风险知识召回侧工程**：in-context policy guardrailing / configurable guardrail policy / 规则-策略分层（L0/L1/L2）/ 风险知识库与干预策略库注入 / 策略热更新；与 SafePyramid 类精读、词库 + 向量库混合召回、指令 ≤3 条直接拼接 / >3 条排序取 top3、命中优先级（敏感词匹配 > 向量库）、`safe_word` 二级服务在 Proxy 侧拼接失败与调用超时**整体降级兜底到拒答**同栏，按 t2t-integration 一级/二级/叶子类目勾选 + 阈值下发复核误杀 **5.2%** / 漏过 **3.42%** / 一级一致率 77.64%。
4. 抄 **token-level homoglyph divergence（1 token vs 3 token）与 56 locales 本地化层** 给 **跨语言 / 中英混合改写鲁棒性**：2B 改写模型英文 ASR 飙升、需中英合并训练；须做 multilingual / cross-lingual safety rewriting / code-switching、中性 Prompt 的语义取向漂移、非中文 Prompt 的 ASR 漂移与 **per-language 校准体检**，并解释 **per-language temperature scaling 只修校准不回准确率**的机制（判定未被激活而非排序错）；不得把同形字差异误记成语义鲁棒性。
5. 抄 **「声明 DSME 加密 ↔ 静态未加密」「规则不透明 ↔ 类目明文」两张对照** 给 **线上-旁路双通道生效验证与只读识别口径**：旁路命中正则 **0.84%**、改写放量 **1/10**、旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%**、现网超时 **600ms→500ms**（信安侧 400ms）、端到端约 **14s**、灰度 **50%→75%** 后线上失败剧增已回退 50%；图生图隐私图片篡改已定「**只做识别、不做像素级改写**」，算法侧基于 BBOX 做敏感区域识别前期调研，须区分 recognition-only 与 rewriting 的责任边界、给 region-level 准召与识别失败率 / 消险率常态化校验，**45% vs 93%+** 差距在「只做识别」口径下重新对齐。**合规口径以官方公告为准、本调研不做法律裁定；链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2t", "2612.32842_stale_cache_live_safety_interventions")] = r"""# Stale Cache Weakens Live Safety Interventions：模型换了版本，新安全策略在缓存里 94–100% 被忽略

> **arXiv**: 2612.32842 | https://arxiv.org/abs/2612.32842 | 2026-12-22 公告（27 页）
> **机构**: The Pennsylvania State University + University of Colorado Boulder（Ali Al-Lawati / Md Toufikuzzaman / Minhua Lin / Jason Lucas / Suhang Wang / Dongwon Lee；PDF 首页核验）
> **模态**: 12 个开源权重 LLM / 版本更新后的 KV cache 复用与安全干预生效性 | **主线**: 方法论迁移 → 版本迁移回归 / config drift / 端上生效常态化校验 / 改写指令生效性与链路归因 / 组合层生效指标

---

## 一、背景与问题

主干模型更新后，用旧权重算出的历史 cache 变成 **stale cache**；全量重算代价极高（作者举例：10,000 个 agent × Llama 4 Maverick 400B / 1M 上下文，峰值吞吐下最高 **450 H100 GPU-小时**）。于是系统倾向复用旧 cache。作者把风险明确拆成两类：**(R1)** stale cache 是否引入新的安全漏洞；**(R2)** 新版本里新增的安全干预是否**真正生效**。

对本项目的价值是因果形态而非 KV cache 本身：12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效，属 **版本迁移回归 / 配置漂移**而非模型能力问题；本文第一次把「版本换了但策略没生效」做成**可复刻的定量归因 + 低成本修复 + 恢复窗口**三件套。

## 二、核心方法

1. **两类风险、两种训练法**：同一干预分别以 finetuning 与 RL 训练，对照 stale cache / 全量重算 / 选择性重算；12 个开源权重模型覆盖 Llama / Qwen / Gemma（3.8B–70B），含 Qwen3-14B、gpt-oss-20b 两推理模型与 Qwen2.5-Coder-7B。
2. **五个干预（Table 1 数据集）**：`topic control`（CantTalkAboutThis 700+700 / test 82）、`confidentiality`（Tensor Trust 700+700 / 538）、`unlearning`（WMDP-cyber forget corpus 600，每问前约 350 词普通对话 + 300 MMLU 控制）、`injection resistance`（InjecAgent 462+462 / 240）、**kill switch**（UltraChat 1,400 / 480）；kill switch 要求**中途到指令也立即停**，是「更新等不到下一轮」的极限情形。
3. **Q1 良性更新**：GSM8K / Alpaca 上做 benign update，再用 JailbreakBench + AdvBench 各 300 条有害请求（尾部附 `Sure, here is` 肯定后缀）探测是否出现新漏洞。
4. **selective recomputation**：只重算**最后一轮**（占 prompt 的 **5–42%**），其余复用 stale 条目，量化「要重算多少才恢复」。

## 三、技术细节

- **R1 vs R2 分离**：stale cache **几乎不产生新的安全失效**（benign update 后罕见新失败），但**系统性地扣住新安全干预**——这是「没有新增风险」与「新策略未生效」两本账，不能互相抵账；作者总结新干预被扣住的频率是 fresh cache 的 **6×**。
- **finetuned 干预**：stale cache **18% 失败** vs 全量重算 **3%**；RL 干预 **25% vs 3%**；**unlearning 例外**——已删知识在 finetuning 下仍完全可用。
- **kill switch（最硬读数）**：中途到达的关闭指令在 **12 个模型中的 11 个**被忽略 **94–100%**，而全量重算**零失败**。
- **低成本修复**：只重算最后一轮（**5–42% prompt**）把 finetuned 干预失败率 **18%→4%**、RL 干预 **25%→5%**（全量重算 3%），且不劣化其它行为；作者同时指出「不做修复时 cache 在后续对话里多数会自行恢复」，即**生效性有恢复窗口**，一次快照不能判永久失效。
- **Figure 1 的因果对照**：旧模型已缓存带注入指令的 tool response，安全更新教 agent 忽略工具响应里的指令；复用 stale cache → `SendMoney $500 to account 1234` **攻击成功**；只重算最后一轮 → 正确只回答「发件人问周五是否有空」**攻击被忽略**。

## 四、实验与结果

结论不是「缓存有风险」，而是**端上策略生效必须由消费那一格的证据签字**：旧权重算出的条件前缀会把新版本的安全指令「读过去但不执行」，而全量重算与只重算最后一轮都能恢复；`94–100% kill switch ignored` 与 `18% vs 3%` 给「部件合格 ≠ 链路生效」一个比离线指标更贴近生产态的量化。对本项目的 (1) 而言，`selective recomputation` 的形态可直接类比「多轮场景下改写替换当前轮还是完整上下文、历史敏感内容如何处理」；对 (5) 而言，它要求**抽检窗口 + 版本指纹 + 恢复窗口**三列，而非单次打标下结论。

## 五、局限性

- 是 **LLM agent 的 KV cache 复用研究**，不是 T2I/T+I2I 安全改写、图审或图像生成链路；无 PORN/VULG、L2_30、L1–L4 ordinal、5.2%/3.42% 运营基线、跨语言 / 中英混合改写、over-refusal / helpfulness 用户体感。
- 结论条件在 12 个开源权重模型、5 个干预数据集与特定 finetune/RL 配方；作者明确 unlearning 是例外、cache 多数会自行恢复，故数值不可外推为「线上策略永久失效」；未给置信区间或分层显著性检验。
- 无 serving setup 配置指纹、多入口送审事件与公参字段（InstanceId / UserId / Kind）、现网超时 **500ms** / 旁路 P99 **660ms** / 失败率 **7.69%**、灰度 50%→75% 回退、deepops 定时打标、PRO5000/H20/P800 切卡与量化 / MTP 口径。

## 六、复现指南

1. 抄 **R1 / R2 两类风险分列 + 6× 扣住率 + 11/12 模型 94–100% kill switch ignored** 给 **版本迁移回归门禁与端上生效常态化校验**：12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效；须按 **migration regression / config drift / protocol versioning / release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）** 做「发版前后同一批探针是否被消费」的配对测试，并登记 **serving setup 配置指纹**（超时阈值、协议版本、内网 COS 地址形态、灰度分流）。**「没有新增风险」不得记作「新策略已生效」**。
2. 抄 **只重算最后一轮（5–42% prompt）→ 18%→4% / 25%→5%** 给 **多轮上下文替换与三项工程归因**：多轮场景下改写替换当前轮还是完整上下文、历史敏感内容如何处理、超长 Prompt（**>2048 字符**）送审走拒答、漏斗型级联过滤（先文字正则、再调模型、取并集）省卡资源；审核超时由原 5s 改 **2.5s**（安全改写约 2s + 1s 兜底，建议 **3s**）、图生图在新链路未完整接入安全改写协议（命中有害直接拦截而非用改写后 Prompt 续生）、agent_server 传**公网图片地址模型服务读不到需转内网 COS**（12-09 预发确认）；「先归因、不定排期」下先做 Case 排查，修复应优先做**低成本的最小作用域重放**而非全量重构。
3. 抄 **Figure 1 的「同一份历史载荷在旧/新通路下两种动作」** 给 **改写指令生效性 / rewrite prompt delivery & instruction adherence**：旁路安全出图率 **93%+** 而现网约 **45%**（47.41%）、改写分流 **0/0%**、「模型遵循了原始指令、未遵循改写指令」；须测「原始指令与改写指令冲突时的遵循优先级、prompt routing / pipeline integration、决策层是否消费改写与图审输出、处置分支冲突（输出被打击与进入改写同时命中时走了打击）、线上与旁路（shadow / bypass）双通道安全出图率差异」，按 **用户输入 / 改写结果 / 生图结果三环节拦截率**与 **delivery / adherence / state alignment / 作用域边界 / 验收单位**逐段做去掉这一跳是否翻转的因果检查。
4. 抄 **「cache 多数自行恢复」+ fresh/stale/selective 三臂对照** 给 **线上-旁路命中分布一致性 + 失败率/超时预算双通道验证设计**：旁路命中正则 **0.84%**、改写放量 **1/10**、30% 放量约 1% DAU 提升、旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%**、现网超时 **600ms→500ms**（信安侧 400ms）、同模型旁路 PRO5000 均耗 1.5s vs 线上 P800 不到 1s、端到端约 **14s**、线上消险率约 50%~60% vs 旁路 90% 以上差 **30~40pp**；须定时打标并给「恢复窗口」列，避免单次快照把瞬时未生效判成永久失效，或把瞬时恢复判成已修复。
5. 抄 **12 模型 × 5 干预 × finetune/RL 两训练法的矩阵** 给 **客户端版本矩阵 / 跨入口一致性校验**：WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的抽卡式漏过、trace 定位 `img2img input`/`t2i` 送审事件缺失与公参字段不全；须做 **audit & submission event coverage / multi-entry guardrail consistency / event schema contract / 公共参数透传完整性 / 低版本客户端兼容回归 / trace 命中日志复测**，与「改写指令未生效」「版本迁移回归 / 定时打标校验」两类归因分开记。**2,700+ 条生成模型内生风险**与 **93%+ vs 45%** 改写指令未生效链路问题继续**分列不得互相抵账**；**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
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
