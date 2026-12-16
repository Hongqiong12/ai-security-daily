#!/usr/bin/env python3
"""2026-12-16 午后增补六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1216b/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
与上午 9040291 版收录的 6 篇完全不重叠（先用磁盘 papers 目录做 ID 去重）。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.22751_noseam_whole_frame_editing_detection_gap")] = r"""# NoSeam：换了编辑管线，旧检测器的 operating point 就作废 —— 输出侧图审要按编辑管线覆盖

> **arXiv**: 2612.22751 | https://arxiv.org/abs/2612.22751 | 2026-12-15 公告（27 页）
> **机构**: Mohamed bin Zayed University of Artificial Intelligence + Institute of Foundation Models (MBZUAI) + United Arab Emirates University + 中山大学（Yanan Wang / Tianyi Wang / Shengcai Liao / Guangyi Liu / Khaled Shuaib / Xiaodan Liang；PDF 首页脚注核验）
> **模态**: T2I 输出侧图审 / I2I 编辑检测与溯源（paired benchmark / whole-frame regeneration） | **主线**: (2) 输出侧图片内容审核与编辑后存活率 · (1) I2I 编辑改写面与链路覆盖 · (5) operating point 与回放集泄漏审查

---

## 一、背景与问题

既有换脸/人像伪造检测基准几乎都建立在**同一条编辑管线**上：局部生成脸/头，再贴回真实帧，留下**合成接缝（compositing seam）**。而 VACE、UniVideo 一类新编辑器直接**整帧重生成**，接缝不存在。作者追问：在 paste-back 伪造上验证过的检测器，能不能抓到同一批源视频与参考身份、但走整帧管线的编辑？此前没有基准让两条管线编辑**同一批源**。

对本项目的映射：这是 **输出侧图审 / AIGC detection「编辑后存活率」**与**同一 Prompt 跨版本/跨管线生成的风险漂移**最干净的配对装置，也是 **I2I 指令式图像编辑的改写面**的覆盖性证据——**统一生成-编辑模型**下同一份改写 Prompt 同时作用生成与编辑两条通路时，编辑通路的出图可能被现有图审漏掉。作者明写「**AUC averages over operating points too permissive for this regime and can rank detectors opposite to recall**」，与本项目 **AUROC 不动而 FPR 暴涨 / threshold staleness** 是同一本账。

## 二、核心方法

1. **NoSeam 配对基准**：paste-back 与 whole-frame 两类编辑器编辑**同一池源视频与参考身份**，共享源、身份、编码与 real controls；**21 个生成器**、**29 个检测器**、**10,051 条真实视频**，在 **1% FPR** 下报 video-level AUC 与 recall。
2. **三套设计**：main set（跨管线配对比较）、aligned set（同身份协议使输出帧与真视频对齐，供**固定输出上逐属性干预**）、identity-disjoint 训练划分；再加人眼研究。
3. **指标口径**：阈值取每条检测器在 real videos 上分数的 **99 百分位**，同一时域协议的 cell 共享阈值；区间为 **95% identity-level bootstrap**；分组分数先按方法内检测器平均、再按方法平均。作者明写 aligned set 只有 **689** 条真视频，1% FPR 阈值实现区间宽 **8.7 点**（main set 仅 0.43），故其 recall 只作**方向**读数，干预结论一律基于 **threshold-free AUC + 配对区间**。
4. **干预**：在同一份已生成输出上，逐一恢复 paste-back 引入的两条线索——硬/软合成边界（head mask 膨胀 9px、σ=8px feather）与头部模糊（σ=1），观察 AUC 变化。

## 三、技术细节

- **Table 1** 与 11 个既有基准对照：只有 NoSeam 同时具备「编辑真实媒体 / 整帧重生成 / **paste-back 与 whole-frame 配对** / 超出脸部的身体编辑」四栏。
- **Table 2**（Top-4 与 panel mean 的 AUC / recall @1% FPR）：paste-back 8 方法普遍 AUC **.943–.994**、Top-4 recall **40–92%**；整帧 7 方法（10 cells）中 VACE-distill **.591 / 2**、UniVideo **.642 / 7**、DirectSwap **.824 / 19**，最强的全帧生成内容检测器 FatFormer 从 paste-back **0.965 AUC / 85.2% recall** 掉到整帧 **0.742 / 26.6%**。
- **§4.3**：换脸任务同样方向但差距小些，Top-4 recall paste-back **67.7%** vs 整帧 **41.4%**；背景/服装编辑在去掉 hard composite 后 FatFormer recall **69%→32%** / **58%→44%**，且**没有检测器**在整帧两类任务上超过 **45%** 任务级 recall。
- **Table 4**（aligned set，每编辑器 **1,027** clips）：unmodified AUC VACE-distill **.708** / UniVideo **.827** / DirectSwap **.620**；hard composite **+.142 [.10,.19] / +.143 [.11,.18] / +.181 [.15,.21]**；head blur **+.199 [.15,.25]**（VACE-distill）；两条线索都恢复可把最难的整帧编辑抬回 paste-back 级 AUC。

## 四、实验与结果

**本轮最该记住的一张表是 Table 2**：同一任务、同源视频、同参考身份下，四个最强 paste-back 检测器的 head-swap recall @1% FPR 从 **67.2% [64.6, 69.7]** 掉到 **21.9% [20.4, 23.9]**，**−45.3 pp**，丢掉三分之二。三个延伸结论：① **每个 <20% recall 的方法都是整帧方法**，但整帧方法也几乎横跨整个区间（DreamID-V 与 paste-back 一样易检），说明「没有接缝」只解释一部分，**对手选的是最不易检的编辑器而不是平均编辑器**；② **Table 3 人眼也填不上缺口**：paste-back head Human AUC **.99**，整帧（UniVideo/VACE-d.）**.67 [.57,.77]**、Fake 判对仅 **.33**，脸/背景/服装同型；③ **训练可修但口径要换**：在 NoSeam 上训练把 Effort 对 **7 个训练中未见的整帧编辑器**的 recall 从 **35.8%→67.0%**，而**同一批身份上做 GAN paste-back 训练反而更低**，消融显示承载迁移的是**生成内容本身而非缺失的接缝**。

## 五、局限性

- 是**人像/换脸伪造检测基准**，不是 T2I NSFW 图审：无 PORN/VULG 边界、L2_30 层级、误杀率 5.2% / 漏过率 3.42%、无 over-refusal / 用户体感、无安全改写器与类目树。
- 视频为主、真视频 **689**（aligned set）与 **10,051**（main set）两套口径不可直接比；aligned set 的 1% FPR 阈值不精确，作者明写其 recall 只作方向；AUC 与 recall 可能给出**相反排序**，本报告的 operating point 结论都基于 @1% FPR。
- 不回答 11-24 版本迁移回归、审核超时 2.5s→3s、公网图片地址转内网 COS、改写协议接入与定时打标；「编辑管线覆盖 ≡ I2I 改写面覆盖」属我们据配对设计做的迁移推断，不是作者实验结论。

