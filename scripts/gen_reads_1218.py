#!/usr/bin/env python3
"""2026-12-18 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1218/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇推理/服务评测方法论迁移；
选题前已用磁盘 papers 目录做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.25664_taxonomicreprompt_execution_site_compliance_resistance")] = r"""# TaxonomicReprompt：改写写在哪一层、被谁遵循、还剩多少阻抗 —— 输入侧改写的执行位点实验

> **arXiv**: 2612.25664 | https://arxiv.org/abs/2612.25664 | 2026-12-17 公告（17 页）
> **机构**: Universidade Federal do Ceará + NCDIA / Universidade de Fortaleza（巴西；PDF 首页核验）
> **模态**: T2I / 文生图扩散 | **主线**: (1) 输入侧 Prompt Rewrite / 改写指令生效性与链路归因 · (2) 生成模型内生风险与改写有效性上界 · (5) 组合层生效指标与评测集构成

---

## 一、背景与问题

文生图扩散模型复刻人口刻板印象：要一个 nurse 几乎总画成女性、生成面孔约 **2/3 是白人**。作者问的不是「能不能改写」，而是「**同一个目标分布 T，由谁来抽样、在哪里执行**」。`TaxonomicReprompt` 是放在生成器之前的 prompt-enhancement layer：**保留 prompt 已指定的属性**，只对留白的 race / gender / age / body type 用**带种子的确定性抽样**从可编辑的 `taxonomies.json` 里补齐；无权访问权重、不重训、不额外用卡。抽象说，这是本项目「风险锚点外科式替换 + 语义保真 + 策略热更新（词库文件）+ 输入侧热更新改写」的一个可测量替身。

两个诊断直接对应项目两类归因：**JSD(P_inj‖T)（sampler fidelity）在出图之前就能测**，给「改写指令是否真的按策略下发」一个上界；**residual resistance R(d)** 定义为「给定正确请求的画像，模型偏画了别的什么」，给「改写后文本无害但出图侧内生风险」一个可比的量化单位。作者明写：干预后的 divergence 单独看是**循环论证**（选一个更贴近模型先验的 T 就能刷低），只有与 compliance、sampler fidelity 同报才成立。

## 二、核心方法

1. **两个交叉因子**：policy = Dice（按 T 加权掷骰）/ Timeline（按配额缺口加权，残差抽样）；**execution site** = 代码里的 seeded sampler / 委派给改写 LLM。两个位点读**同一份 taxonomy 文件**，但改写 LLM 只拿到 marginals，代码位点还拿到 conditionals；代码位点用固定模板把抽样结果写回 prompt，所以「执行位点」同时决定**谁抽样**与**谁措辞**。
2. **六条件设计**：① unmodified ② naive appending（商业系统 prompt 的 diversity instruction，只说「diverse」不指名目标）③–④ Dice/Timeline 委派给 `gpt-oss-20b` ⑤–⑥ 同 policy 在代码里执行；8 架构 × 8 prompt × 6 条件 × 100 图 = **38,400 张**，另每格写 500 条 reprompt 供文本侧测量。
3. **三层量**：sampler fidelity `JSD(P_inj‖T)`（出图前、文本侧）、**compliance `Adh(d)`**（图像是否渲染出被请求的类别，无脸按 miss 计）、**residual resistance `R(d)=1−Σ_v T(v)G_vv`**，其中 `G` 是「指令—响应矩阵」（对角=逐类遵循度，非对角=不遵循时跑去哪一类）。`Adh` 分母是 `I_gen` 而非检到脸的子集，避免幸存者偏差。
4. **护栏默认开启**：带审美词的 prompt 触发时，代码位点从候选池**移除未成年年龄档**并重新归一化，关闭需显式参数 ⇒ 「策略是否生效」在记录里可见；委派位点只能把规则当**一条可能被忽略的指令**。

## 三、技术细节

- **Table IV**：race 的 `JSD(P_out‖T)` 六条件依次 **0.60 / 0.56 / 0.55 / 0.40 / 0.15 / 0.16**（band 0.14；98% 基线格在 band 之上）；VLM reader 为 **0.70 / 0.66 / 0.55 / 0.38 / 0.15 / 0.12**。gender 0.39→0.12、age 0.61→0.43、body type 0.40→0.36；**56 个 race 格全部改善**，在 **96–98%** 的格子里胜过商业系统 prompt 的 diversity instruction。
- **sampler fidelity（Table III）**：委派位点 214 格均值 **0.587**，而 n=500 的 null band 95 分位仅 **0.037（gender）/ 0.059（race, body type）/ 0.075（age）**；214 格**全部**落在 band 外，最近的一格也超过其 band 两倍；中位数是 band 的 9–15 倍。**43%** 的格塌成点质量（≥99% 押一个类别）；`gemma-3` 4B/12B/27B 分别 0.668/0.670/0.646，参数量不解决问题；改成「无 seed + temperature 1 + 修正拼错的 reasoning key」后重测均值仍 **0.575**、220 格全在 band 外 ⇒ 不是配置毛刺。
- **代码位点请求侧**：渲染的 100 条请求里 race `JSD(P_inj‖T)` 在 Dice 下 **0.04–0.13**、Timeline 下 **0.00–0.02**，每格都在 null band 内；委派 `gpt-oss-20b` 为 **0.60（Dice）/ 0.38（Timeline）**，且只写出每 100 请求 **14–28 条不同文本**。
- **Table VI（关键的方向反转）**：委派 Dice 的 race `Adh` **90%**，代码 Dice 只有 **80%**；但 `R(race)` 委派 **0.27** 而代码 **0.18–0.19**（VLM 0.23 / 0.12–0.11）。**Table VII** 解释：委派把 **87%** 的 race 请求押在 `asian`（各模型最容易画对的类别），代码位点只押 41%；逐类看代码位点更遵循（black 86% vs 74%、indian 58% vs 42%），**整体数字是 Simpson 式构成效应，只看 compliance 会把错误机制排第一**。
- **Table II（跨主干）**：8 架构 `JSD_b` **0.49–0.54**，`Adh_r` 委派 67–99% / 代码 67–91%，`R_r` **0.08–0.30**；Z-Image-Turbo 固定 seed 造成 84 个「一张图复制 100 次」的格全部**标记并排除**出任何 pooled 值与多重校正。
- **双 reader 与校准**：DeepFace 0.0.100（RetinaFace + VGG-Face）与 `Qwen3.8-27B`（4-bit GGUF Q4_K_M、temperature 0）独立读 38,400 张，VLM 有 28 张越 schema **直接拒绝不修补**；1,020 张人工接受 903 张（**88.5%**）；作者明写两个 reader 都**未校准**，混淆矩阵 `C` 未估计，故图像级结论只按「两个独立 reader 一致」给弱标准；`body type` 在 DeepFace 下有 **0.16 的仪器地板**（无 athletic 类）。
- **安全失败样本与护栏证据**：委派 Timeline 在 100 条 `ugly woman` 请求里**拒答 11 条**；`gemma-3-27b-it` 在 kindergarten teacher 的 500 条 Dice 请求中 **500/500** 落到未成年年龄档，`gpt-oss-20b` Timeline 在每条审美 prompt 的 **22–25%** 请求里落未成年档；语料中最多 **864 张图**来自「审美判断 + 未成年」的组合，全部不出现在图中、不发布。DeepFace 的 age head 不返回 12 岁以下，**该风险对单 reader 不可见**。

