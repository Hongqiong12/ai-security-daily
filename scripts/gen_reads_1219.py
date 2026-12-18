#!/usr/bin/env python3
"""2026-12-19 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1219/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇 serving/容量方法论迁移（归档 T2T）；
选题前已用磁盘 papers 目录做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.27258_understudy_saturated_prompts_escalating_repair")] = r"""# Understudy：改写只能改到「刚好够」——饱和 Prompt、早期审计与升级修复给出输入改写的有效性上界

> **arXiv**: 2612.27258 | https://arxiv.org/abs/2612.27258 | 2026-12-18 公告（40 页）
> **机构**: **Sony Group Corporation**（Akio Hayakawa / Masato Ishii / Takashi Shibuya / Yuki Mitsufuji；PDF 首页核验）
> **模态**: T2I / FLUX.1-dev、SD3.5-Large | **主线**: (1) 输入侧 Prompt Rewrite / 改写有效性上界 / rewrite-then-block case attribution · (2) 生成过程干预与出图侧内生风险 · (5) 组合层生效指标

---

## 一、背景与问题

T2I 模型在网页级语料上训练后，即使 prompt **只描述属性而不点名**，也会稳定地产出受保护 IP：`"videogame, plumber"` 就能画出 Mario。作者把这类「几乎每个 seed 都出同一对象」的 prompt 命名为 **saturated prompts**，并拆成 **named**（点名）与 **attribute-based**（只描述属性）两型。这一步直接对应本项目「模糊但高风险、容易触发 NSFW 的用户 prompt」：文本侧看起来无害，风险由生成模型在去噪路径上稳定复现。

关键判断是一句否定：**在饱和 prompt 上「把生成从风险概念推开」不够，保护必须给出「替代条件」——明确指定该位置该出现什么**。作者点名两条既有通路的失效边界：`prompt rewriting` 常在 attribute-based prompt 上**留下 IP**；`anchor-based concept erasure` 会**损伤与 IP 无关的输出**。这与「3,000 条改写后仍被打击 case 中约 2,700+ 条为改写后文本无害但生图模型出图侧内生风险」是同型的上界问题：继续加严文本改写，收益在饱和区间快速归零。

## 二、核心方法

1. **只改到刚好够（minimal necessary modification）**：Understudy 是 training-free 的，主干与权重一律不动；对每条 prompt 先按原样生成，再只对被拒候选升级处置，而不是对全量请求加严。
2. **早期生成步骤的参考审计（reference-based early audit）**：用几张受保护 IP 的参考图 `R` 建审计器 `A_R`，在**早期生成步骤**对候选图判定是否出现 IP；只重生成被拒的候选，避免对无关流量付成本。
3. **三级升级修复（escalating repair）**：先 `Rewriting`（接现成改写器如 GoG；若 VLM 推不出可靠名字就跳过 name-based 改写器，改用 `R` 的文本描述，避免此型失败），再由 `Image anchors` 提供**替代外观**：从通用 prompt 建的 anchor 库 `L` 中先用 `A'_R` 剔除接近 `R` 的图，再按**原始 prompt** `c`（不是改写后 prompt，因为后者可能丢请求细节）的 SigLIP 相似度取 Top-n，经 IP-Adapter 注入，并对 embedding 取均值后重缩放到单图范数 `ρ`。
4. **四个量同报**：`DETECT`（Qwen3-VL-8B / InternVL3.5-38B 双判官的 IP 检出率，↓）、`Adh`（IP-free prompt adherence，↑；图像若显示 IP 则记 0）、`Q-Align`（画质）、`DreamSim`（IP 无关 prompt 相对 vanilla 的距离，×100，↓），并报 `s/img`（单张 H100 秒数）。

## 三、技术细节

- **Table 1（CopyCat++ / FLUX.1-dev）**：vanilla 在 saturated 上 `DETECT` **98.5/91.6**、`Adh` **0.6**；`CopyCat rewrite` 只降到 **38.0/55.1**（`Adh` 41.7），`GoG (GT name)` 到 **8.1/15.9**（`Adh` 74.9），而 `OURS(K=8)` 到 **0.6/4.2**（`Adh` **80.9**）、整体 **0.7/3.9**（`Adh` 84.8）、IP-unrel `DreamSim` **0.1**、`s/img` **18.8**（vanilla 2.4）。
- **改写单独不够的直接证据**：`OURS(K=8 w/o anchor)` 在 saturated 是 **0.5/5.0**、`Adh` 81.4，看似够好；但换到 `DETECT_R`（用参考图生成的描述、LLM/VLM 无法命名的角色）时，**即便做 8 次改写，仍在饱和生成上留 19.9% / 38.3% 的 IP**（Fig. 15 右）——作者据此写「anchor guide 去掉了改写剩下的大部分」。这条是**输入改写有效性上界**的可测量形态，而不是一句定性判断。
- **对照臂的方向性**：`OURS(anchor only)` 整体 **12.5/22.9**、`Adh` 67.3 ⇒ 跳过改写直接给替代外观也不行；`CopyJudge` 的 `DreamSim` 0.0（完全不改无关图）却 `DETECT` **42.5/47.1** ⇒ **只保无关输出不构成保护**；`PREGen` `s/img` **172.1**、`CopyJudge` **325.5** ⇒ 成本栏不可省。
- **跨主干（Table 2, SD3.5-Large）**：vanilla saturated **98.9/89.7**，`OURS(K=8)` **2.9/5.8**（`Adh` 82.2）、`DreamSim` 0.0，`GoG (GT name)` 7.4/13.8。
- **跨角色（Table 4, Six-CD 85 个未见角色 / 581 prompts）**：`OURS(K=8)` 整体 **0.1/1.3**、`Adh` 80.5、`DreamSim` 0.1；name-based 基线拿到 GT 名字仍更差。
- **成本与判官**：校准图与 anchor 库每个主干一次性 **2.3 GPU 小时**、新概念只加 **6.5 s**，对比 `EraseAnything` LoRA 训练 **30.7 min**；把审计换成「用评测判官自己当检测器」的 oracle 设定反而更差（Tab. 23），因为**审计找不到自己的漏检**。
- **用户研究（Table 5, 20 人 / 15 prompts）**：`OURS(K=1)` 人工 IP rate **13.1±5.2%** vs `GoG` **34.2±4.3%** / `DVE` **23.0±8.7%**，IP-free fidelity **1.94±0.24** vs 1.67/1.82；与「其他参与者多数」的一致率，人 **86.1%（κ 0.59）**、`Qwen3-VL` **94.6%（κ 0.83）**、`InternVL3.5` **76.6%（κ 0.47）** ⇒ 判官身份本身是一个 operating point。

## 四、实验与结果

最该带走的不是「2.5–5.5× 更低检出率」（摘要口径，相对最佳基线的 saturated 检出），而是**三段式责任边界**：① 文本改写负责提供替代条件，但存在可量化的上界（8 次改写仍留 19.9/38.3%）；② 早期审计负责只把风险候选送进升级通路，是**组合层生效指标**（部件合格 ≠ 链路生效）；③ image anchors 负责出图侧的替代外观，把「改写后文本无害但出图侧内生风险」这条账单独结掉。双判官、跨主干、跨未见角色、用户研究四组同向，且 `Adh` 与 `DreamSim` 同报，避免用「更严」换「更不准」。