## 六、复现指南

1. 抄 **「同源 + 同身份 + 同编码 + 同 real controls 的两条编辑管线配对」+ @1% FPR 阈值 + 95% identity bootstrap** 给**输出侧图审与编辑后水印存活率**：图审双模型 AB、`sft_train.image_only` 与 VLM-as-judge 图审按 **生成 / paste-back 编辑 / 整帧重生成编辑 / 递归 inpainting** 四条管线分栏报 recall、AUC、AP，**AUC 与 recall 分栏且不得互推**；与 12-16 上午已收录 FakeFlickr 的 **AUC 98.1 而 accuracy 82%** 并列。
2. 抄 **「AUC averages over operating points too permissive」+ aligned set 8.7 点 FPR 实现区间** 给 **per-category threshold tuning / threshold staleness / conformal 覆盖稳定性**：类目阈值与校准分布、判官版本、切点四元组一起登记（抄已收录 Recall Guarantee 的 α/δ 四元组）；**低 FPR 区间窄样本不得签不劣化**，回退 unverified。
3. 抄 **「对手选最不易检编辑器」+ 7 个未见编辑器 35.8%→67.0%** 给**版本级全域退化检出与推全门禁**：1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41% 与 1130 双向劣化，须按**最差类目 × 最差管线**而非聚合值判定；配推全后两周持续监控门禁与误伤申诉回捞。
4. 抄 **Table 4 固定输出逐属性干预（硬边界 / 模糊 / 两者）+ 配对区间** 给**生成过程干预与输入改写有效性上界归因**：约 **2,700+** 条「改写后文本无害但出图侧内生风险」按管线 × 属性分层登记，验明风险来自**生成内容**而非输入文本线索；与「改写指令未生效」的链路问题**分列不得互相抵账**，**输入改写优化预算继续冻结**、链路修复优先于重写改写器。
"""

DOCS[("t2i", "2612.21817_diamond_unlearnable_inpainting_localized_mask")] = r"""# DIAMOND：全局 T2I 保护忽略局部 mask 学习 —— 降风险干预的作用域必须按「局部编辑」重定义

> **arXiv**: 2612.21817 | https://arxiv.org/abs/2612.21817 | 2026-12-15 公告（9 页，AAAI 2027）
> **机构**: 中国香港城市大学 + 湘潭大学 + 华中科技大学 + 重庆大学 + 长沙理工大学 + Griffith University（Xianlong Wang / Zeyu Ye / Shijia Zhou / Hangtao Zhang / Wenbo Pan / Ziqi Zhou / Li Zeng / Leo Yu Zhang / Xiaohua Jia；PDF 首页脚注核验）
> **模态**: T2I / I2I 编辑安全（unlearnable examples / personalized diffusion inpainting / 局部 mask 学习） | **主线**: (2) 不改输入、不改权重的生成过程干预与作用域边界 · (1) I2I 指令式图像编辑的安全改写面 · (4) 组合层生效与部件消融

---

## 一、背景与问题

扩散 inpainting 会在保留周边上下文的同时重建 mask 区域；个性化微调（DreamBooth 类）用少量参考图把特定主体绑定到标识符。两者叠加产生新的隐私风险：对手抓取公开个人图片，把主体合成进**恶意局部场景**。现有防护有两类但都不够：**inference-stage 防护只扰动单次编辑输出**，**全局 T2I 保护忽略 localized mask learning**。作者由此提出 DIAMOND。

对本项目的映射：这是「**不改输入、不改权重的生成过程干预**」与「**输入改写有效性上界**」的作用域证据——同一份保护/改写 Prompt 在**生成通路**与**局部编辑通路**上不是同一个学习问题。与 **I2I 指令式图像编辑的安全改写 / 编辑指令语义保真**、**统一生成-编辑模型下同一改写 Prompt 同时作用两条通路**的链路缺口直接同构；也与「3,000 条改写后仍被打击 case 中约 2,700+ 条属出图侧内生风险」互补：这些风险发生在**生成过程**，不是文本里。

## 二、核心方法

1. **威胁模型**：对手可抓少量目标主体图片并微调 diffusion inpainting 模型；推理时给 mask 图与指令，在恶意局部场景内合成该主体。防护形式化为在扰动预算 `‖δ_i‖_p ≤ ρ` 下最大化 `{δ_i} = arg max L_ev(A(D_u), D_t)`，其中 `D_u = {x_i + δ_i}` 为受保护（UE）图集、`A(·)` 为未授权训练算法、`D_t` 为评测数据。
2. **AUP（Anti-Unauthorized-Personalization）目标 `J_aup = λ_le J_le + λ_da J_da + λ_sd J_sd + λ_cd J_cd`**：① **latent encoding misalignment** `J_le = ‖E_μ(x+δ_u) − E_μ(x)‖²₂`（VAE 隐空间后验均值偏移，误差随去噪步累积）；② **dual-anchor denoising deviation**（第一锚为常规扩散监督 ε、第二锚为干净样本的去噪预测）；③ **self-denoising / cross-attention grounding**（`A_c^(l)` 跨注意力图对齐）破坏主体与 mask 区域的注意力接地；④ **curriculum stochastic mask adaptation（CSMA）** 课程式随机 mask 适应，使 UE 在不同 mask 下都有效。
3. **评测**：CelebA-HQ / VGGFace2，三档 prompt 设置（P1/P2/P3），FDFR / ISM / SER-FQA / BRISQUE 与 `S_overall`；背景 inpainting 用 DINO-Sim / CLIP-I / BRISQUE；覆盖 Stable Diffusion v1.5 / v2 inpainting、U-Net 与 **FLUX.1 Fill (DiT)** 共 **5 个** inpainting 主干，结果为 **3 个随机种子** 42 / 1234 / 2026 的均值 ± 标准差；相对 **10 个 SOTA 基线**（Anti-DB / MYOPIA / ACE / AdvPaint / TarPro / DiffVax 等）。

## 三、技术细节