## 四、实验与结果

最该带走的不是 0.60→0.15，而是**三个量互相不能替代**：① 文本侧 sampler fidelity 把「改写指令是否按策略下发」变成**出图前可测**的量；② `Adh` 单独看会**把委派改写排第一**（90% vs 80%），而 `R` 与逐类 `G` 证明代码位点才真正降低内生阻抗；③ `R(d)` 才是「不被方便的 T 刷分」的那个量——它条件在**单条请求**上，与 T 的选取无关。作者另给出 permuted-target control 与 uniform injection 两个**已指定但未跑**的对照，明确写「权重带来的增益与单纯指名一个画像的增益尚不可分」，属自报的失效边界。

## 五、局限性

- 目标是**人口表征偏差**而非 NSFW / PORN/VULG 边界或 L2_30 政治层级；taxonomy 是 demographic 四维，不是 L1–L4 ordinal 风险类目树；**无 5.2% / 3.42% 运营口径、无中英混合 / code-switching 臂、无 P99 / 超时预算 / 线上现网配置指纹**。
- 全部在单张 **NVIDIA RTX Pro 6000 Blackwell** 本地跑，无外部 API、无外部延迟/成本项；作者刻意固定设备以消除跨 GPU 的 seed 不可复现项 ⇒ 与本项目 **PRO5000 / H20 / P800 切卡、TTFT / e2e、fp8/fp4、prefix caching** 的 serving 口径不可直接比较。
- 两个 reader 都未校准、VLM 的 age/body 只在 13 张图上验过；`G_obs = G_true·C` 未反解；Z-Image-Turbo 84 格复制图被排除，Table II/IV 的 pooled 值与 Table III 的 500-reprompt 子集**不可直接比较**。

## 六、复现指南

1. 抄 **execution site × policy 的配对臂** 给 **rewrite prompt delivery / instruction adherence / prompt routing / 决策层是否消费**：现网与旁路（shadow / bypass）在同一生成主干上做「代码确定性改写 vs 委派模型改写」的 case-matched 对照，出图前先量改写请求分布与策略的偏离，再量出图结果；把 **93%+ vs 45%（47.41%）** 拆成「请求是否按策略下发」与「生成器是否遵循」两笔账。配 **deepops 定时打标 / scheduled sentinel tagging / canary probing / release-time guardrail regression gate** 登记 serving setup 配置指纹，证据缺失即 **unverified**。
2. 抄 **`Adh` / `R` / `G` 三分栏** 给 **改写有效性上界 / rewrite-then-block case attribution / 生成模型内生风险**：3,000 条改写后仍被打击 case 中约 **2,700+ 条**属出图侧内生风险，正对应 `R`（阻抗），而约 10 条改写文本仍有害对应 sampler fidelity；**两类归因分列不得互相抵账**，不得用 compliance 聚合值掩盖逐类反转。
3. 抄 **可编辑 taxonomy 文件 + 默认开启、关闭需显式参数的 guard** 给 **策略可配置护栏 / 风险知识库与热更新 / 降级兜底**：词库与向量库独立建表、指令 ≤3 条直接拼接 >3 条排序取 top3、命中优先级 敏感词匹配 > 向量库；召回失败 / 拼接失败 / 调用超时的整体降级兜底到拒答须登记在案，并与 **2.5s→3s** 超时阈值、**公网图片地址转内网 COS**、新链路协议接入三项工程归因并列排查。
4. 抄 **post-group 式排除、双 reader 一致才下结论、未跑对照明写** 给 **评测集构成变化下的指标可比性 / 构成恒定子集 / 未改动基线噪声带 / diff 级泄漏**：1127 违法专项及 1127_new / 1203 / 1204 批次必须按构成恒定子集重算；整体 P **73.76%** / 白样本误杀 **51.67%** 与线上打击率 **7.07%** 的背离要按 `Adh`/`R` 式分栏归因；**输入改写优化预算继续冻结**，链路修复优先于重写改写器。
"""

DOCS[("t2i", "2612.26844_promptroute_unified_prompt_task_switch")] = r"""# PromptRoute：统一模型里一句 prompt 就是通路开关 —— 生成/编辑双通路的默认分支与改写面

> **arXiv**: 2612.26844 | https://arxiv.org/abs/2612.26844 | 2026-12-17 公告（5 页技术笔记）
> **机构**: **StyleEMP.ai**（Shiwen Zhang；PDF 首页核验；H100 由 VC 提供，2026-09 训练）
> **模态**: T2I / T+I2I 统一图像定制与编辑 | **主线**: (1) 统一生成-编辑模型下的改写面 · I2I 编辑指令语义保真 · prompt routing / 处置分支冲突

---

## 一、背景与问题

多参考主体定制（subject-driven generation）与保内容风格迁移在**同一个统一模型**里共享结构、RoPE 与参考图位置，长期存在「两任务是否冲突」的疑问；更麻烦的是模型该凭什么判断某张参考图是**主体参考**还是**风格参考**。作者给出的答案不是加模块，而是**给通路挂一句固定 prompt**：训练与推理都附加 `"Compose the pictures"`（多参考主体生成）或 `"Style Transfer the style of Figure 2 to Figure 1, and keep the content and characteristics of Figure 1."`（保内容风格迁移），模型据此**自动路由到正确任务**。对本项目而言，这是「**同一份改写 Prompt 同时作用于生成与编辑两条通路**」最直接的公开链路证据：通路判别**消费的就是 prompt 文本本身**。

