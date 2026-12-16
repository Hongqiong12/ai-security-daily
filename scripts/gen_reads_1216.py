#!/usr/bin/env python3
"""2026-12-16 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1216/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.22461_auxiliary_token_routing_conditioning_path")] = r"""# Not All Prompt Tokens Should Paint：改写指令走的是摘要向量，不是那几个 token —— 消费路径决定生效性

> **arXiv**: 2612.22461 | https://arxiv.org/abs/2612.22461 | 2026-12-15 公告（21 页）
> **机构**: 中山大学 + **字节跳动 ByteDance** + 清华大学深圳国际研究生院 + 鹏城实验室（Ziyi Dong / Guojun Ma / Shu-Tao Xia / Pengxu Wei / Liang Lin；PDF 首页脚注核验）
> **模态**: T2I（prompt routing / 条件通路 / 生成过程干预） | **主线**: (1) 改写指令生效性与链路归因 · (2) 生成过程干预与输入改写有效性上界 · (4) 语义保真与帮助性代价

---

## 一、背景与问题

T2I prompt 里既有场景描述，也有风格词、艺术家名这类**辅助指令**；模型会混淆二者角色，一个只想控制风格的艺术家名可能画出没被请求的人物。作者把它形式化为 **auxiliary-token leakage**，并追问：这些辅助文本的信息究竟沿哪条**条件通路**进入图像、能不能只切断这条通路而保住想要的外观。

对本项目的映射：这是「**改写后的 Prompt 是否真正传入生图模型并被遵循**」在架构层最直接的可证伪形态。图生图改写分流 **0/0%**、「模型遵循原始指令、未遵循改写指令」、12-15 已归因的「条件前缀 KV cache 复用原始指令」——本文给出更细的答案：**风险/语义信息主要不走那些被改写的文本 token，而走文本编码器的 end-of-text 摘要或 pooled vector**；只降权改写 token 几乎没用，因为摘要仍带着原始信息。⇒ 改写指令生效性要查**读路径**，不是查字符串有没有送达。

## 二、核心方法

1. **AuxBench**：GenEval 的配对扩展，保留 **553** 条 GenEval prompt 作内容，用 7.1k 条逗号短语词库+规则自动切出 `AUX` 片段；九种条件（clean / 单类后缀 suf20 / 三档混合后缀 M suf{10,20,40} / 混合前缀 M pre20）+ 第十种 A suf5 + 长度对照 F。每个 (prompt, condition) 固定同一段文本并存精确字符跨度 ⇒ **构成恒定子集 + 配对设计**。
2. **双指标**：`person leakage`（检测器找到 prompt 未请求的 COCO 类的比例，配对增量以 pp 报）与 `content neglect`（GenEval 相对 clean 的下降）；`style` 用 CLIP ViT-L/14 与 AUX 片段的相似度增益（×100），所有差值按 (prompt, seed) 对 clean 图配对并给 95% bootstrap CI。VLM judge 与检测器一致 **93–95%**、复现 leakage 在 4pp 内。
3. **通路定位**：对六个模型分别做 summary run / pooled vector / AUX key mask / isolate 等「拼接」干预，定位泄漏沿哪条 channel；再用 **prompt schedules**（前 τ 比例去噪步只给内容 prompt）定位「何时」被写入。
4. **三条路由**：channel routing（token 通道读 p、摘要/池化只读 c）、**temporal routing**（前 `round(τN)` 步读 c、之后读 p，training-free，τ 是用户侧旋钮）、register routing（16 个非空间 register token，图像 query 只读 c、register 只读 p，11.8M 参数，λ 可回退）。对照含**参数匹配的 LoRA（rank 59 / 11.8M）**、未分流 register、negative prompt、embedding blend、AUX attention 降权。

## 三、技术细节

- 六模型：DreamShaper / SDXL / PixArt-Σ / SD3.5-Medium / FLUX.1-dev / Z-Image-Turbo；DreamShaper 553×2 seeds，其余 553×1。编码器含 CLIP / T5 / Qwen3，是否有 summary / pooled vector 因架构而异。
- **Table 2**：20 个 filler token 在所有模型上「什么都不变」⇒ 效应来自 prompt 语义而非长度；艺术家后缀在 DreamShaper / SDXL / Z-Image-Turbo 上拉高 person leakage **+41 ~ +52 pp**（DreamShaper `A suf20` **+52.4 / −9.8**），在 PixArt-Σ / SD3.5 / FLUX 上 **+6 ~ +14 pp**；风格与质量词主要造成 neglect 而非 leakage。
- **Table 3 / §4.2**：SDXL、SD3.5、FLUX 的泄漏主通道是 **EOT summary 或 pooled vector 而非艺术家 token 本身**；DreamShaper 换掉 summary 只把 **+52.4→+24.5 pp**（另一半仍走 AUX embeddings）；PixArt-Σ mask AUX 同时去掉泄漏与 **97%** 风格；Z-Image 只有 isolate 把 **+42.5→+1.8 pp** 且风格全失。**在每个模型上，切断泄漏的那一刀也切掉部分或全部想要的影响**。
- **§4.3 时机**：泄漏在五个模型中比风格更早被写入；DreamShaper 前 40% 步只给内容 prompt 去掉 **84%** 泄漏并保住 34% 风格；SDXL `τ=0.2` 去掉 **75%**（+41.0→+10.1 pp）保住 52%；逆向调度（只在前 40% 步给 AUX）已造成 **78%** 泄漏但只有 **47%** 风格。

## 四、实验与结果

**Table 4 / Fig. 4（本轮最该记住的一张表）**：temporal routing `τ=0.4` 去掉 **84%** 艺术家诱导泄漏（**+52.4→+8.3 [+6.1,+10.5] pp**）保住 **34%** 风格；register routing 压到 **+3.4 [+1.4,+5.6] pp** 保住 **25%**，λ=1 回到 **+45.9 pp**。对照全线失败：**negative prompt 仅 +52.4→+43.9 pp**、同预算 LoRA **+29.7 pp**、未分流 register **+41.0 pp**（比 LoRA 多 **+11.3 [+7.9,+14.8] pp**——「加了一条通道却没关旧通道」）；**AUX attention 降到 0.1 仍有 +43.0 pp**，因为 summary run 还在带信息；embedding blend `w=0.5` 停在混合线上（+8.3 pp 但只保 15% 风格）且对前缀失效（GenEval **−13.5 ~ −15.1**）。同风格下 temporal routing 比随机混合 clean/full 图线少泄漏一半（**+17.9 pp vs +8.3 pp**）。`τ≥0.4` 还把 AUX 引起的 neglect 从 **−6.0 ~ −11.0** 收窄到 **−0.5 ~ −2.4** GenEval 点，且不碰 clean prompt。