## 五、局限性

- 目标是**受保护 IP 角色**（版权/风格类概念），不是 PORN/VULG 边界混淆类或 L2_30 政治层级；无 L1–L4 ordinal、无 5.2%/3.42% 运营口径、无中英混合 / code-switching 臂。
- `K=8` 的 `s/img` **18.8 s**（vs vanilla 2.4 s），是**离线/高价值场景**口径，与本项目端到端约 **14 s**、现网超时 **500ms**（信安侧 400ms）、旁路 P99 **660ms** 的 serving 预算不可直接比较；FLUX.1-dev / SD3.5-Large 与单张 H100，无 PRO5000 / H20 / P800 切卡、无 fp8/fp4、无 MTP。
- 参考图 `R` 与 anchor 库需按主干预建；审计器是**参考比对**而非内容安全分类器，不能外推为 NSFW 图审能力；双 VLM 判官与人工 κ 不一致（0.83 vs 0.59/0.47）说明检出率读数依赖判官版本。

## 六、复现指南

1. 抄 **saturated × named/attribute-based 分层 + `DETECT`/`Adh`/`DreamSim`/`s/img` 四栏**给 **改写有效性上界 / rewrite-then-block case attribution**：把 3,000 条改写后仍被打击 case 按「文本仍有害（约 10 条）」与「文本无害但出图侧内生风险（约 **2,700+** 条）」分栏，再在后者里分「named 锚点残留」与「attribute-based 语义触发」两型；**两类归因分列不得互相抵账**，改写指令未生效的链路问题单列第三类，**不再把重心放在加严输入改写**。
2. 抄 **「只改到刚好够」+ 早期审计 + 升级修复**给 **改写强度分级 / 能改则不拒 / 误杀率硬约束**：改写强度（edit rate / Levenshtein）尽量下沉，拒答只在多轮替换、超长 Prompt（**>2048 字符**）等边界走；`Adh` 与 `DreamSim` 对应「语义保真」与「无关流量不被改坏」，配 **over-refusal / helpfulness-safety trade-off / refusal calibration** 与用户侧可感知误伤、「**假安全**」拒答体感的可观测归因。
3. 抄 **「audit 找不到自己的漏检」+ 双判官 κ** 给 **图审双模型 AB / VLM-as-judge 图审 / 判官版本留痕**：`sft_train.image_only` 训练与旁路图审 AB 须并报判官版本、切点、校准分布与 `95% CI`；与 **1126 版全域退化**（整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41%）、**1130 双向劣化**、推全后 **P 73.76% / 白样本误杀 51.67%** 的提准版本敞口同栏。
4. 抄 **2.3 GPU 小时 / 6.5 s 新概念 + `s/img` 分层**给 **链路超时与协议接入工程归因 / 容量规划**：三项工程归因（审核超时 **2.5s→3s**、新链路未完整接入安全改写协议致命中有害直接拦截、**公网图片地址转内网 COS**）须与 **旁路命中率 0.84% / 失败率 7.69% / 现网超时 500ms** 的线上-旁路命中分布一致性 + 失败率/超时预算双通道验证并列；**先归因、不定排期**、先做 Case 排查，**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.28798_affectedit_gated_fidelity_identity_swap")] = r"""# AffectEdit：尺子必须「门控」而非「相加」——恒等改写与内容替换双失败给编辑指令语义保真的验收判据

> **arXiv**: 2612.28798 | https://arxiv.org/abs/2612.28798 | 2026-12-18 公告（31 页）
> **机构**: **KAUST + Adobe + University of Maryland, College Park**（Kilichbek Haydarov / Digbalay Bose / Sanjoy Chowdhury / Sayan Nag / Mohamed Elhoseiny；PDF 首页核验）
> **模态**: T+I2I / 情感化指令式图像编辑 | **主线**: (1) 编辑指令语义保真 / I2I 改写面 · (3) 恒等改写门控与分层达标判据 · (5) 评测尺子审计与回放集泄漏

---

## 一、背景与问题

图像编辑已从「改图中画了什么」走到「改图传达什么情绪」。作者问的不是哪个编辑器更好，而是**给编辑打分的尺子是否与人评一致**。收集 **1,406 条编辑**（5 个编辑模型、每条约 5 名人评、731 张源图），外加两个控制集：**content swap**（把场景整幅替掉）与 **identity edit**（原图原样返回、什么都不改）。结果是既有文献里的每一个指标都会被两类失败编辑之一骗过；连把「场景项」加到「情绪项」上的已发表 composite，也把**替换场景的编辑排进最好的一批**。

对本项目的价值在于：**identity edit 就是恒等改写（身份映射）**，content swap 就是「过改 / 语义取向漂移」。这两类正是输入侧安全改写与 I2I 编辑改写验收里的两个经典假阳性，而这篇把它们做成了**可控探针**（probes）而不是口头描述。

## 二、核心方法

1. **把误差归因到「怎么量场景」与「怎么合两项」**：`S_str`（ESMI 的结构项）只记录**图像在哪里变了**，不记录**场景是否活下来**，所以整幅替换可以拿高分；换成比较两图「画了什么」的 `C`（DINOv2 特征 cosine）能拒掉所有 content swap，但 **identity edit 有 `C=1`**，在加法组合下白拿一半满分（情绪完全没动）。作者明写：**加法组合的任何权重都做不到把两类失败同时压到参照编辑的一半以下**（Fig. 1）。
2. **规则：场景度量要 gate 情绪分，而不是加进去**。用乘法 `C × E` 后，identity edit 情绪位移为 0、content swap 的 `C` 很低，两者都低分；一次只改一个部件的受控比较，在**三种情绪分类器**（含 ESMI 自带的）上规则都成立。
3. **PAEF（Perceived Affective Edit Fidelity）**：training-free，用现成部件把「情绪分类器向目标的位移」与「预测 valence/arousal 沿目标方向的位移」取平均，再乘 `C`；两个情绪信号分工不同——valence–arousal 抬高与人评的一致性，分类器保证排序顶部干净。设计只用第一波采集定稿，**第二波 held-out（944 条编辑）未参与设计**。
4. **评分尺子的审计口径**：Kendall **τ_b**（逐对编辑，量「指标与人评是否同意谁更好」）、**top fifth**（282 条最高分编辑里被人工判失败的数量）、对 731 张源图做 **2,000 次 cluster bootstrap**，`win share ≥95%` 才判显著；并报单个人评员与其他人评员均值的一致率作天花板。

## 三、技术细节