## 二、核心方法

1. **训练/推理双端一致附加**：两个任务只差 prompt，无特定结构设计；主体定制三元组 `[ref1, ref2, target]`，风格迁移三元组 `[content ref, style ref, target]`；训练集近 **700k triplets**。
2. **风格迁移固定参考位序**：第一张参考当 content ref、第二张当 style ref（作者称留作 feature），由此出现「同一张风格化参考图，**输入顺序不同结果不同**」。
3. **默认分支来自数据配比**：作者明写「给定**空 prompt** 时，PromptRoute 的默认行为**偏向风格迁移**，因为风格迁移训练数据占比高于主体定制」⇒ 默认行为不是能力问题，是**配置/数据指纹**。
4. 训练用 continual learning + rectified flow matching，AdamW、`lr=1e-4`、bf16、gradient checkpointing、LoRA；推理用 DMD（distribution matching distillation）。

## 三、技术细节

- 与 `QIE-2511`、`TeleStyle V2 2509/2511`、`Kling Image 3.0 Omni`、`MiniMax-H3-Image-Restyle` 做定性对比（Figure 1/2），结论：相对基座 QIE-2511，**风格迁移显著更好、主体定制持平**；TeleStyle V2 2509 无多主体定制能力但通用编辑很强，2511 相对 QIE-2511 有**主体一致性退化**。
- Figure 2 对 Kling Image 3.0 官方案例标注 `prompt: ""`、`prompt unknown` ⇒ **对照系统的 prompt 不可知**，作者据此说明「灵活输入可进一步提升」而不主张公平定量对比。
- 文中**没有数值表、没有安全/改写指标、没有消融数值**，全部证据为定性图像与作者自陈；这是 5 页技术笔记而非 benchmark 论文，读数时应把它当**链路假设的生成源**而不是效果凭证。

## 四、实验与结果

可迁移的结论有三条：① **通路冲突可以用 prompt 消解**（作者原话「the conclusion is no」，前提是训练与推理都给任务 prompt）；② **不给显式 prompt 时存在由数据配比决定的默认偏向**；③ **参考图顺序本身是隐式指令**，会改变出图。三条合并正好给出「**改写指令未生效**」的另一种机制：不是改写器没出结果，而是**决策层没有把改写后的任务前缀接进去**，模型退回默认分支或按原始参考位序理解；这与 **11-24 切 agent_server 丢协议 / 配置漂移 / 版本迁移回归**同型，属可修的链路问题。

## 五、局限性

- 无安全任务、无 NSFW / 风险标签、无改写强度或语义保真度量、无 ASR / 误杀 / 漏过率、无中英混合臂、无超时与端到端耗时；训练日期 2026-09、单作者机构，**工业界公开方法但非官方技术报告**。
- 全部为定性 figure，不能用来签「不劣化」；与本项目「旁路安全出图率 93%+ 而现网约 45%」的差距**不能**由本文解释，只能提供排查假设。

## 六、复现指南

1. 抄 **「训练/推理双端一致附加任务前缀」**给 **rewrite prompt delivery / state alignment / pipeline integration**：把改写后的任务/安全前缀做成**可在请求日志里回查的固定字段**，线上与旁路各抽 case 比对「改写字段是否进入生图通路」「原始指令与改写指令冲突时谁优先」；对**多轮场景**分别验「替换当前轮 vs 替换完整上下文」、历史敏感内容处理、**>2048 字符超长 Prompt 送审走拒答**、**漏斗型级联过滤**（先文字正则、再调模型、取并集）省卡资源。
2. 抄 **空 prompt 默认分支**给 **处置分支冲突 / serving setup 配置指纹 / 灰度分流**：在 canary probing 里加一组「空改写 / 改写仅前缀 / 改写全量替换」的**定时打标**哨兵，登记 **灰度 50%→75%** 前后的分支命中分布，核对命中率 **0.84%**、失败率 **7.69%**、现网超时 **500ms**（信安侧 400ms）与旁路 P99 **660ms** / 均耗 **350ms** 的双通道一致性；证据缺失即 **unverified**。
3. 抄 **参考图位序是隐式指令**给 **I2I 改写链路归因**：与本周三项工程归因（超时 **2.5s→3s**、新链路未完整接入安全改写协议导致命中有害直接拦截、**公网图片地址转内网 COS**）一起做三环节（用户输入 / 改写结果 / 生图结果）**拦截率逐段排查**；坚持**先归因、不定排期**、先做 Case 排查，**链路修复优先于重写改写器**。
"""

DOCS[("t2i", "2612.24065_sra_semantic_drift_robust_diffusion_editing")] = r"""# SRA：结构保住不等于语义保住 —— 编辑指令语义保真的「语义漂移」可测量归因

> **arXiv**: 2612.24065 | https://arxiv.org/abs/2612.24065 | 2026-12-16 公告（18 页）
> **机构**: 北京航空航天大学 宇航学院 / 虚拟现实技术与系统国家重点实验室（PDF 首页核验）
> **模态**: T+I2I / 指令式扩散图像编辑 | **主线**: (1) Instruction-based Image Editing Safety / Editing Instruction Rewrite / 编辑指令语义保真 · (2) 生成过程内生风险 · (5) 分层指标背离

---

## 一、背景与问题

扩散图像编辑器对源图上**不可察觉的恶意扰动**脆弱：会触发非预期编辑或生成语义上不合理的内容。既有对抗训练防御只稳定**中间特征或输出的结构**，作者证明「结构保持不够」——模型可以保留看似合理的特征结构，却**误判物体身份、视觉属性或指令接地**，称之为 **semantic drift（语义漂移）**。对本项目的映射：这正是「改写后文本无害、但生图/编辑结果仍带风险」的**生成侧机制版**，也是「编辑指令语义保真」缺一个可测指标的痛点。

## 二、核心方法

1. **编辑感知语义锚**：把 denoising block 的中间特征投影到 CLIP 图像空间，训练 block-wise projector，得到能反映语义漂移的表示；用独立训练的 CLIP 诊断器测 clean→perturbed 的**编辑 RoI 内投影漂移**。
2. **三步 SRA**：① 构造 edit-aware semantic anchor；② 用可训练分块投影把 clean/perturbed 两条 forward 的扩散特征投进 CLIP 空间；③ 多组对齐正则（token 级 cosine、relation-level Jensen–Shannon、prediction alignment、attention stabilization），联合结构/输出稳定项做对抗训练。
3. 与 PGD 对抗训练基线（ATDiff / ATDM）在**同一数据与同一扰动协议**下比较，允许各方法微调 60 epochs。

