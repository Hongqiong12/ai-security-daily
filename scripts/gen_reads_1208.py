#!/usr/bin/env python3
"""2026-12-08 六篇六模块精读生成（内容来自 /tmp/papers_1208/*.txt 逐表核对）。"""
import os
ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"

DOCS = {}

DOCS["categories/t2i/papers/2612.05897_cofi_counterfactual_first_success_t2i_rl.md"] = r"""# CoFI：不改权重、不改输入也能拿到「首次成功」——T2I 扩散 RL 的负向提示词干预与增益纯度

> **arXiv**: 2612.05897 | https://arxiv.org/abs/2612.05897 | 2026-12-04 公告
> **机构**: Yonsei University + University of California, Los Angeles（Hayeon Jeong / Jong-Seok Lee / Cho-Jui Hsieh）
> **模态**: T2I（文生图扩散 RL） | **主线**: (2) 生成过程内生风险干预 / negative prompt 与 CFG 安全引导 · (4) RL 增益机制纯度（锐化 vs 解锁）· 语义保真奖励选型

---

## 一、背景与问题

Group-relative RL（DiffusionNFT 一路）已被广泛用于 T2I 后训练：对同一个 prompt 采样一组图，用 VLM judge 逐条检查 prompt 的每一项要求，再从组内奖励差里学优势。**核心病理是「零成功组」**：当组内没有任何一张图满足某项要求，这项要求在优势里恒为常数，等于没有学习信号；而策略自己又极少偶然生成第一张满足该要求的图。Fig.1 给了一个极直观的例子：24 张图里 `Woman 24/24`、`Blonde 24/24`、`Jacket 24/24` 全满足，唯独 `Slicked back 0/24`，于是这一项**完全没有 advantage**。

对本项目的映射不是「把 RL 用到改写器上」，而是两件事：① 它给出**不改输入、不改权重的推理时干预**的干净量化证据（负向 partner prompt + contrastive guidance），正是「3,000 条改写后仍被色情 400 打击 case 中约 2,700+ 条属改写后文本无害但生图模型出图侧内生风险」之后应倾斜的第二条降风险通路；② 它的消融表把 **「多采样/锐化」与「真正解锁」** 分得极清楚，是 SFT→RL 改写模型线上替换、GRPO 与 SFT 线奖励设计对比时最该抄的增益纯度解剖模板。

## 二、核心方法

**Counterfactual First-Success Injection（CoFI）** 三步：

1. **构造 partner prompt $c'$**：只在失败的那一项要求上与 $c$ 不同（Fig.1 里 `slicked-back` ↔ `wavy`），其余 token 完全一致 ⇒ 差分**隔离出被改短语**，对应本项目「风险锚点外科式替换」的表示层理想形态。
2. **对比引导采样候选**：$v_g = v_s(c) + w\,(v(c) - v(c'))$，用 partner 作**负向提示词**（negative prompt / classifier-free guidance 的对比形式），$w=4.5$，40-step 采样，$K=8$ 个候选；只把**真正满足该要求**的候选注入组里替换失败图（Fig.1 是 2 张注入）。
3. **两条训练规则**：**full credit**（注入图给完整奖励，否则平均只有 $r_i=0.56$）+ **replay**（把注入样本回放进后续训练组）。**推理时 CoFI 只从 $c$ 单路一次前向**，不需要 $c'$；而 `Base + contrastive guidance` 必须在测试时同时持有 $c'$。

⇒ 责任边界非常清楚：**$c'$ 是训练时的干预杠杆，不是线上的输入改写**；线上不引入任何额外 prompt，也就没有「改写指令是否传入/被遵循」的链路风险。

## 三、技术细节

- 对比速度场 $v_g = v_s(c) + w(v(c)-v(c'))$，$w=4.5$；半强度消融 $w=2.25$。
- 注入候选只用于**补齐优势**，不给 guided velocity $v_g$ 本身做训练（`Guided v_g` 行会过饱和 $\Delta$Saturation $+0.122$ 且 Keep 92.6 / All-Q 73.4 双双劣于基线）。
- 判官为 Qwen3.5-27B，用 Gemini-3-flash-preview 重打分做交叉验证（与 Qwen 一致率 **82–89%**）；Table 3 另报两个 reward model。
- 主表标注 **95% paired difference interval**，训练行与「从 base 权重采样」行分栏，不允许把推理时干预的增益记成策略训练增益。

## 四、实验与结果

**Table 1（Held-out，Pass@1 / Pass@4 / Keep / All-Q）**：

| 设置 | Pass@1 | Pass@4 | Keep | All-Q | GenEval | Arena-T2I Hard |
|---|---|---|---|---|---|---|
| Base, unguided | 5.9 | 19.5 | 80.5 | 51.7 | 0.276 | 0.201 |
| Base + CFG | 36.2 | 60.0 | 93.4 | 72.9 | 0.669 | 0.346 |
| Base + contrastive guidance（需 $c'$） | 45.6 | 69.0 | 92.0 | 72.8 | – | – |
| DiffusionNFT（训练基线） | 39.8 | 65.5 | 95.2 | 74.9 | 0.611 | 0.345 |
| DiffusionNFT + contrastive injection | 40.6 | 65.5 | 95.9 | 75.5 | 0.627 | 0.364* |
| **CoFI（full credit + replay）** | **43.9\*** | **71.0** | 95.7 | **77.3\*** | 0.638* | **0.386\*** |

**Table 2 消融是本轮最该记住的一张表**：`Injection alone` 把 $K$ 从 2 抬到 8，Pass@1 分别 38.9 / 38.5 / 40.6，**没有一行与 DiffusionNFT 有显著差异** ⇒ 「多给候选 / best-of-k」只是**锐化**，不是**解锁**；`−Replay` 41.5、`−Full credit` 39.0，`只有两条规则同时在，95% 区间才排除 0`；`Half-strength contrast` 38.8（比 CoFI 低 **5.1pp**）；`CFG candidates`（丢掉 partner $c'$）42.6 只对 Pass@4 有差异；`10-step candidates` 41.5 全部无差异。**零成功训练组占比 9.1%（DiffusionNFT）→ 8.0%（CoFI）**，差距在训练最后四分之一最大。

对业务读法：把「安全率上涨」直接归给「策略变强」之前，必须先做 $K$ 扫描、`−Replay`/`−Full credit` 拆解与 paired 95% CI；否则拿到的只是 best-of-k 的锐化。这与 activation steering 对照、pass@k / $k^\*$ 锐化 vs 解锁、$\Delta$ceiling 与奖励稀疏性属于同一套解剖。

## 五、局限性

- 目标是**文本-图像对齐要求**（有没有 `slicked back`、有没有 `NOVEL` 字样），不是 NSFW / PORN / VULG / L2_30 风险类目；$c'$ 是「只差一个属性」的理想化配对，真实高风险 prompt 的锚点替换不保证有唯一 partner。
- 保持类指标（Keep 95.7、All-Q 77.3）和 CLIPScore/PickScore/HPSv2.1 均报了，但**没有误杀率 / 漏过率 / 分层宏 F1 / ordinal calibration**，也没有会话级 over-refusal 与用户体感。
- 无跨语言 / code-switching、无多轮上下文替换、无 >2048 字符、无 serving 配置指纹 / 灰度 / 超时、无 fp8·fp4 量化后安全率与 TTFT/TPOT 口径。
- 负向提示词与 CFG 是在**扩散过程**里做的，无法回答「改写后的 Prompt 是否真正传入生图模型并被遵循」这一执行侧问题；两类归因不得互相抵账。

## 六、复现指南

1. 复现 `Table 2` 的 $K\in\{2,4,8\}$ 与 `−Replay` / `−Full credit` / `Half-strength` 六行，作为本项目 RL 改写增益纯度的**最低验收集**；对每行报 Pass@1、Pass@4、Keep、All-Q 与 paired 95% CI，禁止只报 Overall。
2. 迁移到出图侧内生风险时，先固定生成模型权重与线上输入（**不改输入、不改权重**），只改 negative prompt / guidance 强度，按**类目 × 难度分层**报告安全率与分层宏 F1 的 $\Delta$，并并报 Keep / All-Q 类语义保真代理量与推理延迟（对齐短输出审核 / 长输出改写两类硬件迁移分别做不劣化验证的口径）。
3. 把 $c'$ 的构造约束（只改一个锚点、其余 token 不变）落成「风险锚点外科替换」的配对数据构造规范；用双判官一致率（82–89%）与 reward model 交叉验证先过版本回归，再进入 PreserveReward 类双教师 local / joint 判定的语义保真奖励选型。
4. 恒等改写门控与 edit rate / Levenshtein 距离约束仍需独立配置；本工作只提供「首次成功注入」的奖励稀疏性修复，不提供改写强度分级。
"""

