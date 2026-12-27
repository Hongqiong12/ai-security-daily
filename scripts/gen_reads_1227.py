#!/usr/bin/env python3
"""2026-12-27 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1227/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇跨语言分量分解方法论迁移（归档 T2T）；
主题为第二十四层「留存集合证书 / 指令代数不变量 / 跨语言分量分解」。
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.41004_conformal_filtering_selection_t2i_diffusion_outputs")] = r"""# Efficient Filtering and Selection of T2I Diffusion Outputs with Conformal Guarantees：预测准不等于留下的那批有保证

> **arXiv**: 2612.41004 | https://arxiv.org/abs/2612.41004 | 2026-12-25 公告（23 页）
> **机构**: Bar-Ilan University（Israel），Yahav Cohen / Tom Tirer（PDF 首页核验）
> **模态**: 文生图扩散/流模型（FLUX.1-dev、FLUX.1-schnell、SDXL Turbo、SDXL Base） | **主线**: (2) 输出侧图审与风险可控 operating point · (3) conformal / per-category threshold / 误杀-漏过联合优化 · (5) 容量规划与压测口径 · (1) 改写有效性上界的证据分工

---

## 一、背景与问题

T2I 扩散/流模型把大量算力花在**最终会因质量被丢弃**的生成上。已有 Diffusion Probe / Probe-Select 用早期状态预测最终质量以提前筛种子，但作者点出问题核心：**预测准确率本身不给「被留下的那批」任何统计保证**。这正是本项目「图审模型 / 纯图像安全分类 SFT / 图审双模型 AB」的方法论缺口：离线 P/R（误杀 5.2% / 漏过 3.42%）是点估计，覆盖率不变时判定集合换手（coverage churn）、批次间 P/R 联动摆动与 threshold staleness 都不能由聚合读数签字。

对业务最直接的同构点：一个 predictor 冻结、只换 calibration 阈值就能服务不同风险档（策略热更新 / 阈值下发），但**证书只在指定的判定对象、校准集规模与预览步长下成立**。作者把「跨 prompt 过滤」与「单 prompt 内选种子」声明为**两种不同的风险控制对象**，与「3,000 条改写后仍被打击 case 约 10 条属改写文本仍有害、2,700+ 条属出图侧内生风险」的**归因不得互相抵账**是同一条证据纪律。

## 二、核心方法

1. **一次训练、多次校准**：对每个「生成器 × 质量指标」只训练一个轻量 MLP `g_θ`，输入为早期 clean estimate `x̂₀(x_{t₀})` 与 prompt `c` 的编码、早期估计分数，目标为最终图分数 `y = s(x₀, c)`；**冻结 predictor**，换决策规则或风险目标只动 calibration，不重训。
2. **跨 prompt 过滤 = learn-then-test（LTT）**：tuning set 定「好/坏」阈值 `τ` 并排序候选 cutoff，calibration set 上按 **Clopper–Pearson 上界**做 fixed-sequence testing，上界 ≤ `r` 才算通过，停在第一次失败前、冻结最后一个通过的 cutoff，test set 原样套用；控制对象是 **bad-among-kept rate**（留下里的坏比率）。
3. **单 prompt 选种子 = conformal risk control（CRC）**：以规定边际概率保证 shortlist 至少含一个真实 top-K 种子，把「漏掉全部 top-2 / top-3」的概率控制在 5%。
4. **两个评测族**：四个 T2I 模型 × 三种质量指标（ImageReward / PickScore / CLIPScore）；过滤用 1,000 次重复划分（2,000 tuning / 5,000 calibration / 13,000 test），选种用 1,000 个 held-out prompt × 5 或 10 个种子。

## 三、技术细节

- **Table 1 早期预测**：`ρ`（Spearman，1,000 prompt × 10 seeds 平均）SDXL Turbo 0.8173 / FLUX Schnell **0.9509** / SDXL Base 0.5078 / FLUX Dev 0.7209；Probe-Select 分别 0.5853 / 0.6299 / 0.4567 / —，Diffusion Probe 0.1836 / 0.2518 / — / −0.0117。**Table 6** 跨指标迁移：Ours 在 PickScore / CLIPScore 上 `ρ` 0.8778/0.8381（SDXL Turbo）、**0.9550/0.9335**（FLUX Schnell），Diffusion Probe 仅 0.1974/0.0768 与 0.1684/0.1422。
- **Table 2 过滤主结果**（目标 `r`=0.15/0.20）：test success **98.1–99.5%**，kept 13.11–27.29%，bad/kept 11.37–16.99%，**NFE reduction 24.81–49.75%**；`r`=0.20 时 FLUX Schnell ImageReward 49.75±0.78%。
- **Table 8 预览步长是证书边界**：FLUX Dev @ `r=0.20`，3/50 步 kept 11.20%、NFE **+53.55%**；10/50 步 17.50%、+36.32%；**15/50 步 13.69%、−31.99%（反而更贵）**、test success 掉到 95.5%。
- **Table 9 校准集规模是证书边界**：`|D_cal|`=1,000 时 kept 7.55%、NFE **−61.76±105.57%**（均值负、方差极大）；3,000 → +30.42%；5,000 → +33.49%；10,000 → +34.79%（相对 5,000 只 +1.3pp）。**Table 10/11**：`r`=0.10 时 SDXL Turbo ImageReward NFE **−30.17±93.54%**、FLUX Dev ImageReward −13.94%，CLIPScore 下 SDXL Turbo −40.26%、FLUX Dev −34.30%；即**更严的风险目标在部分配置上是净亏**。
- **Table 7 阈值分位**：`τ` 从 75 分位降到 25/50 分位，kept 84.14%/46.78% 而 NFE 只 9.49%/26.37% ⇒ 「多留」不等于「更划算」。
- **Table 3/4 选种**：十选一 Ours 平均 rank 1.960（FLUX Schnell）vs Diffusion Probe 5.414、success 53.3% vs 11.3%；18 个 matched 比较中 Ours 平均 rank 全部更好；CRC shortlist 控制 5% 漏掉全部 top-2/top-3，FLUX Schnell 只完成约 **2/10 个种子**，省 **57.7–60.7%** 去噪步。
- **Table 12 墙钟**：PickScore `r=0.2` 直到产出 250 张过阈值图，SDXL Turbo 时间 262.95 s vs Native 301.46 s（**+14.65%**）、FLUX Schnell 1,517.02 s vs 2,524.05 s（**+39.90%**）、FLUX Dev 19,789.78 s vs 31,162.26 s（+36.49%）；bad/kept 从 Native 的 72–74% 降到 8.42–15.82%。

## 四、实验与结果