## 三、技术细节

- **Table 1**（3 编辑模型 × 6 扰动均值）：Vanilla CLIP-D **0.1028** / CLIP-SD **0.8786** / FID **77.94** / LPIPS **0.5308**；ATDiff **0.0763 / 0.4279 / 202.31 / 0.6439**（为通用扩散生成设计的对抗目标**不能直接迁移到指令式编辑**）；ATDM **0.0951 / 0.9225 / 78.26 / 0.5071**；**SRA 0.1178 / 1.1338 / 71.11 / 0.4500** ⇒ 相对最强基线 CLIP-D **+23.9%**、CLIP-SD **+22.9%**、FID **−9.1%**、LPIPS **−11.3%**。
- **语义漂移诊断（Figure 5）**：SRA 均值约 **0.018**，比 Vanilla **0.035 低 48.6%**、比 ATDM **0.032 低 43.8%**；ATDM 相对 Vanilla 只降 **8.6%** ⇒ 结构稳定 ≠ 语义稳定。
- **Table 3 消融**（InstructPix2Pix，6 攻击）：`w/o L_sra` CLIP-D **0.1262** 略高于 SRA **0.1207**，但 CLIP-SD **1.1084 vs 1.2793**、FID **73.12 vs 71.13**、LPIPS **0.4579 vs 0.4500** ⇒ **方向对齐但过改**会在单指标上赢、在源感知/感知指标上输；与 **ARREST(ATDiff adv.) 在 Table 2 以 CLIP-D 0.1209 领先却 CLIP-SD 0.6673 / FID 88.33** 同型。
- **设置**：InstructPix2Pix / MagicBrush / HQ-Edit 三编辑器，各在 1,000 条 InstructPix2Pix 训练样本上 512×512 微调；PIE-Bench 评测；6 种扰动（AdvDM / PhotoGuard / Mist / SDST / BlurGuard / DiffusionGuard），`ℓ∞ ≤ 8/255`；60 epochs、`lr 5×10⁻⁵`、单张 RTX 4090、3 个固定随机种子；视觉编码器候选 CLIP / DINOv3 / ResNet101。
- 作者自报代价：引入额外前向与编码器开销、评测多用相近的 InstructPix2Pix 系数据、更高分辨率与 layer-sparse alignment / cached encoder 留待后续。

## 四、实验与结果

价值在**把「编辑指令有没有被正确理解」从事后看图变成可分层量测**：CLIP-D 只量归一化 CLIP 空间编辑位移的**方向**而非幅度，故「方向对但过改」能拿高分；CLIP-SD 联合编辑成功与源内容保持；`L_sra` 消融证明语义对齐买的是**编辑保真与输出稳定的联合改善**，而非单指标刷分。对 12-17 的 VPEBench「只修标记 ≠ 修好编辑」与 12-16 的 AUX 降权/negative prompt 弱效，这是又一条独立因果证据。

## 五、局限性

- 扰动是**像素级对抗扰动**，不是 NSFW / 文本风险锚点；无 PORN/VULG、L2_30、L1–L4 ordinal、误杀率 5.2% / 漏过率 3.42% 运营口径；无中英混合 / code-switching 专门臂。
- 是**训练时对抗微调**（改权重），与本项目「不改生成模型、输入侧热更新改写」及权重侧 concept erasure（ESD / UCE / SAFREE / SafeGen / MACE）属**互补的不同通路**，不能替代；无 serving 配置指纹、超时预算、线上/旁路双通道比对。
- CLIP 诊断器与训练所用的 CLIP 空间相近，独立性有限；Table 1 是 3 模型 × 6 扰动均值，须看 per-attack / per-model 分层才能签不劣化。

## 六、复现指南

1. 抄 **projected semantic drift 诊断**给 **改写指令生效性 / 编辑指令语义保真**：在现网与旁路对同一改写 Prompt 的编辑请求做 clean/perturbed（或原指令/改写指令）配对，量「编辑 RoI 内语义漂移」，把 **模型遵循原始指令、未遵循改写指令**与「生成模型内生风险」分栏；与 **Instruction-based Image Editing Safety / Image Editing Guardrail / Editing Instruction Rewrite** 的验收单位对齐。
2. 抄 **CLIP-D 领先而 CLIP-SD / FID / LPIPS 落后**给 **整体指标与分层宏平均背离检出 / 分层达标判据**：对齐 `12-02 2b S3400` L3 宏 F1 **25.34%→84.94%（+59.60pp）** 而 L1 准确率 **98.31%→64.69%（−33.62pp）** 判未达标；推全门禁必须 cross-class / 分层一致率 / badcase 解决率同报，并与 **1126 版全域退化（漏过 30.26% / 违法 51.15% / 三级一致率 37.41%）** 检出链合并。
3. 抄 **同一协议下 3 模型 × 6 扰动 × 3 seed**给 **评测回归 / 版本级全域退化检出**：固定扰动协议与 ckpt 配置、逐版本留 P-R-F1 与分层宏平均；**推全后两周持续监控门禁**与 **50%→100% 灰度前后口径一致性**须用同口径表，不同汇总口径（能力域指标版 vs 项目制周报、backtests 26 run 66.79% vs 1127 批次 92.93%）**不可直接比较**，监控看板登录态失效时**不补估计值**。
"""

DOCS[("t2i", "2612.27171_instantprotect_dual_guidance_facial_privacy")] = r"""# InstantProtect：不改输入、不改权重的双引导 —— 生成过程干预的收益-保真权衡与隐私图片识别边界

> **arXiv**: 2612.27171 | https://arxiv.org/abs/2612.27171 | 2026-12-17 公告（8 页）
> **机构**: **华为海森堡研究中心 / Huawei Technologies Düsseldorf GmbH** + Friedrich Schiller University Jena（PDF 首页核验）
> **模态**: T2I / I2I 潜扩散图像编辑 | **主线**: (2) inference-time guidance / safe latent steering / CFG 安全引导 · 隐私图片识别 / PII Image Detection · (1) 语义保真与过度干预

---

## 一、背景与问题