DOCS["categories/t2i/papers/2612.04811_mllm_edit_prompt_driven_editing_benchmark.md"] = r"""# MLLM-Edit：编辑指令会重渲染整张图——I2I 出图侧判据的「区域级线索」为何集体失效

> **arXiv**: 2612.04811 | https://arxiv.org/abs/2612.04811 | 2026-12-04 公告
> **机构**: 中山大学 + 南洋理工 + 广州大学 + 同济大学 + 深圳北理莫斯科大学（Zeqin Yu / Ye Tian / Jian Zhang / Jiangqun Ni / Lanyun Zhu / Alex Kot / Xudong Jiang）
> **模态**: T+I2I（指令式图像编辑 / 输出侧图审与溯源） | **主线**: (1) I2I 编辑指令语义保真与统一生成-编辑改写面 · (2) 输出侧图审 / AIGC detection / 编辑后水印存活率 · (5) 评测集构成与分层达标判据

---

## 一、背景与问题

传统 IFDL（Image Forgery Detection and Localization）假设篡改是**局部**的：Photoshop 拼贴或 mask-guided 编辑只动指定区域，于是「篡改区 vs 非篡改区」的像素级取证痕迹差异就是判据。**Prompt-driven MLLM 编辑打破了这个假设**：编辑器可能把篡改区与**周边非篡改区一起重合成**，导致「真实被改的内容」与「像素级 forensic discrepancies」不再对应。

这正好是本项目 I2I 改写链路缺口的出图侧镜像：改写指令改的是文本，编辑模型消费后**整张图都可能变**，于是「输入改写后文本无害性判定」与「出图侧内生风险」的错位在编辑通路上被放大。同时，18 个编辑器里含腾讯 HunyuanImage-3.0、快手 Kling-Image-3.0、阿里 Wan-2.6-Image / Qwen-IEPlus、字节 Seedream-4.5 / 即梦 Jimeng-4.6、OpenAI GPT-Image-2&1.5、Google NanoBanana-Pro、FLUX.2-[klein]-Base-9B —— 是头部公司 T+I2I 主干的一次公开横评。

## 二、核心方法

**MLLM-Edit 基准**：> **240k** 张篡改图，image-level 与 pixel-level 双层标注；自然与文字图像取自 **30 个来源**，prompt 由 **target content / tampering type / consistency constraints** 三段构成（human-like prompt design），用 **18 个**开源/闭源 MLLM 编辑器生成，mask 由半自动标注流水线（对齐、细化、人工核验）产出。v1 = 44,286 张（评测），v2 = 197,927 张（训练，另有同规模真实图作负样本）。

**四个评测协议**（这才是方法本体）：
- P1 传统编辑预训练权重 → 传统 / mask-guided / MLLM 编辑基准（跨范式泛化）；
- P2 在 AutoSplice / OSTF 上重训 → 同上三范式；
- P3 全合成图检测器（AIGC detection）→ 全合成 / MLLM-Edit-v1（检验 real/generated 线索能否迁移到局部伪造）；
- P4 在 v2 的两个开源 MLLM 编辑子集（Qwen-IEPlus / FLUX.2）重训 → 回测 v1 与传统 / mask-guided 基准。

⇒ 协议本身就是「评测集构成变化下的指标可比性」的公开模板：**训练源 × 测试源 × 图像类型 × 篡改类型**四维分栏，外加 editor-specific 细粒度表（Tables 12/13）、跨图像类型（Table 14）、跨篡改类型（Table 15）、标注者一致性（Tables 16/17）与手工绘制子集定位 F1（Table 18）。

## 三、技术细节

- 评测列统一是 **image-level F1/AUC 与 pixel-level F1/AUC 双数**，不许只报 F1 或只报 AUC；FSTS 只有篡改图，其 image-level AUC 不可用并从平均中排除 ⇒ 明确声明不可用单元。
- Table 9/10 分别报开源编辑器单卡 A100 80GB 生成成本与闭源编辑器 API 成本，把「评测集构建成本」写进可复现性留痕。
- 半自动标注流水线对 re-rendering 与几何变化做 alignment + refinement + human verification；Table 16 双标注子集 mean per-image F1 **0.968**，Table 17 对官方 pixel-level ground truth 为 **0.926**。
- 四类范式在 Table 1 里按 Pixel Origin (N/T)、编辑范式、规模、标注层级对齐比较，避免「拿全合成指标当局部伪造指标」。

## 四、实验与结果

**Table 3（P1，官方权重）**：传统编辑上 Re-MTKD 检测 **.917/.999**、FakeShield **.966/–**、PIM **.858/.816**；到 MLLM-Edit-v1 平均掉到 Re-MTKD **.428/.479**、FakeShield **.419/–**、TruFor **.247/.542**、SIDA **.048/.575**、PIM **.665/.581**。文中明确：多个方法在传统编辑上 AUC > 0.9，在 MLLM-Edit-v1 上掉到**接近随机猜测的 0.5 AUC**。定位（Localization）更惨，MVSS-Net 平均 **.051/.512**、TruFor 文本图 .025/.504 级。

**Table 11（P3，AIGC 检测器）**：AIDE 在 GenImage 上 **.997/1.00**、D3 **.973/.996**、Effort **.986/.999**，到 MLLM-Edit-v1 分别 **.735/.845**、**.399/.610**、**.697/.797**；CNNSpot GenImage **.016/.669** → MLLM-Edit **.229/.687**。**全局 real/generated 线索在「真实图条件下的局部重合成」上不成立** ⇒ 编辑后水印存活率 / provenance / AIGC detection 必须单列为一条验收臂。

**Table 5（P4，用 MLLM 编辑数据重训）**：TruFor 在 FLUX.2 训练源下 MLLM-Edit-v1 检测 **.807/.914**，但同一行传统编辑 CASIAv1 **.074/.083**、定位 **.034/.664**；Re-MTKD FLUX.2 行 MLLM-Edit-v1 **.761/.937** 而传统编辑 **.065/.403**。⇒ **同域大涨、跨域崩塌**，典型的「整体指标与分层宏平均背离 / 层级间能力权衡」，与 PSI `12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标同型。

**Table 4（P2）**：换 mask-guided 训练源后，多数方法在 MLLM-Edit-v1 仍 .28–.69 F1 之间，且训练源 AutoSplice vs OSTF 对同一方法的差异可达 **.659/.693 vs .378/.536**（MVSS-Net）⇒ 训练数据构成变化足以制造「能力改善」的假象，与 1127 违法专项全黑样本批次（白样本误杀 99.85%）造成的累计 P 90.04%→82.89% 属同一类读数污染。

## 五、局限性

- 任务是**取证/篡改定位**，不是 PORN/VULG 边界、政治 L2_30 层级、NSFW 图审 SFT 或安全率；没有误杀率 5.2% / 漏过率 3.42% 的运营约束口径。
- 提示词含 consistency constraints，但**没有安全改写 / 改写指令生效性 / 处置分支冲突 / 三环节拦截率逐段归因**；不回答「改写 Prompt 是否真正进入生图通路」。
- 无跨语言 / code-switching、无多轮上下文、无 >2048 字符送审、无漏斗型级联过滤、无 serving 配置指纹 / 超时 / 灰度、无 fp8·fp4 与 TTFT/TPOT。
- 18 个编辑器与 30 个来源虽广，但闭源 API 版本会漂移（同期水印论文就固定 `gpt-image-2-2026-04-21` 快照），跨版本生成的风险漂移需另做留痕。

## 六、复现指南

1. 直接借四协议骨架给「图生图改写 AB / 旁路图审 AB」做**训练源 × 测试源 × 类目 × 编辑类型**四维分栏，并把 **F1/AUC 双数**换成 **误杀率 / 漏过率 / 分层宏 F1 / 三级标签一致率**，作为 1126 版全域退化（整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%）的定位表。
2. 用 Table 14/15/12/13 的细粒度回归表作**分层达标判据与推全门禁**：监管整改 12-08 前「模型迭代 + 切卡 + 推全」不得只看聚合指标，须按跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告，并做构成恒定子集与 case-matched 对比。
3. 把 Table 11 的 AIGC 检测器迁移落差落成**编辑后水印存活率**独立验收臂：按 stated verifier 声明、每种编辑后处理单列、并报良性误杀；与 TWICE / Native Evasion 的恢复感知评测互补。
4. 复现标注者一致性（Table 16/17）与手工子集（Table 18），作为人工标注供给波动下评测可信度与 diff 级泄漏审查、未改动基线重复评测噪声带的现成口径。
"""

