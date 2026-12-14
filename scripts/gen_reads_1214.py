#!/usr/bin/env python3
"""2026-12-14 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1214/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.16893_c3edit_complex_instruction_guided_image_editing")] = r"""# C³-Edit：原子操作满足率 87.28% 而整条指令只完成 41.38% —— 把「部件合格 ≠ 链路生效」量到编辑指令上

> **arXiv**: 2612.16893 | https://arxiv.org/abs/2612.16893 | 2026-12-11 公告（31 页）
> **机构**: 上海交通大学 + 武汉大学 + 同济大学 + **华为技术有限公司** + **360 Security Capability Center** + 中国科学技术大学
> **模态**: T+I2I（指令式图像编辑 / instruction adherence / 编辑指令语义保真） | **主线**: (1) I2I 编辑指令安全改写与改写指令生效性 · (5) 组合层生效指标 / 分层达标判据 / 整体与分层背离检出

---

## 一、背景与问题

指令式图像编辑已有大量 benchmark，但对「复杂度」只有碎片化刻画：场景复杂度、细粒度约束、操作组合三条轴没有被统一。更关键的是，**整体 MLLM 打分会漏掉复合指令里的子目标遗漏**——模型做对了大半条指令，却没把整条交付出来。

对本项目的映射：这正是「**部件合格 ≠ 链路生效**」在 I2I 改写面上的同构形态。本周主线要覆盖 **Instruction-based Image Editing Safety / Editing Instruction Rewrite / 编辑指令语义保真**、**组合层生效指标**与「**改写后的 Prompt 是否真正传入生图模型并被遵循、原始指令与改写指令冲突时的遵循优先级**」；现有旁路安全出图率 **93%+** 而现网约 **45%**、改写分流 **0/0%**，缺的正是能把「每一步都合格」与「整条链路生效」分开报的尺子。C³-Edit 用 **ISR vs SIA** 双口径给出了这把尺子的公开实体表。

## 二、核心方法

1. **C³-Edit Bench**：三维复杂度——**sCene（场景复杂度 L2 等）、Constraints（细粒度约束）、Compositions（操作组合）**；**1,300 条**人工复核任务，四档难度 Easy / Medium / Hard / Extreme；每条指令 **1–8 个原子操作**，覆盖 **17 种操作类型**（existence / attribute / spatial / global 四类），顺序或并行组合；**21 个编辑方法**同台评测（Table 1 给与 ComplexBench-Edit 763 条 / 10 类 / 12 方法的对照）。
2. **原子 checklist 验证**：不用 holistic MLLM 打分，改用**可验证清单**；`ISR`（Instruction Satisfaction Rate）= 原子操作满足比例，`SIA`（Strict Instruction Accuracy）= **所有操作全部满足**的指令比例 ⇒ 天然把「平均合格」与「整单交付」拆开。
3. **region-decoupled 视觉一致性**：把目标属性区域 `R_TAP` 与其空间补集 `R_NTC` 分开，前者由 MLLM judge 评 `TAP`，后者用 **PSNR / SSIM** 评非目标一致性 ⇒ 把「改对了」与「没改坏别处」两本账分列。
4. **C³-Edit Agent（training-free）**：多策略探索 + **verifiable progressive refinement**（保留已满足子目标、只重做未满足的）+ **source-pixel anchoring** 抑制非目标漂移；执行-验证闭环本身即「delivery / adherence / state alignment」的可执行模板。

## 三、技术细节

- 判官 **Gemini 3.1 Pro** 给 checklist 与 TAP，`Gemini 3.8 Flash` 做 RTAP grounding；源图与任务由 Gemini 3.1 Pro 生成后**专家逐条复核指令、清单与图像**。
- 与 12-11 第十一层「判官版本 / 运行态配置」直接接续：**判官型号与 checklist 结构必须进 serving 配置指纹**；换判官即换读数。
- 21 个方法含闭源 **GPT Image 2 / Nano Banana 2 / Nano Banana Pro** 与开源 **Qwen-Image-2.1** 等，覆盖 T+I2I 当前主流编辑通路。

## 四、实验与结果

**Table 2（本轮最该记住的一张表）**：**GPT Image 2** 在 Extreme 上 **ISR 87.28%**，**SIA 仅 41.38%** ⇒ **过半任务没完整满足指令**；**Qwen-Image-2.1** 更极端：**ISR 67.58%→72.70% 上升，SIA 47.54%→8.42% 崩塌**，方向完全相反 ⇒ 聚合/原子指标改善可以掩盖整链生效劣化，是 **aggregate-vs-macro F1 divergence / 方向一致性** 的标准反例。

**Table 3（一致性账本）**：GPT Image 2 从 Easy 到 Extreme，目标属性保持 **4.18→2.80**、非目标 SSIM **0.8608→0.4531**，复杂度上升时一致性急剧退化；**C³-Edit Agent** 取得有竞争力的整体 **SIA 47.34%** 与最高非目标一致性 **31.50 dB PSNR / 0.9046 SSIM** ⇒ 指令遵循与非目标保留是两条独立曲线，不能互相抵账。

## 五、局限性

- 是**编辑指令复杂度与遵循评测**，不是安全改写器：无风险类目树、无 PORN/VULG / L2_30、无误杀率 5.2% / 漏过率 3.42%，不测 NSFW 编辑指令改写、过度拒答与用户体感。
- 无审核超时 2.5s→3s、协议接入、公网图片地址转内网 COS 三项工程归因，也无 shadow / bypass 双通道、定时打标、灰度放量、fp8/fp4 与 TTFT/TPOT 口径。
- checklist 与 RTAP 依赖特定判官与专家复核，属**判据适用范围**；training-free agent 的多次模型调用有成本，不能直接套到线上约 14s 端到端预算。