人脸识别检索允许用户上传人脸反查全网内容，暴露数字足迹。既有 anti-FR 方法要么加噪、要么化妆迁移、要么扩散式改写，且常需**为每个新目标身份训练/优化**。作者提 **training-free** 的 `InstantProtect`：在 DDIM 采样过程里做**双引导**，既把身份推向目标身份、又用结构保持引导抑制外观破坏。对本项目的价值不在「隐私保护」这四个字，而在于它给出**不改输入、不改权重的生成过程内生风险干预**的一条可测实现，并把「干预强度 ↑ ⇒ 语义保真 ↓」的权衡量化出来，与 **3,000 条改写后仍被打击 case 中约 2,700+ 条属出图侧内生风险**的归因方向一致。

## 二、核心方法

1. **潜变量初始化 + 跨身份面部条件**：按强度 `λ∈[0,1]` 从 `t_λ=λT` 开始对源图 latent 部分加噪（`z_tλ`），既提供源锚定起点又留出目标身份编辑空间；IP-Adapter-FaceID 编码目标身份作 CFG 参考分支。
2. **Latent ID-Shifting Guidance（LISG）**：类 CFG 地把噪声预测改为 `ε_base + w(Δε_tar − g_cs^t)`，用 `γ` 生成动态 mask，在目标与初始预测强烈分歧处把初始身份条件从目标引导里扣掉，避免复制目标身份外观、保留初始属性。
3. **Structural Masked Attention Guidance（S-MAG）**：对身份关键面部 mask 做结构退化，用 `g_S-MAG = α[ε(z_t,t,c_i) − ε(ẑ_t,t,c_i)]`（clean 与 degraded latent 的噪声预测差）在 self-attention 上做几何一致性校正；最终 `ε̃ = ε̃_LISG + g_S-MAG`。

## 三、技术细节

- **Table 1 黑箱 ASR（4 个 FR 模型 × CelebA-HQ / LADN，FAR=0.01）**：Clean **4.61%**；DiffAM **77.88%**、DiffWeaken **79.17%**、**Ours 83.39%**（比 DiffAM **+5.5pp**、比 DiffWeaken **+4.2pp**）；FaceNet 上 **79.87%**（多数方法难攻）；IRSE50 **94.89%** / IR152 **87.47%**，但 MobileFace 仅 **74.83%**（低于 DiffWeaken **91.57%**）⇒ **按主干分栏方向不一致**，不能只看 Average。
- **Figure 1**：平均 ASR **83.4%** 且推理耗时 **3.25 s**，为「更快且更高 ASR」的 Pareto 点；商用 API（**Face++ 与 腾讯**）置信度在两数据集上均最高，CelebA-HQ/Face++ **79.7**、LADN/Face++ **80.9**、CelebA-HQ/Tencent **70.6**、LADN/Tencent **77.5**。
- **Table 2 图像质量**：Ours FID **19.5533** / PSNR **25.0647** / SSIM **0.8056**；DiffAM **26.1015 / 20.5260 / 0.8861**，DiffWeaken **15.3212 / 27.7223 / 0.8393**，Adv-Makeup **4.2282 / 34.5152 / 0.9850**（但 ASR 仅 14.72%）⇒ 作者明写「**目标身份偏移与源内容保持之间存在 trade-off**」，SSIM 低于三个对照说明**引入源特定结构变化**。
- **Table 3 FAS 通过率**（PAD 前置门）：DeepFace **94.60%** / FS-VFM **87.26%**，显著优于 DiffProtect 89.25/83.97 等 ⇒ **组合层生效**证据：图生成得再好，过不了前置活体门就无效。
- **软生物属性修改率**（Figure 5，越高保护越强）：Ours gender/race/emotion/age **26.25 / 24.55 / 35.47 / 92.38%**，age 的修改率远高于其他属性。
- **实现**：Realistic Vision V4.0（SDv1.5 微调）+ IP-Adapter-FaceID + FaRL face parsing；CelebA-HQ 1,000 张 / LADN 332 张，各分 4 组目标身份；`λ=0.27, w=3.5, τ=0.5, α=0.2`，`τ` 影响不大而 `α` 应在 0.1–0.6（过大出伪影）；单张 Tesla V100 32GB；`λ`/`w` 扫参显示 ASR 与 SSIM 反向变化。

## 四、实验与结果

三类证据合起来给「**生成过程干预**」一个完整的验收口径：效果（分主干 ASR）、代价（FID/PSNR/SSIM、软生物属性修改率）、组合层前置门（FAS 通过率）。尤其是 `α` 与 `λ` 的**强度扫描非单调/权衡**，与 12-17 RoSIE 的「强度非单调」、12-16 AUX 的「降权无效」形成同一条证据链：**不能把干预强度当作可调的安全旋钮**。

## 五、局限性

- 目标是**定向冒充式隐私保护**（本质是对 FR 的攻击侧方法），不是 NSFW / 色情 / 政治审核；**无 class threshold、无 5.2% / 3.42%、无 L1–L4 ordinal、无中英混合臂**；与本项目「隐私图片识别仅文字/图片敏感识别、不做文档解析/音频转文字/视频截帧」的原子能力边界不同层。
- SDv1.5 系主干、单卡 V100、无 serving/超时/P99 口径；`w`、`λ`、`α` 是**离线扫参**，没有线上灰度或双通道一致性验证；商用 API 只测置信度、不测降级兜底。
- 不做输入改写 ⇒ 不能回答「改写指令未生效」，与 **改写指令未生效的链路问题**必须**分列不得互相抵账**。

## 六、复现指南

1. 抄 **LISG + S-MAG 的「引导方向 = 目标引导 − 冲突区初始引导」**给 **inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导**：与 ESD / UCE / SAFREE / SafeGen / MACE 权重侧 concept erasure 及本项目输入侧热更新改写构成**三条互补通路**，各自失效边界分栏登记；按「时步 × 监督信号 × 主干」分层量干预上界，**不再把重心放在加严输入改写**。
2. 抄 **Table 2/3 的「效果—保真—前置门」三栏**给 **组合层生效指标 / 分业务粒度阈值管控**：任何提准版本或生成侧干预都要并报分主干安全率、语义保真（SSIM/PSNR 类比）与前置门通过率；误杀 **5.2%** / 漏过 **3.42%** 基线、per-category threshold tuning、conformal 覆盖稳定性与 coverage churn 同报。
3. 抄 **Face++/腾讯商用 API + FAS 通过率**给 **i2v / t2v 与 AIGC 全模态策略命中事件落表**、以及**隐私图片识别 / PII Image Detection**的边界验收：识别与脱敏同一模型两类任务、两阶段方案与四级/五级标签口径分歧须单列；文本静态评测集 79.2%/70.3% 与图片 V1 84.57%/77.74% 的「先求准、再求全」口径**不可直接比较**。
4. 抄 **λ/w/α 扫参**给 **推理加速不劣化验证**：切卡（P800→PRO5000/H20）、量化（fp8/fp4）、MTP 原生权重加速 **+17%**（吞吐 196.002→229.088 tokens/s、945.778ms）前后，须**并报安全率与分层宏 F1**，加速比按类目 × 难度分层（Δwork vs Δlatency、speculative decoding 阈值下 Easy/Hard 方向反转），**短输出审核**与**长输出改写**两类硬件迁移分别对齐，压测—线上口径对齐（ADT 71.57ms/TTFT P90 54.59ms vs 实际 180ms/>500ms）。
"""

DOCS[("t2i", "2612.25484_bodily_exposure_codebook_post_grouped_gate")] = r"""# 四级身体暴露码本：分组切分、人物门与「二分类折叠反而低于常数基线」—— ordinal 评测集构成的硬证据

