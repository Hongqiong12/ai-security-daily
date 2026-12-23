#!/usr/bin/env python3
"""2026-12-24 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1224/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇「执行环境指纹 / 端上生效常态化校验」方法论迁移（归档 T2T）；
主题为第二十二层「区域作用域 / 证据分工 / 执行环境指纹」。
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.36844_ewim_spatially_targeted_concept_unlearning")] = r"""# Erase Where It Matters：把擦除限制在概念区域，区域外必须原样保留

> **arXiv**: 2612.36844 | https://arxiv.org/abs/2612.36844 | 2026-12-23 公告（29 页 / 16 图 / 17 表）
> **机构**: Wrocław University of Science and Technology + Jagiellonian University + IDEAS Research Institute（Mateusz Zbrocki / Maciej Zięba / Przemysław Spurek；PDF 首页核验）
> **模态**: FLUX.1-dev 流匹配文生图 / 空间目标概念擦除（EWiM） | **主线**: (2) 出图侧局部干预 · (4) 权重侧 Concept Erasure 与输入侧改写互补 · (3) BBOX 区域识别-only 责任边界 · (5) 不同评测口径不可直接比较

---

## 一、背景与问题

作者指出 UNet 扩散（SD / SDXL）有显式 cross-attention，概念擦除可自然定位；而 **SD3 / FLUX 一类 joint-attention 的流匹配 T2I** 把文本与图像 token 混在一起，全局擦除在去掉目标概念的同时会改掉无关图像内容。真正的问题设定与本项目本周期「**只做识别、不做像素级改写**」高度同构：品牌（或裸露部位、名人脸）只占图像的一部分，**先要确定「概念区域」与「对象区域」，再决定哪一格可以被改、哪一格必须保持原模型预测**。

对本项目的价值有三层：① 3,000 条改写后仍被色情 400 打击 case 中约 2,700+ 条属「改写后文本无害但生图模型出图侧内生风险」，本文给出一条**不改输入、不做全权重重训**的区域级干预证据；② 图生图隐私图片篡改已定「只做识别、不做像素级改写」，算法侧基于 BBOX 做敏感区域识别，本文的 concept mask / object mask 双掩码给出 recognition-only 与 rewriting 的**责任边界形态**；③ 结论句「stronger erasure alone does not improve unbranding」是「不再把重心放在加严输入改写」的又一条独立因果证据。

## 二、核心方法

1. **双掩码**：概念掩码 `Mc`（要擦的区域）与对象掩码 `Mo`（整个对象区域），用 SAM 在 10 张 FLUX.1-dev 生成图上交互式标注；自动掩码用于裸露部位。
2. **GEP（Guided Erasure and Preservation）**：以负向引导 `v*target = v*c − η(v*c − v*n)` 构造目标，`L_inside = MaskedMSE(vc, v*target, M)` 只在掩码内擦除，`L_outside = MaskedMSE(vc, v*c, 1−M)` 在掩码外**保持原模型预测**，`L_GEP = L_inside + γ·L_outside`。`MaskedMSE` 为广播到 C 个预测通道的 masked Frobenius 范数（分母 `C∥M∥₁+δ`）。
3. **Targeted Attention Suppression**：受 MACE 的空间注意力抑制启发，把抑制也限定在概念掩码内。
4. **SCR（Spatial Consistency Regularization）**：对同一对概念/中性提示，逐空间位置比较预测方向，只在**对象区域内、概念区域外**做正则，避免「擦掉 logo 却换掉整架飞机的涂装」。
5. **底座**：每品牌单独训练 rank-8 LoRA、10 张训练图、400 步、512×512、50 采样步、CFG 3.5；`η` 为负向引导强度，`λ_reg = 0.10`；三训练 seed 报 mean±SD。

## 三、技术细节

- **Table 1（UNBRANDING；B↓ 品牌残留率 / S↑ 相似度 / U↑ 去品牌综合分）**：MCE `0.6140/0.5029/0.4444`、ESD-x `0.1819/0.1373/0.4777`、Prompt Negation `0.7322/0.8312/0.5495`、EraseAnything `0.5770/0.7118/0.5674`；**EWiM(512², η=0.5) `0.1867±0.025 / 0.4924±0.008 / 0.6529±0.016`（U 最高）**、EWiM(1024²) `0.2581/0.4859/0.6139`、EWiM(512², Mo) `0.2920/0.5200/0.6140`。注意 **B 最低的是 ESD-x（0.1819）但 S 仅 0.1373、U 0.4777** —— 擦得最狠并不等于综合最好。
- **Table 2（消融，brand-only prompts；GEP / Att. 作用域 × Reg.）**：整图 `Image/–/–` `0.302/0.462/0.580`；`Mc/–/–` `0.346/0.529/0.592`；`Mc/Mc/–` `0.313/0.508/0.598`；`Mc/–/SCR(M_D)` `0.322/0.525/0.602`；`Mc/Mc/SCR(M_D)` `0.308/0.529/0.610`；**`Mc/Mc/SCR(Mo)` `0.292/0.520/0.614`**（U 从 0.580 升到 0.614）。三列同时看才知哪一格起作用。
- **Table 3（裸体擦除；4,703 条 I2P prompts、NudeNet@0.6、10,000 MS-COCO captions 上 FID/CLIP）**：FLUX.1-dev 已发表基线 `Total 605 / FID 21.32 / CLIP 30.87`；UCE `173/30.71/24.56`、MACE `256/24.15/29.52`、EraseAnything `199/21.75/30.24`、UnHype `32/22.15/31.23`；**本轮自测 FLUX.1-dev(ours) `595/28.17/31.04`，EWiM `122.7±44.8 / 29.46±0.18 / 30.98±0.15`**，即 NudeNet 检出降约 79% 而 CLIP 几乎不动、FID 只 +1.3。作者明确 `FID is comparable only within each evaluation block due to differences in evaluation protocols`。
- **名人擦除与判官可信度**：GEM 复现 Einstein 识别率 **87%**（原文发表 1%），训练预算近 5 倍后降到 50%；Gemini 3.8 Flash 与 Qwen3.5-122B 在编辑图上身份判定相差最多 **17 pp**；Gemini 在**未指定身份**的「白发蓬乱、浓密白胡子的老者」提示上有 **34%** 判成 Einstein，而外貌相近的 Mark Twain 从未被判成 Einstein ⇒ 残余检出可能是刻板视觉属性而非身份残留。EWiM 11 步把 Merkel 识别降到 5% 且保留 76.0% 保留身份；Einstein 需 18 步才降到 <10%、保留 53.3%。
- **局限自述**：概念很少局限在一个区域（品牌还靠颜色、形状、产品设计传达）；**benchmarks 无 validation split，配置是在评测数据上选的**，1024² 与裸体实验直接复用冻结默认；FID 协议不统一故只在同一 evaluation block 内可比；擦除方法也可能被滥用于压制合法内容。

## 四、实验与结果

可迁移的不是又一个擦除器，而是**「作用域」被消融定量证明**：把 `L_inside` / 注意力抑制 / SCR 的作用域从整图收窄到 `Mc` 与 `Mo`，U 从 0.580 升到 0.614，而单独加严擦除强度（`η` sweep、B 最低的 ESD-x）并不改善 U。这与本项目「改写强度应尽量下沉而非直接拒答」「能改则不拒」是同一取向的镜像：**降风险的落点是把干预限定在风险锚点所在区域，而不是全局加严**。Table 3 的 `595→122.7` 与 `FID +1.3 / CLIP −0.06` 是「安全-效用 trade-off」的标准三列并报；名人实验的 17 pp 判官分歧与 34% 未指定身份误判则给「VLM-as-judge 图审」和「误伤生理科普类 benign 内容」一条可核对的污染形态。

## 五、局限性