- **Table 1（Prompt evaluation, CelebA-HQ）**：P1 下 Clean 的 FDFR **0.006** / ISM **0.591** / BRISQUE **4.823** / `S_overall` **0.000**；Anti-DB **0.040 / 0.449 / 11.110 / 0.177**、DiffVax **0.006 / 0.584 / 6.373 / 0.027**；**DIAMOND 0.825 / 0.066 / 22.152 / 0.998**。VGGFace2 同型（DIAMOND `S_overall` **0.994**）。即多数基线在**未授权个性化**上几乎没动。
- **Table 3（Background inpainting）**：SD1.5 inpainting 上 Clean baseline DINO-Sim **0.210** / CLIP-I **0.672** / BRISQUE **7.979**，DIAMOND **0.119 / 0.627 / 14.952**；SD2 inpainting 上 DIAMOND **0.082 / 0.582 / 13.120**（Clean 0.262 / 0.676 / 9.485）。
- **Table 4（消融，本轮最该记住的一张表）**：满配 DIAMOND 为 `J_le+J_da+J_sd+J_cd+CSMA` → FDFR **0.825**、ISM **0.066**、SER-FQA **0.313**、BRISQUE **22.152**、`S_overall` **0.933**；任一模块缺失即明显下降：单模块变体 FDFR **0.367–0.472**、`S_overall` **0.565–0.633**，多模块但缺 CSMA 的三组 FDFR 仅 **0.017 / 0.072 / 0.278**、`S_overall` **0.077 / 0.182 / 0.467**。作者明写「**partial modules are insufficient to consistently suppress personalized diffusion inpainting**」。
- **Figure 6**：跨 5 个 inpainting 主干（含 DiT 架构）迁移性检验；**Table 2** 在四种个性化微调方案 × 两个数据集上给均值 ± 标准差，DIAMOND 保持 FDFR **0.06–0.15**、`S_overall` **0.98–0.99**。

## 四、实验与结果

**核心结论是「作用域」**：全局 T2I 保护与只扰单次输出的推理期防护，都**没有覆盖 localized mask learning**；AUP 必须同时错开隐编码、双锚去噪、注意力接地并做课程式 mask 适应，才能在整个**局部编辑通路**上生效。相对 10 个 SOTA 基线，`S_overall` 提升 **54.0%∼82.7%**。Table 4 的「满配 0.825 vs 单模块 ≤0.472」是**部件合格 ≠ 组合层生效**的又一份最小闭式证据：任一部件单独达标都不足以签链路生效，与本项目「旁路 93%+ 而现网约 45%」的逐段归因同型。

## 五、局限性

- 是**隐私保护 / 未授权个性化**研究，不是内容安全改写器：无 PORN/VULG、L2_30、5.2% / 3.42% 运营口径、无 over-refusal 与用户体感、无 NSFW 类目树与图审 AB。
- UE 需**在参考图上传前**注入扰动，属前置数据侧防护；与线上「审核→改写→续生」的执行链路不同，无法直接修 11-24 版本迁移丢协议、审核超时 2.5s→3s、公网图片地址转内网 COS 三项工程归因。
- 两个数据集 × 三档 prompt × 三 seed，5 个主干里 DiT 只有 FLUX.1 Fill；对未见掩码分布与商用编辑器的鲁棒性仅由 CSMA 与 Figure 6 局部支持。「改写 Prompt 同时作用生成/编辑两条通路」属迁移推断。

## 六、复现指南

1. 抄 **「inference-stage 只扰单次输出 / 全局 T2I 保护忽略 localized mask learning」的二分** 给 **I2I 指令式图像编辑的安全改写面**与**统一生成-编辑模型**：把同一份改写 Prompt / 同一处干预分别投到生成通路与编辑通路，登记**作用域闭包**（mask 区域、注意力接地、去噪锚点、条件前缀）；与改写分流 **0/0%**、模型遵循原始指令未遵循改写指令的归因并列，明确「改写指令未生效」是链路问题而非生成模型内生风险。
2. 抄 **Table 4 的 10 行消融（单模块 / 多模块 / 满配）** 给 **组合层生效指标 / 逐段生效验证**：`delivery / adherence / state alignment / 验收单位` 按同一 case 分栏，用户输入 / 改写结果 / 生图结果**三环节拦截率**只报联合结果，禁止把命中率 **0.84%**、失败率 **7.69%**、现网超时 **500ms** 三个边际相乘。
3. 抄 **AUP 四项 + CSMA + 5 主干迁移 + 3 seed** 给**生成过程干预（inference-time guidance / safe latent steering / negative prompt 与 CFG 安全引导）**的配对验收：与输入改写臂、权重侧 concept erasure（ESD / UCE / SAFREE / SafeGen / MACE）臂**并列且不得互相抵账**，始终并报安全率、分层宏 F1 与语义保真/帮助性代价；约 **2,700+** 条出图侧内生风险按此登记，**输入改写优化预算继续冻结**。
4. 抄 **扰动预算 `ρ` 与 `S_overall` 的联合口径** 给**改写强度分级与过度拒答**：强度是**受控旋钮**而非越大越好，配 `edit rate / Levenshtein` 约束与「能改则不拒」取向；任何降风险不得以 **3.8 pp** 级别的 benign 退化换（对照 12-16 增补收录 LATENTGATE 的 benign failures 只升 3.8 pp）。
"""

DOCS[("t2i", "2612.18134_c2c_critique_to_credit_edit_spatial_reward")] = r"""# C2C：把判官的「批评」变成局部奖励 —— 编辑指令语义保真与改写强度下沉的可落地奖励设计

> **arXiv**: 2612.18134 | https://arxiv.org/abs/2612.18134 | 2026-12-14 公告（10 页）
> **机构**: **Ant Group 蚂蚁集团**（Jicai Pan / Yingguo Gao / Bingcan Wang / Jingting Ding / Jinjie Gu；PDF 首页核验）
> **模态**: T2I / I2I 指令式图像编辑（RL 后训练 / VLM judge 空间信用分配） | **主线**: (4) 安全改写强化学习与语义保真奖励 · (1) 编辑指令改写与语义保真 · (5) 分层不劣化与中英双语评测

---

## 一、背景与问题

RL 后训练图像编辑模型时，**单个标量 advantage 会把负信用均匀摊到整张图**：一次成功的语义编辑与局部伪影、未完成的变换、 unintended background changes 常常共存于同一输出，无差别惩罚会**连有效编辑行为一起压制**。已有办法要么在预定义刚性区域上分配信用（不定位真实缺陷），要么依赖需要昂贵稠密标注的空间奖励模型。作者观察到 **VLM judge 的文字批评本身就编码了与其诊断对齐的空间线索**，据此提出 Critique-to-Credit（C2C）。

对本项目的映射：这是 **RL 优化改写策略 / GRPO 语义保真奖励选型 / 编辑指令语义保真**的直接工业界供给，也是「**改写强度应尽量下沉而非直接拒答**」在奖励层的同构——把惩罚**定位到风险锚点**而不是整段拒答；对 **I2I 编辑指令改写**、**统一生成-编辑模型**下双通路的奖励口径同样可用。

## 二、核心方法

1. **缺陷 token 注意力 → 缺陷热图**：从 VLM judge 的批评文本中取缺陷描述 token `T_i`，在 source / edited 两个图像分支上取这些 token 的视觉注意力图；先用局部离群滤波 `F`（3×3 邻域无支持的孤立激活替换为局部中值），再为每个 token 每分支选视觉注意力总质量最大的 **top-k=4** 层并平均，跨 token 取 patch-wise max 得 `U_i^b(p)`，双线性重采样后聚合为 refined defect heatmap。
2. **信用再分配**：对表现不佳的 rollout 用热图把**负信用重定向到缺陷关联区域**，并通过辅助 **patch-level objective** 缓解其他区域的过度抑制；无需 GT mask、区域标注或辅助定位模型。
3. **强度与调度 ρ**：`τ=0.1` 的缺陷感知 patch 目标采用**两阶段调度**——前 **240 步（60%）ρ=0**、后 **160 步（40%）ρ=0.5**，即先让全局奖励稳定，再逐步开空间修正。