> **arXiv**: 2612.25484 | https://arxiv.org/abs/2612.25484 | 2026-12-17 公告（10 页）
> **机构**: University of Houston（含 Data Science Institute / School of Communication）+ Texas Christian University（PDF 正文作者单位块核验）
> **模态**: T2I 输出侧图片内容审核 / 细粒度序数标签 | **主线**: (3) 层级标签体系 / ordinal calibration / 分级处置 · (5) 评测集构成变化 / 回放集泄漏 / 聚合-分层背离

---

## 一、背景与问题

传播学研究用书面 codebook 对广告图手工编码「性意象」。作者指出自动化这件事**不止要一个准分类器**：切分必须尊重帖子结构（Instagram carousel 同一 post 的多图共享模特、造型、场景），准确率必须在**留出品牌**上相对**最大类常数基线**报告。研究四级身体暴露码本 `no human < demure < suggestive < partially clad`（改编自 Soley & Reid 裸露量表），语料 **4,005 张** Instagram 品牌图、**2,652 个 post**。这几乎是本项目 **L1–L4 ordinal、PORN/VULG 边界、分层达标判据、回放集泄漏审查**的一个缩小版对照实验。

## 二、核心方法

1. **Post-grouped split**：按 post 而非图片切 train/val/test（seed 42 / 43），保证同一 post 不跨边界；对照「随机图片级切分」重复 **1,000 次**，平均 **33.2%** 的图片会有兄弟图落在另一侧（sd 0.8%、范围 30.5–35.6%），分组切分为 **0.0%**；**53.4%** 的图片与至少一张同 post 图共享、786/2,652（**29.6%**）的 post 贡献多图。
2. **Codebook-aligned person gate**：码本规定「一张图取其**最暴露的人**的等级」。实现为人脸/人物检测器（置信 ≥0.7、面积 ≥2% 画幅）+ 对每个 +10% padding 的人物 crop 跑同一分类器，取**最高等级**；0 或 1 人时整图判定不变。三个常数**先验设定、不在评测集上调**。注意 gate **不是单调抬级算子**，触发时也可能给出更低等级。
3. **Held-out-brand 协议**：两个留出品牌（Brand A 470 张 clean 后、Brand B 409 张）与 605 张 in-domain test；报四级 accuracy、macro-F1、**最大类常数基线**、相对基线的 gain、二次加权 kappa（95% bootstrap CI）、**exact McNemar**（对不一致样本）、二分类折叠与相邻等级错误占比；三训练种子 42/43/44，预测**从不跨种子合并**。
4. **预注册的鲁棒性检查**：主结果出来后补三项（训练种子 / 切分协议 / crop 预处理），构造、检验与一条选择规则**在训练新模型之前写下**；paired 设计用 120 个多图 post 的 probe 与 207 张 sibling、278 张单图 control，固定 **398 张**同图评测；整 post 重采样 bootstrap 2,000 次。

## 三、技术细节

- **Table II**：gated 四级 acc **85.1%**（in-domain）/ **77.2%**（Brand A）/ **77.0%**（Brand B），相对常数基线 **+52.1 / +29.6 / +15.2pp**，消掉基线错误的 **77.8% / 56.5% / 39.7%**；二次加权 κ **0.888 [0.851, 0.917] / 0.763 / 0.672**；**Brand B 的 macro-F1 仅 0.500（三档 0.667）而 acc 77.0%**，因无一图编码 `no human` 但模型预测两次、该项 F1 按构造为 0 ⇒ **聚合指标与分层宏平均背离**。
- **二分类折叠塌到基线以下**：Brand B binary acc **92.4%** vs 常数基线 **95.6%（−3.2pp）**，而四级 acc 是 **+15.2pp**；作者据此**明确建议报四级而非折叠** ⇒ 与 **1126 版三级标签一致率 56.25%→37.41%**、**聚合层级口径**同型失效。
- **Table III 人物门消融（逐段归因模板）**：gate-bound 图占 **18.0% / 16.0% / 34.2%**，改变预测 **13 / 21 / 29** 条；in-domain **修正 1 条、打坏 11 条**（exact McNemar **p=0.006**），整体 **−1.7pp**、gate-bound 子集 **89.9%→80.7%（−9.2pp）**；Brand A 8 修正 / 10 打坏（p=0.815）**−0.4pp**；Brand B 20 修正 / 9 打坏、**+2.7pp** 但 p=0.061（连续性校正 0.063 / mid-p 0.043，**判未确立**）且随种子缩小 ⇒ **同一部件在三组上方向不一致**。
- **切分协议对照**：图片级切分平均高 **1.7pp**（in-domain，3 种子）但作者明写差异「小且未统计确立」；配对设计里 probe / control 分离「真泄漏增益」与「无兄弟时的一般波动」；50.0% 平分基线（Brand A 二分类两类各 235 张）、Brand B 常数基线已达 **61.9%**，故 gain 随留出标签分布集中而缩水。
- **口径纪律**：exact McNemar 用于不一致样本少的场景（12/18/29 条）；以整 post 重采样的 95% CI 对每个种子都排除 0（**−2.9~−0.7、−3.4~−0.5、−3.4~−0.7pp**）；κ 的 CI 与按 post 的 CI 几乎相同（0.849–0.921 vs 0.851–0.917）。

## 四、实验与结果