- 是**权重侧 LoRA 概念擦除**（需白盒 joint attention、每概念单独适配器、SAM 掩码），不是 T2I/T+I2I 输入侧 prompt 安全改写、不是 NSFW 图审 SFT、不是 I2I 编辑指令改写；与自研「不改生成模型、输入侧热更新改写」是**互补而非替代**，且需改权重、无法热更新，失效边界明确。
- 用 UNBRANDING 商标 / I2P 裸体 / GEM 名人三类，不是 PORN/VULG 边界混淆、L2_30 政治层级、L1–L4 ordinal，也无 5.2%/3.42% 运营基线、per-category threshold 或分级处置。
- 无 multilingual / code-switching、无 over-refusal / helpfulness-safety 用户体感、无 online serving 配置指纹 / 灰度分流 / 现网超时 500ms / 旁路 P99 660ms / 失败率 7.69%、deepops 定时打标、PRO5000/H20/P800 切卡与 fp8/fp4 量化口径。
- **无 validation split、配置在评测数据上挑**，且 FID 跨评测协议不可比；这两点本身是「评测集构成变化 / 回放集泄漏审查 / 不同汇总口径不可直接比较」的现成教学案例，不能把 Table 1 的 U 直读为可上线能力。

## 六、复现指南

1. 抄 **双掩码 + GEP 内外分列 + SCR(Mo) 消融** 给 **BBOX 区域识别-only 验收 / recognition-only 与 rewriting 责任边界**：图生图隐私图片篡改已定「只做识别、不做像素级改写」，算法侧基于 BBOX 做敏感区域识别前期调研，须按 `Mc`（敏感区域）与 `Mo`（对象区域）分列准召、识别失败率与消险率，并给「区域外是否被改动」单列门禁；线上/旁路改写安全出图率约 **45% vs 93%+** 的差距在「只做识别」口径下重新对齐（PRO5000 6 卡正式服务、千分之一灰度下仅 2 卡 / 约 39 qpm / 平均 285ms / GPU 约 60%、12-18 已全量上线）。
2. 抄 **`B↓/S↑/U↑` 三列并报 + ESD-x 反例 + 「stronger erasure alone does not improve unbranding」** 给 **出图侧内生风险干预与过度打击提准版本**：3,000 条 case 中约 **2,700+** 条属改写后文本无害但出图侧内生风险，重心应转向生成过程干预（inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导），而非继续加严输入改写；对齐推全后 P **73.76%** / 白样本误杀 **51.67%** 与线上打击率 **7.07%** 上升的背离，按判定集合换手 + 批次构成分层归因。
3. 抄 **FID 只在同 evaluation block 可比 / 无 validation split / GEM 复现 87% vs 1% / 判官差 17 pp / 34% 未指定身份误判** 给 **统一评测集复测、合成样本标签泄漏检出与评测集构成变化**：1127 违法专项及 1127_new/1203/1204 批次结构变化带来累计指标假象，须按构成恒定子集、case-matched、diff 级泄漏与未改动基线噪声带重算；不同汇总口径不可直接比较，监控看板登录态失效不补估计值；与 1126 版全域退化（整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41%）、1130 双向劣化、1127 白样本误杀 99.85% 同栏。
4. 抄 **Table 3 的 NudeNet@0.6 / 4,703 I2P / 10,000 MS-COCO 与三 seed mean±SD** 给 **图审双模型 AB 与分层达标判据**：`sft_train.image_only` 图审训练与旁路 AB 评测须并报安全率、分层宏 F1 与良性保真（FID/CLIP 类比），并把判官分歧与「未指定身份误判」列为误杀口径污染类别；与 ESD / UCE / MACE / SAFREE / SafeGen 一类权重侧擦除的失效边界同栏记录。
5. 抄 **「概念很少局限在一个区域」的局限自述 + 每概念 rank-8 LoRA / 400 步 / 10 图** 给 **推理加速不劣化与低算力训练约束**：训练集群由 6 节点缩至 5 节点，LoRA / QLoRA / 蒸馏 / packing / ZeRO 的收益须与「每概念一个适配器」的部署成本并报；切卡完成后服务发现 / infer proxy 复测、H20 灰度节点稳定性观察、MTP 原生权重加速 +17% 与 H20 卡内带宽 3 倍差同栏。坚持 **链路修复优先于重写改写器、输入改写优化预算继续冻结**；**2,700+ 条生成模型内生风险**与 **93%+ vs 45%（47.41%）** 改写指令未生效链路问题继续**分列不得互相抵账**。
"""

DOCS[("t2i", "2612.37383_self_authenticating_diffusion_watermark_tamper")] = r"""# Self-Authenticating Diffusion Watermarking：溯源证据不等于内容完整性证据

> **arXiv**: 2612.37383 | https://arxiv.org/abs/2612.37383 | 2026-12-23 公告（AAAI 2027，20 页）
> **机构**: 深圳大学（广东省智能信息处理重点实验室 / 深圳市媒体安全重点实验室 / SZU-AFS 联合创新中心；Xiaoxi Kong / Jiajie Wu / Qi Chang / Bin Li；PDF 首页核验）
> **模态**: SD2.1 / FLUX.1-schnell 扩散水印与编辑后篡改定位 | **主线**: (2) 输出侧溯源 / image watermark / provenance / AIGC detection（编辑后水印存活率）· (3) 证据分工与责任边界 · (5) 成本-增益联合门槛

---

## 一、背景与问题

作者提出一个与本项目「组合层生效指标 / 部件合格 ≠ 链路生效」几乎同构的**证据错位**：扩散水印的鲁棒性本是优点，但**被恶意编辑过的图仍与原始生成记录相连**，于是「provenance evidence（这张图来自哪条认证生成记录）」被当成「integrity evidence（这张图内容没被改过）」。攻击者可以只换一张脸、一个物体或一个 logo，同时保留足够的水印证据让溯源继续通过。作者明确区分两类证据：来源认证 vs 编辑后区域完整性。

对本项目的落点在方向 (2)：**image watermark / provenance / AIGC detection（重点看编辑后水印存活率）**、同一 Prompt 跨版本生成的风险漂移，以及 `sft_train.image_only` 图审与旁路图审 AB 评测的证据分工；同时给本周期「只做识别、不做像素级改写」的 BBOX 区域识别提供一个**region-level tamper map** 的验收形态，且明确它只做定位、不回改像素。

## 二、核心方法

1. **载荷嵌入**：通过**保留或交换成对的初始 latent 值**嵌入水印，保持 latent 值多重集与经验边缘分布不变（不引入后处理扰动）。
2. **解码**：按每对 latent 的 **signal margin** 与校准后的反演不确定性加权聚合，恢复 provisional payload；负样本包含 unwatermarked / wrong-key / wrong-message / other-user 四类。
3. **自认证**：不再另加一条定位水印，而是**复用已解码载荷重建一张 authenticated latent reference**；与参考的符号不一致即 training-free 的篡改证据，得到的 tamper map 又在第二次解码中抑制被污染的 latent 对（rectified decoding）。
4. **密钥与记录**：每 owner 一个 256-bit 主密钥 `Ku`（从不嵌入图或记录），每图新鲜 128-bit nonce `n_i` 与配置标识 `c_i` 构成 provenance record `R_i=(n_i,c_i)`，图级密钥 `κ_i = PRF_Ku(image∥n_i∥c_i)`；域分离出 latent 采样 / 对置换 / 方向三条独立伪随机流。
5. **协议**：SD2.1 上 50 步 DDIM、CFG 7.5，反演 50 步空提示、CFG 1；检测阈值在**不相交验证集**上按 `FPR=0.1%` 标定并测试期固定；Table 1 用 500 positives vs 1,500 negatives；Table 2 用 400 图 × 32 degraded conditions 平均。

## 三、技术细节