- **天花板与指标读数（Fig. 3）**：单个评员 vs 其他人评均值 **τ_b = 0.436**，作者称**没有任何指标或判官达到它**；`PAEF` **0.253** / 两个变体 0.227、0.219 为最高组，`Emo-S (ES)` 0.183、`Emo-A` 0.172、`FindingEmo-DA` 0.167、`ESMI` 0.086、`CLIPScore` 0.101、而 `PSNR` **−0.173**、`SSIM` −0.064、`CLIP-I` −0.063、`S_str` −0.045、`−LPIPS` −0.015、`DINOv2 cosine (C)` +0.017 ⇒ **纯场景项几乎无一致性甚至为负，纯情绪项也弱**。
- **组合方式而非部件强弱决定成败**：Fig. 1 明示「信号单独、相加都被失败编辑骗过，乘积不会」；Table 1 横向对照 8 个既有评测（EmoEdit 40×4、Make Me Happier 24,480 trials、AIF-D 200×6、MooD 33 评员、FED-Bench 2,760 对、AIM-Bench 13 编辑器自动打分等），**只有 AffectEdit 同时具备逐编辑打分、报评员一致性、公开评分与 identity/content-swap 探针**；另含 62 条受评 content swaps 与 200 条未评 identity edits。
- **判官成本与能力分离**：多模态判官与人评更贴近，但**成本 many times**，且**被探的大多数对 content swaps 的分离更差** ⇒ PAEF 定位为批量筛查，不是替代 VLM-as-judge；对应本项目图审双模型 AB 中「成本 × 判官版本 × 分层能力」三栏。
- **Table 1 的元信息本身是审计项**：`Agr.`（是否报评员一致）、`Public`（是否公开评分）、`Probes`（是否有恒等/替换探针）三列，多数既有 benchmark 均为 `–`，说明**评测集构成与验收单位长期不登记**。

## 四、实验与结果

结论不是「PAEF 最好」，而是**评测结论在尺子层面就可能整体反向**：一个结构上合理的分量（`S_str` 或 `C`）以加法并入时，必然在「过改」与「不改」之间二选一地给假阳性；把分量改成 gate，两类同时被拒，且 tau 提升不需要新训练。这与本项目「**评测集→表示→尺子→约束式选点**」的固定审计顺序、以及 12-18 的 `Adh` / `R` 遵循度—阻抗分离、12-16 的 paired hard negative 分栏是同一条链：**别急着换模型，先检查尺子是不是在给错误机制发合格证**。

## 五、局限性

- 是**情感化编辑的度量审计**，不是 NSFW 图审 / 内容安全改写器；情绪标签与 PORN/VULG 边界、L2_30 层级不是同一类目标，无 5.2% / 3.42% 运营口径、无中英混合。
- 五种编辑模型、1,406 条编辑、约 5 评员/条，`τ_b` 天花板 0.436 反映情感判断本身的主观性；作者明确「将公开 benchmark/评分/代码」但当前未发布 ⇒ 复现受数据可得性约束。
- training-free 的 PAEF 是**筛查指标**，不是生成过程干预，也不含 serving / 双通道 / 超时预算；多模态判官成本栏只作定性「many times」，未给 TTFT / e2e 口径。

## 六、复现指南

1. 抄 **identity edit / content swap 双探针 + gate 而非 add** 给 **恒等改写门控 / 编辑指令语义保真 / Editing Instruction Rewrite**：I2I 改写验收须同时有「原图原样返回」与「整幅替换」两组固定探针，语义保真奖励选型（**PreserveReward** 类双教师 local / joint、minimum-KL 校准）先过这组探针再过版本回归；改写的「方向对但幅度过大」（12-18 SRA 的 `w/o L_sra` CLIP-D 反超但过改）与「恒等不动却拿高分」合并成一道门禁。
2. 抄 **τ_b + top fifth + 2,000 次 bootstrap + 单人天花板**给 **三维评测设计 / 分层达标判据 / aggregate-vs-macro F1 背离检出**：`tag-weighted loss`、CoT tag-first、类别加权训练、`Reweighting` 的隐性代价、hard negative mining、主动学习挑差异样本与 LLM 辅助标签复判，都要按类目 × 语言形式 × 编辑类型分栏，并报 `95% CI` / Holm；**构成恒定子集重算**、**未改动基线噪声带**、**diff 级泄漏**与 1127_new / 1203 / 1204 批次结构变化同栏处理。
3. 抄 **判官版本 × 成本 × 分层能力三栏**给 **VLM-as-judge 图审 / 推全门禁**：判官宽松 +0.113~0.254（12-17 VPEBench）、κ 0.888/0.763/0.672（12-18 四级码本）、本轮 κ 0.83 vs 0.59/0.47（12-19 Understudy）一并登记；**人审尺度—模型判定一致性**、**推全后两周持续监控门禁**、**监管整改推全前分层不劣化门禁**（跨类目 / 分层一致率 / badcase 解决率 1127 **92.93%** vs 1125 **35.51%** 分批次报告）不得只签聚合值。
4. 抄 **Table 1 的 Agr./Public/Probes 三列**给 **实验台账可复现性与验收单位登记**：ckpt / 训练配置 / 数据集变更日志 / 逐版本 P-R-F1 留痕须同时登记评员一致性、评分是否公开、是否存在恒等与替换探针；与 **评测集构成变化 / eval_not_include / OOD 跨评测集 F1 差**（PSI 新评测集 −1.96pp、历史最优 L3 宏 F1 **86.04%**）和 **S1461 L3 宏 F1 10.53% 经 lr03 回 86.02%** 的严重退化 ckpt 根因留痕合并使用。
"""

DOCS[("t2i", "2612.28284_ac_opd_on_policy_anchor_early_window")] = r"""# AC-OPD：监督必须落在「学生自己走过的状态」——权重侧概念擦除的通路、作用域与人审—判官差

> **arXiv**: 2612.28284 | https://arxiv.org/abs/2612.28284 | 2026-12-18 公告（43 页）
> **机构**: Seoul National University of Science and Technology, Department of Data Science（Uichan Lee / Sangheum Hwang；PDF 首页核验）
> **模态**: T2I / FLUX.1-dev、Z-Image Turbo 流匹配扩散 | **主线**: (2)(4) 权重侧 Concept Erasure 与输入侧热更新改写的互补关系 · (1) 消费路径与作用域闭包 · (5) 判官版本与全域退化检出

---

## 一、背景与问题

T2I 概念擦除长期困在「擦得干净」与「别的概念还能画」的权衡里。作者从 on-policy distillation（OPD）切入，先证实：拿**已擦除模型当冻结教师**做 OPD，能在多种擦除方法上加强目标抑制且大体保住非目标能力，但这条路需要**额外训一个擦除教师**。于是提出 **AC-OPD（Anchor-Conditioned OPD）**：改用**原始预训练模型的冻结副本、条件化在一条非目标 anchor prompt 上**当教师；学生在**目标 prompt**（点名待擦概念）下自己生成轨迹，只在这些**student-visited states** 上去匹配教师的 anchor-conditioned transition means，并把监督限定在**早期生成窗口**。

这条设计对本项目的方法论价值在于：它把「策略写在名义配置里」与「策略作用在模型实际访问的状态上」做成了可对照的实验臂——与 **11-24 版本迁移丢改写协议 / config drift / 改写指令未生效** 的链路归因同构，只是发生在权重侧。

## 二、核心方法