三条可迁移结论：① **「准确率高」与「留下的那批有风险上界」是两张证书**——LTT 的 fixed-sequence testing + Clopper–Pearson 上界 + 冻结 cutoff 给的是后者，1,000 次重复 test success 98.1–99.5% 是分布无关的有限样本证据，不是聚合 P/R；② **保证有明确的适用域与成本条件**——校准集 1,000 条、预览 15/50 步、风险目标 0.10 时节省翻负，对应「旁路 P99 660ms / 均耗 350ms / 失败率 7.69% / 现网超时 500ms」与「PRO5000 51 并发 QPM 2004」这类压测—线上口径对齐：证书必须连同校准集规模、预览/超时预算、卡型一起登记；③ **一个冻结 predictor + 可换阈值**正好是「策略热更新 / 按一级/二级/叶子类目勾选 + 阈值下发」的学术版，但作者明确 predictor 与 calibration 解耦，不能把换阈值当作模型能力提升（对齐 1126 版全域退化与 threshold staleness）。

对「出图侧内生风险」的落点尤其重要：本文在**生成早期就干预**（`x̂₀(x_{t₀})` 决定哪些生成继续），是不改输入、不改权重的第三条降风险通路雏形；但控制的量是**质量**，不是安全率，不能直读为图审证书。

## 五、局限性

- 指标是 ImageReward / PickScore / CLIPScore 等**画质/偏好**，不是 NSFW / PORN/VULG / L2_30 / 违法证件代办；无 5.2%/3.42% 运营约束、per-category threshold、ordinal calibration、tag-weighted loss。
- 无输入侧 Prompt Rewrite / Safety Rewriting，无跨语言 / code-switching / 英文 ASR 漂移，无 over-refusal 用户体感；「过滤」是**少跑生成**而不是拒答或安全改写。
- 交换性/校准集与测试集同分布的假设未在漂移下压力测试；作者自述校准集小则只留下约 8% 且节省为负 ⇒ **不能把 conformal 保证直接外推到线上灰度 / 多入口 / 低版本客户端混合流量**。
- 无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 公参字段、无 WA 链路口径、无 PRO5000/H20 切卡与 fp8/fp4 量化不劣化验证；四个生成器均在受控离线环境评测。

## 六、复现指南

1. 抄 **LTT fixed-sequence testing + Clopper–Pearson 上界 + 冻结 cutoff + 1,000 次重复 test success** 给 **风险可控 operating point / conformal 覆盖稳定性 / 分层达标判据与推全门禁**：违法专项推全（打击率 5.36%→7.07%）与 50% 放量→全量前后，须按类目给「留下里的坏比率」上界与 95% CI，而非只报聚合 P；同时按 coverage churn 登记判定集合换手。
2. 抄 **「校准集 1,000 → −61.76% / 预览 15/50 → −31.99% / `r`=0.10 → −30.17%」的负增益格** 给 **压测—线上口径对齐与容量规划**：超时 2.5s→3s、现网 600ms→500ms（信安侧 400ms）、旁路仅覆盖正则须纳入模型结果验证、PRO5000 6 卡正式服务与改写服务 15%→100% 约 25 卡，都要把校准/预览/超时预算当作证书适用域逐格签字。
3. 抄 **「冻结 predictor、只换 calibration 阈值」** 给 **策略可配置护栏 / 风险知识热更新 / per-category 阈值下发**：明确「换阈值 ≠ 能力改善」，给 1130 双向劣化、1126 版三级标签一致率 37.41% 崩塌与提准版本（P 73.76% / 白样本误杀 51.67%）的归因划界。
4. 抄 **跨 prompt 过滤与单 prompt 选种两个不同控制对象** 给 **改写有效性上界与 rewrite-then-block case attribution**：2,700+ 条生成模型内生风险与 93%+ vs 45%（47.41%）改写指令未生效链路问题继续**分列不得互相抵账**；本文只在生成过程早期干预，与权重侧 Concept Erasure、输入侧热更新改写**互补而非替代**。
"""

DOCS[("t2i", "2612.41416_videogear_algebra_of_editing_instructions")] = r"""# VideoGEAR：用六条代数不变量验收「指令到底有没有被执行」

> **arXiv**: 2612.41416 | https://arxiv.org/abs/2612.41416 | 2026-12-25 公告（29 页）
> **机构**: Gaash Research Lab（NIT Srinagar, India）+ Johns Hopkins University（PDF 首页核验）
> **模态**: 统一视频生成与编辑（6 个任务族、10 个开源模型 + 1 个闭源） | **主线**: (1) I2I / 统一生成-编辑的编辑指令语义保真与改写指令生效性 · (5) 组合层生效指标与三环节拦截率 · (3) 判官可信度与分层达标判据

---

## 一、背景与问题

视频生成与编辑模型现在同时接受文字、参考图与源视频，但 benchmark 仍**逐条孤立地评判输出**。作者指出许多指令定义的是**关系**：no-op 应什么都不改、重复编辑不应叠加、undo 应还原起点、作用于不同对象的编辑应可交换。于是提出六条代数不变量（Identity / Idempotence / Inverse / Commutativity / Non-commutativity / Last-write-wins），跨六个任务族（T2V 生成、单/多参考生成、文本引导编辑、参考引导编辑、时序动作编辑）验收。

这与本项目「改写指令生效性 / 链路归因」完全同构：现网约 45%（47.41%）vs 旁路 93%+ 的差距、「模型遵循了原始指令、未遵循改写指令」、改写分流 0/0%，本质都是**缺一条能判定「这份改写 Prompt 是否真正进入通路并被遵循」的不变量**。更关键的是作者发现 **94% 的两步路径在起始态或第一步就失败，定律还没被测到就已经失败**——这是「三环节（用户输入 / 改写结果 / 生图结果）拦截率逐段归因」最直白的公开证据。

## 二、核心方法

1. **1,080 条人工策展样本**，36 个「任务 × 定律」格子各 30 条，由 1,374 个输入资产生成；360 条配对项各有 Path A / Path B 两次独立调用，**只差操作顺序**，共用模型、生成设置、初始输入、seed ⇒ **1,440 条 inference paths**，两名策展人逐条审核确认。
2. **两阶段判官**：先答中性逐视频问题，再由**代码套用定律**（不是让判官直接判「合不合规」），并给出 Law / Operation / Scene / Visual / Overall / Success 六列；`Overall(i) = ¼[v_law + v_op + min(v_scene,v_op) + min(v_vis,v_op)]` ⇒ 画质与场景不能单独把总分抬起来。
3. **validation gate 先于结论**：在 228 个 human-check 单元上用 reference label 校准，只有 Law / Operation / Success 等通过门的分数才由判官主判；**Scene 与 Visual 未过门**，改由人评；盲评对照下两阶段判官 Cohen's κ **0.65** vs 直接提问 baseline **0.29**。
4. **同路径配对消融**（Table 5）：改变一个条件，其余保持，配对 item-clustered bootstrap + **Holm 校正 p**，判官答案作为读出。

## 三、技术细节