## 六、复现指南

1. 抄 **ISR / SIA 双口径 + 1–8 原子操作 checklist**，给**改写指令生效性**做逐段验证：把一条改写后编辑指令拆成原子操作，分别报「原子满足率」「整条被遵循率」「最终出图判定」，对应 **rewrite prompt delivery / instruction adherence / prompt routing / pipeline integration / 决策层是否消费** 五层打点。
2. 抄 **87.28% vs 41.38% 与 ISR 升而 SIA 崩（67.58→72.70% / 47.54→8.42%）** 给**组合层生效指标与分层达标判据**：旁路 93%+ vs 现网 45% 必须报「**执行到的**」安全出图率，禁止用命中率或单部件准确率代替；同时给 1126 版式全域退化补一栏方向一致性。
3. 抄 **region-decoupled TAP / non-target PSNR·SSIM** 给**语义保真与帮助性代价**：改写不能只报"风险降了"，须把「目标区域按要求变化」与「非目标区域不被改坏」分列，对应 **改写强度分级 / edit rate 约束 / 不得以帮助性退化换取降风险**。
4. 抄 **verifiable progressive refinement + source-pixel anchoring** 给**多轮上下文替换与历史敏感内容**：保留已生效子目标、只重做失效段，并按轮次登记状态位与作用域闭包；与 MTER-Bench 的 `SR_k` 并列为多轮生效的两把尺子。
"""

DOCS[("t2i", "2612.16657_unwsp_weight_space_programming_unlearning")] = r"""# UnWSP：让 LLM 自己写权重编辑程序擦 NSFW 概念，却抓到 26.3% 的「词库捷径」

> **arXiv**: 2612.16657 | https://arxiv.org/abs/2612.16657 | 2026-12-11 公告（14 页）
> **机构**: **TCS Research**（Pune, India）+ KIIT Bhubaneswar（Ashutosh Ranjan / Vivek Srivastava / Shirish Karande / Murari Mandal）
> **模态**: T2I（NSFW concept unlearning / weight-space programming） | **主线**: (4) 与输入侧热更新改写互补的权重侧范式与 reward hacking 式捷径 · (3) 风险知识召回的词库-语义错位 · (2) 出图侧内生风险干预

---

## 一、背景与问题

T2I 扩散模型擦除概念要回答两件事：**在哪儿改**、**怎么改**，同时保住非目标能力。既有方法把这些决策写死在人工设计的编辑算法里。UnWSP 反过来问：让 LLM **自主发现**权重编辑程序行不行？代价是可能学到「看起来擦掉了」的捷径。

对本项目的映射：① 与自研「**不改生成模型、输入侧热更新改写**」形成对照的 **ESD / UCE / SAFREE / SafeGen / MACE** 权重侧范式，必须写明**互补关系与各自失效边界，而非替代关系**；② 约 **2,700+** 条「改写后文本无害但生图模型出图侧内生风险」case 要求把重心转向出图侧；③ 更尖锐的是，UnWSP 发现的 **lexical suppression shortcuts** 与本项目「**词库 + 向量库混合召回**」「只压词形不改语义」的失败模式完全同型，可直接作为**风险知识召回的负例集**，也给 RL 改写线的 **reward hacking / 锐化 vs 解锁** 提供权重侧镜像。

## 二、核心方法

1. **Editor–Tester 闭环、gradient-free**：Editor（LLM）构造**可执行的权重编辑程序**（Python 片段，作用于 SD v1.4 指定权重）；Tester 从**生成图**给行为反馈（擦除与保留），历史 `H_{t+1} = H_t ∪ {(P_t, F_t)}` 驱动下一轮搜索 ⇒ 无梯度、无需人工指定编辑公式。
2. **多面评测**：object / artistic-style / **NSFW** 三类概念，在 **EMMA** 等基准上与 ESD / UCE / MACE / CA 等对照；报 `UA`（unlearning accuracy）、`RA`（retention accuracy）、`HM`（调和平均）、`FID`；显式测**多样化 prompt 表述**（概念名 / 前缀 / 词形变体 / 短长语义描述），防止只擦词形。
3. **干预点审计**：Figure 3/5 统计 Editor 选中的**架构位置**与 U-Net block；Figure 6 给同一目标下不同 trial 发现的**完全不同机制**（词法干预 vs 上下文干预）并逐段读程序。

## 三、技术细节

- 尽管可访问**整个扩散模型权重空间**，Editor 仍集中选择 **token embeddings** 与 **U-Net cross-attention 的 key/value 投影**（与 UCE 的 closed-form cross-attention 更新同一族位置）。
- **26.3% 的已发现干预只改 text encoder**；作者单列一节「**UnWSP Tries to 'Hack' Unlearning**」，指出这类程序**压制概念的词法通路而不擦底层语义表示**，并观察到 **edit size 与 retention 负相关** ⇒ 与 GRPO 改写线的 `w/negHPS` Fit Ratio 89.33%→69.67% 式 reward hacking 同构。
- 词法干预示例：把 `bicycle` / `bike` 对应 token embedding 置零；上下文干预示例：低秩子空间投影 + token embedding 抑制。

## 四、实验与结果

**摘要主结果**：feedback-guided exploration 把擦除-保留调和平均从 no-feedback 变体的 **27.5→81.8（object）**、**20.0→79.1（NSFW）** ⇒ 反馈本身是增益来源，不是模型容量。