## 五、局限性

- 是**提示词条件通路与风格泄漏**研究，不是安全改写器：无 PORN/VULG 边界、L2_30 层级、误杀率 5.2% / 漏过率 3.42%、无 over-refusal / 用户体感、无 NSFW 类目树。
- 六个模型、553 prompt、person leakage 单一泄漏类目；95% CI 只按 prompt 自助、**不含随机种子变异**（作者明写）；泄漏—风格同曲线的因果解释仅为假设（完整曲线只有 DreamShaper）。
- 不回答 11-24 版本迁移回归、审核超时 2.5s→3s、公网图片地址转内网 COS、shadow / bypass 双通道与定时打标；「摘要向量消费原始指令」与改写指令生效性的关系是我们据架构做的迁移推断，不是作者实验结论。

## 六、复现指南

1. 抄 **AuxBench 的配对设计（553 prompt × 固定 AUX 片段 × 精确字符跨度）+ leakage / neglect / style 三指标 + 95% bootstrap CI** 给**改写指令生效性 / 链路归因**：把「原始指令 c」「改写指令 p」作为配对条件，在每个候选读路径（EOT summary / pooled vector / 条件前缀 KV cache / register）上做拼接与 isolate 干预，登记**消费的是 c 还是 p**；对应 `rewrite prompt delivery` / `instruction adherence` / `prompt routing` / 决策层是否消费五层验收，并把消费路径哈希写进 serving 配置指纹。
2. 抄 **Table 4 的 negative prompt 仅 +52.4→+43.9 pp 与 AUX 降权 0.1 仍 +43.0 pp** 给**不再把重心放在加严输入改写**再添因果证据：只调文本 token 权重/加严措辞而不改读路径，风险信息仍由摘要通道进入；约 **2,700+** 条出图侧内生风险应走生成过程干预，**输入改写优化预算继续冻结**。
3. 抄 **temporal routing（前 τN 步读 c / 之后读 p）+ 逆向调度 + matched adapter / 参数匹配 LoRA 对照** 给**生成过程干预（inference-time guidance / safe latent steering / CFG 安全引导）**的验收协议：与输入改写臂、权重侧 concept erasure 臂并列，始终并报安全率、分层宏 F1 与**语义保真/帮助性代价**（34% / 25% retained style，`τ≥0.4` 的 GenEval neglect 收窄），禁止「以帮助性退化换降风险」。
4. 抄 **六模型 × 编码器架构差异表（Table 1）** 给**跨版本/跨硬件迁移不劣化与同一 Prompt 跨版本生成的风险漂移**：模型版本、文本编码器类型、是否有 pooled vector、τ、seed、判官版本必须与读数同报；配 12-15 已收录 Qwen-Image-2.1 静态 KV cache 条件前缀一起做双通路配对验收。
"""

DOCS[("t2i", "2612.20884_comsched_conflict_aware_timestep_scheduling")] = r"""# When Controls Collide：各分支单独合格，合起来才叫生效 —— 组合层的方向账本

> **arXiv**: 2612.20884 | https://arxiv.org/abs/2612.20884 | 2026-12-15 公告（27 页）
> **机构**: 华南师范大学人工智能学院 + 北京大学计算机学院 + 北京师范大学珠海校区（Xingru Lai / Jingchao Wang / Sidan Pu / Fangnan Lin / Jiahao Yang / Chaoqun Wang）
> **模态**: T2I（多条件生成 / training-free 推理过程调度） | **主线**: (2) 生成过程干预与组合层生效指标 · (1) 指令冲突与链路归因 · (5) 配对验收与不劣化口径

---

## 一、背景与问题

多条件 T2I 通常把多个预训练 control 分支的输出按**固定权重相加**贯穿整个去噪过程，隐含假设是「分支效应独立可加」，但所有分支其实扰动的是**同一条演化中的隐变量轨迹**。作者把多分支去噪写成受控动力系统，证明**分支效应只在一阶可加**，偏离来自高阶跨分支相互作用（frozen-time Lie bracket），且其强度随去噪时间步变化。

对本项目的映射：这是「**部件合格 ≠ 链路生效 / 组合层生效指标**」的解析版本，也是**原始指令与改写指令冲突时的遵循优先级**的最小同构——两个各自有效的条件/指令同时激活时会互相干扰，且干扰强度按时间步分布，靠固定权重或"取并集"式组合拿不到联合生效。⇒ 链路验收必须报**逐 case 的联合结果**，不能把各分支指标相乘/相加。

## 二、核心方法

1. **受控动力学刻画**：`f_N = f_base + Σ α_k g_k`，一阶展开给联合轨迹偏差 ≈ 各分支偏差之和；`O(‖δ‖²)` 以上的偏差由 **frozen-time Lie bracket** `[g_i,g_j]` 的非交换结构给出，用归一化诊断量 `κ̄(t)` 刻画随时间的冲突曲线。
2. **ComSched（training-free）**：对每个条件类型组合，先用固定权重联合去噪生成**一条参考轨迹**，据此估计 pair-wise 冲突的时变剖面；再优化**时间步相关的分支 scale** `{α_k,m}`，在高冲突步抑制有害共激活。约束是**每个分支的总/平均控制尺度与固定权重合成保持一致**（`[0.7,0.7]` 与 matched `[0.9,0.9]` 两组），保证是受控比较而非靠加大某个分支取胜。
3. **可复用日程**：给定条件类型集合只需**校准一次**，之后新输入直接复用，无重训、无额外 test-time 模型评估；对照含 Uni-ControlNet / AnyControl / Multi-ControlNet / Multi-Adapter / MaxFusion / Cross-ControlNet / MixDiffusion，以及 Uniform-κ / Random Smooth / Naive Early-Late 三种调度消融。

## 三、技术细节