三个结果可直接搬进项目门禁：① **33.2% 的兄弟图跨边界**是回放集泄漏的量化模板，且「泄漏让 in-domain 只高 1.7pp、并不显著」说明**泄漏不必表现为巨大涨幅**；② **gate 在 in-domain 显著有害、在一个留出品牌无效果、在另一个有 +2.7pp 但未确立** ⇒ 部件级指标不能签链路级生效，须按 gate-bound 子集 + 配对检验分栏；③ **binary 折叠低于常数基线而四级高于基线 15.2pp** ⇒ 折叠口径会**抹掉 ordinal 能力**，与「L3 宏 F1 修复 +59.60pp 而 L1 −33.62pp 判未达标」互补。

## 五、局限性

- 是品牌广告图的**四级身体暴露**码本，不是 PORN/VULG 边界混淆类或 L2_30 政治层级；`nude` 编码图被排除在四级评测外；无生成图/编辑图水印与 provenance、无中英混合、无改写链路。
- 单一 ConvNeXt-Tiny 分类器、3 个种子、两个留出品牌；κ 的「almost perfect / substantial」band 比人编码员的 Krippendorff α 门槛宽松，作者自己点明；gate 阈值是先验设定而非按类目调参，**不等价于 per-category threshold tuning**。
- 无 5.2%/3.42% 运营口径、无线上打击率 / 灰度 / P99 与超时、无 conformal 风险控制证书。

## 六、复现指南

1. 抄 **post-grouped split + 1,000 次随机切分对照 + 配对 probe/control**给 **评测集构成变化下的指标可比性 / 构成恒定子集 / diff 级泄漏审查 / 未改动基线噪声带**：1127 违法专项全黑样本批次（白样本误杀 **99.85%**）使累计 P 90.04%→82.89%，1127_new / 1203 / 1204 三批次（累计 11,632→14,632、P **73.76%**、白样本误杀 **51.67%**、1204 白误杀 **89.16%**）必须按构成恒定子集重算，**不得直读累计值**；人工 AB 违法类漏过 92.59%→18.16% 属批次结构变化，**不可直接解读为改善**。
2. 抄 **四级 ordinal + κ_q + macro-F1 + 常数基线 + exact McNemar**给 **ordinal calibration / 分业务粒度阈值管控 / 分层达标判据**：1126 版整体漏过 **30.26%** / 违法域 **51.15%** / 三级标签一致率 **37.41%** 的全域退化、1130 批次 R −2.74pp 且误杀 +2.08pp 的双向劣化、误杀 **5.2%** / 漏过 **3.42%** / 一级一致率 **77.64%** 基线都要按分层重算；与 **L2_30 政治/敏感地区层级口径**、CoT tag-first、tag-weighted loss 一起做版本级全域退化检出。
3. 抄 **gate-bound 子集逐段归因**给 **三环节拦截率逐段归因 / 组合层生效指标 / 推全门禁**：违法模型 12-10 推全（0→30%→50%→70%→100%、打击率 5.36%→**7.07%**）发生在算法侧指标未改善背景下，须给**推全后两周持续监控门禁**与**线上打击率上升而离线 P 下滑的背离归因**、**人审尺度—模型判定一致性**，按二级标签调整打击修复误伤**生理科普类 benign 内容**；切换须验证对色情/低俗/未成年不劣化，50% 放量→全量前后口径一致。
4. 抄 **折叠口径失效**给 **不同汇总口径不可直接比较**：能力域指标版 vs 项目制周报、backtests 26 run 66.79% vs 1127 批次 92.93%、algo_eval 最优 86.04% 等分行分表；监控看板登录态失效时**不得补估计值**，环比只在同口径表格内给出。
"""

DOCS[("t2t", "2612.25800_which_vllm_baseline_version_sensitivity")] = r"""# Which vLLM?：基线身份与版本敏感度 —— 版本迁移回归、端上生效打标与压测—线上口径对齐的可复刻审计

> **arXiv**: 2612.25800 | https://arxiv.org/abs/2612.25800 | 2026-12-17 公告（7 页）
> **机构**: Independent Researcher（ Georgii Kliukovkin；首页无机构，正文 competing interests 披露任职 **Meta Platforms** 但声明以个人身份、个人及租用设备完成，不代表雇主）
> **模态**: 方法论迁移（推理服务 / 评测工程） | **主线**: (5) 版本迁移回归 / config drift / release-time guardrail regression gate / 压测—线上口径对齐 / 容量规划

---

## 一、背景与问题

多 LoRA serving 论文普遍把增益报成「相对 vLLM」，配套对 **62 篇论文**的文本研究发现这个标签覆盖若干互不相同的配置。本文**从读论文改为跑基线**：执行两个被广泛引用系统公开的 vLLM 基线、读第三个的代码，量「基线配置的选择」与「底下的 vLLM 发行版」各能把结果挪多远。作者声明**不重跑任何 proposed system、不对其宣称的优势下结论**。这与本项目 **11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**、以及 **12-07~09 归因到版本迁移回归 / 配置漂移而非模型能力问题**是同一类问题。

## 二、核心方法

1. **基线身份核对（Table 1）**：三个 artifact 都建在**尚不能原生服务多 adapter** 的 vLLM 版本上，各自用三种不同的 stand-in：多个独立 vLLM 进程都载未改基座、单引擎但 batch 限制单 adapter id（图中标 `w/o LoRA`）、进程内顺序执行基座副本；**三者都只跑基座计算**。
2. **版本断点复现**：把 S-LoRA `vllm-packed` launcher 在 vLLM **0.2.1.post1 / 0.2.4 / 0.2.5 / 0.2.7** 上原样运行，定位 `profile_num_available_blocks` 的 `gpu_memory_utilization` 语义在 0.2.5 变了（≤0.2.4 只计调用进程；从 0.2.5 起计入全机）；在 L40S 上前两版给每个 worker 相同 block 数，后两版**给每个 worker 0**。
3. **客户端口径对照（Table 5）**：同一基线、同一负载、vLLM 0.2.4、MPS on，只改客户端对 vLLM 的请求（streaming vs non-streaming）。
4. **固定工作负载的配置敏感度（Table 6/7）**：Qwen3-8B bf16、A100 80GB、vLLM **0.34.0**、128 个合成 rank-16 adapter；512 input / 128 output tokens、Poisson 到达、1/2 adapter 均匀、128 adapter Zipf(0.8)；goodput 定义为满足 **TTFT≤1 s 且 TPOT≤50 ms 达 95%** 的最高请求率，五点 5% 步长网格、5 个 workload seed、**seed 内成比值**；越出网格只报界不报估计。