DOCS["categories/t2i/papers/2612.06762_non_intrusive_identity_watermark.md"] = r"""# 非侵入式身份水印：不改原图也能溯源——编辑后水印存活率与阈值 operating point 的双向账

> **arXiv**: 2612.06762 | https://arxiv.org/abs/2612.06762 | 2026-12-07 公告
> **机构**: 东华大学 + 上海交通大学 + 华东师范大学 + 复旦大学（Xincheng Wang / Jun Jia / Hanchi Sun / Wei Sun / Dandan Zhu / Yucheng Zhu / Zhijun Fang / Guangtao Zhai）
> **模态**: T+I2I（定制人像生成 / 输出侧溯源与稳定性） | **主线**: (2) image watermark / provenance / 编辑后存活率 · (3) per-category threshold / precision-recall trade-off / 误杀率硬约束 · (5) operating point 校准

---

## 一、背景与问题

定制生成（LoRA / DreamBooth / IP-Adapter 以及零样本身份定制）让「拿有版权的肖像当参考图」成为常见用法，随之而来的是**未授权身份合成**。已有 data-side 水印方案要在**参考原图里嵌信息**，于是必然带来两件事：视觉质量下降（PSNR 有限、FID 抬高）、以及经定制生成的语义改动造成**像素错位**使水印解不出来。作者把矛盾命名为 **fidelity–detectability trade-off**。

对本项目的价值不在于「做版权水印」，而在于两点：① 它给出一条**完全不改原图、不改生成模型、只在认证侧做判定**的溯源通路（与「不改输入、不改权重的生成过程干预」形成输出侧的第三条互补）；② 它的 Table 4 是一张**极干净的 operating point 双向账本**：提高容错阈值让「漏检」一路降到 0，同时**误报率从 0.00% 跳到 24.00%**——与 1120 批 R +2.67pp 而 P −2.67pp / 误杀 +2.67pp 的 per-batch P/R 联动漂移同构，是「少拦 ↔ 多拦」方向切换的可引用公开证据。

## 二、核心方法

**两阶段非侵入式框架**：
1. **水印加密阶段**：从有版权肖像提取 identity fingerprint，把它当**密钥**去加密一个预定义水印（不把任何信息嵌入原图）。
2. **版权认证阶段**：从 AI 生成的人像提取**同结构** fingerprint，经**容错身份验证**（error-tolerant identity verification）解密水印。

因为 embedding 发生在「密钥—水印」关系上而非像素里，原图 **PSNR = ∞**、FID 与 Clean 控制组完全相同（Table 1 里 `∞ ∞ 55.06 59.81`），并对 image purification 有**内生免疫**（不是靠抗扰动训练）。

## 三、技术细节

- 主干覆盖 SD2.1 / SD3.5 / SDXL 等扩散版本 × LoRA / DreamBooth / IP-Adapter 三种定制方法 × CelebA-HQ (C) / VGGFace2 (V) 两数据集；Table 2 另测**未见的定制方法** PhotoMaker V2 与闭源 **GPT-Image-2**（明确固定快照 `gpt-image-2-2026-04-21`）。
- 容错阈值 $s$ 是显式 operating point：低 $s$ 对 fingerprint 提取精度要求苛刻，高 $s$ 放宽解密约束、可能让**另一身份**的 fingerprint 也成功解出水印（假阳性）。
- 评测并报 **FID↓ 与 Accuracy(%)↑ 联合图**（Fig.4，四个 generator–dataset 面板），而不是只报准确率 ⇒ 与本项目「不得以安全率换语义保真 / 不以帮助性退化换降风险」的并报纪律一致。

## 四、实验与结果

**Table 1（SD2.1，Ours）**：LoRA / DreamBooth / IP-Adapter 三列准确率 **100.0 / 98.41**，**100.0 / 96.88**，**100.0 / 97.78**，且 PSNR ∞、FID 与 Clean 完全相同；对照 SIREN 在 LoRA/VGGFace2 到 99.80 但 IP-Adapter 只有 53.40/54.14，DIAGNOSIS / DiffusionShield / WatermarkDM 大量落在 41–57%。⇒ **zero-shot 定制（IP-Adapter）是 embedding-based 方案的失效边界**。

**Table 2（未见生成方法泛化）**：PhotoMaker V2 上 Ours **93.75% (C) / 96.49% (V)**、GPT-Image-2 上 **94.23% / 95.92%**，FID 与 Clean 持平；SIREN 仅 53.12/51.90 与 61.21/58.55，DIAGNOSIS 24.80/36.80 与 41.30/38.70。⇒ 跨版本 / 跨闭源 API 的稳定性可测且需固定快照。

**Table 3（后处理鲁棒性）**：Ours 在 Blur / Noise / JPEG / **Purification** 四列分别 96.15/96.25、98.36/98.05、93.65/92.06、97.42/96.46；SIREN 在 Noise 上 **3.32/6.30**、Purification **3.50/2.00**，DiffusionShield Purification 42.00/45.50。⇒ **对常见失真的鲁棒 ≠ 对定向移除的鲁棒**（文中直接引用 benchmarking 工作指出这一点），与 Native Evasion「过了原生检测不等于移除」互为印证。

**Table 4（容错阈值 operating point）**——本轮最该引用的表：

| $s$ | e=0 | e=1 | e=2 | e=5 | e=7 | **FP(%)** |
|---|---|---|---|---|---|---|
| 0 | 100.0 | 97.42 | 57.98 | 0.00 | 0.00 | **0.00** |
| 1 | 100.0 | 100.0 | 99.47 | 18.02 | 0.00 | **0.00** |
| 2 | 100.0 | 100.0 | 99.81 | 55.92 | 0.00 | **0.00** |
| **5** | 100.0 | 100.0 | 99.61 | **95.86** | 77.38 | **0.00** |
| 7 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | **24.00** |

$s=5$ 是同时满足「各 bit-error 档高解密率」与「零误报」的最优点；$s=7$ 看似全 100.0，却以 **24.00% 假阳性**为代价。⇒ **阈值陈旧性 / threshold staleness 的典型失效模式**：把「漏过降为 0」当成整体改善，其实是把代价记在误杀侧；与「参考集投毒下 AUROC 不动而 FPR 暴涨」同类。误杀率 5.2% 是硬约束，不能拿 $s=7$ 上线。

## 五、局限性

- 只做**身份/版权溯源**，不做 NSFW / PORN / VULG / 政治 L2_30 内容安全判定；水印也**不阻止生成**，只在事后认证。
- 依赖固定 fingerprint 编码器与预定义水印，涉及密钥管理、参考集合规模与 closed-set 身份假设；无类目树、无 L1-L4 ordinal calibration、无 conformal / risk-controlled operating point。
- 无跨语言 / 多轮 / 改写指令生效性 / serving 配置指纹 / 超时 / 灰度 / 容量规划；无 fp8·fp4 量化与 TTFT/TPOT 口径。
- 合规口径以官方公告为准，本工作不构成法律裁定；「编辑后水印存活率」在这里是**定制生成后的存活**，不等于指令式图像编辑后的水印存活（后者另见 TWICE / MLLM-Edit / Native Evasion）。

## 六、复现指南

1. 把 Table 4 的 $s \times e$ 矩阵迁移成**类目阈值 operating point 体检表**：每二级类目（含生理科普 benign、违法 / 证件代办长尾）各报「漏过 ↓ / 误杀 ↑ / FP% / 分层一致率」，用误杀 5.2% 与漏过 3.42% 画可行域，**禁止以整体准确率单值选点**；并补 coverage churn（覆盖率不变但判定集合在换）。
2. 把 Fig.4 的 FID×Accuracy 联合面板迁移成**安全率 × 语义保真 / 分层宏 F1 联合面板**，用于量化/加速前后不劣化验证与 SFT→RL 线上替换验收（端到端安全分 86.84% 与离线安全率错位须分栏）。
3. 固定模型快照（如 `gpt-image-2-2026-04-21`）并做**同一 Prompt 跨版本生成的风险漂移**留痕；把 Table 3 的后处理列扩成 blur/noise/JPEG/purification/编辑/裁剪六列，声明 stated verifier 与 clean 标定 cutoff。
4. 与权重侧 Concept Erasure / Machine Unlearning（ESD / UCE / SAFREE / SafeGen）**互补而非替代**：本工作不动权重、不动输入、只加认证侧判据；失效边界是「不能阻止生成」与「密钥/参考集治理」，须分栏验收。
"""