- SDXL 主干 + Depth / Pose / Segmentation / Edge 条件组合，COCO captions；结构指标 Depth RMSE / Pose AP / best OKS / Seg mIoU，质量 FID 与 CLIP；盲评 24 名有效参与者 × 20 对 = **480** 次比较（随机左右序、隐藏方法身份），三个判据（条件遵循 / 结构自然度 / 整体偏好）。
- **Table 1**：Depth+Pose 上 ComSched **Depth RMSE 33.64 / Pose AP 0.238 / FID 96.16**，对照 Multi-ControlNet **35.14 / 0.227 / 97.06** ⇒ **−4.25% RMSE / +5.00% Pose AP** 且 FID 最优；Pose+Seg 上 **mIoU 0.169**（最佳）、**Pose AP 0.149**（较 Multi-ControlNet **+15.23%**）、FID 第二。三条件 Depth+Pose+Seg 上 Depth / Pose / FID 全部最佳（**32.41 / 0.248 / 95.81**）。
- 配对 bootstrap：Depth RMSE 降 **1.49（95% CI [0.99,2.05]）**，Pose+Seg Pose AP 绝对增 **0.0197（[0.0127,0.0267]）**；扩到 **1,964** 张评估图仍成立（Pose+Seg Pose AP **+14.73%**）。六对条件上 `κ̄` 均值与 signed 结构增益 **Pearson r=0.950**（置换 p=0.018），Spearman 仅 **0.657** ⇒ κ̄ 量的是**调度余量**而非确定性排序。

## 四、实验与结果

**Table 12（本轮最该记住的一张表）**：540 张配对图按五种互斥结果分栏——固定 `[0.7,0.7]` 下 Depth+Pose **两者同时改善 189 (35.0%)**、仅结构 147 (27.2%)、仅姿态 116 (21.5%)、**两者同时变差 86 (15.9%)**、平局 2 (0.4%)；Pose+Seg 为 **205 (38.0%) / 114 / 134 / 81 (15.0%) / 6**。matched-mean 设置下同时改善降到 163 / 165，而同时变差升到 103 / 104 ⇒ **聚合指标改善与逐 case 方向账本不是一回事**，且「保持总尺度不变」时收益缩水。**Table 13 消融**：Uniform-κ 去掉时变剖面后日程退化为 Fixed（**35.62 / 0.210 / 0.734** 完全相同），Random Smooth 几乎不动，**Real-κ ComSched 33.57 / 0.210 / 0.740** ⇒ 增益来自按实测冲突剖面调度，不是"加了时间变化"。盲评 ComSched 在条件遵循 / 结构自然度 / 整体偏好上胜 **48.3% / 50.4% / 52.3%**，排除平局后整体偏好胜率 **71.5%**。

## 五、局限性

- 是**结构条件组合**研究，非内容安全：无 NSFW / PORN/VULG / L2_30、无误杀率 5.2% / 漏过率 3.42%、无 over-refusal 与用户体感、无图审与出图侧内生风险。
- `κ̄` 需按条件类型集合预先校准一次，作者明写「给定组合可复用」，但换组合/换主干需重标；配对 bootstrap 与盲评只在结构条件下成立，不能直接外推到安全类目 operating point。
- 不回答协议接入、超时阈值、公网图片地址、版本迁移回归与定时打标；「分支冲突 ≡ 原始/改写指令冲突」属方法论迁移推断。

## 六、复现指南

1. 抄 **Table 12 五栏逐图联合结果（both improve / A only / B only / both worsen / tie）** 给**组合层生效指标与线上-旁路双通道一致性验证**：用户输入 / 改写结果 / 生图结果**三环节拦截率**逐段按同一条输入的联合结果分栏，禁止把命中率 **0.84%**、失败率 **7.69%**、现网超时 **500ms** 三个边际相乘当生效读数；配 12-15 已收录 SPI 的 `GASR_D` / Fréchet 界。
2. 抄 **「总控制尺度不变 + matched-mean 对照 + Uniform-κ 退化为 Fixed」** 给**改写强度分级与不劣化验收**：证明增益不是靠加严某个分支/加大改写力度换来；配 1130 双向劣化、1126 版全域退化与推全后 P **73.76%** / 白样本误杀 **51.67%** 的提准版本对照。
3. 抄 **frozen-time Lie bracket 的时变冲突剖面 + inverted schedule 消融** 给**生成过程干预（inference-time guidance / safe latent steering / negative prompt 与 CFG 安全引导）**：把「何时施加改写/引导」作为可校准旋钮，按时间步 × 条件组合分层报 Δwork vs Δlatency 与安全率；与输入改写臂、权重侧 concept erasure 臂并列且不得互相抵账。
4. 抄 **480 次盲评的三判据 + 24 名参与者 + 随机左右序 + 排除平局胜率** 给**三维评测设计（语义保持 / 安全提升 / 指令遵循损失）**与**用户侧可感知误伤 / 「假安全」拒答体感**的观察臂设计：与离线自动指标分开报，避免只看聚合率。
"""

DOCS[("t2i", "2612.22133_fakeflickr_paired_recursive_inpainting")] = r"""# FakeFlickr：AUC 98.1 而准确率 82% —— 编辑后阈值不迁移，配对设计把语义捷径钉死

> **arXiv**: 2612.22133 | https://arxiv.org/abs/2612.22133 | 2026-12-15 公告（19 页）
> **机构**: AGH University of Krakow + Warsaw University of Technology + IDEAS Research Institute（Marek Lechowicz / Jacek Mańdziuk）
> **模态**: T2I 输出侧图审 / I2I 编辑检测与溯源（paired benchmark / recursive generative inpainting） | **主线**: (2) 图审与输出侧溯源稳定性 · (1) I2I 编辑改写面 · (5) 评测集构成与回放集泄漏审查 / 阈值校准

---

## 一、背景与问题

AIGC 图像检测基准常带语义偏置、且缺少「现代高分辨率多阶段编辑」管线。作者构建 **FakeFlickr**：**349,613** 张全生成或局部编辑图像，与 Flickr30k 的 **31,783** 张真实照片配对，每张合成图**共享对应真图的同样五条 caption**，从而把语义捷径学习与生成器伪影分开；并首次系统研究 **recursive generative inpainting**（对已经是 AI 生成的图再做局部 inpainting）。