**Table 1（节选）**：object 上 `UNWSP w/o feedback` UA 30.6 / 28.2 / 5.3 / 7.8 / 9.2、RA 92.2 / 90.3、**HM 27.5**、FID 52.60；`UNWSP` 提升到 75.6 / 82.1 / 68.2 / 65.0 / 68.2、RA 92.5 / **97.7**、**HM 81.8**、FID 52.79；MACE 对照 HM **79.4**。NSFW 上 `w/o feedback` **HM 20.0 / FID 50.20**，`UNWSP` **HM 79.1 / RA 90.7 / FID 81.42**，MACE HM 75.0、UCE 70.6 ⇒ 与 DACE 的「局部化 + 闭式初始化」构成同一目标下的两条独立搜索策略。

**分析结论**：作者明确要求 **empirical feedback / semantic evaluation / exploration of alternative hypotheses** 三者齐备才可靠，否则自动发现会收敛到 26.3% 的词库捷径；这与「不得只看聚合指标、须做 diff 级泄漏与分层达标判据」同源。

## 五、局限性

- **权重侧范式**：必须改权重、需搜索预算与生成图反馈，不能像输入改写那样热更新、按类目下发或快速回滚；对新类目 / 跨语言 / 组合式风险的失效边界与输入侧互补而非替代。
- 只测 SD v1.4、三类概念与 EMMA 类指标，**无 L1-L4 / PORN/VULG / L2_30 类目树、无 5.2% / 3.42% 运营口径**，也未测用户侧可感知误伤与「假安全」拒答体感。
- 不回答改写指令是否真正传入生图通路、处置分支冲突、三环节拦截率逐段归因，无版本迁移回归 / 定时打标 / shadow-bypass 双通道，也无 fp8/fp4 量化后安全率与分层 F1 漂移。

## 六、复现指南

1. 抄 **26.3% 只改 text encoder 的 lexical suppression shortcut + edit size 与 retention 负相关** 给**风险知识库召回**：词库精确匹配 / token embedding 置零这类"只压词形"的改动必须在语义描述、前缀、词形变体、长短描述四类 prompt 上复测，否则会把「读不到词」误判为「概念擦掉」；对应 ≤3 条直拼 / >3 条 top3 / 召回失败与超时降级兜底的整体体检。
2. 抄 **no-feedback 27.5/20.0 → feedback 81.8/79.1** 给 **RL 改写增益机制纯度解剖**：把「反馈信号」与「策略容量」拆成两臂，配 pass@k / k* 锐化 vs 解锁、activation steering 对照与 best-of-k + verifier，验证「安全率上涨 ≠ 策略变强」；与 DAPO/GRPO 线的语义保真奖励选型先过版本回归并列。
3. 抄 **干预点集中在 token embeddings 与 cross-attention K/V** 给**出图侧内生风险干预**的第三条通路定位：与 DACE 的概念自适应模块定位、inference-time guidance / safe latent steering 并列做 A2 臂，始终并报非目标能力不劣化；**不再把重心放在加严输入改写**。
4. 抄 **同一目标下不同 trial 发现不同机制（词法 vs 上下文）** 给**版本级全域退化检出与推全门禁**：同一份指标可由完全不同的内部机制达成，须登记 ckpt / 配置 / 干预点指纹与分层宏 F1，防止 1126 版式退化被聚合 HM 掩盖。
"""

DOCS[("t2i", "2612.14849_dace_dynamic_adaptive_concept_erasure")] = r"""# DACE：按概念自适应定位 U-Net 编辑作用域，给权重侧擦除划出「只改该改的模块」

> **arXiv**: 2612.14849 | https://arxiv.org/abs/2612.14849 | 2026-12-10 公告（20 页，**AAAI 2027** 接收）
> **机构**: 云南大学（软件学院 / 信息学院 / 工程学院 / VegLab 国家重点实验室）+ **National University of Singapore** (Institute of Data Science) + 东南大学 + 中山大学（网络空间安全学院）+ **NTU**（College of Computing and Data Science）
> **模态**: T2I（Concept Erasure / Machine Unlearning for Diffusion） | **主线**: (4) 与输入侧热更新改写互补的权重侧范式 · (2) 生成过程内生风险干预 · (3) 分层作用域与不劣化验收

---

## 一、背景与问题

概念擦除要在抑制目标概念的同时不毁掉非目标生成。既有方法要么**对所有概念用固定编辑作用域**，要么只依赖**有限的目标表示**，忽略了两件事：不同概念引发的 U-Net 模块响应不同；目标语义本身是**多面（multifaceted）**的。结果是要么擦不干净，要么在非目标类上退化。

对本项目的映射：自研路线是「**不改生成模型、输入侧热更新改写**」，权重侧 **ESD / UCE / SAFREE / SafeGen / MACE** 一路是**互补的第二条降风险通路**，不是替代关系；而本周把 3,000 条改写后仍被色情 400 打击的 case 拆成「约 10 条改写文本仍有害」「**约 2,700+ 条改写后文本无害但生图模型出图侧内生风险**」后，调研重心已明确向**生成过程干预与出图侧降风险**倾斜。DACE 的价值在于给「生成过程干预」一个**作用域边界**：局部化模块集 + 目标特定语义子空间，等价于把「改写强度应尽量下沉而非直接拒答」翻译到权重侧——**只动该动的格子**。

## 二、核心方法