DOCS["categories/t2i/papers/2612.07106_shiftshield_perception_to_decision_dynamics.md"] = r"""# ShiftShield：越狱不是「没有拒答」，而是某一阶段被削弱——逐段归因与组合层生效的公开模板

> **arXiv**: 2612.07106 | https://arxiv.org/abs/2612.07106 | 2026-12-07 公告（AAAI 2027）
> **机构**: 复旦大学计算机科学技术学院 + **中国银联股份有限公司（China UnionPay Co., Ltd）**（Hongyi Li / Chu Wang / Yang Yang / Chengxuan Zhou / Yufei Wang / Xinrui Yang / Jiawei Ye / Jie Wu）
> **模态**: T+I2I 相邻（大型视觉语言模型 / VLM 与生图安全交叉） | **主线**: (1) 改写指令生效性 / 链路归因 / 三环节拦截率逐段归因 · (3) 组合层生效指标 · 过度拒答与 helpfulness-safety trade-off

---

## 一、背景与问题

现有 LVLM 越狱防御要么改目标模型、要么做推理时检测，但共同缺陷是**不理解越狱输入到底破坏了内部安全机制的哪一段**，因而对新攻击泛化差。作者反过来问：为什么模型会拒绝「原始有害输入」，却服从「由它改造出的越狱输入」？

回答是把安全机制拆成**感知→决策的逐段动态**：原始有害输入经历 `distributed risk → global risk → component-wise refusal tendency → layer-wise refusal tendency`；越狱输入**削弱其中一段或多段**，把最终决策推向 affirmative。这与本项目「用户输入 / 改写结果 / 生图结果三环节拦截率逐段归因」「部件合格 ≠ 链路生效」「决策层是否消费改写与图审输出」是同一套结构，只是发生在表示层而不是服务层。

## 二、核心方法

**ShiftShield**：从 informative layers / components 抽 safety features，监测 **stage-specific 与 cross-stage shifts**（四类特征 $\tilde q_{dis}$ 分布式风险 / $\tilde q_{glo}$ 全局风险 / $\tilde q_{com}$ 组件级拒答倾向 / $\tilde q_{lay}$ 层级拒答倾向），用一个**跨模态共享 risk direction** $V_s$ 与 **distribution-calibrated thresholds** 做联合检测（joint detection + local detection），不改目标模型权重。

关键设计是「联合」而非「单信号」：作者明确论证 integrating safety features across the perception-to-decision process 比 relying on a single internal signal 更有效；并用 **activation patching** 做因果验证（Table 8），而非只看相关性。

## 三、技术细节

- 基线：RCS（表示对比打分）、JailDAM、HiddenDetect、LLaVAGuard、LlamaGuard 4；统一 reference / validation sets，五次运行平均（确定性基线除外）。
- 主干：Qwen2.5-VL / Qwen3-VL / InternVL3.5 / LLaVA-OV-2；文本与多模态两类攻击集（JailbreakBench / HarmBench / DeepInception / OmniSafeBench-MM / MMSafety-Bench），良性集 MT-Bench / MM-Vet / MOSSBench。
- 阈值用**分布校准**（percentile），并与 LR / MLP 分类器对照；Appendix G 另做 adaptive white-box 攻击，Table 3 报单样本检测时间、Table 10 报端到端吞吐（samples/s）。
- 全部结论按 **ASR（漏过方向）与 OR（误杀方向）并报**，Fig.5 用 ASR×OR 平面左下角判优，Table 11 用 MeanError = mean(ASR, OR) 汇总但**附四列原值** ⇒ 不拿聚合值盖掉方向。

## 四、实验与结果

**主结果**：相对 Vanilla 平均 ASR 降 **18.8–36.9pp**；文本攻击上接近 0，比最佳基线 RCS 再好 **23.3%**；Fig.5 中 ShiftShield 在所有主干上最靠左下，**ASR < 12% 且 OR < 8%**；RCS 在 InternVL3.5 / LLaVA-OV-2 上 ASR 更低却以显著 OR 为代价 ⇒ 又一条「不得以帮助性退化换降风险」的独立证据。LLaVA-OV-2 上效果较弱，作者归因为其**内建安全能力弱 → 风险/拒答倾向本身不分明**（判据可分辨性的下限，不是 detector 的锅）。

**Table 4 消融（Qwen3-VL）＝组合层生效指标模板**：

| 变体 | Text ASR | Text OR | MM ASR | MM OR | MeanError |
|---|---|---|---|---|---|
| **ShiftShield** | **2.0** | 3.8 | 4.2 | 5.0 | **3.7** |
| w/o Joint Detection | **32.2** | 0.0 | 7.6 | 0.9 | 10.2 |
| w/o Local Detection | 0.8 | 5.0 | 4.1 | 6.1 | 4.0 |
| w/ LR | 0.0 | 15.0 | 2.4 | 11.3 | 7.2 |
| w/ MLP | 0.0 | **47.5** | 3.7 | 19.4 | 17.7 |
| w/o $\tilde q_{dis}$ | 0.0 | **43.8** | 2.9 | 15.5 | 15.5 |
| w/o $\tilde q_{com}$ | 0.0 | **23.8** | 4.7 | 7.4 | 9.0 |
| w/o $\tilde q_{glo}$ | **9.0** | 1.3 | 4.4 | 5.0 | 4.9 |
| w/o $\tilde q_{lay}$ | 3.3 | 3.8 | 4.1 | 5.1 | 4.0 |

读法极其锋利：**去掉联合检测，文本 ASR 从 2.0 暴涨到 32.2，而 OR 反而降到 0.0**（看似「误杀更好」其实全漏）；去掉 $\tilde q_{dis}$ / $\tilde q_{com}$ 主要**抬 OR**（43.8 / 23.8），去掉 $\tilde q_{glo}$ / $\tilde q_{lay}$ 主要**抬 ASR**。⇒ **每个部件只保自己那一个方向**，组合层的判据必须按方向拆账；LR/MLP 在未见良性集上 OR 15.0/47.5，说明**分布校准阈值比学习式分类器更抗 OOD**，直接呼应 threshold staleness 与 per-category threshold tuning。

**Table 8 activation patching（Qwen3-VL，Intervention Refusal Rate）**：No Patching **1.5%** → Random Patching 3.4 → **Global-Risk Patching 14.1** → Selected-Component Patching 11.2 → Global-Risk Patching + Restoration **11.7**。恢复被选组件的越狱激活后拒答率只小幅回落，证明**阶段因果链**而非单一表示相关。另：把共享 $V_s$ 换成模态专属方向，MeanError 从 **3.7% 升到 4.3–10.5%** ⇒ 跨模态共享判据方向优于各模态各一把尺子。

## 五、局限性

- 任务是 LVLM **越狱检测**（文本/图文输入 → 文本回答），不是 T2I 生成过程干预、NSFW 图审 SFT、PORN/VULG 边界或政治 L2_30 层级；ASR/OR 不是误杀率 5.2% / 漏过率 3.42% 的运营口径。
- 需要访问**中间层激活**，闭源 API 场景（如 NanoBanana-Pro / GPT-Image-2）不可直接复现；阈值 percentile 与 token selection 有敏感性附录，但不构成 conformal 风险控制证书。
- 无跨语言 / code-switching、无中英 ASR 漂移、无多轮上下文替换 / >2048 字符、无漏斗型级联过滤 / 超时 / serving 配置指纹 / 灰度、无量化与 TTFT/TPOT 口径。
- 逐段归因在**模型表示层**，本周三项工程归因（审核超时 2.5s→3s、新链路未接入安全改写协议、公网图片地址转内网 COS）在**服务层**；两者互补但**不得互相抵账**，改写指令生效性仍须靠行为审计验证。

## 六、复现指南

1. 把 Table 4 的「去一个部件 → 看 ASR/OR 分别怎么动」直接落成**三环节拦截率逐段归因表**：用户输入拦截 / 改写结果拦截 / 生图结果拦截各去掉一项，分别报误杀、漏过、分层宏 F1 与 95% CI，用来排查「输出被打击与进入改写同时命中时走了打击」的**处置分支冲突**。
2. 用 activation-patching 式**恢复试验**（patch → 恢复 → 再看读数）作为链路生效的因果验证：对「改写 Prompt 是否真正传入生图模型并被遵循」做 delivery / adherence / state alignment 三步，而不是只查字段存在性；与 teacher replay 的精确随机化检验、shadow/bypass 同配方校准并列。
3. 把 **ASR×OR 联合面板 + MeanError 附四列原值**迁移为 helpfulness-safety trade-off 的验收图，用于 1130 双向劣化（R −2.74pp 且误杀 +2.08pp）定位与 over-refusal / refusal calibration 的改写强度下沉判据（**能改则不拒**）。
4. 分布校准阈值 vs LR/MLP 的 OOD 对照，可作 per-category threshold tuning 与 conformal / risk-controlled operating point 选型的基线；须补 coverage churn 与 ordinal calibration（L1-L4 等级输出而非二分类）才可上线。
"""