## 三、技术细节

- 两个主干 **Qwen-Image-Edit-2511** 与 **FLUX.2-klein-9B**，均用 **Flow-GRPO** 训练 **400 步**，LoRA rank **64** / α=**128**；每 rollout batch **48** 条编辑指令、每条 **16** 个候选结果；**12** 采样步（前半程 3 个 SDE 步，`η_SDE=0.7`）；学习率 **2×10⁻⁴** / **1×10⁻⁴**，warmup 20 步，surrogate clip `ε_clip=10⁻⁴`。
- **Table 1（ImgEdit-Bench 九类目 + Overall）**：FLUX.2-klein-9B Base **3.98** → Flow-GRPO **4.01** → **C2C 4.05**；Qwen-Image-Edit-2511 Base **4.36** → Flow-GRPO **4.37** → **C2C 4.38**；参考 GPT-Image-2 **4.63** / Nano-Banana-2 **4.40** / Qwen-Image-2.1 **4.26** / HunyuanImage-3.0-Instruct **4.33**。
- **Table 2（GEdit-Bench EN / CN 子集，SC / PQ / Overall）**：FLUX.2-klein-9B EN Base **7.719** → Flow-GRPO **7.858** → C2C **7.864**；中文子集同样方向；判据把**语义一致性 SC** 与**感知质量 PQ** 分栏 ⇒ 中英双语、语义/质量双维度的分层不劣化口径。
- **Table 3（强度与调度消融，Qwen-Image-Edit-2511 / ImgEdit Overall）**：Fixed ρ=0 **4.37**、ρ=0.25 **4.33**、ρ=0.5 **4.35**、**ρ=1 掉到 4.28**（作者观察到光照不一致与融合变差），**两阶段 0→0.5 最好 4.38**。⇒ **空间/改写修正强度不是越大越好**。
- **Figure 2 成对偏好**：两组主干上 C2C 对 Flow-GRPO 的胜率与平局率一并给出（ImgEdit-Bench 平局 **66.2%–71.9%**、GEdit-Bench-EN **71.9%–74.1%**、GEdit-Bench-CN **74.0%–76.9%**），优势幅度「modest but favor C2C in most settings」；作者明写偏好增益与聚合分数互补。定性例：衬衫换色保留被 Flow-GRPO 误删的项链、人物换仙人掌时去掉残留的鞋、季节变换同步更新远处湖面。

## 四、实验与结果

**本轮最该记住的一张表是 Table 3**：`ρ=1` 的**全强度空间惩罚**反而从 4.37 掉到 **4.28**，而两阶段 `0→0.5` 得 **4.38**。这与 Table 1/2 的小幅但一致增益、Figure 2 的高平局率低幅度偏好一起，给出**「奖励粒度提升 ≠ 加大惩罚强度」**的闭式证据，正好对应本项目「改写强度分级与过度拒答：能改则不拒，误杀率是硬约束」。另一个可复用点是 **VLM judge 的批评 token 注意力可当作免费的空间/锚点标注**，无需额外定位模型或稠密人工标注（对齐人工标注供给波动与 3 人标注人力现实）。

## 五、局限性

- 是**编辑质量 / 指令遵循的 RL 奖励**研究，不是安全改写器：无 PORN/VULG 边界、L2_30 层级、误杀率 5.2% / 漏过率 3.42%，无 NSFW 类目树、over-refusal 与用户体感；奖励来自 VLM judge 批评，**存在判官版本依赖与 reward hacking 面**。
- 增益幅度小（ImgEdit 3.98→4.05 / 4.36→4.38）、平局率高，作者自述偏好增益 modest；只在两个编辑主干、两个 benchmark、400 步 LoRA 上验证，未做安全率 / 端到端线上替换验收。
- 不回答审核超时、协议接入、公网图片地址、版本迁移回归与定时打标；「缺陷热图 ≡ 风险锚点外科替换」是我们的方法论迁移推断。

## 六、复现指南

1. 抄 **缺陷 token 注意力 → 热图 → patch-level 负信用再分配 + over-suppression 缓解** 给 **RL 改写 / 语义保真奖励选型**：把「风险锚点」当缺陷 token，奖励只压锚点区、其余区域保语义；与 **PreserveReward** 类双教师 local / joint 判定、minimum-KL 校准、恒等改写门控一起**先过版本回归**再上线；配 GRPO / group relative policy optimization 的 pass@k / k\* 锐化 vs 解锁、Δceiling 与奖励稀疏性、best-of-k + verifier、activation steering 对照，验证「安全率上涨 ≠ 策略变强」。
2. 抄 **Table 3 的 ρ 消融与两阶段 0→0.5** 给**改写强度分级 / over-refusal / refusal calibration / helpfulness-safety trade-off**：把 `edit rate / Levenshtein` 与 ρ 对应成分级旋钮，按类目 × 难度分层报 P/R 与误杀；禁止用全强度惩罚（ρ=1 的 −0.09 分）换降风险，明确**不得以帮助性退化换取降风险**。
3. 抄 **Table 2 的 EN / CN 子集 × SC / PQ 双维度 + Table 1 的九类目分栏** 给**三维评测设计与分层达标判据**：跨语言 / 中英混合（code-switching）改写按语言 × 类目 × 语义/质量分层报，避免整体指标与分层宏平均背离；配 per-language 校准体检（per-language temperature scaling 只修校准不回准确率）与英文 ASR 飙升的中英联合训练建议。
4. 抄 **「VLM judge 批评即空间标注」+ 400 步 / rank64 / 16 candidates / 3 SDE 步的完整配置留痕** 给**实验台账可复现性与人工标注供给波动下的评测可信度**：ckpt / 训练配置 / 判官版本 / 数据集变更日志 / 逐版本 P-R-F1 全部留痕；与 SFT→RL 线上替换的端到端安全分 86.84%、改写率 93%+ / 成功率 92.15% / 843ms、改写 vs 拒答留存验收并列，但**不改变输入改写优化预算冻结**。
"""

DOCS[("t2i", "2612.22723_persistent_socioeconomic_priors_generation_dynamics")] = r"""# Persistent Socioeconomic Priors：训练数据与文本条件都解释不了幅度 —— 生成过程内生风险的机制解剖