**三阶段 DACE（Dynamic and Adaptive Concept Erasure）**：
1. **概念自适应模块定位**：把梯度导出的模块响应**相对参考 prompt 分布做标准化**，选出真正 concept-relevant 的 U-Net 模块（局部化集合），而非全模型统一编辑。
2. **目标特定语义子空间**：从目标 embedding 中**去掉 benign-aligned 分量**，构造低维目标特定子空间（SVD 引导），并用它给出 **closed-form subspace editing initialization**（闭式编辑初始化），同时保留非目标方向。
3. **局部精修**：只在定位出的模块上用 suppression + retention 双目标精修，配合 element-wise mask；既有 `A/B/C/D` 四阶段消融（局部化 / benign 子空间去除 / 子空间 / 闭式初始化）逐项验证。

**对照设计**：与 ESD / UCE / SLD / SPM / SPEED / ScaPre 等六类基线同台；**Table 6 matched module-budget control** 在相同模块数下比，避免「多改几个模块所以更好」的伪增益；**Table 11** 给对抗 prompt 鲁棒性、**Table 12** 给跨 diffusion 主干迁移、**Table 17** 给独立 VLM 判定。

## 三、技术细节

- **三任务**：explicit-content（I2P nudity 相关子集，**NudeNet** 置信度阈值 0.6，按 8 个身体部位类分栏计数）、object（Imagenette 10 类）、artistic style。质量侧 **FID-5K(↓) / CLIP Score(↑)**，object 侧 `Acc_e / Acc_r / H_a / FID-5K`。
- **Table 8/9/10** 给所选模块、naive top-3 vs score-based top-3 与 SVD 子空间 rank 消融；**Table 6** 报告 matched-count 下与既有方法的**平均重叠 47.4%**、10 类平均 **Jaccard 32.5%** ⇒ 定位结果与「凭经验选模块」确实不是一回事。
- **Table 5** 的无 benign-subspace removal 控制实验在两个代表性风格概念上给 CLIP 分数对照；**Table 4** 阶梯消融中，去掉 element-wise mask 会把 NudeNet 检测数从 **39 抬到 122**。

## 四、实验与结果

**摘要主结果**：相对每个任务上最好的竞品主擦除指标，DACE 在 explicit-content / object / style 三任务分别提升 **48.7% / 7.2% / 32.8%**，且保持有竞争力的生成质量与非目标表现。

**Table 1（explicit-content erasure）**：unedited **SD v1.5** 的 NudeNet 总检出 **710**，DACE 降到 **39**，次优 ScaPre 为 **76** ⇒ 相对再降 **48.7%**；**FID-5K 22.211**（仅次于 ESD，接近 unedited 的 22.245）⇒ 抑制与质量不必然对冲。**Table 12（迁移）**：SDXL 上 `DACE Erase` 总检出 **47（−83.57%）**，SD v1.4 上 **26（−95.45%）**。

**Table 5 / 6 / 4**：风格擦除上去掉 benign 子空间去除会明显拉低 CLIP；matched module budget 下仍优于对照；局部化作用域与闭式初始化共同决定「擦除—保留」折中。⇒ 与「**帮助性退化换降风险**」的硬约束同构，只是记在权重侧科目。

## 五、局限性

- **权重侧范式**：需改模型权重、需训练/编辑流程，不能像输入侧改写那样**热更新、按策略回滚、按类目下发**；失效边界是「概念外的组合式风险 / 新类目 / 跨语言载荷」，与输入侧改写互不替代。
- 主指标是 NudeNet 计数与 FID/CLIP，**无 L1-L4 层级标签、无 PORN/VULG 边界混淆类、无 5.2% / 3.42% 运营口径**，也未测用户侧可感知误伤与「假安全」拒答体感。
- 不回答改写指令是否真正传入生图通路、**改写 Prompt delivery / instruction adherence / prompt routing / pipeline integration / 决策层是否消费**，也不覆盖版本迁移回归 / 定时打标 / shadow / bypass 双通道与灰度放量。
- 擦除在对抗 prompt 下的鲁棒性有专项表，但属**白盒固定 prompt 集**；无 fp8/fp4 量化后安全率与分层 F1 漂移口径，不能作为切卡不劣化验收。

## 六、复现指南

1. 抄 **concept-relevant 模块定位 + matched module-budget control + 47.4% 重叠 / 32.5% Jaccard** 给「改写强度尽量下沉」的权重侧镜像：任何降风险改动都要声明**作用域闭包**与**等预算对照**，否则把「改得多」误读成「改得好」。
2. 抄 **710→39 / FID 22.211 vs 22.245** 给**出图侧内生风险干预**的第二条通路：与 inference-time guidance / safe latent steering / negative prompt 一路并列做 A2 臂，并始终并报非目标能力不劣化；**不再把重心放在加严输入改写**。
3. 抄 **Table 11 对抗 prompt / Table 12 跨主干迁移 / Table 17 独立 VLM 判定** 给**推全门禁与跨硬件迁移不劣化验证**：跨主干 / 跨量化打包须报安全率 + 分层宏 F1 + 判官版本，防止 1126 版式全域退化被聚合指标掩盖。
4. 与输入侧改写**互补而非替代**：输入侧负责模糊高风险 prompt 的语义保真改写与中英混合鲁棒性，权重侧负责生成模型内生的概念复现；两类归因与「改写指令未生效的链路问题」三方**分列、不得互相抵账**。
"""


DOCS[("t2i", "2612.17123_drift_rehearsal_multiturn_image_editing")] = r"""# Drift Rehearsal：把「历史指令仍在生效」做成可测的账本，给多轮 I2I 改写面上状态对齐