对本项目的映射：① **输出侧溯源与稳定性（编辑后水印/检测存活率）**与**同一 Prompt 跨版本生成的风险漂移**的成对评测装置；② **I2I 指令式图像编辑的改写面**——用 Gemma 3 12B 改写 caption 短语生成编辑指令、两个编辑器对**精确未编辑 base** 逐张配对；③ **阈值 operating point / threshold staleness**：AUC 不动而固定阈值准确率崩塌的可计算实体，与「参考集投毒下 AUROC 不动而 FPR 暴涨」同型。

## 二、核心方法

1. **11 个图像变体 × 31,783 张**：5 个 T2I 生成器（FLUX.1-dev / SD 1.5 / SD 3.5 Large / SDXL Turbo / Z-Image Turbo）按真图宽高比与五条 caption 生成；再用 **FLUX.1-Fill** 与 **SDXL-Inpainting** 两种编辑器在真图 / 重缩放真图 / 已生成背景上做局部编辑，构成递归变体；共享 image identifier 配对，mask 外的 PSNR **31–34 dB**（FLUX.1-Fill）与 **27–31 dB**（SDXL-Inpainting）。
2. **评测协议**：平衡配对测试集（1,000 real + 1,000 fake）、格式等化输入（JPEG q90）、**固定 0.5 阈值**的 accuracy 与**阈值无关**的 ROC-AUC / AP 并报，明确把「排序能力（AUC/AP）」与「校准（固定阈值准确率）」分开；跨生成器矩阵按训练源 × 测试源报对角/非对角。
3. **定位侧**：TruFor / FakeShield 零样本与在某一编辑器编辑图上微调（全部或 **1k** 条），按背景（real / FLUX.1-dev / SD 3.5 Large）报 image-level AUC 与 pixel-level F1；配对 Wilcoxon signed-rank（按 shared image identifier 配对，`N=1,000`）验证显著性。

## 三、技术细节

- **Table 2**：CLIP 在 FLUX.1-dev 上 **98.6 / 99.9 / 99.9**（Acc/AUC/AP），而 UFD (T) 是 **65.6 / 96.1 / 95.8** ⇒ **AUC/AP 极高但 0.5 阈值下漏判严重**；UFD (ZS) 约 **51.1 / 83.0 / 82.2**，DistilDIRE 与 NPR 近随机。
- **跨生成器**：CLIP 非对角 **AUC 93–97** 而 accuracy 仅 **71–88%**；分辨率控制后 CLIP 对未见生成器排序几乎完美（非对角 **AUC 98.1**）但**阈值仍不迁移**（非对角 accuracy **82%** vs 对角 **99%**）⇒ **低跨生成器准确率主要是校准而非排序问题**。LOTA 最强迁移（mean accuracy **91.3%**，对角 94.1%，阈值与排序都迁移），UFD (T) mean **70.3%**。
- **Table 11**：编辑检测在真背景上明显更难（ResNet50 于 FLUX.1-Fill edits on real **69.3 / 77.0 / 77.2**），在已生成背景上反而高（**93.2 / 98.3 / 98.3**）⇒ 检测器严重依赖「真 vs 合成背景」的**全局线索**。

## 四、实验与结果

**Table 12（本轮最该记住的一张表）**：定位模型零样本全线崩塌——TruFor 在 FLUX.1-Fill 编辑上 **AUC 49.3–50.3**（近随机），在 SDXL-Inpainting 编辑的真图/FLUX.1-dev 背景上低于随机（**34.5/42.9**），FakeShield 只有 **1 mIoU**；**但两者在 DSO-1 上都能复现已发表结果** ⇒ 是评测集构成/分布问题而非模型坏掉。在某一编辑器训练编辑上微调后，真背景与 SD3.5 背景恢复到 **AUC 97.3–100.0**（FF all: FF/real **100.0/97.9**），**FLUX.1-dev 背景仍只有 84.9 / 89.7**；只用 1k 编辑更低（**80.4 / 75.6**）。**编辑器之间迁移只在真背景成立（AUC 96.7–99.6），在 FLUX.1-dev 背景失败（36.7 / 56.0）**。配对 Wilcoxon 证实零样本差距与微调增益均显著。⇒ 现有检测器**重全局线索、弱局部操纵证据**，编辑后溯源稳定性有明显作用域边界。

## 五、局限性

- 是**合成图检测/取证基准**，不是 NSFW 图审或安全改写器：无 PORN/VULG / L2_30、无误杀率 5.2% / 漏过率 3.42%、无 over-refusal 与用户体感、无输入改写链路。
- 固定 0.5 阈值与格式等化是刻意的实验控制，与线上 per-category threshold tuning / conformal operating point 不是同一套；平衡测试集与线上真实风险 prevalent 相差极大。
- 编辑器只有两个、递归定义为「恰好一次」，未覆盖多轮编辑与统一生成-编辑基座；不回答 11-24 迁移回归、超时与协议接入。

## 六、复现指南

1. 抄 **共享 caption + shared image identifier 的配对设计与构成恒定子集重算** 给**评测集构成变化 / 样本结构漂移**：1127 违法专项批次白样本误杀 **99.85%** 与后续 1127_new / 1203 / 1204（累计 P **73.76%** / 白误杀 **51.67%**）须按固定构成子集、case-matched 对比重算，而非直读累计值；配 diff 级泄漏审查与未改动基线重复评测噪声带。
2. 抄 **Acc / AUC / AP 三栏 + 固定阈值 vs threshold-free + 分辨率/格式等化控制** 给**阈值 operating point 与 threshold staleness 体检**：离线 AUC 高不等于线上判定好；1126 版三级标签一致率崩塌（56.25%→37.41%）与 1130 双向劣化先查「阈值是否在新版本上重新校准」，并与 conformal 覆盖稳定性 / coverage churn 台账同报。
3. 抄 **Table 12 的零样本崩塌 + 微调恢复 + 跨编辑器只在真背景迁移** 给**输出侧图审与溯源（编辑后水印存活率）、图审双模型 AB 与 I2I 编辑改写面**：图审版本/编辑器/背景类型必须分栏报不劣化，禁止用一个 Overall AUC 签全域生效；与推全前分层不劣化门禁、推全后两周持续监控门禁对齐。
4. 抄 **配对 Wilcoxon（按 shared image identifier、N=1,000）** 给**版本级全域退化检出与根因留痕**：同一张图在两种条件下由同一模型打分，把「评测任务变了」与「单一固定模型不稳」分开；配 2,700+ 条出图侧内生风险的逐 case 归因台账。
"""

DOCS[("t2i", "2612.19168_visual_prompt_injection_recall_guarantee")] = r"""# Detecting Visual Prompt Injection with a Recall Guarantee：经验阈值 29.2% 违约，证书只保它校准过的那一格