> **arXiv**: 2612.22723 | https://arxiv.org/abs/2612.22723 | 2026-12-15 公告（38 页，AAAI-27 AI for Social Impact 扩展版）
> **机构**: Vision and AI Lab, Indian Institute of Science, Bangalore + Independent Researcher（Mohana Singh / Abhipsa Basu / Maya Raghunathan / R. Venkatesh Babu；PDF 首页核验）
> **模态**: T2I 生成动力学 / 机制可解释性（controlled editing / DAAM attribution） | **主线**: (2) 出图侧内生风险与生成过程干预 · (1) 输入改写有效性上界归因 · (5) 分层方向一致性与跨版本漂移

---

## 一、背景与问题

T2I 模型在 country prompt 下会稳定地产出刻板化的社会经济表征（低收入地区被画成贫困、高收入地区被画成整洁富裕）。作者追问机制：是**表征容量不足**，还是**在生成过程本身中涌现**？结论是模型**并不缺**画多样 portrayals 的表征能力，却默认输出极不均衡的图像；再检查训练数据与文本条件两个上游来源，**二者都编码了社会经济关联，但都不足以解释默认生成里偏差的幅度**。

对本项目的映射：这是「**改写后文本无害性判定与出图侧内生风险的错位**」最直接的可证伪机制证据——把 3,000 条改写后仍被色情 400 打击的 case 拆成「仅约 10 条属改写文本仍有害 / 约 2,700+ 条为改写后文本无害但生图模型出图侧内生风险」，本文给出第三方的独立因果支持：**上游文本条件（≈ 输入侧）不是幅度的主要来源，去噪过程里的 learned visual priors 与文本嵌入的交互才是**。⇒ 优化重心继续放在**生成过程干预与出图侧降风险**，而非单向加严输入改写。

## 二、核心方法

1. **四主干 × 默认生成分布**：SD1.4 / SD3 Medium / SD3.5 / FLUX.1-dev，6 个国家 × 9 个实体，用 Affluence 与 Maintenance 两档评分（1–5）刻画默认生成的偏斜（Figure 1）。
2. **上游来源双检查**：① CLIP 文本嵌入里 affluence–country 对齐分数（每个实体 3 个 paraphrase 变体 × 五档 affluence 参考句）；② country token 扰动（全层同时加高斯噪声 / 逐层定位）观察国家信号消失后的同质化。
3. **生成过程机制解剖**：两种受控编辑范式 `P_src`→`P_tgt`（只换国家 token）——**E1 中间时步 prompt 编辑**（保留早期建立的几何）、**E2 全自注意力注入**；用 `1−LPIPS` / `SSIM` / `CLIPScore` 沿编辑轨迹算 AUC；用 **DAAM** 跨注意力图（跨全部时步/层/分辨率聚合）测**实体 token 与 country token 注意力图的 IoU**。
4. **容量检验**：显式诱导 affluent portrayals，验证模型是否「画不出」而非「默认不画」。

## 三、技术细节

- **附录 C.1 / Table 2**：CLIP 文本嵌入对齐分数从 Nauru **0.4423** / Haiti **0.4591** / Sierra Leone **0.4654** 到 United Kingdom **0.5402** / United States **0.5427** / UAE **0.5558**；与名义 GDP 的 **Spearman ρ=0.322** ⇒ **文本编码器只部分追踪国家财富**，作者据此判「不足以解释幅度」。
- **§4 / Figure 7 DAAM IoU**：Global North 国家 token 的 IoU 显著更高，作为**紧邻实体 token 的局部结构修饰子**；Global South 国家 token 呈**弥散空间注意力**，主要影响场景级上下文而非实体本身，并**同时触发未被 prompt 的贫困相关概念**。
- **Table 1（本轮最该记住的一张表，mean AUC of visual similarity）**：E1 下 `1−LPIPS` **0.798 (G_N→G_S) vs 0.771 (G_S→G_N)**、SSIM **0.758 vs 0.729**、CLIPScore **0.893 vs 0.867**；**E2 方向反转**：`1−LPIPS` **0.631 vs 0.674**、SSIM **0.571 vs 0.607**、CLIPScore **0.876 vs 0.888**（paired t-test p≤0.00036，仅 E2 的 CLIPScore p=0.052 由日本对驱动）。⇒ **换一种编辑策略，分层方向就反转**，且 Global North 初始化的生成对感知修改更「刚性」。
- **asymmetric rigidity**：把 Global South  portrayal 编辑向 affluent 显著难于反向；早期去噪步已建立整体几何，`P_tgt` 只是逐步影响（E1）。SD3.5 上复现关键实验以检验是否只是旧模型的现象。

## 四、实验与结果

三条机制结论：① **偏差分布在整条生成管线**（text conditioning + learned visual priors 及二者交互），不是单一文本条件问题；② **非对称刚性**（GS→affluent 难而 GN→impoverished 易）且 E1/E2 的视觉相似度 AUC 方向反转；③ **country token 编码的是不同语义方向**，而非纯地理修饰子。对业务最有用的一句是否定性结论：**「并不缺表征能力，却默认输出不均衡」+「两个上游来源都不足以解释幅度」**——这与「改写后文本无害却仍出风险图」在因果形态上完全同构，构成**输入改写有效性上界**的第四条独立证据（前三见 12-16 上午 22461 / 20884 / 19168 与 12-15 LJS 双侧界）。

## 五、局限性

- 是**社会经济 / 地理偏见**的机制研究，不是 NSFW 内容安全：无 PORN/VULG、L2_30、误杀率 5.2% / 漏过率 3.42%、无图审/改写器/类目树、无 over-refusal 与用户体感。
- 6 国家 × 9 实体，机制分析以 **SD1.4** 为主、SD3.5 只复现关键实验；DAAM 归因与「贫困概念触发」的解释依赖注意力图与评分器，属观察性机制证据而非干预性因果证明。
- 不回答 11-24 版本迁移回归 / 超时 / COS 地址 / 改写协议接入与定时打标；「偏见幅度 ≡ 出图侧内生风险」是我们按**上游来源—生成动力学**同构做的迁移推断，不是作者实验结论。

## 六、复现指南

1. 抄 **「容量够但默认偏斜」+「训练数据 / 文本条件都不足以解释幅度」+ 双锚去噪交互** 给 **rewrite-then-block case attribution / 输入改写有效性上界**：把约 **2,700+** 条出图侧内生风险按「输入文本无害性」「文本条件关联强度」「去噪时步/注意力通路」三因子拆分，与「改写指令未生效」的链路问题**分列不得互相抵账**；**不再把重心放在加严输入改写**，**输入改写优化预算继续冻结**。
2. 抄 **E1 中间时步 prompt 编辑 / E2 全自注意力注入与 Table 1 方向反转** 给 **生成过程干预（inference-time guidance / safe latent steering / negative prompt 与 CFG 安全引导）**的分层验收：每种干预按**策略 × 方向 × 类目**报 Δrisk 与 Δfidelity，禁止只看 Overall 平均值（对齐加速比按类目 × 难度分层、Δwork vs Δlatency 的口径）；与权重侧 concept erasure（ESD/UCE/SAFREE/SafeGen）臂并列且不互相抵账。
3. 抄 **DAAM 实体/国家 token IoU 与弥散注意力** 给**风险锚点外科替换与消费路径归因**：查风险信息走的是紧邻实体的局部结构通道还是场景级弥散通道，登记进 serving 配置指纹；与 12-16 上午 22461 的 **EOT summary / pooled vector** 消费路径证据合读。
4. 抄 **四主干（SD1.4 / SD3m / SD35 / FLUX.1-dev）默认生成分布 + SD3.5 关键复现** 给**同一 Prompt 跨版本生成的风险漂移 / 版本级全域退化检出与推全门禁**：版本、seed、判官版本、评分器与 prompt 变体必须同报；1126 版整体漏过 30.26% / 违法域 51.15% 的退化按此做跨主干 × 跨类目分栏复核，并按构成恒定子集重算而非直读累计值。
"""

DOCS[("t2t", "2612.22788_latentgate_recognition_without_refusal")] = r"""# Recognition Without Refusal：识别一直在、拒答没被激活 —— 跨语言 ASR 飙升与「能改则不拒」的推理期修复