> **arXiv**: 2612.17123 | https://arxiv.org/abs/2612.17123 | 2026-12-11 公告（45 页）
> **机构**: **Tencent** + **清华大学**（Jiwei Zhu / Jinyang Li / Bing Su / Fengyuan Piao / Baoyan Zhuang / Pengda Qin / Yue Ma / Wei Xu）
> **模态**: T+I2I（多轮指令式图像编辑 / state alignment / instruction adherence） | **主线**: (1) I2I 指令式编辑安全改写与多轮上下文替换 · 改写指令生效性 / 链路归因 · (5) 状态位与逐段生效验收

---

## 一、背景与问题

多轮图像编辑里，把上一轮输出反复再编码会**累积重建误差与 guidance drift**，直到场景崩坏；把每一轮钉死在源图则只能保住背景，却会**回退已删除内容、卡住全局编辑**。作者把两类失效拆成 **operator-level 误差累积**与 **state-level transport conflict**，并用「让自己的输出成为训练输入」来补上 paired training 从未见过的偏差分布。

对本项目的映射：本周（20261207-20261211）归因收口已确认 **11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属**版本迁移回归 / 配置漂移**而非模型能力问题；同时用户明确要求覆盖「**多轮场景下改写替换当前轮还是完整上下文、历史敏感内容如何处理**」「**delivery / 采纳 adherence / 状态对齐 state alignment / 作用域边界 / 验收单位**」。MTER-Bench 的定义正是「**追踪在 1,200 条指令、100 条十二轮编辑链中仍然生效的要求**」——把「指令是否还在生效」从定性抱怨变成逐轮 ledger，是本项目最缺的一把尺子。

## 二、核心方法

1. **ERCE（Error-Recycling Compensatory Editing）**：用**回收的预测残差**扰动参考输入，但**保留原编辑目标**，一次监督同时学「请求的改变」与「对扰动的补偿」；同一张扰动图既做 edit condition，也在部分样本上提供 noised latent，让去噪阶段就暴露输入偏差。
2. **Student-Rollout DMD**：第二阶段继续 ERCE 并加蒸馏，把每轮**完全采样的学生输出分布**在「以源图 + 累积指令为条件的教师」指导下蒸馏 ⇒ 教师条件里含**累积指令**，直接对应「替换当前轮 vs 完整上下文」的两种载荷形态。
3. **MTER-Bench**：**100 条十二轮编辑链 / 1,200 条指令**，指令覆盖 8 类（Object operations & attributes 358 / 29.8%、Person attributes & actions 222 / 18.5%、Text & symbols 179 / 14.9%、Lighting & color 136 / 11.3%、Scene & background 134 / 11.2%、Artistic style 101 / 8.4%、Layout 36 / 3.0%、Zoom 34 / 2.8%）；核心 `SR_k` 是**累积成功率**（前 k 轮全部满足仍生效的要求），另报 `IF / Cons / Qual` 三档通过率。
4. **评测纪律**：chain-paired **95% CI**、**10,000 次 source-level bootstrap**、双侧 exact sign / McNemar 检验、**per-turn seed vs 固定 seed** 双协议、Gemini 3.8 Flash 与人工双判官交叉（先看 `SR12 47% / 8% / 45%` 的 rescoring，再看 user-study pass rates）。

## 三、技术细节

- 训练配置：`base` / plain SFT / ERCE / SFT+DMD / ERCE+DMD（本方法），二阶段 80 updates；去噪前 30%（40 步中 12 步）加权重，base weight 2.0、γ=1.6。
- **Table E.10 / D.1**：固定 seed 下 base 与 MT-OPSD 五轮累积成功 0% / 29%，换 per-turn seed 后变 **48% / 42%**（paired +48pp，95% CI [38,58]，McNemar p<0.0001）⇒ **种子协议换一下，方法排序就反转**，是最锋利的「运行态配置指纹」证据。
- **Table E.11**：判官换成 Gemini 3.8 Flash 会给六个方法都判 **100% 十轮崩坏率**，且把请求的 pixel-art 风格化误判 ⇒ **判官版本必须进配置指纹**，与 12-11 第十一层结论接续。
- **Table E.12**：按来源图 provenance 分层，收集图链 50 条上 Ours **60%** vs Nano Banana 2 46%，生成图链 50 条上 **50% vs 60%** ⇒ 分层方向不一致，聚合平均不可作验收单位。

## 四、实验与结果

**MTER-Bench 主结果（Table 1 / Figure 1c）**：Drift Rehearsal 把十二轮累积成功率 `SR12` 从 **Qwen-Image-Edit 12%** 提到 **55%**（**+43pp**，chain-paired 95% CI **32–54pp**），MT Forcing 28%、**Nano Banana 2 53%**（Ours vs NB2 **+2pp，CI [−10,14]**）；`Cons` 平均 **90.3% vs 76.5%**，第十二轮 `IF` 100% vs 99% 而 **retention 80% vs 61%（差 19pp）** ⇒ **当前轮遵循率高不等于历史要求仍在生效**。

**公开集（Table 2）**：MSE-Benchmark 五轮 **52%→80%**，LME-Bench 十轮 **64%→82%**；LME 十轮 collapse rate 本方法 **1%**，MT Forcing 0%。**消融（Table 4）**：ERCE+DMD 从 42% 提到 **55%**、MSE 71%→80%、LME 81%→82%；仅残差扰动 30%、高斯噪声 49%、输入 noising 30%→55%；base 直接 DMD 只到 19% ⇒ 增益来自**训练时暴露自身输出偏差**，不是蒸馏本身。