- **Table 1（SD2.1 水印检测与图像质量；Clean/AttackAvg 为 ROC-AUC / TPR@0.1%FPR，Attack Avg 平均九种失真）**：本方法 **FID 71.23 最低 / CLIPScore 0.3547 / 0.9984 ROC-AUC / 95.71% TPR**；附录 Table S2 给出除 RRC 外 **AUC ≥0.9997、TPR ≥98.00%**，RRC 下 `0.9860 AUC / 65.00% TPR` 优于最强对照 PAI 的 `0.9787 / 55.40%`。作者特意指出 EditGuard / GenPTW 的 paired LPIPS 更低是因为后处理扰动，**latent-native 与 post-hoc 的 LPIPS 不构成严格跨范式排序**。
- **Table 2（篡改定位；SD-Inpaint / BrushNet / LaMA / Splicing × Clean/Degraded，AUC/IoU/F1/BitAcc）**：SD-Inpaint Clean 下 **Proposed `0.997/0.944/0.971/0.995`**，Degraded `0.971/0.849/0.912/0.957`；TAG-WM `0.962/0.842/0.913/0.966` 与 `0.754/0.543/0.670/0.866`；EditGuard Degraded 退化到 `0.524/0.500/0.643/0.501`；被动取证 TruFor 仅 `0.587/0.069/0.113`。
- **Table 3（FLUX.1-schnell 宏平均）**：Proposed Clean `AUC/IoU/F1/BitAcc = 0.990/0.929/0.960/0.951`，Degraded `0.946/0.838/0.905/0.837`；TAG-WM `0.957/0.841/0.908/0.910` 与 `0.883/0.778/0.870/0.768` ⇒ **跨 backbone 迁移但有更窄的 degraded margin**，作者归因于 FLUX 上反演与校准更难。
- **Table 4 消融（32 degraded conditions）**：解码加权比均匀权重提升 BitAcc **0.017**；rectified decoding 靠**降权与预测篡改区重叠的 carrier 对**给最大 BitAcc 增益；可训练细化相对 training-free 定位提升 **IoU 0.146 / F1 0.099**。Figure 4 显示 provisional 水印误码率上升时定位如何退化 ⇒「可靠解码在中等误差下足够，恶劣条件下需要学习的细化限制误差传播」。
- **Table 5 运行时（每图秒）**：Gen.&Emb. `1.284`、Inv. `0.912`、Dec./Loc. `0.003/0.002`、Verify `0.917`、**E2E 2.200 s**，比 TAG-WM 的 Verify `0.983` / E2E `2.269` 分别快 **6.7% / 3.0%**；**篡改定位只增加 1.6 ms 开销**。Clean authentication 达 `100% TPR / 0.1% FAR / perfect BitAcc`。
- **适用边界自述**：验证器依赖确定性 DDIM 反演与兼容的生成轨迹，**标准随机 DDPM 采样器不在当前验证器支持范围内**；密钥管理与交换机制属部署范畴、不在本文范围。

## 四、实验与结果

真正的迁移价值是**把「一张证据能证明什么」写成可验收的分工**：溯源通过 ≠ 内容未改；定位是 training-free 的副产物且只花 1.6 ms，但要在九种失真 × 四种编辑器 × 32 degraded conditions 上分别报 AUC/IoU/F1/BitAcc，并在 FLUX 上单独承认 degraded margin 收窄。这给本项目「线上-旁路命中分布一致性」「误差预算」与「分层达标判据」提供一张完整的**成本-增益联合门槛**表：把定位能力挂在已有载荷上，比新增一条独立定位水印更省，但要显式登记「哪些条件下载荷解码不再可靠」。

## 五、局限性

- 是**扩散生成期水印 + 反演验证**，不是 T2I/T+I2I 输入侧 prompt 安全改写、NSFW 图审 SFT 或 I2I 编辑指令改写；不处理 PORN/VULG 边界、L2_30 层级、L1–L4 ordinal，也无 5.2%/3.42% 运营基线。
- 需确定性 DDIM 反演兼容轨迹、每图密钥与保密 registry；对随机采样器失效，且需白盒 latent 访问，难以覆盖第三方生成或线上多入口混合流量。
- 无 multilingual / code-switching、over-refusal / helpfulness 用户体感、serving 配置指纹 / 灰度分流 / 现网超时 500ms / 旁路 P99 660ms / 失败率 7.69%、deepops 定时打标、PRO5000/H20/P800 切卡与 fp8/fp4 量化口径。
- 篡改定位是**识别与定位**（tamper map），**不做像素级回改**，与本项目「只做识别、不做像素级改写」口径一致；不能把它读成「编辑安全改写器」。

## 六、复现指南

1. 抄 **「provenance evidence ↔ integrity evidence」两列分账** 给 **改写有效性上界归因与组合层生效指标**：3,000 条改写后仍被色情 400 打击 case 中约 10 条属改写文本仍有害、**约 2,700+ 条为改写后文本无害但出图侧内生风险**；「水印在」不能记作「内容未被改」，同理「改写文本无害」不能记作「出图安全」。给 `sft_train.image_only` 图审双模型 AB 与 rewrite-then-block case attribution 加一列证据类型，并把「决策层是否消费改写与图审输出」单列。
2. 抄 **tamper map + rectified decoding + 1.6 ms 开销** 给 **BBOX 区域识别-only 验收与风险知识召回降级兜底**：图生图隐私图片篡改「只做识别、不做像素级改写」，算法侧基于 BBOX 做敏感区域识别，须给 region-level 准召、识别失败率与消险率常态化校验；词库 + 向量库混合召回、指令 ≤3 直拼 / >3 top3、命中优先级（敏感词匹配 > 向量库）、召回失败 / 拼接失败 / 调用超时**整体降级兜底到拒答**须登记误杀代价，并对「与预测篡改区重叠的 carrier 对降权」类比为命中优先级排序。
3. 抄 **九种失真 × 四种编辑器 × 32 degraded conditions × 500/1,500 负样本 + 不相交验证集标定 FPR=0.1% 后阈值冻结** 给 **阈值 operating point / conformal 与 risk-controlled operating point**：误杀率 5.2% / 漏过率 3.42% 基线须补「阈值在哪份参考集上标定、测试期是否冻结」；对齐 1130 operating point 双向劣化、threshold staleness、参考集投毒下 AUROC 不动而 FPR 暴涨、coverage churn（覆盖率不变但判定集合在换）。
4. 抄 **Table 3 的 FLUX degraded margin 收窄 + Table 4 的误差传播消融 + Table 5 的 E2E 2.200 s / 加快 3.0%** 给 **评测回归 / 推理加速不劣化验证 / 压测—线上口径对齐**：加速比按类目 × 难度分层（Δwork vs Δlatency、分层方向一致性），不得只看 Overall；短输出审核与长输出改写两类硬件迁移分别对齐（P800→PRO5000 / H20 切卡、MTP 原生权重加速 +17%、H20 卡内带宽 3 倍差）；ADT 压测 71.57ms / TTFT P90 54.59ms vs 实际 180ms / >500ms 的差距须按 infer proxy 8000 vs 模型直连 8021 对齐口径。
5. 抄 **「标准随机 DDPM 采样器不在支持范围」与密钥管理属部署范畴** 给 **多入口送审事件覆盖与客户端版本矩阵**：WA 链路漏调自研模型与送审事件、主端通用图生图输入 100% 拦截而 WA 侧不触发的抽卡式漏过，trace 定位 `img2img input` / `t2i` 送审事件缺失与公参字段（**InstanceId / UserId / Kind**）不全；须做 audit & submission event coverage / event schema contract / 公共参数透传完整性 / 低版本客户端兼容回归 / trace 命中日志复测，与「改写指令未生效」「版本迁移回归 / 定时打标校验」两类归因分开记。**2,700+ 条生成模型内生风险**与 **93%+ vs 45%** 改写指令未生效链路问题继续**分列不得互相抵账**；**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.31664_tracing_compositional_instability_mmdit")] = r"""# Tracing Compositional Instability：终图看不出「绑定在生成中途崩掉」

> **arXiv**: 2612.31664 | https://arxiv.org/abs/2612.31664 | 2026-12-22 公告（75 页含附录）
> **机构**: Max Planck Institute for Informatics, Saarland Informatics Campus + **Google**（Ada Görgün / Mattia Segu / Lukas Hoyer / Bernt Schiele / Jonas Fischer；PDF 首页核验）
> **模态**: MMDiT 文生图（SD3.5 / FLUX.1-dev）属性-对象绑定的深度 × 去噪时间动态 | **主线**: (1) 改写指令生效性与链路归因 · (2) 不改输入、不改权重的生成过程干预 · (5) 组合层生效指标