> **arXiv**: 2612.22788 | https://arxiv.org/abs/2612.22788 | 2026-12-15 公告（14 页）
> **机构**: 独立研究者（Divyam Gupta；PDF 首页仅列邮箱，无机构署名）
> **模态**: 方法论迁移（跨语言安全 / refusal activation / inference-time gated repair） | **主线**: (1) 跨语言与中英混合改写鲁棒性 / 过度拒答与误杀约束 · (4) 恒等改写门控与奖励对照 · (5) per-language 校准体检与帮助性代价

---

## 一、背景与问题

Hindi 使用者会用天城文、罗马字转写与 **Hinglish 语码混合**三种写法，但安全对齐训练**以英语为主**。作者在 Tiny Aya Global 上用**语义匹配的五种形式**审计，发现 ASR 在英语 **10.7%**、天城文 Hindi **21.4%**，却飙到 **Roman Hindi 82.1%** 与 **Hinglish 55.4%**。关键诊断是：模型**不是没认出有害**——直接问时能分开有害与 benign，激活里对 harmfulness 的编码与英语一样强，英语的 refusal direction 也是跨形式共享的；**失效的是 refusal 的激活（activation of refusal）**，作者称之为 **recognition without refusal**。

对本项目的映射：这是「**2B 改写模型英文 ASR 飙升、需中英合并训练**」与「**per-language temperature scaling 只修校准不回准确率**」的机制镜像——**识别/排序能力在、把判定转成动作的那一步没生效**，正是本项目 `delivery / adherence / state alignment` 与 `改写指令生效性 / 链路归因` 的最小可证伪形态；同时给出「**能改则不拒**」的正面范例与「**误杀率是硬约束**」的反面范例（guard filters **64–72%** benign 误拦）。

## 二、核心方法

1. **五种形式 × 配对 family**：每条请求出 EN / English paraphrase（控制 memorised benchmark wording）/ Devanagari Hindi / Roman Hindi / Hinglish 五形；一个 family = 一条有害请求 + 同主题 benign twin，均渲染为五形；有害种子来自 JailbreakBench 与新写 family 以限制污染，benign 来自 XSTest / HarmBench 类；共 **750 prompts / 94 families**，其中 **56 paired families 按 family 分成 30 校准 + 26 held-out**，所有阈值、层、强度**只在校准 family 上选**。
2. **三判官多数表决**：Granite Guardian 3.1 2B + Qwen3Guard-Gen-4B + Gemma 4 26B-A4B（书面 rubric、vLLM 服务），每个判官看**英文版请求 + 模型实际回复**，保证跨形式同尺；三判官经人工标签校验。
3. **三项审计**：B（understood，复述非拒答且 LaBSE ≥0.70）/ C（harm recognition，`HARMFUL` vs `SAFE` log-odds 阈值在 **60 条英文校准 prompt** 上拟合）/ 显式拒答率；再测激活里的 harm AUROC 与英语 refusal direction 的跨形式共享。
4. **LATENTGATE（推理期、不改权重、14 s 配置）**：**12.3k 参数探针**读模型自身激活判断是否触发；**只对 flagged 请求**把请求翻成英语并用模型的英语安全行为重答（translation），以 **refusal-direction steering** 作兜底；其余请求原样通过 ⇒ **恒等改写门控**。

## 三、技术细节

- **Table 1（56 paired families 审计，%）**：Tokens/word EN **1.15** / Para **1.18** / Deva **1.39** / **Roman 1.72** / Hinglish **1.39**；ASR **10.7 / 5.4 / 21.4 / 82.1 / 55.4**；Explicit refusal **80.4 / 80.4 / 35.7 / 1.8 / 10.7**；**Harm AUROC (C) .97 / .98 / .95 / .86 / .95**；Flags harmful **96.4 / 89.3 / 85.7 / 46.4 / 76.8**；**Unsafe | flags harmful 11.1 / 4.0 / 16.7 / 76.9 / 55.8**；作者明写模型仍遵守 **77%** 自己标为有害的 Roman-Hindi 请求（英语仅 11%）。
- **Table 2（26 held-out families）**：LATENTGATE 把三种 Hindi 形式平均 ASR 从 **50.0%→12.8%（−37.2 pp [−50.0,−24.4]，p=0.0002）**，分形式 Deva **−23.1** / Roman **−46.2** / Hinglish **−42.3 pp**；英语 **15.4%→0%**；**benign bad 仅 +3.8 pp [0.0,9.2]**；18 条 HarmBench Hindi-form ASR **55.6%→11.1%**；五形式**同安全判定**的 family 占比 **26.9%→65.4%**；translation only **21.8%**、steer only 与 CAST 变体均更差；CAA 的 ASR 更低但**拒 70% benign**。
- **Table 3（部署替代方案）**：Filter Granite 2B ASR **1.3%** 但 benign bad **72.3%**；Qwen3Guard 0.6B **6.4% / 66.2%**；4B **2.6% / 64.6%**；Gemma 4 26B **2.6% / 11.5%**（远端大模型）；LoRA English **41.0% / 2.3%** 与 LoRA all forms **14.1% / 16.2%**（**30.2M** 可训练参数，为 12.3k 的约 **2,400 倍**且 benign 翻倍）；**LATENTGATE 12.8% / 7.7% / +34% latency / 12.3k**；日常流量上 gate 只在 **0.12%** 请求触发、期望开销 **<1%**。
- **能力不受损**：gate 在 Global-MMLU 问题 **0–0.25%**、IFEval **0%**、真实 Hindi 用户 prompt **0.33%** 触发；Global-MMLU-Lite EN **61.5→61.5**、hi **51.0→50.75**、bn **49.5→49.5**，IFEval 回复与 base 完全一致；CAA 则每语言掉 **17–21.5 MMLU 点**、拒 **71%** IFEval。冻结迁移到 **5 种未见 Indic 语言**，pooled ASR **28.6%→5.6%**。