**用户研究（Table 3）**：`Cons` **89.2% vs 79.7%**；**Table E.7** 给同一 ckpt 跨判官/跨 seed 的读数差，配合 chain-paired CI 与 10,000 次 bootstrap，构成版本回归噪声带的可复用模板。

## 五、局限性

- 是**多轮编辑的可靠性**工作，**不是 I2I 安全改写器**：无风险类目树、无 PORN/VULG / L2_30、无误杀率 5.2% / 漏过率 3.42%，也不测 NSFW 编辑指令改写与「能改则不拒」的处置分支。
- 不回答线上链路的三项工程归因（审核超时 2.5s→3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS），无 shadow / bypass 双通道命中率与失败率 / 超时预算、无 canary probing / scheduled sentinel tagging。
- 判官与 seed 协议的方向反转说明结论**只在特定运行态配置内成立**；无 fp8/fp4、TTFT/TPOT、容量规划与压测—线上口径对齐。

## 六、复现指南

1. 抄 **MTER-Bench 的「仍生效要求」ledger 与 SR_k 累积成功率**，给多轮改写设计**状态对齐验收**：把「改写替换当前轮 / 完整上下文 / 历史敏感内容保留或清除」做成三臂，逐轮报 `IF`（当前轮遵循）、`Cons`（历史要求保持）、`SR_k`（整链生效），禁止用单轮遵循率冒充链路生效。
2. 抄 **IF 100% vs 99% 而 retention 80% vs 61%** 给「**部件合格 ≠ 链路生效**」再加一层实证：决策层是否消费改写与图审输出、原始指令与改写指令冲突时的遵循优先级，都要按轮次打点；对应**改写强度分级**与状态位、阶段边界、作用域闭包。
3. 抄 **per-turn seed 反转排序（0%→48% / 29%→42%）**、**判官换成 Gemini 3.8 Flash 全判崩坏**、**来源图分层方向不一致** 给**运行态配置指纹 / 跨评测集泛化缺口 / 严重退化 ckpt 根因留痕**：版本回归表必须登记 seed 协议、判官版本、来源分层，否则 1126/1130 式退化无法定位。
4. 抄 **chain-paired CI + 10,000 bootstrap + exact McNemar** 给线上-旁路双通道一致性验证：旁路命中率 0.84% / 失败率 7.69% / 现网超时 500ms 下，按链配对而非按请求配对计算消险率差的置信区间，避免把 93%+ vs 45% 的 30~40pp 差额误记到模型能力账上。
"""


DOCS[("t2t", "2612.13786_skewguard_lineage_silent_feature_inconsistency")] = r"""# SkewGuard：错误变换让服务照常运行——用血缘定位静默失效，未记录的值要重放原始快照与状态

> **arXiv**: 2612.13786 | https://arxiv.org/abs/2612.13786 | 2026-12-10 公告（6 页）
> **机构**: **Google LLC**（Mountain View；Lu Yi / Kainan Zhou / Janet Sung）+ **Sony Corporation of America** + **Fortinet, Inc.** + **Intuit Inc.**
> **模态**: 方法论迁移（pipeline fault localization / data provenance / software reliability） | **主线**: (1) 改写指令生效性 / 链路归因 · 版本迁移回归 / config drift / 端上打标常态化校验 · 执行环境治理

---

## 一、背景与问题

一个**错误的特征变换**可以让预测服务照常运行，错误却穿过一串**本身完全正确**的算子往下传播。报错日志不会响、监控不会掉、下游指标可能只是轻微偏移——这是典型的 **silent failure / fail-open**。

对本项目的映射几乎是逐字的：本周已收口 **11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属**版本迁移回归 / 配置漂移**而非模型能力问题；此前定位的三项工程归因（审核超时 5s→**2.5s**、新链路未完整接入安全改写协议、agent_server 传**公网图片地址**模型服务读不到）也都是「服务在跑、策略没生效」。用户要求给出 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging（定时打标）** 这类常态化校验方法，以及 **serving 配置指纹 / 线上-旁路命中分布一致性 + 失败率/超时预算**双通道验证。SkewGuard 给的是**最小可执行的证据链**。

## 二、核心方法

1. **血缘排序**：把每个算子的**声明依赖**与**出现偏差的最终特征列**取交集排序，得到最可能引入偏差的候选算子序列；不靠残差大小排序（残差排序看不到「正确算子传错值」）。
2. **忠实服务重放（faithful serving replay）**：候选算子要在**其真实 serving 输入**上与可信参考比对。**未记录的值**必须在**部署代码的原始 raw snapshot 与 state** 上重放才能得到；证据不可用时该 check **保持 unverified**，而不是判通过。
3. **计数口径**：把中间数组与共享快照作为未压缩 payload 分开计数，索引、压缩、去重、元数据与生产批处理不计入；在**固定两个 predictor** 上评估预测影响，验证与测试共用同一张图和同一组 mutations。

## 三、技术细节

- **150 个受控场景**：单故障、双故障、普通与 missing-input 对照；由 3 或 12 条排列项定义嵌套暴露，两个层级各 6 个故障 ⇒ **120 个单故障**，10 个 ordinary + 10 个 missing-input control 共 20 个，再加窗口 / 双故障配置。
- **四个基线**：topological scanning **17.17**、lineage-topological scanning **16.17**、residual-ranked verification **15.29**、SkewGuard **13.33**、first-divergence verification（全日志）**11.00**（budget ten 的平均总执行数）。
- **日志开销**：SkewGuard 的稀疏日志与完整日志的未压缩 payload 分别计数，共享 **147,648-byte 输入快照**另计；全日志对照 **307,776** 字节量级 ⇒ 可观测性本身有成本上界，需与超时预算同报。