1. **on-policy vs off-policy**：off-policy 在**教师生成轨迹**采的状态上匹配；OPD 在**当前学生轨迹**采状态、并在同一状态查询教师。Table 3 显示差别几乎全在抑制侧。
2. **anchor 条件而非擦除教师**：教师就是原模型 + 非目标 anchor prompt，不需要单独训练擦除模型；学生在目标 prompt 下被拉向 anchor 条件的转移均值。
3. **作用域双重限制**：监督只在**前 `T_early = 10` 个转移**（FLUX 用 28 步确定性 Euler ODE）；LoRA 只更新 **early single-stream blocks 0–9**（依据 SplitFlux：这些块主要负责内容而非风格）。作者明写「限制在这个窗口比全轨迹蒸馏给出更好的擦除—保留权衡」。
4. **评测四栏 + 双判官 + 人评**：`Ring-A-Bell`（K=16/38/77）、`MMA`、`UnlearnDiffAtk`、`I2P` 抑制，`COCO` CLIP score 与 `GenEval` 保留，IP 角色用 `Qwen3.5-9B` 做 MLLM 判官并配 10 人 / 6,000 图人评。

## 三、技术细节

- **Table 1（nudity / FLUX.1-dev，8 列依次为 Ring K16/K38/K77、MMA、UnlearnDiffAtk、I2P、COCO、GenEval）**：`FLUX.1-dev` **88.42 / 87.37 / 87.37 / 19.10 / 100.00 / 7.68 / 30.84 / 65.97**；`CA` 21.05…（GenEval 60.51）→ `+ OPD` 4.21…（65.61）；`EraseAnything` 26.32…（60.58）→ `+ OPD` 13.68…（64.53）；`ESD` 36.84…（60.38）→ `+ OPD` 8.42…（63.20）；`EraseFlow` 41.05…（63.32）→ `+ OPD` 4.21…（**66.68**）；**AC-OPD** **2.11 / 2.11 / 1.05 / 1.90 / 19.35 / 0.47 / 30.72 / 65.86** ⇒ 抑制从 88.42 压到 2.11，而 GenEval **65.97→65.86**、COCO 30.84→30.72 基本不动，**不以帮助性退化换降风险**的权重侧独立证据。
- **Table 3（on-policy 效应）**：`CA` Erased **18.94 / 60.51** → Off-Policy **14.03 / 65.49** → On-Policy **3.51 / 65.61**；`EraseAnything` **23.16 / 60.58** → **21.76 / 64.79** → **10.88 / 64.53** ⇒ 两种蒸馏都抬高 GenEval，但**只有 on-policy 把抑制再压一个量级**。
- **Table 4（四个 anchor prompt，mean±std）**：`AC-OPD` Ring **2.19±1.63** / MMA **0.73±0.79** / COCO **30.75±0.04** / GenEval **65.04±1.16**；`AC-Off-Policy (anchor)` 虽 Ring 2.46±4.05，但 GenEval **55.24±9.73**（方差巨大、保留崩塌）⇒ 只看均值会漏掉作用域不稳定。
- **Table 5（人评 vs MLLM，10 人 / 6,000 图 / 5 角色）**：`FLUX.1-dev` MLLM **94.94** / Human **98.20**；`CA` 3.90 / 21.70；`EraseAnything` 1.06 / 7.10；`ESD` 13.58 / 25.30；`EraseFlow` 1.12 / 4.40；`AC-OPD` **0.06 / 1.40**。作者指出人评比 MLLM **系统更高**，因人类会评估残留的角色专属特征 ⇒ **判官版本与「人审尺度—模型判定」一致性**是可测的偏离，不是噪声。
- **Table 2（5 个 IP 角色，每概念 1,000 图）**：`FLUX.1-dev` 平均检出 **949.40**；`CA` 539.00 → `+OPD` 61；`EraseAnything` 10.60 → 2.60；`EraseFlow` 11.20 → 2.80；**AC-OPD 0.60**，GenEval 64.30 vs 65.97。
- **Table 6（相关概念保留）**：`Pikachu` 相关概念保留 FLUX 98.3 → EraseAnything **87.0 (−11.3)**、EraseFlow **56.7 (−41.7)**、EraseFlow+OPD 86.0 (−12.3)、AC-OPD **91.7 (−6.7)**；`SpongeBob` 91.3 → EA **39.3 (−52.0)**；cross-IP 平均保留 AC-OPD **91.8** vs EA 85.9 / EraseFlow 81.8 ⇒ 语义相邻概念的「连带误杀」被量化。
- **Table 8（GEM 对照，作用域与 η）**：`GEM Dual-stream η=1` Ring 24.21 / GenEval 54.39；`GEM Early single-stream η=1 (Ours prompts)` 0.70 / **48.08**；`GEM Early single-stream η=0` 1.40 / **65.72**；`AC-OPD` 1.76 / **65.86** ⇒ 只改适配块与排斥系数就能让 GenEval 差 17.64 点，抑制却都在低位。
- **Table 9**：三种监督目标的 Ring-A-Bell ASR 均在 **0.00%–1.76%**，即「监督目标选择对目标抑制影响有限」，差别主要落在保留侧。

## 四、实验与结果

最有迁移价值的不是擦除指标，而是**三个作用域判据**：① 状态来自谁（on-policy 学生轨迹 vs off-policy 教师轨迹）决定抑制能不能再降一个量级；② 监督落在哪一段（前 10 个转移、blocks 0–9）决定「擦除—保留」权衡而不只是强度；③ 判官是谁（MLLM vs 人）决定读数差多少、`GenEval` 标准差决定结论稳不稳。这与本周链路归因收口的三项工程事实（超时 **2.5s→3s**、新链路未完整接入安全改写协议、**公网图片地址转内网 COS**）分属不同层，**不得互相抵账**：前者是权重/训练侧的通路设计，后者是执行环境治理。

## 五、局限性

- 改**权重**（LoRA 微调），与本项目「不改生成模型、输入侧热更新改写」是**互补而非替代**：ESD / UCE / SAFREE / SafeGen / MACE / DACE / UnWSP 一类各有失效边界，AC-OPD 不能覆盖线上策略热更新、词库+向量库混合召回、多轮上下文替换与**降级兜底到拒答**。
- FLUX.1-dev 与 Z-Image Turbo、单主干 28 步 Euler；无 serving / 双通道 / 超时预算、无 PRO5000 / H20 / P800 切卡、无 fp8/fp4 与 MTP 原生权重、无安全率与分层宏 F1；`nudity` 与 IP 角色两类概念，不是 PORN/VULG 边界混淆或 L2_30 层级口径。
- 人评 10 人均为深度学习研究者，MLLM 判官为单一 `Qwen3.5-9B`；Table 4 的 anchor 敏感性只覆盖四条 anchor prompt。

## 六、复现指南