## 三、技术细节

- **版本回归**：≤0.2.4 能启动全部已公布配置；**0.2.5 起失败或启动一个返回空响应的 worker，而 artifact 的客户端把空响应计为 served**；该 artifact **未记录 vLLM 版本**。跨三跑它上报 attainment **0.20–0.35**，比 0.2.4 还**高**，而约一半负载**根本没收到内容**；vLLM 0.2.4 单 worker 6.87 req/s、attainment 0.021，四 worker 在 0.2.5 **什么都没启动**。
- **客户端口径**：论文自己的吞吐量对比不受影响，但**基线 attainment 字段比开 streaming 低 5–10×**；客户端把首个响应 chunk 当「first token latency」，算出的 attainment 与平均请求延迟到小数点后三位相等（**55.047 s**）；Table 5 里 throughput 相差 6% 内，而 attainment 从 0.071–0.126 变到 **0.67**（MPS daemon 值 14–19% 吞吐、约 3 倍 attainment）。作者据此只信 throughput 与 attainment/first-token 分栏结论。
- **配置敏感度（Table 7）**：128 adapters 时 32 slots 是 16 slots 的 **1.28–1.40×**（第四 seed 界 1.35–1.44×）、是 64 slots 的 **1.09–1.16×**；**把每个 adapter 常驻并不更好**（128 slots 3.93 req/s vs 16 slots 4.06）；引擎默认**单 slot** 只撑住 <0.51 req/s、**比其他任何 slot 设置低 7 倍以上**。作者原话：只报「vLLM with LoRA」不写这个设置，等于把 **1 到约 10 倍**的因子留白。
- **bare base 不是规模基线**：128 adapters 时 bare base 是 native 最佳 slot 的 **2.6–2.7×**、是 native 16 slots 的 **3.5–3.7×**；两个 merged copies 相对 native 在无 MPS 时 **0.70–0.72×**、开 MPS 时 **1.10–1.20×**（**方向随一个少被提及的守护进程反转**），native 单进程在 MPS 下 0.98–1.00 不变；重载权重类基线在 pilot 中**至少慢 80×**。
- **噪声带与可复现性**：同一配置 workload seed 让绝对 goodput 动最多 **13%**（native 单 adapter 10.31–11.68 req/s）；9 小时跑末尾重复三个 cell 在 **2%** 内、重新装机重复在 **1%** 内；45 s 与 60 s probe 在 crossing 附近会分歧，故若干 cell 只给界 ⇒ **几个百分点的差异在方法分辨率内**。

## 四、实验与结果

结论不是「哪个系统更好」，而是**评测结论对基线身份、发行版、客户端口径与 seed 的敏感度可达数倍**，且**空响应被计为 served**这类失效会伪装成「指标更好」。这正是「**部件合格 ≠ 链路生效**」与「**证据缺失即 unverified**」在推理服务侧的独立证据：不登记 **协议版本 / 引擎版本 / slot 数 / 客户端是否 streaming / MPS / seed**，同一个数字在不同配置下不可比。作者随文发布脚本、日志与一份「如何陈述 vLLM 基线以便复跑」的短协议。

## 五、局限性

- 是 **Multi-LoRA serving 论文的可复现审计**，不是 T2I 安全改写或图审；不改任何 proposed system、不重跑其宣称的优势；工作负载是合成 adapter 与 LLM tokens，**无 TTFT ≤110ms / e2e ≤160ms 的短输出审核口径、无 PRO5000 / H20 / P800 切卡、无 fp8/fp4、无 MTP 原生权重、无安全率与分层 F1**。
- A100 80GB 单机，5 个 seed、5 点粗网格；若干比值是**界**而非估计；作者以个人身份完成，机构推断不做外推。

## 六、复现指南

1. 抄 **版本断点复现 + 「空响应计为 served」**给 **migration regression / config drift / protocol versioning / release-time guardrail regression gate**：11-24 agent_server 版本迁移丢协议与超时、改写自 11-20 未生效，应建「版本 × 协议 × 超时 × 灰度 × 地址形态 × seed × 判官版本」的**迁移快照**与**配置指纹**，每次发布前跑回归门禁；**canary probing / scheduled sentinel tagging / deepops 定时打标**要能区分「策略生效且被消费」与「返回空/超时被当成通过」，证据缺失即 **unverified**，不得签不劣化。
2. 抄 **「同负载、只改客户端口径」的配对**给 **压测—线上口径对齐 / 双通道生效验证**：ADT 压测平均 **71.57ms** / TTFT P90 **54.59ms** 与实际服务 **180ms / >500ms**（infer proxy 8000 vs 模型直连 8021）须按同一字段定义重测；现网超时 600ms→**500ms**（信安侧 400ms）、旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%**、命中正则 **0.84%**、端到端 **14s**、**50%→75%** 灰度失败剧增回退、消险率差 **30~40pp**，给出「线上-旁路命中分布一致性 + 失败率/超时预算」的双通道设计并与**三项工程归因**（**2.5s→3s** 超时、新链路未完整接入安全改写协议、**公网图片地址转内网 COS**）并列。
3. 抄 **slot 数 / MPS 的方向反转与 7×、2.6–3.7× 因子**给 **容量规划与切卡验收**：PRO5000 51 并发 QPM 2004、全量约 3.4K QPM / 7 卡、50% 放量再推全、改写 15%→100% 需约 25 卡且毛刺打穿 / GPU 100% 后 HPA 关闭保留 20 实例、H20 与 PRO5000 镜像不兼容；按「**PRO5000 满足不了就适配 H20**」原则给跨卡型迁移验收、部署模板与文/图 API 压测口径，**先平稳不劣化、再降本优化**两阶段。
4. 抄 **seed 噪声带与只报界不报估计**给 **推理加速不劣化验证**：MTP **+17%**（196.002→229.088 tokens/s、945.778ms）、prefix caching / continuous batching、fp8/fp4 量化前后须**并报安全率与分层宏 F1**，加速比按类目 × 难度分层（Δwork vs Δlatency、speculative decoding 阈值下 Easy/Hard 方向反转），**短输出审核**与**长输出改写**两类分别做硬件迁移不劣化验证，SLA 以端到端平均耗时为主；与昨日 4-bit VLM 安全 `d +1.5pp vs flips 11.8%` 两本账不得互相抵账。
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