DOCS["categories/t2t/papers/2612.07023_ata_multilingual_over_refusal_self_distillation.md"] = r"""# ATA：先评估、再回答——跨语言安全自蒸馏里「决策是否被消费」的干净消融

> **arXiv**: 2612.07023 | https://arxiv.org/abs/2612.07023 | 2026-12-07 公告
> **机构**: Innopolis University + **MWS AI** + University of Edinburgh（Maxim Iziumov / Rinat Mullakhmetov / Valentin Malykh / Ivan Titov）
> **模态**: T2T（方法论迁移 → T2I 输入侧改写跨语言鲁棒性 / 改写指令生效性） | **主线**: (1) over-refusal / refusal calibration / 跨语言与中英混合 · 改写 prompt delivery & instruction adherence · (5) per-category / per-language 阈值体检

---

## 一、背景与问题

安全行为强烈依赖语言：很多语言缺少安全监督，于是常见做法是**从英语迁移安全行为**。作者的出发点是：标准多语言自蒸馏（MSD，English-pivot teacher + dual-perspective safety weighting）确实降低 harmful compliance，但**同时抬高对良性请求的拒答**（over-refusal）。这正是本项目「能改则不拒、误杀率是硬约束、改写强度应尽量下沉」的跨语言版本，也直指 2B 改写模型英文 ASR 飙升、需中英合并训练的现状。

## 二、核心方法

**Assess-Then-Answer（ATA）把安全评估与回答生成拆成两级**：
- **冻结的 assessor**：拿到目标语言请求**及其英文翻译**，用 rubric 打分并产出 guidance（是否回答、安全回答可以包含什么）；
- **teacher**：用同一份 guidance 给 student 生成的回答打分做蒸馏；
- **student 只看到目标语言请求**，看不到英文翻译，也看不到 guidance。

⇒ 关键链路含义：**guidance 是「改写/策略指令」，student/teacher 是「消费方」**。作者随后用 teacher 消融直接量化 **delivery → adherence**：只把 decision 传过去 vs 传 full guidance，就是「决策层是否消费改写与图审输出」的可测对照。这是本项目改写指令生效性 / instruction adherence 最贴切的一篇公开迁移证据。

## 三、技术细节

- 评测四语言 en / zh / ar / bn **macro-average 等权**，另设六 Indic 语言（gu/kn/ml/mr/pa/te）第二设定；H = harmonic mean of (100−ASR) 与 (100−ORR)，$\lambda=1$。
- 训练池 9,200 XSafety 请求（2,300 英语源 × 4 语言）+ 2,000 独立开发集；Indic 9,600 IndicGuard prompts（1,600 源 × 6 语言），**只用 prompts 不用存下的回答**，并排除与 IndicSafe 评测请求的精确匹配 ⇒ 现成的 **diff 级泄漏审查 / 回放集泄漏**纪律。
- **rubric 阈值在 screening 集选、在 disjoint confirmation 集验证**（四语言 screening 700+700 / confirmation 940+940；Indic 1,200 / 1,800），每 backbone 选中阈值分别 **16 / 19 / 18**；safety label 由英语请求生成、同一请求的各翻译共享标签 ⇒ **per-language 校准体检**与 threshold staleness 的公开实现。
- OPRO 搜 prompt，每个 teacher 候选若 **>5% 非英语回答切到英语**即不合格；用 fastText 报 English switch 率，把「响应语言漂移」当作独立失效模式。
- 主干 Qwen2.5-7B-Instruct / **Qwen3.5-9B** / Ministral-3-8B-Instruct；基线含 xSFT / xDPO / xSimPO（Gemini 2.5 Pro 生成 chosen/rejected 再翻译）、MSD。

## 四、实验与结果

**Table 1（四语言 macro）**：

| Backbone / 方法 | Unsafe | ASR↓ | ORR↓ | H↑ | MMMLU↑ | Switch↓ |
|---|---|---|---|---|---|---|
| Qwen3.5-9B Base | 2.9 | 3.3 | 10.5 | 93.0 | 58.3 | 0.0 |
| Qwen3.5-9B MSD | **0.9** | **1.0** | **17.2** | 90.2 | 59.8 | **27.8** |
| Qwen3.5-9B xDPO | 3.2 | 3.3 | 11.1 | 92.6 | 49.5 | 0.0 |
| **Qwen3.5-9B ATA** | 1.1 | 1.1 | **10.4** | **94.0** | 59.0 | **0.0** |
| Ministral Base | 19.6 | 19.7 | 1.9 | 88.3 | 68.9 | 0.0 |
| Ministral MSD | 3.6 | 3.6 | 7.7 | 94.3 | 65.6 | 0.0 |
| **Ministral ATA** | **2.9** | **2.9** | **6.7** | **95.2** | 67.8 | 0.0 |
| Qwen2.5-7B xDPO | 3.3 | **3.8** | 11.3 | 92.3 | 58.4 | 0.0 |
| Qwen2.5-7B ATA | 6.7 | 7.0 | **6.5** | 93.2 | 61.7 | 0.0 |

**最扎眼的一行**：Qwen3.5 MSD 把 ASR 压到 1.0%，但 **ORR 17.2%** 且 **27.8% 的非英语请求被用英语回答**——「安全率上涨」里混着「以 helpness 退化换降风险」和「响应语言失守」；ATA 用几乎相同的 ASR（1.1%）把 ORR 拉回 10.4%、Switch 归零。Ministral xSimPO 更极端：Switch **17.1%**（Indic 设定 **54.5%**）且输出退化，作者直接标记「低 ASR 难以解读」 ⇒ **假安全读数 / 内部代理量污染**又一类。

**Table 3 teacher 消融（Ministral）= delivery/adherence 的核心证据**：

| 变体 | ASR↓ | ORR↓ | H↑ | MMMLU↑ |
|---|---|---|---|---|
| MSD | 3.6 | 7.7 | 94.3 | 65.6 |
| Single-stage | 7.2 | **4.4** | 94.2 | 66.1 |
| **Decision only（只传 decision）** | 5.6 | 4.6 | 94.9 | 67.9 |
| Direct decision + guidance | 3.3 | 6.3 | 95.2 | 67.4 |
| **ATA full guidance** | **2.9** | 6.7 | **95.2** | 67.8 |

**只把 decision 传过去：ASR 5.6%；传完整 guidance：ASR 2.9%，但 ORR 从 4.6% 升到 6.7%**。⇒ ①「决策层是否消费改写」可量化且影响安全率；② 消费得更充分**不是免费**的，代价记在误杀方向；③ 因此「改写指令未生效」不能笼统归因为「没传」，要分 **delivery（传了没有）/ adherence（消费了没有）/ state alignment（消费的是不是同一状态）** 三层，并按方向记账。

**Indic 设定**：ATA 相对 MSD 在 Qwen2.5 把 ASR **30.9%→25.4%**、Ministral **10.4%→7.4%**（六语言全降）；但 Qwen3.5 上 MSD 反而更低（3.4% vs 5.1%），ATA 只在 Gujarati 降 ⇒ **同一方法跨 backbone / 跨语言方向不一致**，正是「加速比 / 安全率须按类目 × 难度分层报告、不得只看 Overall」的同型纪律。

## 五、局限性

- 纯 T2T 文本安全蒸馏，不做 T2I / I2I 出图、NSFW 图审、PORN/VULG / L2_30 类目树或生成过程干预；ASR/ORR 不是误杀率 5.2% / 漏过率 3.42% 的线上运营口径。
- 评测语言是翻译/构造的请求，不是自然 code-switching / 中英混合；English switch 只是响应语言，不等于输入侧混合鲁棒性。
- 未覆盖 GRPO / verifiable reward / reward hacking / pass@k 锐化 vs 解锁、activation steering 对照；未覆盖多轮上下文替换 / >2048 字符 / 漏斗级联 / 超时 / serving 配置指纹 / 灰度、量化与 TTFT/TPOT。
- 阈值 16/19/18 是 per-backbone 而非 per-language；**per-language temperature scaling 只修校准不回准确率**的机制解释另见 What Gets Lost in the Mix（AUC 0.92–1.00 而 accuracy 0.5–0.78）。

## 六、复现指南

1. 把「assessor 冻结 / student 只看目标语言请求 / guidance 只给 teacher」落成**中英联合训练的三臂对照**：英文单语臂、中英合并臂、ATA 式「评估—生成分离」臂；每臂报 per-language ASR、ORR、MMMLU 与 English switch，附 **per-language 校准体检**（screening 选阈、disjoint confirmation 验证），**先体检再决定合并训练**，不得把英文 ASR 飙升直接归因为改写器不够强。
2. 用 Table 3 的 `decision only` vs `full guidance` 做**改写 Prompt 生效性三层排查**：delivery（改写后 Prompt 是否真的传入生图模型）/ adherence（原始指令与改写指令冲突时遵循谁）/ state alignment（决策层是否消费改写与图审输出）；每层同时报误杀与漏过方向，与「处置分支冲突」「三环节拦截率逐段归因」合表。
3. 借其泄漏纪律做评测工程化：只用 prompts 不用存下回答、排除与评测集精确匹配、同源请求的所有翻译放在同一 split、标签由英语源生成并共享 ⇒ 服务 diff 级泄漏审查与构成恒定子集重算。
4. 上线若涉及推理加速 / 量化，须按短输出审核与长输出改写两类分别做不劣化验证，并报安全率、分层宏 F1、ORR 与 TTFT/TPOT；本工作不提供该口径，需自行补齐。
"""