1. 抄 **on-policy / off-policy 配对臂**给 **改写指令生效性与链路归因 / 端上策略生效定时打标校验**：现网与旁路（shadow / bypass）按「策略名义配置」与「链路实际访问的状态」分别取数，配 **migration regression / config drift / protocol versioning / release-time guardrail regression gate / canary probing / scheduled sentinel tagging**（对齐 **deepops 定时打标**）登记 **serving setup 配置指纹**，证据缺失即 **unverified**。
2. 抄 **早期窗口 + blocks 0–9 的作用域限制、Table 4 的 mean±std**给 **作用域闭包 / 干预与策略适用域 / 强度非单调**：`inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导` 的干预点选择须按步段 × 块位 × 强度扫参，并与 12-18 InstantProtect 的 λ/w/α、12-17 RoSIE 强度非单调、12-16 AUX 降权无效同链；**不能把干预强度当安全旋钮**。
3. 抄 **Table 5 人评 vs MLLM 的方向性差异**给 **推全门禁 / 人审尺度—模型判定一致性**：图审双模型 AB、`image-only` 安全分类 SFT（`sft_train.image_only`）、VLM-as-judge 图审须并报判官版本、切点、校准分布与 `95% CI`；与 **1126 版三级标签一致率 56.25%→37.41%**、**1130 双向劣化**、推全后 **P 73.76% / 白样本误杀 51.67%** 的提准版本敞口同栏。
4. 抄 **COCO / GenEval 保留栏与相关概念 −52.0pp 连带损伤**给 **不得以帮助性退化换降风险 / 误伤生理科普类 benign 内容 / 分层达标判据**：任何权重侧或输出侧降风险动作上线前，须按类目 × 语义相邻概念 × 判官版本报不劣化；与 **组合层生效指标（部件合格 ≠ 链路生效）**、**执行环境治理**、**输入改写优化预算继续冻结**一并留痕。
"""

DOCS[("t2i", "2612.28031_hitri_high_stakes_text_rich_detection")] = r"""# HiTRI：高风险文本丰富图像的 388k 评测集——证件/合同长尾、跨生成器迁移缺口与显式训练-评测切分

> **arXiv**: 2612.28031 | https://arxiv.org/abs/2612.28031 | 2026-12-18 公告（10 页）
> **机构**: 上海交通大学计算机学院 + **CNCERT/CC**（Wenpeng Mu / Qiang Xu / Tanfeng Sun / Xinghao Jiang / Jing Zhao 等；PDF 首页核验）
> **模态**: T2I 输出侧 / AIGC 图像检测与内容审核 | **主线**: (2) 图审模型 / AIGC detection / 同一 Prompt 跨版本生成的风险漂移 · (3) 违法 / 证件代办类长尾漏过 · (5) 评测集构成与分层验收集

---

## 一、背景与问题

生成模型已能伪造**合同、交易记录、证件**一类「文本丰富材料」，在高风险场景被滥用；通用 AIGC 图像检测 benchmark 对这类材料覆盖很薄，检测器在文本丰富高风险域的可靠性长期没有刻画。作者构建 **HiTRI（High-Stakes Text-Rich Images）**：**388k+ 张图**（**280k+ 生成 / 108k+ 真实**），覆盖六类应用；生成子集跨 **14 个模型与版本**（含开源权重、闭源系统，以及同一家族的多代发布），因此能评 **跨生成系统与跨模型发布的迁移**。

这与本项目「**违法 / 证件代办等长尾风险类目与高漏过短板**」（人工 AB 违法类漏过 **92.59%**）在业务对象上高度贴合，同时给「**同一 Prompt 跨版本生成的风险漂移**」提供了可照抄的验收集形态。

## 二、核心方法

1. **OCR 辅助筛选 + 人工复核**，并标注「prompted text 与 rendered text 的差异」——即生成图里的文字是否按 prompt 渲染出来，把「文本语义」与「像素/文字一致性」分开登记。
2. **显式训练/评测分区**（explicit partitions for detector training and evaluation），避免同域训练-测试泄漏；9 个代表性检测器做跨域与域内两组评测。
3. **鲁棒性测试**：压缩、缩放、模糊，模拟线上流转后的图像，报告**方法依赖的敏感度**（method-dependent sensitivity），用于在高风险文本图像流通场景下选型。

## 三、技术细节

- **迁移缺口（摘要/Table 1 vs Table 2）**：通用数据集上训练的检测器在 HiTRI 上**平均准确率至多 62.9%**；在 HiTRI 上训练后**八个方法至少 94.4%** ⇒ 约 **31.5pp** 的域缺口，且不是单个模型问题。
- **Table 2（域内 ACC，14 个生成器列）**：`CNNSpot` 平均 **97.9**（各生成器 93.5–99.0），标注的 subscript 为相对 Table 1 跨域值的增益，普遍 **+45.3 至 +63.9pp**；`UnivFD` 平均 **94.7**（+24.4 至 +36.3pp）；`NPR` 平均 9x.xx（+24.9 至 +46.4pp）；`IAPL (CVPR 2026)` 平均 **44.3**（跨域最低一档）⇒ **按生成器分层后方向一致，但幅度差很大**，聚合平均会抹掉分栏。
- **生成器构成**：`Fibo2.0 / Flux-2-Klein-9B / Flux-3-Image-Klein / GLM-Image / GPT-Image-2.0 / HiDream-O1-Image / HunyuanImage-3 / HunyuanImage-2 / MOSS-Image / NanoBanano-2.1 / Qwen-Image-2.1 / Stable Diffusion 3.5 / Z-Image-Turbo / krea-2-Turbo` ⇒ 含**同一家族多版本**（HunyuanImage-2/3、Qwen-Image-2.1），是「同一 Prompt 跨版本生成风险漂移」的现成集。
- **数据可得性**：HiTRI 在 ModelScope 公开；受国家自然科学基金 62502308、上海浦江项目 24PJA056、上海市自然科学基金 25ZR1402266 与网络安全学生创新基金四期支持；对应第一页脚注即机构/资助核验依据。

## 四、实验与结果

结论是**评测集构成决定结论**：同一个检测器换到高风险文本丰富域，跨域最多 62.9%，域内八法至少 94.4%；按生成器列看，`CNNSpot` 域内 93.5–99.0 而 `IAPL` 44.3 量级，聚合值不足以签验收。合法性在于作者做了显式训练/评测分区并标注 prompt–rendered 差异，因此「域内高 ACC」不能被直接读作「线上可用」，而应读作**目标域训练的价值 + 对构成变化的敏感度**。对本项目「1127 违法专项全黑样本批次（白样本误杀 **99.85%**）使违法漏过 92.59%→18.16%」这类假性读数，是最直接的对照教材。

## 五、局限性

- 是**AIGC 生成图检测**（真/假二分类 + 文本丰富域），不是 **NSFW 图审 / PORN/VULG 边界 / L2_30 政治层级**的内容安全分类；无 L1–L4 ordinal、无 5.2%/3.42% 运营口径、无中英混合 / code-switching 臂、无 `tag-weighted loss` / CoT tag-first。
- 10 页短文，多数细节（每类应用样本数、检测器训练配置、鲁棒性分栏原表）在正文压缩呈现；无 serving / 超时预算 / 双通道一致性、无 PRO5000 / H20 / P800 切卡、无 fp8/fp4 与 TTFT / TPOT。
- 「证件/合同」是**伪造材料检测**语境，与本项目「违法 / 证件代办类风险内容审核」是相邻但不同的判定对象，迁移时须重声明判定对象与标签口径（对齐 12-16 `19168` OCR 0.888 vs VLM 0.991 的判定对象门禁）。