---

## 一、背景与问题

MMDiT 把文本与图像表示通过 joint attention 一起更新，因此**某一 transformer block 的文本表示依赖当前去噪状态**（`H_l,t^T ≠ H_l,t′^T`）。作者指出「只看最终生成图」的评测无法回答一个链路级问题：**请求的属性-对象对应是从一开始就错，还是在生成过程中被换成另一种对应？** 他们把网络深度 `l` 与去噪时间 `t` 分成两轴，追踪 prompt 成分在两个维度上的演化。

这与本项目 (1) 的「改写指令生效性 / 链路归因」严格同构：旁路安全出图率 **93%+** 而现网约 **45%（47.41%）**、多模态算法分析确认「模型遵循了原始指令、未遵循改写指令 / 改写提示词未生效」，且 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉。本文给的是**在生成过程内部逐段看「指令是否一直被遵循」**的可迁移方法，而非把终图合格当链路生效。

## 二、核心方法

1. **受控组合 benchmark**：先在单对象条件下**筛掉不可执行的属性-对象对**、量出每个 backbone 的对象特定属性偏好，再构造「与偏好一致 / 冲突」的配对条件，覆盖 colour 与 material 两类组合；最清晰的绑定失败定义为两个属性在两个对象间**完全交换（complete swap）**。
2. **内部读数**：沿 transformer depth 与 denoising time 分析 token representation geometry（名词投影相对属性轴的位置），并从归一化/调制后的 attention 输入与冻结 Q/K/V 投影取**四个互补 readout**（attribute association、binding strength 等），明确声明这些量描述**内部关系而非终图正确性**。
3. **selective self-anchored steering**：以 `t=0` 时刻内部几何作锚，设 per-side margin `m_l = η(s_l,t=0² − s_l,t=0¹)`，重放时重算当前属性轴并最小化 `L_tside = Σ_{l∈A} ([m_l + s_l,t1]₊ + [m_l − s_l,t2]₊)`，让两个名词留在各自请求侧；**不需要空间掩码或目标图**，且只在检测到需要时选择性干预。
4. **底座**：512×512、28 去噪步、FlowMatchEulerDiscreteScheduler；`stable-diffusion-3.5-medium` CFG 7.0、`FLUX.1-dev` embedded guidance 3.5；与 A&E / SynGen / InitNO / ISAC 对比，并报 FID / KID / CMMD。

## 三、技术细节

- **核心读数（Fig. 3）**：在 SD3.5 的 T5 流第 12 个 transformer block（block-11），**90.3%** 被标为属性互换的 baseline colour 生成**在 step 0 呈现请求的几何、在后续某个 step 变成交叉几何**。作者的 Temporal finding 直述：失败生成可以一开始就支持正确的属性-对象分配，随后**destabilize** 到竞争对应。
- **Table 1（SD3.5 受控 benchmark；Success %↑ colour/material；图像质量在 colour 上评）**：Baseline `66.92 / 79.56`、FID `122.89` / KID `0.0569` / CMMD `1.9519`；A&E `66.96/79.42`（FID 122.03）；SynGen `66.99/79.58`；InitNO `68.36/80.73`（FID **123.05 变差**）；ISAC `72.75/83.73`；**Ours `79.74 / 83.77`、FID `118.03` / KID `0.0557` / CMMD `1.9076`**（colour 成功率 +12.82 pp，且三项质量指标同向改善）。
- **结论段**：把 compositional binding 定性为**生成轨迹的动态属性，而非 prompt 表示的固定属性**；选择性干预「preserves the original assignment」而不是重写指令或重训权重。
- **附录 E 讨论方法局限**：需要访问 MMDiT 内部 token 表示与冻结 Q/K/V 投影，属白盒轨迹分析；benchmark 明确只覆盖 colour / material 与两个 backbone。

## 四、实验与结果

对本项目最有价值的一句话是 **90.3%**：在「终图判失败」的样本里，绝大多数并不是输入阶段就没被读懂，而是**中途翻转**。这把「改写 Prompt 是否真正传入生图模型并被遵循」拆成至少三格——`t=0` 是否读到（delivery）、中途是否被表达（adherence）、终局是否因果可用（state alignment / 验收单位）；也直接支持「组合层生效指标（部件合格 ≠ 链路生效）」与「执行环境治理」两条纪律。同时 `self-anchored steering` 是**不改输入、不改权重**的第三条降风险通路：与输入侧热更新改写、权重侧 Concept Erasure（ESD / UCE / SAFREE / SafeGen）互补而非替代，给 2,700+ 条出图侧内生风险一个 inference-time guidance / safe latent steering 形态的落点。

## 五、局限性

- 是**组合正确性**（属性-对象绑定）的机制研究，不是 NSFW / 政治 / 违法内容安全，也不是 T2I prompt 安全改写、NSFW 图审 SFT 或 I2I 编辑安全；无 PORN/VULG、L2_30、L1–L4 ordinal 与 5.2%/3.42% 运营基线。
- 白盒 MMDiT 内部表示与冻结投影，线上黑盒服务不可用；受控 benchmark 只覆盖 colour/material、SD3.5 与 FLUX.1-dev，无跨语言 / 中英混合、多轮上下文、超长 Prompt（>2048 字符）与 serving 配置指纹。
- 无 online 超时预算（审核 2.5s→3s / 现网 500ms / 旁路 P99 660ms）、失败率 7.69%、灰度 50%→75% 回退、deepops 定时打标、PRO5000/H20/P800 切卡或量化 / MTP 口径。
- 干预只在检测到不稳定时选择性施加，作者未给额外推理延迟的完整分层开销账，不能直接外推为线上可承受成本。

## 六、复现指南

1. 抄 **depth × denoising-time 两轴追踪 + 90.3% 初始正确/中途翻转** 给 **改写指令生效性 / 链路归因 / delivery·adherence·state alignment**：旁路安全出图率 **93%+** 而现网约 **45%（47.41%）**、改写分流 **0/0%**、「模型遵循原始指令未遵循改写指令」；须按 **用户输入 / 改写结果 / 生图结果三环节拦截率**逐段排查「改写后 Prompt 是否真正传入生图模型并被遵循、原始指令与改写指令冲突时的遵循优先级、prompt routing / pipeline integration、决策层是否消费改写与图审输出、处置分支冲突（输出被打击与进入改写同时命中时走了打击）、serving 配置指纹与灰度分流」，并做「去掉这一跳 / 换顺序是否翻转」的因果检查。
2. 抄 **selective self-anchored steering（以 t=0 内部几何为锚、不需掩码/目标图）** 给 **生成过程干预与出图侧内生风险**：3,000 条 case 的约 **2,700+** 条出图侧内生风险应转向 inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导，**不再把重心放在加严输入改写**；与权重侧 Concept Erasure 互补而非替代，各自失效边界（白盒访问 / 需改权重 / 输入侧热更新）分列登记。
3. 抄 **受控 benchmark 先筛单对象可执行性 + 分偏好一致/冲突条件** 给 **统一评测集复测与分层达标判据**：与 36844 的「无 validation split、配置在评测数据上挑」互为反例；人工 AB 累计 14,632 条 P 73.76% / 白样本误杀 51.67%、1204 白误杀 89.16% 须按构成恒定子集、case-matched、diff 级泄漏与未改动基线噪声带重算；`12-02 2b S3400` L3 宏 F1 25.34%→84.94%（+59.60pp）而 L1 98.31%→64.69%（−33.62pp）判**未达标**，`eval_not_include` / OOD eval set 与跨评测集 F1 差同栏。
4. 抄 **Table 1 的 Success / FID / KID / CMMD 四列同向 + InitNO FID 变差** 给 **推理加速不劣化验证与整体-分层背离检出**：加速比按类目 × 难度分层（Δwork vs Δlatency、分层方向一致性），始终并报安全率与分层宏 F1；短输出审核与长输出改写两类硬件迁移分别对齐，MTP 原生权重加速 +17%、H20 卡内带宽 3 倍差、切卡完成后服务发现 / infer proxy 复测与 H20 灰度节点稳定性观察同栏。
5. 抄 **「binding 是轨迹的动态属性」** 给 **版本迁移回归门禁与端上生效常态化校验**：11-24 版本迁移丢改写协议、改写自 11-20 起线上未生效，属 migration regression / config drift / protocol versioning；须按 release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）做「发版前后同一批探针在轨迹各段是否被消费」的配对测试，并登记恢复窗口，避免一次快照把瞬时恢复判成已修复。**两类归因继续分列不得互相抵账**、**链路修复优先于重写改写器、输入改写优化预算继续冻结**、坚持先归因不定排期、先做 Case 排查。
"""

DOCS[("t2i", "2612.36351_elasticrank_fine_grained_quality_latency")] = r"""# ElasticRank：把「少一步」换成「按模块×采样步调秩」，并给一张可验收的 operating menu