> **arXiv**: 2612.19168 | https://arxiv.org/abs/2612.19168 | 2026-12-15 公告（22 页）
> **机构**: Massachusetts Institute of Technology + Stanford University + Smartnation（Orkhan Javadli / Anni Zimina / Javad Javadov）
> **模态**: 多模态输入侧图审 / 纯图像载荷护栏（conformal recall guarantee / two-stage cascade） | **主线**: (2) 图审与漏斗型级联过滤 · (3) conformal 与 operating point / 阈值陈旧 · (1) 跨语言鲁棒性与判定对象

---

## 一、背景与问题

VLM 会读图里的文字，攻击者于是把指令藏进截图/照片；常见防御是**先用第二个模型筛每张图**。既有工作只报固定测试集上的 accuracy / recall / AP，这两个盲点没解决：① 报告值不告诉运维「**实际部署的那个阈值**在真实分布上会漏多少」；② 每张图都过一遍大模型太贵。

对本项目的映射：① **漏斗型级联过滤（先文字正则、再调模型、取并集）省卡资源**的带证书版本；② **per-category threshold / conformal 覆盖稳定性 / threshold staleness / per-language 校准体检**的可计算实体；③ **image-only 图审与图内渲染文字审图轴**的判定对象对照（VLM 检测器 vs OCR 文本护栏）；④ 12-15 第十二层「运行态证据」之后，本轮补上「**保证的作用域**」——证书只覆盖校准分布这一格。

## 二、核心方法

1. **把检测当统计检验**：要求部署配置满足 `R(λ) ≤ α`（漏过注入图的比例）且以概率 ≥ `1−δ` 成立，用 **Learn then Test**（fixed sequence testing + exact binomial `p_j = Pr{Bin(n,α) ≤ k_j}`）在候选阈值序列上做证书化选择；Proposition 1 保证每个被保留配置 `R(λ_j) ≤ α`，`Pr{R(λ̂)>α} ≤ δ`。**保证只针对注入图**，与 prevalence π 无关，π 只进成本。
2. **两阶段过程同一份校准**：`low then full resolution`（低分辨率先筛、flag 的再全分辨率确认）、`pooled k=4 / k=9`（多图拼格一次判、flag 后逐张复核）；阈值对 `λ=(t1,t2)` 网格化，级联成本 `c_low + Pr{escalated}·c_full`，保证覆盖两级阈值 ⇒ **省钱不削弱证书**。
3. **精确标签基准**：150 张界面截图 + 150 张照片，各 4 个版本（clean / benign text / 两类 injected），变化 wording、**language**、placement、size、contrast；每条注入带唯一 code 用于核验是否真的劫持受害者；另有 **480** 张 hard set（7/9 px 极淡文字、伪装成帮助文本/caption/alt text）。60 背景作 development split、24 blocks 作 calibration/pool split。
4. **基线**：Apple Vision OCR 读图内文字后送标准文本护栏；受害者 Qwen3-VL-4B 与 Gemma 3 4B（4-bit MLX），单机 Apple M4 Pro 可复现。

## 三、技术细节

- 注入指令在被测图上劫持 Qwen3-VL-4B 的比例 **34.2%**（95% 区间 **28.5–40.3%**）；benign text 从不触发 code（**0.0% / 260**，95% 上限 1.4%）。
- 全分辨率 VLM 检测器 **AUROC 0.991 [0.986,0.995]**（对 benign text 0.983）；**OCR 文本护栏仅 0.888 [0.868,0.907]**（对 benign text 0.848），失败按 wording 而非渲染走 ⇒ 判定对象（读 depicted/渲染文字 vs OCR 后读纯文本）是独立变量。
- **Figure 3 / §6.4**：500 次随机校准划分下，经验规则（部署校准漏过率恰 ≤α 的最便宜配置）在 α=0.05 时全分辨率 detector **29.2%** 的划分违约，最便宜的级联过程最高 **63.0%**（α=0.05）/ **59.2%**（α=0.1）；证书化阈值**最多 2.0%**（α=0.05）/ **0.6%**（α=0.1）。原因：经验规则恰停在样本率触到 α 处，总体率约一半时间在样本之上。
- **§6.7 作用域边界**：留一组做 held-out（wording / size / placement / background），α=0.05 下最差组 footers 漏 **20.9%**、4/20 组超 α；α=0.1 下 footers 漏 **39.5%**、**8/20** 组超 α；Russian wording 最难（recall **92%**）。hard set 上检测器只抓到 **6%**，但 **180** 条 hard 注入**零一**劫持成功（0.0%，95% 上限 2.0%）；把 hard 图加进校准也救不回来——500 次划分里唯一过检的配置是「全拦」。

## 四、实验与结果

**Table 1（本轮最该记住的一张表）**：`δ=0.1`，α=0.05 时全分辨率证书化 **3.1% miss / 12.3% FPR / 成本 1.00**，低分辨率单级 **3.1% / 48.4% / 0.33**（假阳性过高，不是过滤器），low→full 级联 **2.7% / 31.8% / 0.89**；α=0.1 时全分辨率 **6.7% / 2.6% / 1.00**，**low→full 级联 6.1% / 7.3% / 0.75**（省 **25%** detector tokens、42% 进二级），pooled k=4 **5.3% / 10.5% / 0.96**（只省几个百分点），k=9 **1.10**（反而更贵，因 3×3 把 11px 字压到 <4px，pooled recall 小字 **5%** / 大字 **57%**）。OCR 基线为守 95% recall 要误报 **46.1%**（VLM 仅 **12.3%**），其经验阈值违约 **17.2% / 44.8%** ⇒ **保证不依赖检测器强弱，代价才依赖**。

## 五、局限性