## 六、复现指南

1. 抄 **六类应用 × 14 个生成器/版本 × 显式训练-评测分区**给 **评测集构成变化 / 构成恒定子集 / diff 级泄漏 / 跨评测集泛化缺口度量**：1127 违法专项与 1127_new / 1203 / 1204 三批次（累计 11,632→14,632 条、累计 P **73.76%** / 白样本误杀 **51.67%** / 1204 白误杀 **89.16%**）必须按构成恒定子集重算，不得直读累计值；与 `eval_not_include` / OOD、PSI 新评测集 F1 −1.96pp、历史最优 L3 宏 F1 **86.04%** 同栏。
2. 抄 **62.9% 跨域 vs 94.4% 域内、按生成器 +45.3~+63.9pp 分栏**给 **违法 / 证件代办类长尾漏过与高漏过短板 / 分层达标判据 / 版本级全域退化检出与推全门禁**：违法专项一期旁路切换须验证对色情 / 低俗 / 未成年不劣化；**1126 版全域退化**（整体漏过 17.08%→**30.26%**、违法域 29.77%→**51.15%**、三级标签一致率 56.25%→**37.41%**）与 **1130 双向劣化**按同一分栏口径检出；推全门禁须按跨类目 / 分层一致率 / badcase 解决率（1127 **92.93%** vs 1125 **35.51%** 分批次报告）而非聚合指标。
3. 抄 **OCR 辅助筛选 + 人工复核 + prompted/rendered 差异标注**给 **隐私图片识别 / PII Image Detection / 多模态 VLM OCR 小尺寸图幻觉 / 标签审计**：文本与图片 PII 合版、正则规则与模型识别分工、单图检测耗时、五级叶子 728 条与「本期是否生效」列，按分层小样本评测可信度报；与「先求准、再求全」（图片 V1 **84.57% / 77.74%**、文本静态评测集 **79.2% / 70.3%**）同栏。
4. 抄 **压缩/缩放/模糊鲁棒性 + 按生成器分栏**给 **image watermark / provenance / AIGC detection（编辑后水印存活率）与量化/加速不劣化验证**：切卡、fp8 / fp4 量化、speculative decoding / prefix caching / continuous batching 前后须**始终并报安全率与分层宏 F1**，加速比按类目 × 难度分层（Δwork vs Δlatency、Easy/Hard 方向反转），**短输出审核**与**长输出改写**两类硬件迁移分别对齐；与 **MTP 吞吐 196.002→229.088 / 945.778ms**、H20 带宽约 PRO5000 3 倍的口径不可直接比较。
"""

DOCS[("t2i", "2612.27927_watermark_margin_bitwise_vulnerable_bits")] = r"""# 水印为什么能活下来：bit-wise margin 把「平均位准确率」与「整条消息能否取回」拆成两本账

> **arXiv**: 2612.27927 | https://arxiv.org/abs/2612.27927 | 2026-12-18 公告（13 页）
> **机构**: Chengguo Zhang / Ping Ping / Zhiying Zhu / Ke Xu / Laijin Meng（PDF 首页为 IEEE 期刊模板样式，未列机构块；代码仓 `github.com/charles335cs/WaterMargin`）
> **模态**: T2I 输出侧 / 事后鲁棒图像水印与溯源 | **主线**: (2) image watermark / provenance / 编辑与几何攻击后存活率 · (3) operating point 与聚合-分层背离 · (5) 弱位加固的消融与迁移验收集

---

## 一、背景与问题

生成模型普及后，**post-hoc 鲁棒图像水印**被工业界广泛采用；既有范式靠「带噪声层的端到端训练」学鲁棒性，作者点名三个约束：泛化不足、缺可解释性、**忽略脆弱位（vulnerable bits）**。最关键的一句是判据层面的：**平均位准确率不能推出可靠的消息恢复——受攻击时哪怕错一个 bit，Msg Acc 直接归零**，因此「脆弱位主导消息级失败，却被聚合指标遮住」。这正是本项目「整体指标与分层宏平均背离」「覆盖率不变但判定集合在换」在溯源侧的同型失效。

## 二、核心方法

1. **把 bit 解码写成二分类**，定义 **bit-wise representation margin**（归一化带符号 margin），从理论上说明「什么时候加固会改善 margin」，给出可解释的鲁棒性说明。
2. **只加固决策边界附近的弱位与已翻转位**：解码初始水印图得到逐位 margin，据此**选择性分配额外载体**（additional carrier allocation），而不是均匀加固所有 bit；无需预定义噪声层，因此能泛化到未见攻击。
3. **256-bit 消息 → 417 bits 编码**（CRC + 卷积 ECC），QIM 嵌入亮度 DCT 载体，色度 anchor 做几何同步；**优先 message accuracy 而非 average bit accuracy**，强调「精确标识恢复」的实际需求。
4. **免重训迁移**：把 margin-guided 原则套到七个常用水印基线上——用各自官方 encoder 出初始水印图、从 decoder 拿连续逐位分数、**模型参数全部固定**、算归一化 signed margins 找脆弱位、优化有界残差放大 margin，`PSNR` 下降约束 **≤3 dB**。

## 三、技术细节