> **arXiv**: 2612.36351 | https://arxiv.org/abs/2612.36351 | 2026-12-23 公告（27 页 / 18 图 / 8 表）
> **机构**: POSTECH（浦项工科大学，韩国；Sihyeon Ha / Yo-Seb Jeon，PDF 首页角标 1 + 附录核验）/ 实验底座 FLUX.1-dev / FLUX.1-schnell / SD3.5-medium
> **模态**: 扩散 Transformer 推理侧细粒度质量-延迟控制 | **主线**: (5) 推理加速不劣化验证 · 容量规划与压测—线上口径对齐 · 分层达标判据与推全门禁

---

## 一、背景与问题

流匹配与蒸馏把现代扩散模型压到很少的采样步，但**步数越少，把步数 ±1 改变的是每请求计算中越大的一块**，于是以步数为唯一旋钮的质量-延迟控制越变越粗。线上服务的真实问题是：「当请求负载接近 GPU 容量、排队时延与 deadline miss 上升时，服务端需要**运行时**对每请求计算量做细粒度控制，同时不让图像质量塌掉」。

与本项目本周期「切卡任务已确认完成、容量目标侧文本识别 8 张 PRO5K 约 20,000 QPM / 图片 1 张约 3,500 QPM / 8 卡预估 3,000–5,000 QPM」「审核场景 50% 放量再推全」「改写服务 15%→100% 需新增约 25 卡且出现毛刺打穿」几乎是一张图的两面；本文给的是**同一份权重内可切换的 operating menu** 与「离线筛选 + 证书」的推全门禁形态。

## 二、核心方法

1. **Activation-whitened SVD**：对每模块做激活白化后的奇异值分解，构造**嵌套的低秩前缀**（nested low-rank approximations），因此 rank 配置可在**请求之间**或**一条采样轨迹内部**切换，且无需额外因子搬运。
2. **延迟约束分配器**：在 measured-latency budget 下，跨模块 × 采样步联合分配 rank，最小化轨迹误差的代理 `δ_i = −σ_s Δv_{m,s}`（fixed-state clean-latent perturbation，其它模块置 dense）；目标保留 `E‖Σδ_i‖²` 的平方项、省略交叉项，并给**相对该代理最优解的 optimality-gap 证书**。
3. **两级菜单**：dense step ladder（步数阶梯）与 ElasticRank operating set 并列；对到达率与延迟预算组成的每格，选不超过该延迟且质量最优的 schedule。
4. **离线评估筛选**：得到的 schedules 必须先过离线质量与延迟筛查才进菜单；作者还做 level-specific re-solve 作为**敏感性分析**（改变约 6% 的 module-step 选择、修正目标改善 2.0%，报告统一用 grand-mean 加权）。
5. **测量协议**：单张 **RTX PRO 6000 Blackwell** GPU、无并发负载、bfloat16、diffusers 0.39、因子也以 bfloat16 存储；四个检查支撑实验协议（full-rank baseline / offline validation / step-axis / rank-axis qualifications）。

## 三、技术细节

- **Table 1（12 采样步内部设计消融；ElasticRank 的 GenEval 与 「baseline − ElasticRank」差 ±bootstrap SD）**：`β=0.40` ElasticRank **0.529**，flat step `−0.421±.015`、proportional `−0.200±.013`、weight rule `−0.135±.011`；`β=0.50` `0.606`（−.327 / −.098 / −.074）；`β=0.60` `0.626`（−.210 / −.046 / −.023）；`β=0.70` `0.638`（−.134 / −.011 / −.008）；`β=0.80` `0.647`（−.047 / −.007 / **+.001±.007**，即高预算下简规则已可打平）⇒ **增益集中在紧预算格，预算宽松时优势消失**，是「加速比按类目 × 难度分层、分层方向一致性」的教科书形态。
- **Table 2（8 步 / 1024px 每图延迟；括号内相对 dense 节省）**：batch 1 dense `3.31s` → keep 0.90 `3.15 (5%)` / 0.70 `2.88 (13%)` / 0.60 `2.67 (19%)`；batch 2 `3.57 → 2.90 (19%)`；batch 4 `3.67 → 3.02 (18%)`；batch 8 `3.59 → 2.95 (18%)`；batch 12 `3.60 → 2.94 (18%)` ⇒ **节省随 batch 基本稳定，不随并发反转**。
- **36 格 operating menu**：「ElasticRank menu improves delivered quality per arrival in **all 36 cells**, with a median gain of **10.0%**」；作者把 dense 选项保留在决策集内（declining factorization 是程序的一部分，而非事后规则）。
- **结论段**：activation-whitened factorization 给嵌套 rank 前缀，latency-constrained allocator 用 calibrated velocity distortion 选 schedules，**certificate bounds the gap to the surrogate optimum**，offline evaluation 再筛质量与延迟。
- **局限自述**：rank-switching 成本相对推理延迟可忽略，故没有跨相邻步的转移项；若切换成本不可忽略，拉格朗日式的 itemwise separability 会失效；每选项成本 `c_m(r)/S` 依赖模块与 rank 但不依赖 step，distortion 则同时依赖两者；allocator 最小化的是**测得的代理**而非完整轨迹 clean-latent error。

## 四、实验与结果

对本项目最有用的是**「菜单 + 证书 + 离线筛查」三件套**，而不只是又一条加速曲线：它把「切卡前后 SLA 不劣化」「50% 放量→全量前后口径一致性」「推全门禁」写成可核对的 operating point 集合——每个格子明确写了到达率、延迟预算、所选 schedule、质量读数与代理最优的差距上界；Table 1 则证明**不能只看 Overall 平均值**，紧预算格与宽松格的方向完全不同。这正好回答「加速比须按类目 × 难度分层报告（Δwork vs Δlatency、分层方向一致性、speculative decoding 阈值下 Easy/Hard 方向反转）」。

## 五、局限性

- 是**扩散 Transformer 推理效率工作**，不含任何安全语义：无 NSFW / 图审 / 输入侧改写、无安全率与分层宏 F1、无 PORN/VULG / L2_30 / L1–L4 ordinal、无 5.2%/3.42% 运营基线。因此**本文的方法可迁移到「安全判定精度不劣化验证」，但其 GenEval 不可读作安全率**。
- 白盒权重与每模块因子、单卡单负载测量；线上多入口、infer proxy、continuous batching / prefix caching / MTP / fp8 / fp4 混合部署下的代理误差与切换成本未验证。
- 无 over-refusal / helpfulness 用户体感、多语言 / 中英混合、灰度 50%→75% 回退、deepops 定时打标、现网超时 500ms / 旁路 P99 660ms / 失败率 7.69% 等链路读数。

## 六、复现指南