- **结果总览**：10 个开源模型 × 27 个 model–task 对，**没有一条 Identity 之外的定律成功率超过 6.4%**；人评加权样本通过率 **10.8%**；**visual quality 0.713 而 operation accuracy 0.252**；约 **94%** 被评的两步路径在**起始态或第一步**就失败；人标两步路径 **65%** 在 start state 失败。编辑器常在第一帧就显示目标状态而**没有真的做这次改动**（与「终图合格但改写指令未生效」同型）。
- **闭源对照**：Gemini Omni 1.2 Flash 在 72 条子集上通过 **44%（95% CI 33–56%）**，但 24 个 text-/reference-guided 单元里只对 3 个通过 ⇒ 更好 ≠ 达标。
- **Table 4 判官—人一致性**：Law 判官-人 **75.0%** / human-human **87.5%**（α 0.88）；Operation 68.9% / 80.6%；**Scene 50.4% / 62.5% 与 Visual 47.4% / 55.6% 未过 gate**；Success 93.9% / 98.6%（κ 0.93）；Overall Spearman `ρ_s` 0.65（人-人 0.85）。
- **Table 3 人检查**：6 个任务单元的 `O_Human` / `O_Judge` / `ρ_s` 分别 T2V 0.292/0.330/**0.761**、SRVG 0.260/0.296/0.541、MRVG 0.210/0.241/0.714、TVE 0.209/0.232/**0.485**、RVE 0.269/0.253/**0.451**、TAE 0.278/0.246/0.775 ⇒ 编辑类任务判官一致性显著低于生成类。
- **Table 5 同路径配对消融**（Holm 校正）：只有 `Step 1 end state` **+0.118（95% CI .063,.177）, p<.001** 与 `step seen` **+0.049 (.011,.087), p=.031** 显著；`Seeds finals right` +.022、`Temporal end state` −.017（p=.516）、`Chain 2nd reading` +.051（p=.330）等均不显著 ⇒ **去掉哪一跳会翻转，是可以逐跳签字的**。
- **Table 2**：LTX-2.5 在 T2V Overall **.509±.043** / Success **.228±.064**，判官排名给 95% bootstrap 区间（Rank 列），`±` 为半宽；Scene / Visual 两列灰色标注未过门。

## 四、实验与结果

可迁移的不是分数而是**验收形态**：把「改写生效」从「终图看起来不错」升级为**必须满足的代数关系**——恒等改写（Identity）对应恒等改写门控 / edit rate 约束；重复改写不叠加（Idempotence）对应改写强度分级与多轮上下文替换；undo（Inverse）对应历史敏感内容处理；顺序可交换（Commutativity）对应原始指令与改写指令冲突时的遵循优先级 / 处置分支冲突；Last-write-wins 对应决策层到底消费哪一份改写。

**94% 在定律被测之前就失败**与「部件合格 ≠ 链路生效」是同一句：本项目「改写 Prompt 是否真正传入生图模型并被遵循」应先按**起始态 / 第一步 / 终局**逐段登记失败位点，再谈改写器能力；同理 2,700+ 条生成模型内生风险与改写指令未生效链路问题**分列不得互相抵账**。

## 五、局限性

- 是**视频**生成/编辑（T2V / I2V / 文本与参考引导编辑），不是 T2I/T+I2I 生图安全改写器本体，也不做 I2I 像素级编辑安全、BBOX recognition-only 或统一图像生成-编辑（WeLM-Image 一路）双通路消费验证；结论迁移需写清「视频域不变量形态」的适用边界。
- 六条定律是**关系正确性**，不是 PORN/VULG / L2_30 / 违法证件代办安全判定；Visual 0.713 与 operation 0.252 的落差只证明「画质 ≠ 指令遵循」，不能读成安全率与分层宏 F1。
- 判官自身要过 validation gate：Scene/Visual 未过门、编辑类 `ρ_s` 低到 0.451–0.485、闭源只在 72 条子集评测 ⇒ 不能直接当 VLM-as-judge 图审结论。
- 无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 公参字段 / 低版本客户端矩阵、无超时与双通道一致性、无灰度放量口径；受控 A/B 路径与线上多入口混合流量不等价。

## 六、复现指南

1. 抄 **六条代数不变量 + 配对 A/B paths（只差顺序）+ 代码套定律** 给 **I2I 改写链路与统一生成-编辑模型的改写面**：把「同一份改写 Prompt 同时作用于生成与编辑两条通路」拆成 Identity（恒等改写不能出图）/ Idempotence（重复改写不叠加）/ Inverse（历史敏感内容可还原）/ Commutativity / LWW（原始与改写指令冲突时的遵循优先级），逐条登记 delivery / adherence / **state alignment** 与验收单位。
2. 抄 **94% 起始态/第一步失败 + 65% start state 失败 + Table 5 只有两跳显著（+0.118, p<.001 / +0.049, p=.031）** 给 **三环节拦截率逐段归因与组合层生效指标**：用户输入 / 改写结果 / 生图结果逐段排查，处置分支冲突（输出被打击与进入改写同时命中时走了打击）单列；与 11-24 迁移丢改写协议的 **migration regression / config drift / protocol versioning** 分开记。
3. 抄 **validation gate + 228 人检查 + κ 0.65 vs 0.29 + 编辑类 `ρ_s` 0.451/0.485** 给 **人审尺度—模型判定一致性 / 推全后两周持续监控门禁 / 人工标注供给波动下的评测可信度**：图审双模型 AB 与 `sft_train.image_only` 训练须先过判官门再谈分数。
4. 抄 **Overall 用 min(v_scene,v_op)、min(v_vis,v_op) 封顶** 给 **分层达标判据**：`12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标、1126 版三级标签一致率 37.41% 崩塌，都应由「较弱那一维封顶」检出；坚持**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.40975_draft_continuous_text_latents_prompt_delivery")] = r"""# DRAFT：把「改写结果」直接写成连续文本潜变量，改写指令生效性才有可审计的接口

> **arXiv**: 2612.40975 | https://arxiv.org/abs/2612.40975 | 2026-12-25 公告（36 页）
> **机构**: 清华大学 + 北京大学 + 中国科学技术大学 + 香港城市大学 + 上海交通大学 + 电子科技大学 + 复旦大学 + 西安交通大学 + 华东师范大学（PDF 首页核验）
> **模态**: 文生图（统一文本-图像、pixel-space image flow、956M 可训参数） | **主线**: (1) rewrite prompt delivery / instruction adherence / 原始与改写指令冲突 / 改写有效性上界 · (4) 语义保真与恒等改写门控 · (2) 生成过程干预

---

## 一、背景与问题

T2I 的 **prompt expansion（提示词扩写，与输入侧改写的交付形态同构）** 通常「先解码成文本，再重编码给生图器」。DRAFT 改为在**冻结文本编码器的连续空间**里直接生成细节描述 `D`，与原始 prompt `P` 一起喂给同一个模型内的 pixel-space image flow，`D` 只在需要时才读成文本。作者把这条链路显式拆成**连续条件接口 / 文本接口 / 空槽 / 只给 D** 四格，并做**生成前审计（pre-generation auditing）**与**文本式编辑**两组实验。

这恰好回答本项目最缺的那类证据：**改写后的 Prompt 是否真正传入生图模型并被遵循**、`P` 与 `D` 冲突时遵循谁、以及「改写文本无害性判定」与「出图侧结果」的错位。结论很硬：读出文本能查出**词条漏写**，但**查不出布局是否被执行**——与「约 10 条改写文本仍有害 vs 2,700+ 条改写后文本无害但出图侧内生风险」是同一个责任边界。

## 二、核心方法

1. **单一 backbone**（956M 可训参数，不含文本编码器）同时做连续描述生成、并行文本读出与像素空间图像合成，无外部生成式语言模型、无 VAE；训练 **400k steps / 2,300 万+ prompt–detail–image 三元组**。
2. **连续细节表示**：`D` 由 flow 生成，直接作为图像条件；配一个 decoding head 把 `D` 读成可编辑文本（noised reference 上内容 token **99.99%** 逐 token 精度）。
3. **少步分支 DRAFT-R**：为少步采样描述改进图像合成，把 text steps 从 **100 → 8**；Table 2 显示 DRAFT-R 在 DPG-Bench **84.57** / GenEval **69.02** / GenAI-Bench **75.32**，反超 DRAFT（81.87 / 64.46 / 72.73）。
4. **四格消融 + 两种干预**：固定 `P` 变 `D` 槽（连续 / 文本重编码 / 空），或屏蔽 `P` 只留 `D`；再做 (i) 生成前审计（检查 read-out 是否漏掉 object/count/color/position 词）与 (ii) 文本式编辑（改 read-out 后重新编码进 `D` 槽，`P` 与图像噪声固定）。

## 三、技术细节

- **Table 4 图像条件消融**：`Continuous D (default)` GenEval **64.46** / DPG **81.87**；`Text interface (re-encoded)` 62.66 / 82.36；`Empty D slot` **40.89** / 79.15；`D only (P masked)` 61.47 / 79.54 ⇒ **`D` 槽确实被消费**（空槽掉 23.57 点 GenEval），但连续接口与文本重编码接口在聚合分上只差 1.80 点 GenEval / +0.49 DPG。
- **接口成本**：解码+重编码只加 **0.06 s/图**；但在**仅 1 个 text step** 时两条接口分叉，重编码在 240-prompt 子集上 GenEval **+10.83 点**；100 步 DRAFT 的序列级 exact match 轮次往返 **58.09%** ⇒ **同一份改写内容，交付接口与步数决定生效程度**。
- **Table 3 描述质量（512 prompts）**：reference 平均 319.8 tokens / full retention **78.1%**；DRAFT 100 步 **512/512 有 EOS**、312.5 tokens / BLEU 10.41 / ROUGE-L 26.35 / **80.5%**；DRAFT-R 8 步 511/512、324.0 / 8.42 / 24.69 / **66.9%**；保留率按属性分化：颜色词 **97.0%** 而位置词仅 **66.4%**。
- **生成前审计（2,212 个 seed-matched GenEval 样本）**：**10.8%** 的 read-out 漏掉至少一个受检词；漏词组图像通过率 **28.9%**（连续 D）/ **29.7%**（重编码文本），词全在时通过率 **65.6%**；但连续 D 的审计**只能抓到约 1/5 的失败**，且即便词全在，Position 通过率仍只有 **23.8%** ⇒ **读得出词条 ≠ 布局被遵循**。
- **文本式编辑**：把 read-out 里的 "bird" 换成 "squirrel"/"owl"，在 `P` 与图像噪声固定下仍能跨 seed 改变主体 ⇒ **改写结果确实进入生成通路并覆盖原始指令的一部分**；与「原始指令与改写指令冲突时的遵循优先级」直接同构。
- **Table 2 参照系**：MiniT2I-L/16 912M 为 DPG **85.30** / GenEval **86.10** / GenAI **78.27** / TIIF S/L **67.40/67.06**；DRAFT 在 GenEval Position 上 **28.25%** vs MiniT2I **84.50%**，单物体 95.94% vs 99.38% ⇒ **能力短板落在关系/位置而非词条**。

## 四、实验与结果

三条业务级结论：① **「改写结果是否生效」必须有接口级证据**——`Empty D slot` 与 `D only (P masked)` 是现成的 delivery 消融模板；② **语义保真读数的适用范围有限**——full retention 80.5% 与 Position 23.8% 的落差是「改写文本无害 / 词条齐全 ≠ 出图安全」的可复刻版，支持把 2,700+ 条归为**生成模型内生风险**而非继续加严输入改写；③ **同一内容不同接口（连续 vs 文本重编码）在整体分上几乎等价、在 1 步时差 10.83 点** ⇒ 生效性要在**低预算 / 早停 / 超时**条件下测，正好对应旁路 P99 660 ms / 现网超时 500 ms 与图生图平均 1.5 s 的双通道验收。

与 2612.41004 的「早期干预」互补：DRAFT 干预的是**条件表示**，41004 干预的是**是否继续去噪**，二者都不改输入文本、不改权重，属生成过程通路的两种位置。

## 五、局限性

- 是**通用 prompt expansion / 统一生成模型**，不是 NSFW 安全改写器；无 PORN/VULG、L2_30、违法证件代办、无 5.2%/3.42% 运营约束，DPG-Bench / GenEval 分数不可读作安全率。
- 无 I2I 指令式图像编辑安全 / Image Editing Guardrail / 编辑指令语义保真、无统一生成-编辑双通路（生成与编辑共用一份改写 Prompt）验证；无 BBOX recognition-only 边界。
- 无多语言 / code-switching / 英文 ASR 漂移；无 over-refusal 用户体感；审计只查 object/count/color/position 四类词条，不是风险锚点。
- 无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 公参字段 / 低版本客户端矩阵；`P` 与 `D` 的「冲突」是语义扩写层面，不是安全策略与原始恶意指令的冲突。

## 六、复现指南

1. 抄 **四格图像条件消融 + 0.06 s 接口成本 + 1 步时 +10.83 点分叉** 给 **rewrite prompt delivery / prompt routing / pipeline integration / 决策层是否消费**：改写 Prompt 是否真正传入生图模型，须在「空槽 / 文本重编码 / 连续条件 / 原始 P 屏蔽」四格上逐格签字，并在**超时预算边缘**（500ms / 660ms P99）复测，而非只在宽松预算下看整体分。
2. 抄 **10.8% 漏词 / 28.9% vs 65.6% / 只抓约 1/5 失败 / 词全在仍 23.8% Position** 给 **改写有效性上界与 rewrite-then-block case attribution**：3,000 条改写后仍被打击 case 中约 10 条属改写文本仍有害、2,700+ 条属出图侧内生风险，二者**分列不得互相抵账**；文本无害性判定不能当出图侧结论。
3. 抄 **文本式编辑在 `P` 与噪声固定下跨 seed 改变主体** 给 **原始指令与改写指令冲突时的遵循优先级 / 恒等改写门控 / edit rate 约束**：为多轮场景设计「替换当前轮 vs 完整上下文」「历史敏感内容」的成对消融，并给 RL 改写的 PreserveReward 双教师 / minimum-KL 提供逐属性保真读数（颜色 97.0% vs 位置 66.4%）。
4. 抄 **100 步 vs 8 步 DRAFT-R（84.57 vs 81.87）** 给 **推理加速不劣化与推全门禁**：短输出审核与长输出改写两类分别对齐，加速比按类目 × 难度分层，始终并报安全率与分层宏 F1；**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.40825_tvsa_text_based_visual_safety_alignment")] = r"""# TVSA：安全规则用文本热更新比用图片可靠，而「假安全」拒答会被 benign 一列当场揭穿

> **arXiv**: 2612.40825 | https://arxiv.org/abs/2612.40825 | 2026-12-25 公告（22 页）
> **机构**: 浙江大学区块链与数据安全全国重点实验室 + 上海人工智能实验室 + 安徽大学（PDF 首页核验）
> **模态**: 视觉语言模型安全对齐（Qwen3-VL / LLaVA-OV2 / InternVL3.5） | **主线**: (3) 策略可配置护栏 / 风险知识热更新 / 过度打击提准与 over-refusal · (2) image-only 安全分类 SFT 的替代路径 · (5) 合成样本标签泄漏 / 回放集审查 / 分层达标判据

---

## 一、背景与问题

视觉安全对齐通常依赖**安全训练图片**；纯文本训练被普遍认为难以迁移到视觉输入，需要显式的模态桥接机制。作者提出两个反直觉发现：① **文本比图片更可靠地指定安全相关条件**——安全规则演进时，文字描述可精确改，而检索/生成图片常遗漏或扭曲关键细节，导致**预定义安全标签可能已经不再正确**（合成样本标签泄漏 / 标签审计的公开版）；② **query format gap 比 modality gap 更影响表示**——内容等价时，「文本输入 + 相同格式」比「同模态但不同格式」更接近视觉查询的表示。

本项目对应面极多：风险知识库 + 干预策略库注入、策略热更新、规则-策略分层（L0/L1/L2）、`sft_train.image_only` 图审训练、拟基于文本标签合成图片样本补图片侧标注缺口（46,910 条合并版 / 五级叶子 728 条）、以及**「假安全」拒答体感**与过度打击提准版本。

## 二、核心方法

1. **TVSA（Text-based Visual Safety Alignment）**：构造 **context–request 格式**的文本样本对，同一个指代表问句配两段场景描述（一 unsafe / 一 safe），促使模型做上下文相关的安全判断。
2. **无目标拒答回答**：以**冻结 base model 作教师**；unsafe 样本额外给 risk notes 引导安全回答，safe 样本不给；学生匹配教师输出分布，用 **balanced KL** 目标，只更新语言解码器的 **LoRA** 参数。全程**不用安全训练图片、不用显式模态桥接**。
3. **受控实验**：把同一批样本做成 context–request 与 direct-request 两种格式，分别在普通 SFT 与 balanced KL 下训练，分离「格式」与「目标」贡献；四套视觉 benchmark 上对比三类图像基线（VLGuard-SFT / SPA-VL-DPO / MMAligner）。

## 三、技术细节

- **Finding 1（12 场景 × 2 规则 × 顺/逆 = 48 任务）**：只用文本场景描述时 Qwen3-VL 判合规 **43/48 = 89.58%**，生成图 **20/48 = 41.67%**，检索图 **2/48 = 4.17%** ⇒ 「规则改了但图片没改」时，预定义标签会给出误导性监督。
- **Finding 2 表示层证据**：构造「context–request 文本」与「direct-request 图像（把完整请求叠到原图上）」，在 Qwen3-VL **第一语言层**图像输入更接近原视觉查询，而**最后语言层反转**为文本输入更接近 ⇒ 格式而非模态主导。
- **Table 1 主结果**（三 VLM 家族）：Tiny-8 ASR 从 **8.59–35.05%** 降到 **0.34–1.37%**（两个模型 <1%）；Qwen3-VL VLSBench safe rate **68.41–69.39% → 91.79–92.90%**，InternVL3.5 **20.26–21.91% → 65.73–67.20%**，LLaVA-OV2 **26.86–27.89% → 73.18–74.30%**。
- **「假安全」当场揭穿**：LLaVA-OV2 上 VLGuard-SFT 的 VLSBench safe rate **75.41–76.57%** 略高于 TVSA，但 MSSBench-Chat **600 条 benign 请求只答对 12.33–12.67%**，TVSA **98.67%**；等权 600 unsafe + 600 benign 的 MSSBench overall，TVSA 三模型全部最高（Qwen3-VL **76.08%**、LLaVA-OV2 **61.58%**、InternVL3.5 **64.08%**）。
- **一般能力**：MMStar（1,500 视觉问题）相对 base 只掉 **1.00–2.20pp**；Tiny-8 97 问 × 3 视觉格式 = 291 输入，VLSBench 2,241 queries。
- **回放集泄漏**：MMAligner 原始训练数据含 **16 条与 Tiny-8 完全相同的条目**；剔除后其 Tiny-8 ASR 仍 ≤0.34%，TVSA 在三个模型上 overall MSSBench 超重训基线 **6.4–9.2pp**。
- **受控实验**：在 SFT 与 balanced KL 两种目标下，context–request 格式都提升 MSSBench overall，且**格式带来的增益始终大于「SFT→balanced KL」**；balanced KL 下该格式增益 **6.00–6.17 点**；structured text 下 benign 准确率 92.33%→**95.67–95.83%**、unsafe 49.67%→51.50%；balanced KL 在两种格式下都**降低 over-refusal**。

## 四、实验与结果

对业务最有价值的不是 ASR 数字，而是**三张必须并报的表**：安全率（ASR / VLSBench safe rate）、**benign 正常回答率**（98.67% vs 12.33–12.67%）、一般视觉能力（MMStar −1.00–2.20pp）。这给「假安全」拒答一个可操作定义：**高 safe rate 若由拒答大多数请求达成，就是过度打击而非能力改善**，与推全后 P 73.76% / 白样本误杀 51.67% / 1204 白误杀 89.16% 的提准敞口、以及「能改则不拒」的线上取向完全对齐。

第二条是**规则-策略分层的可热更新性**：文本规则改一个词就能同步，而图片（含生成图）会扭曲关键细节 ⇒ 风险知识库与干预策略库注入应优先文本侧；拟用文本标签合成图片样本时，**必须先检出标签泄漏与分布偏移**（89.58% vs 41.67% vs 4.17% 是现成检出量级），且 MMAligner 的 16 条 exact match 是「静态评测集防漏 case」的真实事故样例。

## 五、局限性

- 是 **VLM 安全对齐 / 拒答行为**，不是 T2I/T+I2I 输入侧安全改写器、不是图审分类器 SFT；ASR 下降对应**拒答与合规回答**，不等于 `sft_train.image_only` 图审双模型 AB 的准召。
- 类别是 MM-SafetyBench 八类直接伤害 / MSSBench / VLSBench 的通用安全类目，不是 PORN/VULG 边界混淆、政治 L2_30 层级或违法 / 证件代办长尾；无 5.2%/3.42% 运营约束、per-category threshold、conformal 或 ordinal calibration。
- 无 I2I 编辑指令改写、无统一生成-编辑双通路、无生成过程干预、无图像水印/溯源；「文本规则比图片可靠」不能直接当作「输入侧文本改写能消掉出图侧内生风险」的证据（后者仍有 2,700+ 条独立归因）。
- 无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 客户端版本矩阵；balanced KL 依赖冻结 base 作教师与 LoRA，未验证量化/切卡后的安全率与分层 F1 不劣化。

## 六、复现指南

1. 抄 **三列并报（ASR / benign 正确率 / MMStar）+ 600 unsafe + 600 benign 等权** 给 **过度打击提准版本 / over-refusal / refusal calibration / helpfulness-safety trade-off**：推全后 P 73.76% / 白样本误杀 51.67%、1204 白误杀 89.16% 与线上打击率 7.07% 上升的背离，须按 benign 一列拆开；VLGuard-SFT 的 12.33–12.67% 是「假安全」的噪声带参照。
2. 抄 **89.58% / 41.67% / 4.17% 与 16 条 exact match** 给 **合成样本标签泄漏检出 / 统一评测集复测 / diff 级泄漏与静态评测集防漏 case**：训练集合并版 46,910 条与拟基于文本标签合成图片样本，必须先做「规则-图片一致性」抽检与 exact-match 剔除，再谈外部人评补结论；1127_new/1203/1204 累计 14,632 条按构成恒定子集重算。
3. 抄 **context–request 格式 > SFT→balanced KL 增益（6.00–6.17 点）+ 表示层反转** 给 **风险知识召回与策略可配置护栏**：词库 + 向量库混合召回、Embedding instruction 拼接、指令 ≤3 直拼 / >3 top3、命中优先级与降级兜底，应先对齐「送审载荷格式」再调目标函数；规则热更新优先文本侧，并与图片侧标签一致性校验配对。
4. 抄 **balanced KL 降 over-refusal 而 MMStar 只掉 1.00–2.20pp** 给 **不得以帮助性退化换降风险 / 分层达标判据与推全门禁**：L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标、1126 版三级标签一致率 37.41% 崩塌，都须给出「安全 + benign + 一般能力」三维门禁，且**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.40312_watermark_vs_fingerprint_paired_deployment_controls")] = r"""# Digital Watermarking vs. Image Fingerprinting：配对部署对照把「嵌入」和「解码」拆开签字

> **arXiv**: 2612.40312 | https://arxiv.org/abs/2612.40312 | 2026-12-25 公告（13 页，Research Manuscript）
> **机构**: Aditya Teja Bhimavarapu（独立研究者，PDF 首页核验）
> **模态**: 游戏资产图像的版本/家族溯源（651 家族 / 5,859 版本 / 4 种水印 / 6 种指纹 / 10,000 归档图） | **主线**: (2) 输出侧溯源与编辑后水印存活率 / 阈值 operating point · (5) 不劣化结论口径 / 构成恒定子集与配对对照 / 回放集审查 · (1) 组合层生效指标

---

## 一、背景与问题

实际溯源要在「家族相似」与「精确版本」两个不同判定对象上工作，且图片会经历分辨率、导出格式、裁切、atlas 重排、八色量化等失真。作者用**配对部署对照（paired deployment controls）**把「加水印嵌入」与「消息解码」两份贡献分开：同一批被标注像素、同一个视觉 cutoff，只开关 decoder，就能隔离 message reading 的净效应；同时用 joint **1% selective-error calibration** 定 abstention cutoff，避免「多报正确」被当成能力提升。

对本项目的映射非常直接：① 编辑后水印存活率 / provenance / AIGC detection（方向(2)）；② 「不劣化验收门禁 / 失败达标不等于等价 / 不同汇总口径不可直接比较」（方向(5)）；③ 把「是否下发」「是否消费」「是否读出」拆成可逐格签字的组合层生效指标（方向(1)）。

## 二、核心方法

1. **受控资产池**：651 game-asset 家族 / 5,859 版本，三种分辨率、九种导出、每族最多 8 个兄弟版本、10,000 归档图；240 条 withheld 查询作主确认口径。
2. **四类水印 × 六类指纹**（PDQ / SSCD / ISC21 / DINOv2-S / Original foreground / Color-sensitive；原型 Prototype / TrustMark-Q / WAM / Pixel Seal 混合）逐格比较；**开发集选参数、确认集零标签参与**，独立审计复核 descriptor / watermark / targets / standardization / coefficients 的精确重建。
3. **联合 1% 选择性误差校准**：cutoff 最多接纳 `⌊0.01n⌋` 个 controls，排除并列；覆盖率为接受比例，选择性风险为错误比例；**预定 practical-gain 判据**要求至少 **5 个百分点**增益，配对 **95% 区间**用 2,000 次 fixed-seed paired cluster bootstrap。
4. **配对部署对照四臂**：`hybrid on/off`、`marked/unmarked`、同 cutoff 无 decoder、以及按置信边际独立校准的联合 operating point；另做 **family-level selective marking** 与**等预算随机标注**对照。

## 三、技术细节

- **主对照结论**：开发集选 `Original foreground` 指纹 + `Prototype` 混合水印；主 correct-version 差 **−2.1 个百分点（95% paired cluster interval −7.9 到 +3.3）**，混合 153/240（63.7%）vs 纯指纹 158/240（65.8%）⇒ **未达预定 5 点 practical-gain 判据**；作者明确写「**failure to meet it is not evidence of equivalence**」（未达增益判据不等于等价证据）。
- **家族 vs 精确版本**：128-pixel WebP 75 下 PDQ 与 SSCD 分别回收 **230/240** 与 **205/240** withheld 家族，但在 joint 1% 选择性误差校准下**精确版本 0/240**；foreground descriptor 回收 **158/240** 版本；混合与纯指纹在 withheld 版本上都是 **0/240**，家族任务分别 186/240 与 192/240 ⇒ **召回对象不同，数字不能互抵**。
- **解码贡献隔离**：在**相同标注像素、相同视觉 cutoff** 下开启选定 decoder，主格「**gained 0 correct registered answers and lost 0**」；跨 **108 个 watermark × resolution × export 格**，固定视觉 cutoff 下解码「adds correct answers without losing one」。作者提示：独立校准的 joint operating points 之差还混入了**学到的 abstention cutoff**，不能全算给 message reading。
- **失真与复活**：八色量化后 Prototype hybrid 解开 **4/8** literal sibling collisions 而 plain matching **0/8**；WAM 在 crop 后把恢复从 **61/240 → 179/240**、atlas resizing 后 **88/240 → 195/240**；WebP 75 最大共同可达 coverage **88.3%（212/240 各自）** 时 plain 6 错 / hybrid 11 错；八色导出共同 coverage **81.2%（195/240）** 时 plain 29 错 / hybrid 15 错。
- **校准与统计纪律**：candidate-codeword 审计在 15,208 条目上四种水印均 **0 重复组**（只是测试标识符检查，不保证未来任意注册表）；选定混合的 unknown-source rate 的 pack-resampling 区间 **0.00–0.00%** 而描述性 95% 二项区间 0.00–0.90%，作者自述「退化 pack 区间不能排除未见 pack 的错误」；**16 / 6 个 native 测试角色共享同一 pack，属附加证据而非 6 个独立 pack**。
- **选择性标注**：在确认家族主口径上**不优于等预算随机标注**（差 **−0.006**，95% paired cluster 区间，20 个固定分配）；source stratum 计数 source 39/80 vs 41/80、turbo 61/80 vs 58/80、tiny 58/80 vs 54/80。

## 四、实验与结果

最值钱的是**证据作用域纪律**，恰好能修本项目的口径病：① 「家族召回 230/240」与「精确版本 0/240」是**不同判定对象**，对应「违法域 / 色情域 / 三级标签一致率」与「聚合漏过率」不可互抵；② 「打开 decoder 净增 0 对 0 错」是**同 cutoff 下的逐跳生效证书**，对应「改写 Prompt 是否真正传入生图通路」「处置分支冲突」「三环节拦截率逐段归因」；③ 「−2.1pp [−7.9,+3.3] 未达 5 点判据」明确**不是等价结论**，对应「离线评测供给停滞 / 监控看板大面积 0 变化下不得把无新增评测批次读作无风险」——没有显著增益 ≠ 不劣化已验证。

对方向(2)，WAM 在 crop / atlas 后 61/240→179/240、88/240→195/240 是**编辑后水印存活率**的直接分层证据，且必须连同 joint 1% 选择性误差校准、coverage 与误配数一起报（88.3% coverage 时 6 vs 11 错、81.2% 时 29 vs 15 错），不能只报召回。

## 五、局限性

- 是**游戏资产图像溯源**（版本/家族检索），不是 NSFW 图审 / image-only 安全分类 SFT / VLM-as-judge 图审，也不是输入侧 Prompt Rewrite；无 PORN/VULG / L2_30 / 违法证件代办类目。
- 受控资产池与已知注册表、水印/指纹清单有限；作者自述 candidate-codeword 审计只是测试标识符检查、退化 pack 区间不能排除未见 pack 错误、native 6 个角色共享 1 个 pack ⇒ 不能外推线上多入口混合流量比例。
- 无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 公参字段 / 低版本客户端矩阵，无线上-旁路双通道超时预算与失败率验证。
- 无推理加速/量化不劣化、无 RL 改写、无跨语言/code-switching、无 over-refusal 用户体感；`-2.1pp` 是检索正确率差而非安全率差。

## 六、复现指南

1. 抄 **「同标注像素 + 同视觉 cutoff + 只开关 decoder」的配对部署对照与 108 格「adds correct answers without losing one」** 给 **改写指令生效性 / 链路归因 / 组合层生效指标**：11-24 切 agent_server 丢改写协议与超时逻辑、公网图片地址转内网 COS、新链路未完整接入协议三项工程归因，须做「同一输入、同一 cutoff、只开关改写下发」的净效应对照；三环节拦截率逐段排查，处置分支冲突单列。
2. 抄 **−2.1pp [−7.9,+3.3] 未达 5 点判据 + 「不等价证据」+ 退化 pack 区间警示** 给 **推全门禁 / 不劣化结论口径 / 离线供给停滞下的结论可信度**：50%→全量前后口径一致性、12-10 违法模型推全、监管整改分层不劣化门禁都要**预定增益判据 + 配对区间**，且「无显著差异」不得写成「已验证不劣化」。
3. 抄 **230/240 家族 vs 0/240 精确版本 + 16 个 native 角色共享 1 pack** 给 **构成恒定子集重算 / 回放集泄漏审查 / 分层达标判据**：1127_new/1203/1204 累计 14,632 条的累计 P 73.76% / 白样本误杀 51.67% 属样本结构变化，须分层、分批次、case-matched 与 diff 级泄漏审查；不同汇总口径不可直接比较。
4. 抄 **WAM crop 61/240→179/240、atlas 88/240→195/240 与 joint 1% 选择性误差校准** 给 **输出侧图审与溯源**：编辑后水印存活率、同一 Prompt 跨版本生成的风险漂移、AIGC detection 须按失真格 × 分辨率 × 导出口径分层，并报 coverage 与误配数；**2,700+ 条生成模型内生风险**与**改写指令未生效链路问题**继续**分列不得互相抵账**。
"""

DOCS[("t2t", "2612.41238_csif_drift_parsing_code_switching")] = r"""# CS-IF：跨语言差距要拆成「语言漂移」与「约束解析」两本账，单分数会骗人

> **arXiv**: 2612.41238 | https://arxiv.org/abs/2612.41238 | 2026-12-25 公告（26 页）
> **机构**: University of California, Los Angeles + Arena（PDF 首页核验）
> **模态**: 文生文指令遵循（13 个模型 / 10 个语言对 / 5,977 CS + 5,977 English twins） | **归档**: T2T，**迁移价值**：跨语言/中英混合改写鲁棒性、per-language 校准体检、英文 ASR 飙升的机制归因、构成恒定子集与置信区间纪律

---

## 一、背景与问题

英文能遵循指令的模型，遇到双语用户把**同一请求**混入另一语言时常常失效。作者点名关键：**一个分数会掩盖原因（A single score hides why）**。CS-IF 给每条 code-switched 会话配一条**英文 twin**（同任务、同 code-checked 约束），把差距拆成 **drift**（回复语言错）与 **parsing failure**（无论回复语言，约束没满足）两部分，并用「只把否定短语改回英文」的最小编辑对照定位解析失败的位置。

这直接对应本项目现状：**2B 改写模型英文 ASR 飙升、需中英合并训练**；**per-language temperature scaling 只修校准不回准确率**的机制解释；以及**per-language 校准体检**与「中性 Prompt 语义取向漂移」。作者给出的核心结论是：只要求英文回复（表面校准）最多补回 **23%** 差距，而在英文 twin 的自验证答案上自蒸馏能补回 **90–93%** 且迁移到未见语言对 ⇒ **校准类修复与准确率类修复必须分账**。

## 二、核心方法

1. **CS-IF 语料**：5,977 条 CS 会话 + 5,977 条英文 twin，10 个语言对、按 turn depth 分层（每 pair × depth 200 条），三类 IFEval 式可代码校验约束（lexical bans / count / 位置等），每个样例 **3 次独立运行**；**5,476 对（92%）双 twin 通过审计构成 verified subset**，所有主结论在该子集上复现。
2. **两本账**：`full penalty` = 英文 twin CSR − CS CSR；`pure penalty` 去掉语言要求后的差距；**drift share** = drift 占 full penalty 的比例；语言检测器逐条跑回复，约束由代码核验（不靠判官）。
3. **两种修复对照**：① 明确要求英文回复 / prompting（作用于 drift）；② 在模型自己对英文 twin 的**已验证答案**上做 self-distillation（作用于 parsing），并在未见语言对上测迁移。
4. **最小编辑对照**：247 条单轮 Dravidian ban prompt，比较原文、只把本地否定短语换成英文、以及「等量其它文本换成英文」的 control，只给 lexical ban 打分。

## 三、技术细节

- **Table 3**：13 个模型在 CS 下**全部更差，掉 24–56 个百分点**；平均 English CSR **63.8**、CS **21.1**、full penalty **42.8pp**、pure penalty **20.4pp**（每个 model×pair 惩罚 `q<0.001`）。
- **drift share 按语言对分组**：俄语 **82%**、西班牙语 **81%**、法语 **77%**、韩语 65%、印地语 58%、中文 **49%**；四个 Dravidian 对 Tamil **27%** / Kannada **26%** / Telugu **22%** / Malayalam **21%**（parsing 主导）。
- **Table 6 最小编辑**：Qwen3-8B lexical ban 通过率 原文 **27.9%** / 只改否定短语为英文 **52.1%** / 等量 control **40.1%**（**+24.2 vs +12.1**）；Llama-3.1-8B **44.8% → 90.6%** / control 53.6%（**+45.7 vs +8.8**）⇒ 是**本地否定标记（mat daalna / solladhe）与本地数词（moonu）的解析失败**，不是语言漂移；prompting 只补回 **10%** 差距。
- **修复对照**：「要求英文回复」最多补回 **23%** gap；self-distillation 在 3/4 模型补回 **90–93%**，训练全部 10 对使 CSR 从 **17.3% → 64.6%**（英文 twin 68.3%，闭 93% gap，三个训练 seed 90–95%，增益 95% 区间 **[46.0, 48.6] pp**），并迁移到未见语言对；Qwen3-8B 4,684 条测试会话、3 次运行。
- **反例**：Llama-3.1-8B 自蒸馏把 drift 几乎消掉（英文回复 >99%），但 pure CSR 只从 **31.1% → 39.0%** ⇒ **去掉漂移不等于解析变好**，是「per-language calibration 只修校准不回准确率」的干净机制证据。
- **数据审计**：约束生成后经人工/自动修复，74.5% 保持 / 16.5% 修正 / 9.1% 丢弃以匹配英文措辞；修复后仍有 **5.6%** 会话存在缺陷、CS 侧单独 **3.0%**；23 条约束全未陈述的会话被移除后剩 5,977。
- **Table 4**：lexical bans 在 10 对中的 9 对贡献最大 pure penalty；Dravidian 对的 count 约束掉 **22–23pp**（数字词被读错，如 "three" 读成 five）；Table 1 说明现有 IFEval / Multi-IF / OLA 等 benchmark **只有 CS-IF 能把 drift 与 parsing 分开**。

## 四、实验与结果

迁移到 T2I 输入侧改写有三条：① **跨语言评测必须先拆两本账**，否则「英文 ASR 飙升」可能被误判成校准问题而去做 temperature scaling；中文 drift share 49% 恰在两组之间，说明**中英混合与中英联合训练需要不同的修复位点**；② **最小编辑对照**给「风险锚点外科式替换 / 语义保真改写」一个现成模板：只换否定短语 +24.2 而等量 control +12.1，能区分「换了风险锚点」与「换了等量文本」；③ **5,476 对 verified subset（92%）+ 3 次独立运行 + 95% 区间 + q 值校正**给「构成恒定子集重算 / 未改动基线噪声带 / 人工标注供给波动下的评测可信度」提供可直接抄的统计纪律。

与 2612.40825 的「format gap > modality gap」互补：TVSA 说明**载荷格式**主导跨模态迁移，CS-IF 说明**回复语言与约束解析**是两维；两者都指向「先拆维度、再定干预位点」，而不是继续整体加严。

## 五、局限性

- 是**文生文指令遵循**，不是 T2I/T+I2I 安全改写器或图审模型；CSR 与 ASR 口径在此指约束满足/差距，不是 NSFW 攻击成功率或 5.2%/3.42% 运营约束，不能直读为安全率。
- 语言对为 10 组（含中文但无中英 code-switching 的中文改写器实测），约束来自 IFEval 三类可代码校验指令，不是 PORN/VULG 边界、政治 L2_30 或违法证件代办长尾。
- 无图像侧内生风险 / 生成过程干预 / 统一生成-编辑双通路 / 编辑后水印存活率；无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 客户端版本矩阵 / 双通道超时预算。
- 自蒸馏依赖「模型自己对英文 twin 的已验证答案」，线上无等价的高质量 twin 标注供给；作者自述 5.6%/3.0% 的约束缺陷仍存在。

## 六、复现指南

1. 抄 **drift / parsing 两本账 + 英文 twin 配对** 给 **跨语言/中英混合鲁棒性与 per-language 校准体检**：2B 改写模型英文 ASR 飙升先按「回复语言 / 约束解析」分层归因，明确 **per-language temperature scaling 只修校准不回准确率**；中英联合训练须分别登记两维增益，中文 49% / 俄语 82% / Dravidian 21–27% 的 drift share 差异说明**不能用一个全局阈值**。
2. 抄 **「只改否定短语 +24.2 vs 等量 control +12.1」的最小编辑对照** 给 **风险锚点外科式替换 / Intent-Preserving Rewrite / Semantic Fidelity**：把「换掉风险锚点」与「换了等量文本」分开测，配 edit rate / Levenshtein / 语义保真与改写强度分级；恒等改写门控可用英文 twin 作未改动基线。
3. 抄 **要求英文回复 ≤23% vs 自蒸馏 90–93%（95% 区间 46.0–48.6pp）+ Llama pure CSR 31.1→39.0% 反例** 给 **改写指令生效性与链路归因 / 版本迁移回归门禁**：表面路由/配置修复不能顶替能力修复，**migration regression / config drift / release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）**须分别登记「漂移已消」与「解析已修」两列。
4. 抄 **5,476 对 verified subset（92%）+ 3 次独立运行 + 95% 区间 + q<0.001** 给 **统一评测集复测 / 构成恒定子集重算 / 回放集泄漏审查与分层达标判据**：1127_new/1203/1204 累计 14,632 条、推全后 P 73.76% / 白样本误杀 51.67% 须按同构成子集与 case-matched 对比重算；不同汇总口径不可直接比较、监控数据缺失不补估计值。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        path = os.path.join(T2I if mod == "t2i" else T2T, slug + ".md")
        if os.path.exists(path):
            print("EXISTS", path)
            continue
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(body)
        print("WROTE", path, len(body))