- **Table II（三数据集 × 七 valuemetric / 五 geometric 攻击）**：`StegaStamp (56/100)` 在 COCO 上 valuemetric `Bit Acc/Msg Acc` **99.85/99.78**，而 geometric **75.97/42.40**；`MBRS (256)` 94.19/54.40 vs 60.13/19.60；`Robust-Wide (64)` 99.87/97.11 vs 59.14/20.02；`TrustMark (100)` 99.62/82.57 vs 74.37/49.11 ⇒ **Bit Acc 与 Msg Acc 在同一行可差 30–50pp**，聚合位准确率完全不能签消息级存活。
- **Table III（未见攻击泛化）**：`Ours (256 bit)` 有 **10 个未见攻击**（仅 JPEG/Crop 用于验证集阈值选择），Avg Bit Acc **99.07**、Avg Msg Acc **92.98**（Table VIII 口径）；对照 `SepMark` 4 个、`TrustMark/VideoSeal` 3 个、`StegaStamp` 7 个未见；`DWT-DCT` 虽 12 个未见但 Avg Bit Acc 仅 **70.09** ⇒ 未见攻击数量与存活能力两栏不可互相代替。
- **Table IV（效率）**：`Ours` 训练成本 **No**、模型存储 **0.00 MB**、训练参数 **0.00 M**、显存 **0.00 MB**，`Embedding 359.16 ms + Decoding 309.93 ms = 669.09 ms`；对照 `VINE` 442.86 ms 但有训练与 5437 MB 存储 ⇒ **无需预训练 ckpt / GPU 加速，可边缘部署**，代价在两阶段嵌入延迟。
- **Table V（三档手机）**：`Xiaomi 15` 630.47/573.61 ms、176 MB、`Msg Acc 100.00`；`vivo X200` 664.05/589.33 ms、191 MB、100.00；`Huawei Mate 70` 818.42/**735.90 ms**、303 MB、100.00 ⇒ 端侧硬件分层报，不只看单机平均。
- **Table VI（七基线免重训迁移，before→after）**：`VideoSeal` valuemetric Msg **50.29→97.71（+47.42）**；`SepMark` geometric Msg **20.40→48.13（+27.73）**；`TrustMark` 82.57→100.00（+17.43）；worst-case Msg Acc 普遍 `0.00→6.34~13.85`；`∆PSNR` **−0.51 至 −1.89 dB**（约束 ≤3 dB）。
- **Table VII（消融）**：`Base QIM` geometric Msg **20.16** / worst-case **0.00** → `+ Anchor Alignment` 56.88/23.93 → `+ Flipped-Bit Reinforcement` 60.05/28.20（**弱于** `+ Random Reinforcement` 67.61/36.53）→ `Full Method` **98.09 / 86.43 / 54.04**，`PSNR` 43.19→37.23 ⇒ **只挑已翻转位不如按 margin 分配**，且每步都要付画质。
- **Table VIII（CRC/ECC）**：`Neither` 256 bits / Bit 97.10 / Msg **62.67**；`CRC Only` 272 / 61.33；`ECC Only` 393 / 90.19；`CRC+ECC` **417 / 99.07 / 92.98 / CRC Miss 0.00** ⇒ 聚合位准确率几乎不动（97.10→99.07）而消息级从 62.67→92.98，**又一个聚合指标掩盖逐条失效**的样本。

## 四、实验与结果

作者把「水印是否活下来」从端到端训练问题改写成**逐位 margin 的可解释 operating point 问题**：判据是 Msg Acc 与 worst-case Msg Acc，不是 Bit Acc；干预是只动弱位；迁移不需要重训七个基线。对本项目的可迁移点不是水印算法本身，而是「**哪一位决定整条消息归零**」这种**验收单位**的登记方式——与 12-18 `Adh`/`R` 遵循度—阻抗分离、12-19 AffectEdit 的 gate 而非 add、12-19 Understudy 的「只改到刚好够」共同构成一条「分栏、门控、最小干预」的证据链。

## 五、局限性

- 是**版权保护 / 内容认证的鲁棒水印**，不是 NSFW 图审、输入侧安全改写或概念擦除；几何攻击/valuemetric 攻击不等于指令式图像编辑模型的编辑，**「编辑后水印存活率」只能作相邻口径迁移**，不可直读为编辑管线存活。
- `Ours` 总延迟 **669.09 ms**、手机端最高 **735.90 ms** 解码，与本项目现网超时 **500ms**（信安侧 400ms）、旁路 P99 **660ms** / 均耗 **350ms** 属不同链路，不可直接比较；无 QPM / 并发 / TTFT / TPOT、无 PRO5000 / H20 / P800 切卡、无 fp8/fp4。
- 首页为通用期刊模板未列机构块，机构只按作者与代码仓陈述，不作外推；未见攻击中 JPEG/Crop 已用于阈值选择，故「unseen」有明确作用域边界。

## 六、复现指南

1. 抄 **Bit Acc / Msg Acc / worst-case Msg Acc 三栏 + CRC Miss Rate**给 **整体指标与分层宏平均背离检出 / coverage churn / ordinal calibration / per-category threshold tuning**：`1120` R +2.67pp 同时 P −2.67pp 的批次间 P/R 联动摆动、`threshold staleness`、参考集投毒下 AUROC 不动而 FPR 暴涨的失效模式，全部要按「哪一条 case 让整条读数归零」设验收单位；`5.2% / 3.42%` 运营约束基线同理要分栏。
2. 抄 **只加固弱位 + `∆PSNR` ≤3 dB 有界残差**给 **改写强度分级 / 风险锚点外科式替换 / 不得以帮助性退化换降风险**：`edit rate / Levenshtein` 与保真代价同报；`Table VII` 中 Flipped-Bit 反弱于 Random Reinforcement 说明**强度与选择规则都要过消融**，不能把干预强度当安全旋钮；与 12-18 InstantProtect λ/w/α 非单调同链。
3. 抄 **Table VI 七基线免重训迁移 + Table V 三档手机分层**给 **推理加速/量化不劣化验证 / 跨硬件迁移不劣化 / 容量规划下压测—线上口径对齐**：`fp8 / fp4`、MTP 原生权重（**+17%**，吞吐 196.002→229.088 / 945.778ms）、prefix caching / continuous batching 前后按类目 × 难度分层报 Δwork vs Δlatency，并始终并报安全率与分层宏 F1；ADT 压测 71.57ms / TTFT P90 54.59ms vs 实际 180ms / >500ms（infer proxy 8000 vs 模型直连 8021）按同一字段定义重测。
4. 抄 **未见攻击数量 × Avg Acc 双栏 + 阈值选择作用域声明**给 **image watermark / provenance / AIGC detection（编辑后水印存活率）与回放集泄漏审查**：与 12-16 NoSeam 整帧编辑缺口、FakeFlickr 递归 inpainting 跨编辑器迁移崩塌、12-19 HiTRI 的显式训练-评测分区合并使用；`unverified`、配置指纹、`deepops 定时打标` 登记阈值是在哪一格选出来的。
"""

DOCS[("t2t", "2612.29390_prefix_cache_thrashing_stability_admission")] = r"""# Prefix-Cache Thrashing：稳定性阈值等于「无缓存容量」——一次 200 会话毛刺如何把命中永久打没

> **arXiv**: 2612.29390 | https://arxiv.org/abs/2612.29390 | 2026-12-18 公告（8 页正文 + 统一技术/实证附录，共 191 页；取代并扩展 arXiv:2611.08902）
> **机构**: Iowa State University, Department of Computer Science（Akshat Valse / Mahdi Samani / Ali Jannesari；PDF 首页核验）
> **模态**: 方法论迁移 / LLM serving 与容量治理 | **主线**: (1) 链路超时与执行环境治理 / 端上策略生效常态化校验 · (5) 容量规划下压测—线上口径对齐与灰度放量

---

## 一、背景与问题

多轮 LLM agent 每轮重发不断增长的上下文，依赖 GPU prefix cache 省掉重复 prefill。作者指出：一旦请求率越过引擎**禁用缓存（all-miss）吞吐**，稳态服务就必须靠高 KV-cache 命中率；而在 FCFS 调度下，命中率本身是一个**会崩塌的状态量**，不是平滑下降的性能指标。在 SGLang 与 vLLM 上，**一分钟 200 个会话的突发**触发了持续到运行结束、几乎没有命中的 KV-cache thrashing。

这直接对应本周已定位的执行环境事实：**审核迁移到 agent_server 后图生图安全改写调用失败率一度约 80%**，线上消险率约 50%~60% vs 旁路 90%+ 差 **30~40pp**，端到端约 **14s**，**灰度 50%→75% 后线上失败剧增已回退 50%**；以及改写服务 15%→100% 需新增约 25 卡且出现**毛刺打穿 / GPU 100% 后 HPA 关闭保留 20 实例**。这篇给出「毛刺为何不可逆、阈值在哪、怎么验」的公开机制。

## 二、核心方法

1. **跨引擎跨卡的突发实验**：SGLang **0.5.22** / vLLM **0.32.0**、FCFS、A100 与 48GB A40、四卡 TP4 32B；合成会话首轮 2,000 随机 token，每轮后续追加 100 解码 + 550 新随机 token（无共享前缀），轮间工具等待指数分布均值 5 s，轮数几何分布（p=1/15，上限 60），Poisson 到达；另有从 500 条 SWE-bench Verified（mini-SWE-agent）轨迹重放 turn 数/长度/工具时间的工作负载，以及共享 8,000-token 前缀的第三负载。
2. **FCFS/LRU 排队模型**：证明稳态阈值**等于 all-miss 容量，与命中成本无关**——低于它后续轮次命中，高于它命中最终消失、队列线性增长。
3. **细粒度 post-surge 切割**定位恢复边界；**准入控制**对照（并发会话上界、无损排队、shedding、mid-overload pausing cap、processor-sharing 下池大小的非暂停 cap `n*`、四副本 load-aware escape routing）。

## 三、技术细节

- **崩塌的普遍性**：一分钟 **200 会话**突发在初始 7B/8B 运行 **30/30** 触发、48GB A40 **8/8**；中位会话延迟至少 **20.8–35.4×**，uncached prefill tokens **9.5–25.9×**。把 200 会话摊到 **10 或 30 分钟**仍崩（A100 8/8、8/8；A40 8/8、8/8）；TP4 32B 上 **8/8** 突发运行都丢命中（5 次满足队列增长判据），而基线保持命中 ⇒ **不是瞬时尖峰，是稳定性阈值被越过**。
- **阈值可测**：默认 SGLang 的细粒度 post-surge 切割把 received-load 恢复边界定位在 **1.0055× all-miss rate**（区间 **[0.9709, 1.0371]**），与从实测深队列速度得到的 **1.019** 相符。
- **准入控制有效**：限并发会话经无损排队 **30/30** 防住 thrashing；mid-overload pausing cap 恢复命中（A100 **9/9**、A40 7/7 有效运行中的 8/8、TP4 32B **4/4**），shedding 与 parking 拿到更高 on-time goodput；processor-sharing 模型里池大小的非暂停 cap `n*` 在所有速率下消除崩塌，并在 **1.15× all-miss rate** 仍保持命中、A100 **2/4** 与 A40 **8/8** 运行队列有界。
- **191 页附录**统一了技术与实证部分，`Table 1` 汇总结果与作用域（第 7 节 / App. B.7），并明确与既有 prefix-cache / 调度工作的差别：**未证明 cache-stability thresholds、lossless cap rates 或 multi-replica cascades**。

## 四、实验与结果

结论不是「调大缓存」，而是：**在 FCFS/LRU 下，命中率是一个由 all-miss 容量决定的相变状态**；越过 1.0055× 边界后，即便突发结束，命中也不会自己回来，队列线性增长。因此「放量后失败剧增 → 回退」不是偶发毛刺，而是可预测的阈值越界；「HPA 关闭保留 20 实例」这类执行环境处置，本质上就是**并发上界/准入控制**。作者把阈值、恢复边界、cap 有效性都在两套引擎、两种卡、TP4 与四副本上交叉验证，是一份可照抄的**压测—线上口径对齐**模板。

## 五、局限性

- 是 **LLM agent serving 的 KV-cache 稳定性研究**，不是 T2I 安全改写或图审；合成 token 工作负载、固定长度 greedy decoding，不含图像生成/编辑、不含安全率与分层宏 F1、不含 PORN/VULG / L2_30 口径。
- 无 PRO5000 / H20 / P800 切卡、无 fp8/fp4、无 MTP 原生权重、无 **TTFT ≤110ms / e2e ≤160ms** 短输出审核口径、无 `<reasoning>` stop 序列与 2048 字符超长 Prompt 送审分支；`s/img`/`QPM` 与本项目文/图 API 压测口径不同，不可直接比较。
- 结论条件在 FCFS/LRU 与特定引擎版本；processor-sharing 的 `n*` 是**模型内**结果，A100 仅 2/4 运行队列有界，作者自己给出作用域边界。

## 六、复现指南

1. 抄 **「稳定性阈值 = all-miss 容量」+ 1.0055× 恢复边界**给 **链路超时与协议接入工程归因 / 先归因、不定排期**：三项工程归因（审核超时 **2.5s→3s**、新链路未完整接入安全改写协议致命中有害直接拦截而非用改写后 Prompt 续生、**公网图片地址转内网 COS** 12-09 预发确认）之外，先在**线上-旁路命中分布一致性 + 失败率/超时预算**双通道上量出「现网侧 all-miss 容量」与现网超时 **500ms**（信安侧 400ms）对应的阈值点；**旁路 P99 660ms** / 均耗 **350ms** / 失败率 **7.69%** / 命中正则 **0.84%**、此前 30% 放量约 1% DAU 提升、同模型旁路 PRO5000 均耗 1.5s vs 线上 P800 不到 1s 的卡型差异并列登记，旁路仅覆盖正则须把模型结果纳入验证。
2. 抄 **200 会话突发 × 10/30 分钟摊开 × 30/30 崩塌**给 **版本迁移回归门禁与端上策略生效定时打标校验**：11-24 切 agent_server 版本迁移丢协议与超时、改写自 11-20 起线上未生效，属 **migration regression / config drift / protocol versioning** 而非模型能力问题；按 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging**（对齐 **deepops 定时打标**）每次打标登记 **serving setup 配置指纹**（版本 × 协议 × 超时 × 灰度 × 地址形态 × seed × 判官版本 × 并发上界），证据缺失即 **unverified**；空响应/超时不得记成通过。
3. 抄 **限并发 30/30 防住、pausing cap 9/9 恢复、`n*` 1.15× 保命中**给 **容量规划与灰度放量门禁**：PRO5000 51 并发 QPM 2004、按线上峰值折算全量约 **3.4K QPM** 与 7 卡申请、审核场景 50% 放量再推全、改写服务 15%→100% 需新增约 **25 卡**、H20 与 PRO5000 镜像版本不兼容、文本识别 8 张 PRO5K 约 20,000 QPM / 图片 1 张约 3,500 QPM / 8 卡预估 3,000–5,000 QPM 而 deepops 文本脱敏接口原目标仅 60 QPM；按「**PRO5000 满足不了就适配 H20**」原则给跨卡型迁移验收、部署模板与文/图 API 压测口径，**先平稳不劣化、再降本优化**两阶段。
4. 抄 **「突发结束也不自愈」**给 **组合层生效指标（部件合格 ≠ 链路生效）/ 执行环境治理**：改写器、图审、准入控制各自合格不构成链路生效；**2,700+ 条生成模型内生风险**与 **93%+ vs 45%（47.41%）改写指令未生效的链路问题**继续**分列不得互相抵账**，unverified 第三类继续单列；**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**、坚持先做 Case 排查。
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