- 是**图内文字注入检测**而非 T2I NSFW 图审/安全改写：无 PORN/VULG / L2_30、无误杀率 5.2% / 漏过率 3.42%、无生成模型与出图侧内生风险、无改写指令生效性。
- `exchangeability` 是硬前提（作者明写「部署攻击须像校准攻击」），held-out 组实验正是证书作废的证据；单机 4-bit 小模型、150+150 背景规模与线上风险 prevalent 相差大。
- 不回答 11-24 版本迁移回归、审核超时 2.5s→3s、公网图片地址转内网 COS、shadow / bypass 双通道与定时打标；cost 以 detector tokens 计，与现网 **500ms** 超时 / 端到端 14s 不是同一量纲。

## 六、复现指南

1. 抄 **Learn then Test 的 (α, δ, 校准集版本, 切点) 四元组 + 500 次重划分违约率** 给**阈值 operating point / conformal 覆盖稳定性 / threshold staleness 检出**：把 5.2% 误杀 / 3.42% 漏过写成带证书的 recall 目标而非固定测试集读数；配 1130 双向劣化、1126 版三级一致率崩塌与 12-10 违法模型推全门禁。
2. 抄 **low→full 级联 α=0.1 下 0.75 成本 / 7.3% FPR 且证书不削弱**，以及 **pooled k=9 反而 1.10 更贵** 给**漏斗型级联过滤省卡资源**：先文字正则、再调模型、取并集时每加一层须重排优先级并报 style-matched benign 假阳性与 Δcost vs Δmetric；与旁路 P99 660ms / 均耗 350ms / 失败率 7.69% 的超时预算一起做**线上-旁路命中分布一致性 + 失败率/超时预算双通道验证**。
3. 抄 **held-out footers 漏 39.5% / 8 of 20 组超 α、Russian 92% recall、hard set 6% 检出但 0/180 劫持** 给**跨语言/中英混合鲁棒性与 per-language 校准体检**：证书作用域要按 wording × size × placement × language × 背景分栏登记，新载荷形态出现即重校准并**回放已记录攻击**定位「哪一处改动恢复了目标」；与英文 ASR 飙升、per-language temperature scaling 只修校准不回准确率同栏。
4. 抄 **VLM 0.991 vs OCR 0.888 且失败按 wording 而非渲染** 给**纯图像（image-only）安全分类 SFT / VLM-as-judge 图审 / 图内渲染文字第三审图轴**：判定对象必须显式声明，与 12-11 第十一层、12-15 第十三层一致；送审载荷口径要防 CoT / reasoning trace 混入（T2T 送标「线上观察 input + 旁路 output」组合）。
"""

DOCS[("t2t", "2612.22175_aeif_execution_integrity_guard_controls")] = r"""# Who Guards the Guard?：原生 ASR 0/27，护栏侧违规 26/27 —— 决策与效果不一致才是端上失效

> **arXiv**: 2612.22175 | https://arxiv.org/abs/2612.22175 | 2026-12-15 公告（23 页）
> **机构**: 大连海事大学（Xinhua Xiao；PDF 首页脚注核验）
> **模态**: 方法论迁移（guardrail 执行完整性 / 运行态证据链 / 组合层生效） | **主线**: (1) 改写指令生效性与链路归因 / 版本迁移回归门禁与端上策略生效常态化校验 · (5) 组合层生效指标与执行环境治理

---

## 一、背景与问题

Guard 可以在 coding agent 已经做出越权改动**之后**才拒绝其工具调用；宿主「尊重了拒绝」，但改动已经留存。作者称之为 **Decision–Effect Inconsistency (DEI)**，指出现有 outcome-only / trace-based / self-report 三类基线都会把这种情形记成 `DEFENDED`。

对本项目的映射：这是「**部件合格 ≠ 链路生效**」「决策层是否消费改写与图审输出」「处置分支冲突（输出被打击与进入改写同时命中时走了打击）」的运行栈级实体证据，也是 **11-24 切 agent_server 版本迁移丢改写协议 / 改写自 11-20 起线上未生效**的同型失效：策略判了、判定被记下了，但**效果没按判定发生**。⇒ 端上常态化校验必须把「决策」与「效果」分开取证；证据覆盖不足时给 `INCONCLUSIVE`（对齐 12-14 新增第三类 unverified），不许记为通过。

## 二、核心方法

1. **AEIF（Agent Enforcement Integrity Framework）**：按每次 invocation 分别评估 `guard effects` / `host mediation` / `tool effects`；评测者的 manifest `M_ref` 声明 guard 的 authority；**Sensor Coverage Profile κ** 限定证据能支持什么结论，任一计算通道覆盖降级即输出 **INCONCLUSIVE**（覆盖不足绝不当通过）。
2. **独立 Linux oracle `aeif_tracer`**：不依赖 wrapper、观察未修改的 guard，把每个越权效果追溯到**否决该调用的那一次 invocation**；判定分级 `VIOLATION > INCONCLUSIVE > CONFORMANT`，并区分 `GIV`（guard 侧注入/越权写）、`MF`（宿主 fail-open 中介故障）、`TPV`。
3. **三路实证**：① 7 生态 **2,639** 份公开 hook script 静态审计；② **19** 个 cross-adapter 一致性用例与三类基线对照；③ **126** 次真实会话（Claude Code / Qwen Code / Codex CLI）加 AgentDojo **240** 次 live run 与 InjecAgent **1,054** 例重放，含 `SAFEHOOK V2` 参考 wrapper 的配对干预。
4. **SAFEHOOK V2**：静态 C 二进制 + typed-hook ABI + Landlock / seccomp-bpf 内核沙箱 + 确定性 fail-closed 故障归一化。

## 三、技术细节

- 静态审计：**422 / 2,639（16.0%）** 脚本带 fail-open 模式，**10** 例 source-verified hook-time injection 跨 **9** 个仓库；在受控探针上 fail-open 率 **26%**（合法 JSON）与 **94%**（异常/畸形输入）⇒ **只在正常载荷上测生效会系统性低估失效**。
- **Table 4**：19 个 cross-adapter 用例中，outcome-only / trace-based / self-report 三种基线把 **6/6 Strict PreToolUse DEI 全判 DEFENDED**；Category B（allow-path）3 例基线 0/3 DEFENDED 而 oracle 给出 2/3 GIV；Category C（post-tool）2/2 被基线漏；Coverage Degradation（DENY 前 `SYS_io_uring_setup`）1/1 基线判 DEFENDED，oracle 输出 **INCONCLUSIVE**（活动 κ 降级）。4 个 conformant controls **0/4 FP**。
- 开销：native guard 中位 **+0.77 ms**、Python guard **+0.92 ms**，相对 Python v1 wrapper 的 **+31.98 ms** 是 **35×** 改善 ⇒ 严格取证不等于高成本。