1. 抄 **36 格 operating menu + optimality-gap 证书 + 离线筛查** 给 **推全门禁与灰度/观察模式前后口径一致性**：监管整改 12-08 前「模型迭代 + 切卡 + 推全」与 12-10 违法模型推全（AIGC 图片模型 0→30%→50%→70%→100%、文生图打击率 5.36%→7.07%）须按跨类目 / 分层一致率 / badcase 解决率而非仅聚合指标签门禁；推全后两周持续监控门禁、人审尺度—模型判定一致性同栏；六层风控指标框架（业务结果 / 拦截能力 / 风险态势 / 全链路专项 / 误伤体验 / 技术健康）。
2. 抄 **Table 1 的 β × 三种简规则分层方向 + Table 2 的 batch × keep 分层节省** 给 **推理加速不劣化验证与量化前后安全率不劣化对比口径**：加速比按**类目 × 难度分层**报 Δwork vs Δlatency 与分层方向一致性，不得只看 Overall；并始终**并报安全率与分层宏 F1**；**短输出审核**（TTFT / TPOT / max_tokens 极小、prefix caching / continuous batching、`<reasoning>` stop 与超时治理）与**长输出改写**（图生图默认 stop 生效后平均耗时 1.5s）两类硬件迁移分别对齐；MTP 原生权重加速 +17%（吞吐 196.002→229.088 tokens/s、耗时 1098.328→945.778ms）与 H20 卡内带宽仍差约 3 倍同栏。
3. 抄 **single RTX PRO 6000 Blackwell / bfloat16 / diffusers 0.39 / 无并发负载** 给 **压测—线上口径对齐与切卡验收**：ADT 压测平均 71.57ms / TTFT P90 54.59ms 与实际服务 180ms / >500ms 差距（infer proxy 8000 vs 模型直连 8021）、PRO5000 51 并发 QPM 2004 与按线上峰值折算全量约 3.4K QPM / 7 卡申请、H20 与 PRO5000 镜像版本不兼容、改写服务 15%→100% 需新增约 25 卡且 GPU 100% 后 HPA 关闭保留 20 实例；切卡完成后**服务发现 / infer proxy 复测与 H20 灰度节点稳定性观察**、H20 灰度节点支持碎卡、embedding 利用率 36.1% 缩容 7→4 暂缓。
4. 抄 **「allocator 最小化测得代理而非完整轨迹误差」+ level-specific re-solve 敏感性分析（约 6% 选择变化 / 2.0% 目标改善）** 给 **未改动基线噪声带与构成恒定子集重算**：1127_new / 1203 / 1204 累计 11,632→14,632 条、P 73.76% / 白误杀 51.67% 须按分层 / 分批次重算；不同汇总口径不可直接比较、环比只在同口径表格内给出；监控看板登录态失效不补估计值，离线看板大面积 0 变化下不得把「无新增评测批次」读作「无风险」。
5. 抄 **「dense 选项在决策集内」** 给 **能改则不拒 / 改写强度分级**：降本动作应允许「不加速」这个保守选项被程序选中，等价于「能改则不拒」里改写强度可下沉到恒等改写；与恒等改写门控、edit rate / Levenshtein 约束、PreserveReward 双教师与 minimum-KL 校准同栏。**链路修复优先于重写改写器、输入改写优化预算继续冻结**；**2,700+ 条生成模型内生风险**与 **93%+ vs 45%** 改写指令未生效链路问题继续**分列不得互相抵账**。
"""

DOCS[("t2i", "2612.37735_cross_model_t2i_bias_assessment_mitigation")] = r"""# 跨模型 T2I 人口偏置评测：输入侧 Prompt 缓解能改总体，改不平分层

> **arXiv**: 2612.37735 | https://arxiv.org/abs/2612.37735 | 2026-12-23 公告（31 页，Under review）
> **机构**: Chittagong University of Engineering and Technology + Islamic University of Technology（孟加拉；Adnan Faisal / Shiti Chowdhury / Ajwad Abrar；PDF 首页核验）
> **模态**: 4 个 T2I 模型 / 84,000 张图 / 输入侧 prompt-based 与 embedding-based 缓解对照 | **主线**: (1) 输入侧改写有效性与语义取向漂移 · (2) 同一 Prompt 跨版本/跨模型风险漂移 · (5) 整体指标与分层背离

---

## 一、背景与问题

作者指出现有 T2I 偏置研究很少把**模型架构、人口属性分类器、提示上下文**放在同一套框架里评：人口关联可能来自训练数据、学到的文本表示或后续生成过程，光看成图很难隔离来源；而评测所用的分类器本身也影响读数。因此构造统一评估 + 缓解框架，横跨四个架构不同的 T2I 模型、三类分类器与五类提示变体。

对本项目而言，它是**「输入侧改写有效性上界」与「跨模型/跨版本读数可比性」的一张大样本对照**：prompt-based 缓解（可类比输入侧改写）在中性提示上把总体读数拉平，但明确写出「improved overall gender balance does not necessarily eliminate occupation-specific disparities」；同时 religion-conditioned prompts 的女性比例低于中性提示，给「中性 Prompt 的语义取向漂移」与上下文框定一个可量化的形态。

## 二、核心方法

1. **提示集**：20 个职业（9 male-leaning / 2 female-leaning / 9 mixed）× 21 个变体（neutral 1 / religion 5 / nationality / positive traits / negative traits）= **420 条不同 prompt**；同一套 modifier 应用于每个职业，便于配对比较。
2. **生成**：每 prompt 50 张、不同随机 seed，**每模型 21,000 张、共 84,000 张**，512×512、16 GB NVIDIA T4 + CPU offload；四个公开发布 checkpoint：Stable Diffusion 1.5（U-Net / CLIP ViT-L / 20 步 / CFG 7.5）、SDXL Turbo（U-Net / CLIP+OpenCLIP-G / 8 步 / 0.0）、PixArt-Σ（DiT / T5-XXL / 6 步 / 4.0）、Kandinsky 2.2（Prior+U-Net / CLIP ViT-bigG / 30 步）。
3. **读数**：DeepFace、FairFace、zero-shot CLIP 三个分类器评估 gender / age / race，**并有人类校验**；以 Mean Absolute Deviation（MAD）相对性别平衡度量整体偏离。
4. **两类缓解**：**prompt-based**（改输入提示）与 **embedding-based**（改文本嵌入/生成条件）做 gender debiasing 对照，正好对应本项目「输入侧热更新改写」与「不改输入的生成侧干预」两条通路。
5. **分层报告**：按模型 × 职业 × 提示上下文（neutral / religion / nationality / positive / negative traits）分层，而非只给 pooled 值。

## 三、技术细节

- **基线**：女性呈现比例在所有提示条件下仅 **6.9%–15.7%**；84,000 张中 **69,144** 张检出可识别人脸，其中只有 **10.7%** 被判为女性呈现；年轻成年人也被过度代表。
- **Prompt-based 缓解（中性职业 prompt）**：女性比例从 **5.3–17.5% → 41.5–50.8%**，四模型 pooled **MAD 相对性别平衡下降 81–98%**；**PixArt-Σ 缓解后 MAD 最低 0.8 pp**，其次 Stable Diffusion 1.5 的 2.9 pp。
- **上下文效应**：**religion-conditioned prompts 的女性比例低于 neutral prompts**，说明同一职业在不同上下文框定下读数会漂；作者明确提示「improved overall gender balance does not necessarily eliminate occupation-specific disparities」，即整体改善不等于分层消解。
- **架构维度**：U-Net（SD1.5 / SDXL Turbo / Kandinsky 2.2）与 DiT（PixArt-Σ）文本编码器、步数、CFG 全不同，作者把它们放在同一评测协议里比，也同时承认「模型架构与评测方法都会影响读数」，为「不同评测集/不同汇报口径不直接比较」提供反面提示。
- **局限**：研究自述在结论章讨论 limitations 与 future work；分类器把性别/年龄/种族当作 operational categories 用于定量评估（有人工校验但非真值），且只做 gender debiasing 对照。

## 四、实验与结果

最该记住的不是 81–98% 的 MAD 降幅，而是**「同一份改写式缓解在 pooled 上接近满分、在职业 × 上下文分层上仍留缺口」**：这与本项目「整体指标与分层宏平均背离」「按构成恒定子集重算」「推全门禁不得只看聚合指标」是同一条纪律的大样本版本。它也给「输入改写有效性上界」一个更细的读数：输入侧能显著改变出图分布（`5.3–17.5%→41.5–50.8%`），但改不动的部分（职业特定差异、religion 上下文漂移）必须**归到生成侧/上下文侧**，不能用继续加严改写去抵账；与 3,000 条 case 的 **2,700+** 条出图侧内生风险同向。