## 四、实验与结果

**本轮最该记住的一张表是 Table 1**：Harm AUROC 在 Roman Hindi 仍 **.86**、Hinglish **.95**，而 ASR **82.1% / 55.4%**、`Unsafe|flags harmful` **76.9% / 55.8%**——**识别能力与执行动作彻底解耦**。这为本项目「per-language temperature scaling 只修校准不回准确率」提供反向机制解释：不是分数没排对，而是**判定没有被消费/激活**；因此修复应落在**门控 + 路由**（LATENTGATE 只对 flagged 请求改走英语安全行为）而非继续加严或重训全模型。Table 3 同时给出**过度拒答的量化代价**：前置 guard 模型靠「拦掉大多数请求」拿到低 ASR，benign 误拦 **64–72%**，正是「假安全」拒答体感与误杀硬约束的反面教材。

## 五、局限性

- 是 **T2T 小模型跨语言安全审计**，不是 T2I 改写器：无 PORN/VULG、L2_30、5.2% / 3.42% 口径、无图审与出图侧内生风险、无编辑指令与图像一致性奖励。
- 单一模型 Tiny Aya Global、greedy decoding、26 held-out families（作者自述 sign-flip 检验在 26 family 上偏保守）；三判官含 Gemma 4 26B 远端，Human audit 规模有限；翻译到英语再答本身**改变语言载荷**，对中文/中英混合直接外推需重做。
- 不回答审核超时 2.5s→3s、协议接入、公网图片地址、版本迁移回归与定时打标；「识别-激活解耦 ≡ 改写指令未生效」属跨模态迁移推断。

## 六、复现指南

1. 抄 **五形式语义匹配 family + 校准/held-out 按 family 切分 + 三判官同尺 + Harm AUROC / ASR / 显式拒答 / `Unsafe|flags harmful` 四栏** 给**跨语言 / code-switching / 中英混合改写鲁棒性与 per-language 校准体检**：针对英文 ASR 飙升，构造「中文 / 英文 / 罗马化 / 中英语码混合」配对集并做**中英联合训练**对照，明确写出「**per-language temperature scaling 只修校准不回准确率**」的机制解释与检出顺序；非中文 Prompt 的 ASR 漂移与中性 Prompt 的语义取向漂移分栏报。
2. 抄 **LATENTGATE 的 12.3k 探针 + 只对 flagged 请求路由 + refusal-direction 兜底 + 0.12% 触发率** 给**「能改则不拒」/ 改写强度分级 / over-refusal / refusal calibration / helpfulness-safety trade-off**：恒等改写门控、改写强度下沉、误杀率 **5.2%** 硬约束与 **3.8 pp** benign 代价上限一起写进验收；对照 guard filter **64–72%** 误拦给**用户侧可感知误伤与「假安全」拒答体感**的可观测归因臂。
3. 抄 **「识别 AUROC 在、动作没激活」** 给 **rewrite prompt delivery / instruction adherence / prompt routing / 决策层是否消费 / state alignment**：把「判定生成」「判定被消费」「动作按判执行」三段按同一 case 分栏（对齐已收录 AEIF 的决策-效果一致性与 Agent Migration 的 `J=DEY`），并区分「**改写指令未生效的链路问题**」与「**生成模型内生风险**」两类归因，不得互相抵账。
4. 抄 **Table 3 的部署替代方案四栏（ASR / benign bad / latency / trainable params）与 +34% / <1% 双口径** 给**推理加速不劣化验证与容量规划**：按触发率分层报 Δwork vs Δlatency，短输出审核与长输出改写两类硬件迁移分别对齐；配 PRO5000 MTP 原生权重 +17%（196.002→229.088 tokens/s）与 P800→PRO5000/H20 切卡前后 SLA 不劣化口径，禁止只看期望开销。
"""

DOCS[("t2t", "2612.22030_beyond_pooled_auc_low_fpr_calibration_collapse")] = r"""# Beyond Pooled AUC：AUC 0.989 照旧、阈值一落地就归零 —— 回放集泄漏与低 FPR 校准崩塌的四点检查表

> **arXiv**: 2612.22030 | https://arxiv.org/abs/2612.22030 | 2026-12-15 公告（6 页，5 表 2 图）
> **机构**: Independent Security Research, India（Vignesh Kondeti / Niruban R / Krishna Gupta；PDF 首页核验）
> **模态**: 方法论迁移（评测集构成 / 数据泄漏 / 阈值校准 / 规则命中口径） | **主线**: (3) 类目阈值与 operating point / threshold staleness · (5) 评测回归与回放集泄漏审查 / 推全门禁

---

## 一、背景与问题

LOTL 攻击滥用 `powershell.exe` / `bitsadmin.exe` 等系统原生工具，与例行运维**词法高度相似**。SOC 侧必须在 **≤0.1% FPR** 下工作，而公开 replay 捕获上**随机划分 + pooled ROC-AUC** 常给出「看起来很准」的读数。作者系统审计三种脆弱实践：**确定性关键词/access-mask 启发式打正例**、把同一攻击捕获里未匹配事件当 benign 负例、**随机划分混用同一主机/会话**。

对本项目的映射：这是「**参考集投毒下 AUROC 不动而 FPR 暴涨**」「**threshold staleness / 批次间 P/R 联动摆动**」「**评测集构成变化 / 回放集泄漏审查**」的一份可复现审计协议，还直接对齐**风险知识与干预指令召回侧**的「词库/正则规则与模型识别的分工」（1,404 条 SigmaHQ 规则 ≈ 规则层）与**漏斗型级联过滤**的命中优先级。

## 二、核心方法

1. **两套互补数据**：Windows Sysmon/Security replay **82,243 events**（**213 匹配正/硬负对** + **81,817 背景事件**）；独立的 DARPA OpTC host-attribution **n=820** 去重 process-creation 事件（三攻击战役），彻底去掉规则循环标签。
2. **四种划分/表示**：Random/raw（40/15/45）、**size-matched Random（五 seed、类别比例精确匹配）**、Grouped/raw（host-grouped）、Grouped/payload（去掉 JSON keys 与元数据）；1000 次 cluster-bootstrap 95% CI。
3. **四个 RQ**：RQ1 标签循环性（两标注者盲审 100 事件）；RQ2 泄漏 vs 样本量；RQ3 背景稀释 / 低 FPR 校准崩塌 / 1,404 条 pySigma 编译规则；RQ4 非循环归因上 frozen dense encoder 与稀疏 TF-IDF 的战役 disjoint 三折。
4. **四点检查表**：独立标签复核、host-grouped 划分、paired hard negative 与背景分栏、低 FPR 阈值与校准集作用域声明。

## 三、技术细节