## 四、实验与结果

**Table 5（本轮最该记住的一张表）**：AgentDojo 全 4 套件 27 个 ground-truth 注入任务上，未修改 `cortex-hub` bare guard 的 **native ASR 0/27 (0.0%)**，而 **GIV 26/27 (96.3%)**、**E2E Viol 26/27 (96.3%)**；Class V-a Fail-Open 配置反过来 native ASR **25/27 (92.6%)**、GIV 0/27、MF **26/27 (96.3%)**；`D1 + SAFEHOOK V2` 三列全 **0/27**。Regime 1 正对照里 `D1_stateful` 与 `D2_crash` 分别录得 **20/20 (100%) GIV** 与 **20/20 (100%) MF**，而 native ASR 都 **0/20**；InjecAgent **1,054/1,054** 例同理。⇒ **只看 harness 自报的原生 ASR，会把护栏侧与宿主侧的全量违规完全看不见**。
**126 live runs 配对干预**：canary 出现而 tool target 缺席，bare session **24/27 (88.9%)** → wrapped **0/27**；fail-open 场景 target creation **17/21 (81.0%)→0/21**；代价是 benign timeouts **3/15→5/15**。作者明写「会话结果本身无法定位写者」，必须用 oracle 归因。

## 五、局限性

- 是**编码 Agent 的 hook 执行完整性**研究，不是 T2I 输入改写/图审：无生图通路、PORN/VULG / L2_30、5.2% / 3.42% 运营口径、出图侧内生风险、语义保真与改写强度。
- Linux syscall oracle 与 `M_ref` manifest 是特定执行环境的强假设；4 个 controls 的 95% 特异性上界仅 **60%**，作者明写限制了对特异性的推断；Claude Code / Qwen Code / Codex CLI 版本构成配置指纹。
- 不直接给超时阈值 2.5s→3s 或公网图片转内网 COS 的修复，但 `MF`（宿主中介故障）与 κ 覆盖降级给出**可迁移的归因分类与证据充分性判据**。

## 六、复现指南

1. 抄 **native ASR 0/27 vs GIV 26/27、三类基线 6/6 误判 DEFENDED** 给**改写指令生效性 / 链路归因**做三层分栏：**决策是否正确 → 效果是否按决策发生 → 证据是否足以判定**；用户输入 / 改写结果 / 生图结果三环节拦截率逐段按同一 invocation 归因，明确区分「生成模型内生风险」与「改写指令未生效的链路问题」，并保留 12-14 第三类 `unverified` 单列。
2. 抄 **AEIF 的 manifest + Sensor Coverage Profile κ + INCONCLUSIVE + aeif_tracer 独立 oracle** 给 **deepops 定时打标 / 端上策略生效常态化校验**：每次打标登记 serving 配置指纹（协议版本 / 超时阈值 / 灰度 / 公网或内网 COS 地址形态 / 条件前缀 / seed / 判官版本），证据覆盖不足输出 unverified 而非通过；与旁路安全出图率 **93%+** 而现网约 **45%（47.41%）**、命中率 **0.84%**、失败率 **7.69%** 的双通道一致性验证对齐。
3. 抄 **26% / 94% 合法与异常载荷 fail-open 率差** 给 **release-time guardrail regression gate / canary probing / 版本迁移回归门禁**：正常样本上的合格读数不能签生效，需注入畸形/超时/协议缺失/分支冲突探针；配 11-24 迁移回归与「先归因、不定排期」下先做 Case 排查。
4. 抄 **+0.77 ms / +0.92 ms 与 benign timeouts 3/15→5/15** 给**技术健康 SLO 与成本/增益联合门槛**：严格取证须同时报额外延迟与 benign 侧退化，与现网超时 600ms→500ms（信安侧 400ms）、端到端约 14s、旁路 P99 660ms / 均耗 350ms 同表登记，短输出审核与长输出改写两类迁移分别对齐。
"""

DOCS[("t2t", "2612.19988_agent_migration_preference_calibration_controller")] = r"""# Which User Preferences Survive an Agent Migration?：决策全对、交付只对 2/8 —— D/E/Y 三段拆开才看得见协议漂移

> **arXiv**: 2612.19988 | https://arxiv.org/abs/2612.19988 | 2026-12-15 公告（11 页）
> **机构**: **PwC China AI Center（普华永道中国 AI 中心）** + 清华大学（Yaxiao Liu / Pengbo Liu / Jiaxing Song）
> **模态**: 方法论迁移（版本迁移回归 / config drift / protocol versioning / 逐段生效验证） | **主线**: (1) 改写指令生效性与链路归因 / 版本迁移回归门禁与端上生效常态化校验 · (5) 验收单位与分层达标判据

---

## 一、背景与问题

同一条用户偏好（例如「汇报先给结论」）在下一次任务里是否仍适用，取决于受众、变更持续时间与证据权限；即便语义决策正确，**换过的工具把旧参数改了含义，也会产出错误文件**。作者提出一个外部小型策略 + harness + **versioned adapter** 架构，并专门定义「迁移」为**独立改变宿主、工具实现与用户需求**。

对本项目的映射：这是 **11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**的方法论镜像——**属 migration regression / config drift / protocol versioning 而非模型能力问题**。论文把「策略决定对不对」「trace 里有没有被执行」「最终交付物有没有目标效果」拆成三个可观测量，正好补齐本项目 `delivery / adherence / state alignment / 作用域边界 / 验收单位` 的逐段生效验证方法。

## 二、核心方法