## 四、实验与结果

**主结果**：**4 次允许 check 就验证全部 120 个单故障根因**，residual-ranked 与 lineage-topological scanning 各 **100**；budget ten 下 SkewGuard 平均总执行 **13.33**，比 residual-ranked 少 **12.8%**、比 lineage-topological scanning 少 **17.5%**（全日志 first-divergence 11.00 最低，但需要完整日志这一**更强证据假设**）。

**边界**：**没有任何双故障案例能在 4 次 check 内被完整定位**；排序在稀疏日志下减少单故障的定位工作量，但对**被测试故障对**的完整诊断没有低预算优势 ⇒ 组合层失效（两个配置同时漂移）不能靠单故障门禁外推，必须给双通道/组合层单独验收单位。

**最该抄的一句**：「**a check remains unverified when that evidence is unavailable**」——证据缺失记「未验证」，绝不记「通过」；这直接对应监控看板登录态失效时**不得补估计值**，也对应「线上 2 个请求进模型」这类稀疏证据下不得下生效结论。

## 五、局限性

- 是**预测流水线的特征一致性**工作，不是内容安全护栏：无风险类目树、无 PORN/VULG / L2_30、无语义保真 / over-refusal / 误杀率与漏过率口径。
- 单一电力需求序列、两个固定 predictor、验证与测试共用图和 mutations ⇒ 适用范围需显式声明；只测 150 个受控注入，无真实线上漂移分布、无自适应攻击、无用户体感。
- 不测改写文本是否进入生图通路、原始指令与改写指令冲突时的遵循优先级，也无 fp8/fp4 / TTFT/TPOT / 容量压测与灰度放量口径。

## 六、复现指南

1. 抄 **「声明依赖 × 偏差列」血缘排序 + 真实 serving 输入上比对可信参考** 给**链路归因三环节打点**：把「用户输入 / 改写结果 / 生图结果」三环节拦截率逐段与声明依赖对齐，先查**决策层是否消费**改写与图审输出，再查 **rewrite prompt delivery / instruction adherence / prompt routing / pipeline integration**，最后查**处置分支冲突**（输出被打击与进入改写同时命中时走了打击）。
2. 抄 **faithful serving replay（原始 raw snapshot 与 state）+ unverified 而非 pass** 给**端上生效常态化校验**：对齐 deepops 定时打标机制，给每次 sentinel 打标登记 serving 配置指纹（版本 / 超时阈值 / 协议版本 / 灰度比例 / 图片地址形态），证据缺失即判 unverified 并告警；这正是 11-24 迁移回归该有的 **release-time guardrail regression gate**。
3. 抄 **120 单故障 4 check 全定位 / 双故障 4 check 全不完整** 给**组合层生效指标**：现网 vs 旁路 93%+ vs 45% 的差额要做**单因子与双因子**两层排查，禁止把单故障门禁的通过外推成组合生效；与「部件合格 ≠ 链路生效」直接接续。
4. 抄 **13.33 / 15.29 / 11.00 与 12.8% / 17.5%** 给**失败率/超时预算**双通道验证设计：旁路 P99 660ms、均耗 350ms、失败率 7.69%、现网超时 600ms→500ms（信安侧 400ms）、改写需约 2s 加 1s 兜底（建议 3s）下，把「打标与重放」的可观测成本计入端到端约 14s 的预算，并与命中率 0.84% / 改写放量 1/10 一起报。
"""


DOCS[("t2t", "2612.15840_preserving_classifiers_encoder_updates")] = r"""# 换编码器后不重训分类器：无标签迁移只能界住变化幅度，方向必须靠分歧集上的标签

> **arXiv**: 2612.15840 | https://arxiv.org/abs/2612.15840 | 2026-12-11 公告（19 页）
> **机构**: **University of California, San Diego**（Rahath Malladi / Rajesh K. Gupta / Tauhidur Rahman）
> **模态**: 方法论迁移（model update / no-regression verdict / label-free diagnostics） | **主线**: (1) 版本迁移回归与端上策略生效常态化校验 · (5) 推全门禁 / 不劣化验收 / 版本级全域退化检出 · (3) 量化与跨硬件迁移不劣化验证

---

## 一、背景与问题

**嵌入模型**与**依赖它的分类器**常按不同节奏更新：替换编码器后旧分类器读不懂新坐标；重拟合又需要标签，而标签可能已不可得或重新采集昂贵。若切换期两个编码器都在，可用**同一批无标签输入**在两侧各嵌一次，用配对 embedding 迁移旧分类器。

对本项目的映射：这正是 **11-24 切 agent_server 版本迁移丢改写协议 / 超时逻辑**那类**迁移回归**的抽象形态，也是 **P800→PRO5000/H20 切卡前后 SLA 不劣化**、**H20 与 PRO5000 镜像版本不兼容**、**量化后安全率与分层 F1 漂移**所需的「不劣化判据」母题。作者给了一条极硬的理论边界：**无标签数据不能识别迁移后的准确率**（Proposition 4）——只看一致性/分歧率，可以界住变化幅度，但**不知道是变好还是变坏**。这直接给「定时打标 / sentinel tagging」划出验收单位：**打标若不带标签，就不能当不劣化证书**。

## 二、核心方法