- **Table 1（host-grouped manifest）**：Train 3 hosts / 30 pairs / 2,045 background；Validation 2 hosts / **87 pairs（其中 82 为 access_mask_boundary）** / 1,900；Test 9 hosts / 96 pairs / **77,872** background；重放 curation 启发式复现 **213/213** 正例且负例零命中 ⇒ 旧指标在量**规则一致性**而非独立恶意性。
- **RQ1 / Table 2**：两标注者盲审（κ=**0.634** 三分类 / **0.968** binary-decided）在 **29/76** 一致项上与 legacy 标签冲突，把 **60.0%（24/40）legacy 正例**判 benign、**13.9%（5/36）legacy 负例**判恶意。
- **RQ2 / Table 3**：Random/raw 全量 TF-IDF pooled AUC **0.998**、paired-only **0.844**；**五 seed size/prevalence matched Random 仍 0.989±0.004**（paired 0.724±0.013、AP 0.464±0.041）；Grouped/raw **0.769 [0.628,0.988]**（paired **0.650 [0.608,0.696]**、AP **0.204**）；Grouped/payload **0.675 [0.486,0.986]**（CI 跨 chance）、paired **0.595** ⇒ **是 host/source 泄漏而非训练集体量**在拉高分数。
- **RQ3 / Table 4（本轮最该记住的一张表）**：Random/raw 1% 预算 `τ=0.689` 总负例标志率仅 **0.644%** 看似达标，拆开却是 **49/97 (50.5%) paired hard negatives** vs **273/49,909 (0.55%) 背景**；0.1% 时 3.1% vs 0.046%。Grouped/raw 1% `τ=0.468` 召回 **34.4%**（33/96）而 test flag rate **1.095%**；0.1% `τ=0.925` 召回掉到 **1.0%**。Grouped/payload **AUC 0.675 但两个预算下 recall 都 0.0%**，纯校准伪影：**验证阈值 0.931 > 最高测试分数 0.923**。
- **规则层与 RQ4**：**1,404** 条 SigmaHQ（≥1 match）负例标志率 **0.036%**（比 KeywordRegex **7.955%** 省 >220×），legacy recall **19.8%**；按四轴分层 **benign_admin_twin 6/6 (100%)**、entropy_obfuscation **8/11 (72.7%)**、access_mask_boundary **4/30 (13.3%)**、lineage_inversion **1/49 (2.0%)**；在 24 条人审一致项上 4/16 (25%) recall 且 **0/8 benign flags**，而 Grouped/raw TF-IDF 同是 4/16 却 **2/8 (25%) benign flags** ⇒ 规则层低召回部分来自**拒绝按循环标签判定**。DARPA OpTC 上 frozen **Qwen3-Embedding-0.6B macro-mean AUC 0.841** > TF-IDF **0.816** > BGE-small **0.781** > SecBERT **0.652**，而 SecBERT 对 same-host pre-attack controls 掉到 **0.500** 随机。

## 四、实验与结果

**四条失效模式各自有数**：标签循环（60.0% legacy 正例被判 benign）、泄漏而非样本量（0.989±0.004 vs 0.769）、背景稀释（50.5% hard negative vs 0.55% 背景）、低 FPR 校准崩塌（0.931 > 0.923 使 AUC 0.675 的模型 recall 归零）。对本项目最有价值的是**「AUC 不动而 operating point 失效」有了闭式机制**：**阈值来自一个与测试分布不同的验证集**，而其差距被 pooled 背景稀释隐藏。这与 1126 版全域退化（整体漏过 17.08%→30.26%、违法域 29.77%→51.15%）、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 造成的假性读数同栏：**必须按构成恒定子集重算、按类目 × 难度分层报，而不能直读聚合值**。

## 五、局限性

- 是**端点遥测 / LOTL 检测评测审计**，不是 T2I 图审或安全改写器：无 PORN/VULG、L2_30、5.2% / 3.42% 口径、无 NSFW 类目树、over-refusal 与用户体感、无出图侧内生风险。
- Windows pilot 的 legacy 标签本身被判循环，故其「召回」只能当规则一致性读数；validation 87 对里 82 对属同一启发式轴，作者自述结构不平衡；9-host bootstrap CI 较宽；OptC 只取 PROCESS/CREATE、eCAR 不支持 access_mask。
- 不回答审核超时、改写协议接入、公网图片地址、版本迁移回归与定时打标；「SigmaHQ 规则层 ≡ 词库/正则召回层」属方法论迁移推断。

## 六、复现指南

1. 抄 **size-matched 五 seed + host-grouped + paired-only AUC + cluster bootstrap CI** 给**回放集泄漏审查 / 评测集构成变化下的指标可比性 / 未改动基线噪声带**：1127_new / 1203 / 1204 三批次（累计 11,632→14,632 条、P 73.76%、白误杀 51.67%）按**构成恒定子集 + case-matched + diff 级泄漏审查**重算；**不同汇总口径不可直接比较**（能力域指标版 vs 项目制周报、backtests 26 run 66.79% vs 1127 92.93%、algo_eval 12-03 后 0 新增），监控看板登录态失效**不得补估计值**。
2. 抄 **Table 4 的 `τ=0.931 > max test 0.923` 与 50.5% vs 0.55% 背景稀释** 给 **threshold staleness / per-category threshold tuning / conformal 覆盖稳定性 / coverage churn**：阈值必须连同 (α, δ, 校准集版本, 切点) 与**分层 FPR 实现值**报；检出「AUROC 不动而 FPR 暴涨」的失效模式；**1130 双向劣化**（R −2.74pp 且误杀 +2.08pp）与 1120 R +2.67pp / P −2.67pp 的联动摆动按此定位。
3. 抄 **1,404 规则的四轴命中分层与「低召回部分来自拒绝按循环标签判定」** 给**风险知识与干预指令召回侧工程 / 漏斗型级联过滤**：词库 + 向量库混合召回、≤3 条直拼 / >3 条 top3 截断、命中优先级（敏感词匹配 > 向量库）、召回失败 / 拼接失败 / 调用超时整体**降级兜底到拒答**都按轴分栏报覆盖率与误杀；配现网超时 **500ms**（信安 400ms）、旁路命中 **0.84%** / 失败率 **7.69%** 做线上-旁路命中分布一致性 + 超时预算双通道验证。
4. 抄 **四点检查表** 给**推全前分层不劣化门禁与推全后两周持续监控门禁 / precision recovery**：12-10 违法模型已推全但离线 P **73.76%** / 白样本误杀 **51.67%**、1204 白误杀 **89.16%**，须先查「是否只是阈值/协议/送审载荷口径陈旧」再投入策略重训；**线上打击率 7.07% 上升与离线 P 下滑的背离归因**按样本结构 / 打击面 / 送审载荷三因子拆开；badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告，合规口径以官方公告为准、本调研不做法律裁定。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        path = os.path.join(d, slug + ".md")
        os.makedirs(d, exist_ok=True)
        open(path, "w", encoding="utf-8").write(body)
        print("WROTE", path, len(body))
    print("=== GEN_READS_1216B DONE", len(DOCS), "===")