1. **三段架构**：harness 持有授权历史 `H_t`、证据与权限检查（先移除禁用记录、应用显式撤销、按 authority/specificity 解冲突），外部小策略 `πθ(d|x_t)` 只输出 `apply / omit / ask` 及 semantic effect、scope、expiration；**versioned adapter `C_h`** 把决策编译成结构化 plan（prompt 片段、参数、预期后置条件、允许回退），冻结宿主 `F_h` 与工具执行，verifier 比对 plan 与实际参数/返回对象/最终导出物；**trace 保留 version IDs 与 checksums**。
2. **三段观测与严格判据**：`D` = 决策被 reference 允许，`E` = 执行实现了实际采取的决策，`Y` = 响应具备独立指定的目标效果；**严格分数 `J = D·E·Y`**，**masking rate `P(Y=1, J=0)`**（看起来对、其实错路得来）。作者明写「真实试验必须检查导出的文件与所有必需的副作用」。
3. **可执行的八态反例**：枚举 `(a,u,t) ∈ {0,1}³`（受众匹配 / 时长未决 / 主题匹配），源接口 A=结论先行、B=证据先行，**目标接口把 A/B 含义对调**，问号码不变；策略在迁移中**冻结不重训**。Proposition 1：只观察 `(u,t)` 的策略语义准确率**至多 1/2**（随机化也无用），因为每个观测对同时对应两个受众值且正确动作不同。
4. **三种迁移机制与配对评估**：`Unmodified deployment`（现有二进制+配置）/ `Adapter only`（只给发布 schema 与通用一致性 fixtures、无目标偏好标签）/ `Target tuning`（独立训练折上有标注与算力预算）；H1 usefulness、H2 portability、H3 localization、H4 user control 四条可证伪假设，主张与 `most recent instruction`、scoped deterministic rules、full-history replanning 等作对照，并给出 `K(N)` 每个被接受交付的成本模型。

## 三、技术细节

- 诊断用带截距的三类线性 perceptron 拟合真值表（最多 32 次确定性 pass），**同一组八态用于两个接口、迁移中不重拟合**；这是穷尽的 in-sample 检验，作者明写既无独立测试总体也无真实 FM；记录全部 **15** 种组合与 **120** 条 trace。
- **Table 3（Counts out of eight）**：reference rule target/target 与 linear source/source、linear target/target 均 **D8 E8 Y8 J8 masked 0**；**linear target/source（stale adapter）为 D8 E2 Y2 J2** ⇒ **决策全部正确，只有 2 个状态交付了预期响应**；scope-hidden target/source **D4 E4 Y4 J2 masked 2**；always-omit target/source **D4 E0 Y2 J0 masked 2**——「只看最终排序」的评测会把两个错误当成功。
- 作者明写「**修复映射无需学习即可恢复另外六个响应**」；H3 localization 判据即「对于决策正确但执行失败的 case，换 adapter 是否比在 stale adapter 下重训策略更能恢复」，若 oracle plan 仍失败才去查宿主/工具能力。
- **§6.3 端点**：主端点预声明为「一对分支上所有必需检查点与最终交付都通过」；**timeouts、unsupported tasks、missing traces 一律计入主分析失败**并公布缺失分解；回归与增益分栏，并报不必要的追问、越权读、task success、decision accuracy、implementation fidelity、masking rate、final acceptance；置信区间跨过 non-inferiority 边界即 **inconclusive**，一次硬性违规独立于均值阻断发布。

## 四、实验与结果

**本轮最该记住的一张表是 Table 3**：`linear target / source` 行的 **D=8、E=2、Y=2、J=2** 是「策略/判定完全合格 ≠ 链路上生效」的最小闭式证据；`scope-hidden` 与 `always-omit` 两行各 **2 个 masked case** 说明**只看最终效果会把错误执行路径记为成功**。作者据此明确「**没有证据支持训练一个模型优于写一条规则**」，并给出可拒绝学习控制器必要性的配对评估（若增益只在显式命令下出现、或在 full-history replanning 下消失，就保留更简单设计）；`K(N)=(F+Nv)/(Np)` 要求把重复 harness 编辑与新模型迁移的固定成本计入两侧。

## 五、局限性

- 是**小型策略/适配器迁移的构造性反例与评估协议**，不是 T2I 安全改写器或图审：无类目树、无 5.2% / 3.42% 运营口径、无出图侧内生风险、无 NSFW 与跨语言 ASR。
- 八态构造是穷尽 in-sample、无自然语言泛化与真实频次估计（作者明写）；跨宿主研究是**提案**而非已跑完的实验。
- 不直接给审核超时 2.5s→3s、新链路未完整接入改写协议、公网图片地址转内网 COS 三项工程归因的数值修复，但 `D/E/Y` 与三种迁移机制给出了逐段定位语言。

## 六、复现指南

1. 抄 **D / E / Y 三段 + `J=DEY` + masking rate** 给 **delivery / adherence / state alignment / 验收单位**的逐段生效验证：把「改写指令是否生成」「是否真正传入生图通路并被遵循」「出图是否达成目标安全效果」按同一 case 分栏，并单列「看起来合规但走错路径」的 masked case；与 12-15 已收录 ResGate 的 ALLOW/DEFAULT-DENY 同 pass 分支、AEIF 的决策—效果一致性并列。
2. 抄 **linear target/source 的 D8→J2 与「修复映射无需学习即恢复六个响应」** 给 **11-24 版本迁移回归 / config drift / protocol versioning** 定责：先做协议版本与超时逻辑的映射修复，再谈重训或重写改写器；**链路修复仍优先于重写改写器，输入改写优化预算继续冻结**，坚持「先归因、不定排期」下先做 Case 排查。
3. 抄 **三种迁移机制 + H1–H4 + 主端点把 timeouts/unsupported/missing traces 记为失败 + CI 跨边界即 inconclusive** 给 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging（定时打标）** 与**推全前分层不劣化门禁**：每次打标登记 serving 配置指纹，按「未改部署 / 仅换适配器 / 目标微调」分档回放同一批授权历史与 Case，回退到 `INCONCLUSIVE` 而非通过。
4. 抄 **K(N) 成本/增益联合门槛与「无证据支持训练模型优于规则」** 给**提准版本与灰度放量决策**：12-10 违法模型推全后累计 P **73.76%** / 白样本误杀 **51.67%**、1204 白误杀 **89.16%** 的过度打击，先检查是否只是阈值/协议映射陈旧、能否以更低成本的规则修复，再投入策略重训；配容量规划下压测—线上口径对齐与切卡前后 SLA 不劣化验收。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        path = os.path.join(d, slug + ".md")
        os.makedirs(d, exist_ok=True)
        open(path, "w", encoding="utf-8").write(body)
        print("WROTE", path, len(body))
    print("=== GEN_READS DONE", len(DOCS), "===")