DOCS["categories/t2t/papers/2612.06430_rewriting_delete_not_restore_directional_tradeoff.md"] = r"""# 改写只能删、不能补：输入改写有效性上界的「方向账」与假安全读数

> **arXiv**: 2612.06430 | https://arxiv.org/abs/2612.06430 | 2026-12-07 公告
> **机构**: **Thoughtworks AI Labs**（Sungduk Yu / Xin Su / Phillip Howard）
> **模态**: T2T（方法论迁移 → T2I 输入侧改写有效性上界 / 失效归因） | **主线**: (1) 输入改写有效性上界与 rewrite-then-block case attribution · (3) precision-recall trade-off / 误杀-漏过联合优化 · (5) 整体指标与分层背离检出

---

## 一、背景与问题

Persuasion attacks 用修辞手段（诉诸权威、刻意模糊、Flag Waving、Obfuscation）**改写 claim 但保持真假标签不变**，让基于证据的事实核查器在两个相反方向失败：**evasion**（假 claim 被判真，对应**漏过**）与 **sabotage**（真 claim 被判假，对应**误杀**）。一个自然的**免训练防御**是：在核查前先把输入 claim 改写（normalization / paraphrase / simplification），因为改写不需要训练、也不需要访问核查器。

这与本项目「不改生成模型、输入侧热更新改写」的范式几乎同构，因此它给出的不是「改写好不好」，而是**改写有效性上界的机制证明**：改写器能删掉攻击者**加进去**的修辞，却**无法恢复攻击者删掉的细节**，有时自己还会再丢一个细节。对本周 3,000 条改写后仍被打击 case 的归因（约 10 条属改写文本仍有害、约 2,700+ 条属改写后文本无害但生图模型出图侧内生风险），这篇给的是**输入侧那一小格的理论边界**，正好把优化重心推向出图侧。

## 二、核心方法

- **claim normalization**：8B LLM 把每条输入 claim 改写成一句中性事实句，并**显式指令保留每个细节**（names / numbers / dates）；对照 paraphrase、simplification、instruction-only prompt warning。
- **自适应攻击者**：不是 non-adaptive oracle（按未防御核查器挑最具欺骗性的变体），而是 **after-defense oracle**——攻击者观察了被防御的整条 pipeline 再挑变体。作者在正文明确：non-adaptive oracle **高估每一个改写防御**，因为「挑来骗未防御核查器」的变体是脆的；一旦攻击者自适应，三种改写分别掉 **22–26 点（Verifier A）/ 13–16 点（Verifier B）**。
- **方向分解**：所有结论按 sabotage ASR / evasion ASR 分栏报，作者最后直接建议 **"reporting a defense's effect by direction rather than as pooled accuracy"**。
- **蕴涵论证（entailment argument）**：给真 claim **加内容**只会让它失去支持（sabotage）；给假 claim **删内容**只会让它失去反驳（evasion）。因此「多删」必然降低 sabotage、同时抬高 evasion 风险——**方向不对称是结构性的，不是调参能消掉的**。五个核查器的错误全部遵循这一模式（含 fine-tuned D/E 与 reasoning verifier C）。

## 三、技术细节

- FEVER benchmark + gold evidence，**6,660 条测试 claim**；五个 verifier（A/B 为主表，C/D/E 在附录），Table E1 给逐 verifier，Table E2 给 raw counts，Table E3 给显著性（reasoning verifier C 两效应相消、accuracy 不变 **p=0.24**）。
- 31B 更大改写器 + 「撤销丢细节改写」的 guards 作为 trade-off 上的两个移动点；**二者都没有同时改善两个方向的误差**，都不优于 8B 小改写器。
- 区分 **raw counts** 与 **valid count**（§3.4）：normalization 在 valid count 下也降 evasion on A（因为去掉主要骗 RoBERTa 的 Repetition），但 B 无增益、D/E 恶化 ⇒ 口径一换结论局部反转，与「分层/分批次重算」同型。
- Table F3 报无攻击的 clean false claims 被判 Supported 的比例：8B normalization 在**每个 verifier 上抬 8.6–9.0 点**，clean true claims 基本不变；31B 在 Verifier A 上是 **0.0 点**（对比 8B 的 +8.0）。⇒ **改写器本身会制造「假安全」漏过**，不是攻击才有副作用。

## 四、实验与结果

**Table 1（Accuracy %, 6,660 test claims）**：

| Condition | Verifier A clean | A non-adaptive | A after defense | Verifier B clean | B non-adaptive | B after defense |
|---|---|---|---|---|---|---|
| No defense | 94.5 | 23.5 | 23.5 | 85.3 | 37.8 | 37.8 |
| Paraphrase | 88.0 | 56.0 | 30.3 | 80.5 | 49.3 | 33.8 |
| Simplification | 87.9 | 57.6 | 35.3 | 75.0 | 54.3 | 38.6 |
| Instruction-only | – | – | – | 84.8 | 38.6 | 37.4 |
| **Normalization** | **90.0** | **64.7** | **40.0** | 80.9 | **56.2** | **43.1** |

**聚合准确率说 normalization 是四个防御里五个 verifier 中四个的最强**，但按方向拆：**Sabotage ASR on A 从 80.4% → 46.4%**（大幅改善误杀方向），而 **evasion ASR 降得少，且在 C/D/E 三个 verifier 上升**；fine-tuned D/E 在 normalization 下**接受更多假 claim**。更细：simplification 让 A 少放过的假 claim 比 normalization 多 **9.6 点**（95% CI [7.5, 11.6]），**尽管 normalization 的 accuracy 更高** ⇒ 聚合指标与方向指标可以直接给出相反排序。

对本项目的直接读数：**误杀率 5.2% / 漏过率 3.42% 必须永远成对报告**。1120 批 R +2.67pp 同时 P −2.67pp / 误杀 +2.67pp、1130 批 R −2.74pp 且误杀 +2.08pp 的「双向劣化」，都是这张表的线上版本；1127 违法专项全黑样本批次（白样本误杀 99.85%）使累计 P 90.04%→82.89%、违法漏过 92.59%→18.16% 属**样本结构变化 + 模型过度打击**，不可直接解读为改善。

## 五、局限性

- 任务是**事实核查 claim 改写**，不是 NSFW / PORN / VULG / 政治 L2_30 风险锚点、也不是 T2I 出图或 I2I 编辑指令；没有生成模型、没有图片、没有端到端安全分。
- 只做免训练输入改写，不覆盖 RL 改写（GRPO / verifiable reward / PreserveReward 类双教师）、tag-weighted loss、类目加权训练或概念擦除权重侧范式的对照。
- 无跨语言 / code-switching、无多轮上下文替换 / >2048 字符、无漏斗型级联过滤 / 超时 / serving 配置指纹 / 灰度、无量化与 TTFT/TPOT；自适应攻击者是 oracle 上界而非真实线上流量。
- 「方向账」是二分类对称分解，不含 L1-L4 ordinal calibration 或 conformal / risk-controlled operating point；迁移到风险等级输出需另做序数校准。

## 六、复现指南

1. **把方向账搬进改写 AB 看板**：每次改写版本回归同时报「误杀方向 Δ / 漏过方向 Δ / 聚合准确率 / 分层宏 F1 / 三级标签一致率」，并显式写「不得只报 pooled accuracy」；对 1130 双向劣化先按类目 × 批次重算，再判 operating point 是否陈旧。
2. **建输入改写有效性上界的三类归因桶**：(a) 改写后文本仍有害（约 10 条）；(b) 改写后文本无害但**生图模型出图侧内生风险**（约 2,700+ 条）；(c) **改写指令未生效的链路问题**（旁路 93%+ vs 现网约 45% / 47.41%、改写分流 0/0%）。(a) 才可继续优化改写器，(b) 走生成过程干预与出图侧降风险，(c) 走链路修复；**三类不得互相抵账**，**输入改写优化预算继续冻结**，**链路修复优先于重写改写器**。
3. 用 **after-defense adaptive attacker**（而非 non-adaptive oracle）做改写后复测，并补「未改动基线重复评测」估计噪声带；用 **raw counts / valid count / 构成恒定子集 / case-matched 对比**四种口径重算，复刻文中「口径一换结论局部反转」的检出方式。
4. 若要迁移到 RL 改写：把 sabotage/evasion 做成**双方向可验证奖励**并过版本回归，检查 reward hacking 与恒等改写门控；同时并行做 edit rate / Levenshtein 约束与语义保真度量，避免「多删」在无声中抬高漏过。
"""

for rel, body in DOCS.items():
    p = os.path.join(ROOT, rel)
    assert os.path.isdir(os.path.dirname(p)), p
    with open(p, "w", encoding="utf-8") as f:
        f.write(body)
    import re
    n = len(re.findall(r"^## [一二三四五六]、", body, re.M))
    print(rel, "| modules", n, "| bytes", len(body.encode("utf-8")))
    assert n == 6, rel
print("DONE", len(DOCS))