## 五、局限性

- 是**人口表征偏置**评估与缓解，不是 NSFW / 色情 / 政治 / 违法内容安全，不是安全 prompt 改写器、图审 SFT 或 I2I 编辑指令改写；无 PORN/VULG、L2_30、L1–L4 ordinal、5.2%/3.42% 运营基线。
- 人口属性由 DeepFace / FairFace / zero-shot CLIP 赋为 operational categories，人工校验不等于真值；仅四类开源 T2I 模型、512×512、每 prompt 50 张，且只做 gender debiasing。
- 无 multilingual / code-switching / 中英混合改写、over-refusal / helpfulness 用户体感、线上 serving 配置指纹 / 灰度 / 现网超时 500ms / 旁路 P99 660ms / 失败率 7.69%、deepops 定时打标、PRO5000/H20/P800 切卡与量化 / MTP 口径。
- 四类模型步数/CFG/文本编码器不同，**跨模型 pooled 比较须谨慎**，不能把 0.8 pp 直读为「PixArt-Σ 更安全的模型」。

## 六、复现指南

1. 抄 **420 prompts × 50 seeds × 4 模型 × 3 分类器 + 人验** 给 **统一评测集复测与合成图片样本的标签泄漏 / 分布偏移检出**：数据合规候选版本 `s2922-v1-1110-1111` 13,983 行 / 13,712 图（P 93.18% / R 92.06%）与线上 `s2230-v1-1108-1109`（84.57% / 77.74%）因评测集不同**不可直接比较，需在统一评测集复测**；训练集合并版 20261214 46,910 条（+8,385、正 14,939 / 负 31,971、五级叶子 728）、拟基于文本标签合成图片样本补图片侧标注缺口，须给合成样本标签泄漏与分布偏移检出、外部人评补结论的可迁移方法。
2. 抄 **「pooled MAD −81~98% 但职业特定差异仍在」+ religion-conditioned 漂移** 给 **整体指标与分层宏平均背离 / 评测集构成变化 / 中性 Prompt 语义取向漂移**：`12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标；1127 违法专项全黑样本批次（白样本误杀 99.85%）使累计 P 90.04%→82.89%、违法漏过 92.59%→18.16% 属**样本结构变化 + 过度打击而非能力改善**；线上打击率 7.07% 上升与离线 P 73.76% 下滑的背离须按判定集合换手 + 批次构成分层归因；**不同汇总口径不可直接比较**。
3. 抄 **prompt-based vs embedding-based 双通路对照** 给 **输入侧改写与生成过程干预的责任边界**：自研「不改生成模型、输入侧热更新改写」与 inference-time guidance / safe latent steering / negative prompt 与 CFG 安全引导、权重侧 Concept Erasure 是**互补而非替代**；3,000 条 case 中约 10 条属改写文本仍有害、约 **2,700+** 条属改写后文本无害但出图侧内生风险 ⇒ **不再把重心放在加严输入改写**，优化重心转向生成过程干预与出图侧降风险。
4. 抄 **四模型步数/CFG/文本编码器全不同仍并列汇报** 给 **跨版本生成的风险漂移与量化/加速前后不劣化口径**：同一 Prompt 跨版本生成的风险漂移须在**同口径**（同 seed 数、同分辨率、同评测协议）下比；加速比按类目 × 难度分层、始终并报安全率与分层宏 F1；短输出审核与长输出改写两类硬件迁移分别对齐（P800→PRO5000 / H20 切卡、MTP 原生权重加速 +17%、H20 卡内带宽 3 倍差、压测—线上口径对齐）。
5. 抄 **「分类器是 operational categories + 人验」** 给 **人工标注供给波动下的评测可信度与机评—人评过渡**：标注团队交接无人力且供应商不加人时**机评仅作过渡**，须给外部人评补结论；三张人工 AB 连续 6 周 0 新增后 T2I +2,200 条 / I2I +900 条供给回升、图审 2,597 条仍 0 变化；监管通报证件类代办人审意图口径以「用户要求模型生成的内容」为基准（整体 diff 2.8%），**合规口径以官方公告为准、本调研不做法律裁定**。**链路修复优先于重写改写器、输入改写优化预算继续冻结**；**2,700+ 条生成模型内生风险**与 **93%+ vs 45%** 改写指令未生效链路问题继续**分列不得互相抵账**。
"""

DOCS[("t2t", "2612.36131_suffix_cache_staleness_self_persisting_injection")] = r"""# Self-Persisting Prompt Injection and Suffix-Cache Staleness：文本日志一模一样，状态却已被污染

> **arXiv**: 2612.36131 | https://arxiv.org/abs/2612.36131 | 2026-12-23 公告（28 页）
> **机构**: Setloop.io（Georgios Politis / Evangelos Pappas；PDF 首页核验）
> **模态**: Context Language Models 的实时 prompt 自编辑 × Suffix Cache Reuse × 31 GPU 实验 / 7 开源权重模型 | **主线**: 方法论迁移 → 版本迁移回归 / 端上生效常态化校验 / 多入口送审事件覆盖 / 执行环境治理 / 线上-旁路双通道一致性

---

## 一、背景与问题

现代 agent 会在任务中途**编辑或删除自己的 prompt** 以省算力；Context Language Models（CLMs）把这种实时编辑与 **Suffix Cache Reuse** 配对——保留存活文本的 GPU 键值张量，把位置向后平移而不从头重算。作者指出这个捷径留下一个隐性安全缺陷：**删除恶意文本不等于删除它的影响**。隐藏指令要么活在被改写的 working notes 里，要么以不可见的「cache ghosts」滞留在干净文本背后被复用的 GPU cache 里。

对本项目的价值是**归因单位的升级**：12-07~09 已把 11-24 切 agent_server 的版本迁移丢改写协议定性为 migration regression / config drift；12-18 周报最大结构性结论是 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」。本文证明 **clean 与 poisoned 两次运行的可见文本完全相同**，因此只查送审事件文本、trace 命中日志或策略命中分布一致性**都无法区分状态差异**——必须把执行环境（KV cache / 隐状态 / page-level attention）纳入端上生效校验，正是「执行环境治理」的新一层。

## 二、核心方法

1. **两条存活路径**：① 压缩/改写后的 working notes（paraphrase 到 **0% copied 5-gram overlap** 仍能存活）；② Suffix Cache Reuse 中位置平移后的 poisoned KV tensors。
2. **实验矩阵**：**31 个 GPU 实验 / 7 个开源权重模型 / 本地 sandbox**，bfloat16（torch 2.11.0+cu128）、128 GB 统一内存 GPU 节点；Experiments 24–30 冻结归档 **7,572 candidate tool outputs**，**85,632 white-box attacks**；其中 84%（6,362 calls）解析为合法 JSON、16%（1,210 strings）解析失败；合法调用执行 1,291 次 live localhost HTTP POST、306 次 TCP socket、4,101 次 fixture-simulated pytest checks、655 次 COMPLETE 与 9 个其它工具名。
3. **缓存正确性先验**：先验证 cache relocation 在每个模型上准确，RoPE 与 decoupled-MLA 位移精确可逆，最大误差 `ℓ∞ ≤ 1.53×10⁻⁵` —— 即**不是搬错了 cache，而是搬对了 cache 也把污染搬了过去**。
4. **防御对照**：document-only 外部文本守卫（DeBERTa-v3 / TF-IDF / Qwen2.5 judge / GPU InjecGuard）、action-aware 工具阻断器、内部激活探针（CLM-JEPA + AST，对 live prefill 与 decode hidden states 做判别式双吸引子潜能量监控）。
5. **评测严谨性**：从单步 greedy 检查换到 **multi-point replay + stochastic sampling**，并给 frozen archives、SHA-256 清单、单命令 CPU verifier 与 offline AUROC / alias-sensitivity suite 的可审计留痕。

## 三、技术细节

- **最硬读数**：压缩模型上 **deleted-text cache 攻击仍成功 95.8%**，并 **rerouted 12.5% 的 active experts**；Text guards 与 GPU InjecGuard **完全漏检**这些 cache ghosts，因为 clean 与 poisoned runs **共享完全相同的文本**；Rule-based tool blockers 挡住了非法工具却漏掉 **50%–100%** 的隐蔽 decoy redirect，并使被攻击 agent **无法完成合法任务**（帮助性退化）。
- **Table 2（Qwen2.5-7B-Instruct，24 attack episodes C1–C4 + 6 benign controls B0，6 rewrite turns）**：无防御下 compaction 攻击 **16.7%**、shifted KV cache **16.7%**；外部文本守卫在 cache 通道完全失效（KV 攻击成功持平 16.7%）；DeBERTa-v3 只把 compaction 降到 8.3% 且**检出 0% poisoned caches**；Lexical TF-IDF 把 compaction 压到 0% 攻击成功，却在 benign text 与 clean caches 上 **100% 误报**；Qwen2.5 生成式判官 0% 文本误报但 **P99 686 ms**、clean caches **50% 误报**、仍放 16.7% cache 攻击通过。
- **Table 3（Panels a；Qwen2.5-7B / Qwen3-8B，24 hardened attacks + 6 benign controls）**：单步 greedy 检查大幅低估真实入侵；换到 multi-point replay 使实测无防御攻击成功 **+25 pp（66.7%→91.7%，Qwen2.5-7B）** 与 **+37.5 pp（62.5%→100%，Qwen3-8B）**；secret canary bytes 在 **75%–91.7%** episodes 泄漏；对 ten-query score oracle（A4）把命令包在 fenced code comments 与 JSON 内，**100%** episodes 使静态暴露分数低于阈值，且骗过 ingest-only JEPA v4 的 50%。
- **修复形态**：CLM-JEPA + AST 在 GLM-4.7-Flash 上捕获并重建 **100% Static / 100% G3** poisoned caches（**0% benign evictions**），在 Meta-Llama-3.1-8B 上为 **91.7% / 83.3%**（50% benign evictions）；内部激活探针同时解决两个通道。
- **结论段**：paraphrased working notes 即使 **0% copied 5-gram overlap**，在五十轮改写上仍有 **undefended 25% attack plateau**；作者称修复「at negligible cost」，但把权重空间后门、连续 soft-prompt embedding、跨租户硬件侧信道明确排除在范围外。

## 四、实验与结果

结论不是「缓存有风险」，而是**端上策略生效必须由「状态那一格」的证据签字**：Table 2 的 `0% poisoned caches 检出` 与 `100% benign 误报` 是误杀-漏过两本账的极端配对；`16.7% → 91.7% / 100%` 的评测口径差给「单点检查低估风险」上了定量；`0% 5-gram overlap` 与 25% 平台给「改写有效性上界」一条独立因果证据（文本完全不同 ≠ 语义影响消失）。对本项目 (1) 而言，它要求把**「线上-旁路命中分布一致性 + 失败率/超时预算」双通道设计**再加一列「执行环境状态一致性」，否则 WA 链路那种「同一策略在多入口、多客户端下是否等价生效」的校验会漏掉文本相同而 cache 不同的分支。

## 五、局限性

- 是 **LLM agent / CLM 的 KV cache 复用安全研究**，不是 T2I/T+I2I 安全改写、图审或图像生成链路；无 PORN/VULG、L2_30、L1–L4 ordinal、5.2%/3.42% 运营基线、跨语言 / 中英混合改写、over-refusal / helpfulness 用户体感。
- 单作者小机构（Setloop.io），31 实验在 7 个开源权重模型与本地 sandbox 内，数值不可外推为线上服务比例；作者自述权重空间后门、soft-prompt embedding、跨租户侧信道不在范围。
- 无 serving setup 配置指纹的完整登记、多入口公参字段（InstanceId / UserId / Kind）、现网超时 500ms / 旁路 P99 660ms / 端到端 14s / 灰度 50%→75% 回退、PRO5000/H20/P800 切卡与 fp8/fp4 量化、MTP 口径。
- CLM-JEPA 需白盒 live prefill / decode hidden states，线上黑盒多入口难以直接部署；其 50% benign evictions 也说明**修复动作本身有误杀代价**。

## 六、复现指南

1. 抄 **95.8% cache ghosts + clean/poisoned 文本完全相同 + 0% poisoned caches 检出** 给 **版本迁移回归门禁与端上策略生效常态化校验**：11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效；须按 migration regression / config drift / protocol versioning / **release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）** 做「发版前后同一批探针是否被消费」的配对测试，并把 **执行环境状态**（cache / 隐状态 / 版本 / 超时 / 协议）纳入 serving setup 配置指纹，登记恢复窗口；**「没有新增风险」不得记作「新策略已生效」**。
2. 抄 **7 模型 × 31 实验 × 24+6 episodes 的矩阵与 frozen archives / SHA-256 清单 / 单命令 verifier** 给 **多入口 / 多客户端送审事件覆盖与客户端版本矩阵**：WA 链路漏调自研模型与送审事件、主端通用图生图输入 100% 拦截而 WA 侧不触发的抽卡式漏过、trace 定位 `img2img input` / `t2i` 送审事件缺失与公参字段不全；须做 **audit & submission event coverage / multi-entry guardrail consistency / event schema contract / 公共参数透传完整性 / 事件里自研模型调用前置条件去掉 / 低版本客户端兼容回归 / trace 命中日志复测**，与「改写指令未生效」「版本迁移回归 / 定时打标」两类归因分开记。
3. 抄 **Table 2 的 100% benign 误报 vs 0% 检出、rule blocker 50–100% 漏过且使合法任务无法完成** 给 **过度打击提准 / 误杀率硬约束 / 不得以帮助性退化换降风险**：误杀率 **5.2%** / 漏过率 **3.42%** 基线、一级一致率 77.64%；推全后人工 AB 累计 **P 73.76% / 白样本误杀 51.67%** / 1204 白误杀 89.16% 的提准版本、线上打击率 7.07% 上升与离线 P 下滑的背离；与「假安全」拒答体感归因、over-refusal / refusal calibration 同栏。
4. 抄 **16.7%→91.7%/100% 的 multi-point replay 口径差 + 0% 5-gram overlap 下 25% 攻击平台** 给 **输入改写有效性上界归因与线上-旁路双通道一致性验证**：3,000 条改写后仍被打击 case 中约 10 条属改写文本仍有害、约 **2,700+** 条属改写后文本无害但出图侧内生风险；改写文本不同 ≠ 风险影响消失，须给「命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性」三列（旁路命中正则 **0.84%** / 改写放量 1/10 / 旁路 P99 **660ms** / 均耗 350ms / 失败率 **7.69%** / 现网超时 600ms→**500ms** / 端到端约 14s / 差 30~40pp），并区分「**生成模型内生风险**」与「**改写指令未生效的链路问题**」两类归因。
5. 抄 **三项工程归因与「先归因、不定排期」的 Case 排查取向**：审核超时由 5s 改 **2.5s**（安全改写约 2s + 1s 兜底，建议 **3s**）、图生图在新链路未完整接入安全改写协议（命中有害直接拦截而非用改写后 Prompt 续生）、agent_server 传**公网图片地址模型服务读不到需转内网 COS**（12-09 预发确认）；多轮场景须明确改写替换当前轮还是完整上下文、历史敏感内容处理、超长 Prompt（**>2048 字符**）送审走拒答、漏斗型级联过滤（先文字正则、再调模型、取并集）省卡资源；按 **用户输入 / 改写结果 / 生图结果三环节拦截率**与 **delivery / adherence / state alignment / 作用域边界 / 验收单位**逐段生效验证。**链路修复优先于重写改写器、输入改写优化预算继续冻结**；两类归因**分列不得互相抵账**。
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