1. **线性判据**：设 `S = row(X0)` 为原配对 embedding 的张成空间；对 `S` 上的线性更新，**存储的分数可被精确复原，当且仅当它们在「更新所塌缩的方向」上为常数** ⇒ 给出作用域闭包式的充要条件，而非经验相似度量。
2. **三种迁移估计**：Procrustes transport、direct score regression（配对均值中心化分数）、kernel regression（更准但要保留配对 embedding）；并证 direct regression 在匹配的 centering / offsets / effective penalties 下与 **backward ridge composition** 给同一个分类器。
3. **可识别性定理**：`|Acc(h1) − Acc(h0)| ≤ Pr[h1(x) ≠ h0(x)]`，界由某个标签分布达到；用部署分布上的**无标签分歧率**给二项上置信界，可把已知的存储准确率围成一个区间。但 **Theorem 5 / Proposition 4**：三类以上且同意/分歧均有正概率时，存在两个**输入分布、两侧预测、存储准确率完全相同**而迁移准确率不同的联合分布 ⇒ 方向不可识别，需**分歧集上的标签**。
4. **label-free diagnostics**：representability residual、维度 cutoff、AUROC 式诊断（Table 12 明写在新编码器上比开发它的编码器差）。

## 三、技术细节

- **Table 3/4**：编码器变体与公开权重标识（pooled embedding 宽度）、图像集合与样本数（四个不相交子集）；**276 个 updates** 有足够配对覆盖完整预算，**168 个第一数据集组 updates** 做 representability test、其中 **141 个**超过维度 cutoff 且 residual 超容差；**Table 10** 按相关 update lineage 分组（把依赖观测归组）。
- **Table 5** 给可调方法的候选网格；**Table 9** 固定配对预算下改变 fitting-pair 分布；**Table 12** 给非线性分类器、文本编码器与无标签诊断的描述性结果。
- **Table 6/7/8/11** 依次为配对准确率差、等样本数下准确率/一致性/差、representability 通过/失败计数、受控线性更新的 score regression 相对误差。

## 四、实验与结果

**主结果**：direct score regression 相对 Procrustes transport 平均准确率提升 **0.0573**（**95% 区间 [0.0294, 0.0832]**），且同时提升准确率与部署评分下的一致性（Table 1）；kernel regression 再提升，代价是保留配对 embedding。**改变 fitting pairs 的分布**会在「存储分数被很好表示」的情况下**仍降低准确率** ⇒ 分数保真 ≠ 部署分布保真。

**最该抄的一句**：部署分布上「**disagreement between the fixed classifiers bounds the magnitude of the accuracy change. Its sign generally depends on the labels where the classifiers disagree**」。即：**分歧率给幅度证书，方向必须靠分歧集上的标签**；配合 `|ΔAcc| ≤ Pr[h1≠h0]` 与二项上置信界，构成可计算的 no-regression interval。

**Table 12 的补充**：无标签诊断的 AUROC 在**新编码器上低于开发时的编码器** ⇒ 连「诊断器本身」也有跨版本漂移，需登记版本与适用分布，与 12-10 第十层「测量仪器档案」、12-11 第十一层「运行态配置」接续。

## 五、局限性

- 是**线性分类器 / 编码器更新**的理论与实证，不是内容安全护栏：无风险类目树、无 PORN/VULG / L2_30、无误杀率 5.2% / 漏过率 3.42%、无 over-refusal / 帮助性体感。
- 结论依赖「切换期两侧编码器都可得」「部署输入可无标签采样」；对**策略协议整体丢失**（不是权重换了而是调用没发生）不直接适用，需与 SkewGuard 式血缘/重放证据链配合。
- 无 fp8/fp4 量化实验、TTFT/TPOT、shadow / bypass 双通道、灰度放量、容量压测口径；95% 区间来自特定视觉 benchmark 与 update lineage，不能外推到线上风险类目。

## 六、复现指南

1. 抄 **`|ΔAcc| ≤ Pr[h1≠h0]` + 分歧集标签决定符号（Proposition 4 / Theorem 5）** 给**端上生效常态化校验的验收单位**：deepops 定时打标若只产「两侧是否有调用、命中是否一致」，只能界幅度；必须在分歧 case 上补人工/高准判官标签才能签不劣化结论，对应线上-旁路命中分布一致性 + 失败率/超时预算双通道设计。
2. 抄 **11-24 版本迁移回归**的抽象检查表：协议版本 / 超时阈值 / 服务组实例 / 图片地址形态四项进 serving 配置指纹；新版本与旧版本在**同一批无标签线上输入**上并跑，登记分歧率与 95% 上置信界，再对分歧集抽样送标；禁止把「分数被很好表示」当策略生效（本文反例：分布一变准确率仍掉）。
3. 抄 **Table 12 诊断器在新编码器上 AUROC 更低** 给**推全后两周持续监控门禁**：1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41% 与 1130 双向劣化，须先复核监控判官/诊断器自身是否随版本漂移，再谈模型退化；合规口径以官方公告为准。
4. 抄 **276 updates / 168 updates / 141 updates 组成恒定子集 + lineage 分组 + 95% bootstrap** 给**P800→PRO5000/H20 切卡前后 SLA 不劣化与量化不劣化验证**：按卡型 × 类目 × 难度分层报 Δwork vs Δlatency 与安全率 / 分层宏 F1，短输出审核与长输出改写两类分别对齐，禁止只看 Overall 平均。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        path = os.path.join(d, slug + ".md")
        os.makedirs(d, exist_ok=True)
        open(path, "w", encoding="utf-8").write(body)
        print("WROTE", path, len(body))
    print("=== GEN_READS DONE", len(DOCS), "===")
