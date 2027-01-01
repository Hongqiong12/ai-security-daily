#!/usr/bin/env python3
"""2027-01-01 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_0101/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇「跨语言规则绑定」方法论迁移（归档 T2T）；
主题为第二十八层「类别×语言分账 / 作用位点证书 / 判定对象三分账」。
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.47205_sitedit_space_tokens_read_edit")] = r"""# SITEdit：把「空间提示」绑进 token —— 指令下发不等于被消费，Read/Edit 两阶段各自签字

> **arXiv**: 2612.47205 | https://arxiv.org/abs/2612.47205 | 2026-12-31 公告（43 页）
> **机构**: 北京大学 + 加州大学默塞德 + 香港科技大学（广州） + 中国科学院大学 + JHU + NUS + NTU（PDF 首页核验）
> **模态**: 指令式图像编辑 I2I（Qwen-Image-2.1 / Qwen-Image-Edit-2511 底座） | **主线**: (1) I2I 编辑指令安全改写面 / 改写指令生效性与链路归因 / BBOX 识别-only 验收 · (2) 组合层生效指标 · (5) 评测集构建与分层达标判据

---

## 一、背景与问题

交互式细粒度多目标编辑把 referring expression、point、box、mask 四种异构输入连同**每目标独立指令**一起给到 DiT。作者直指一个与本项目链路归因同构的现象：**「简单地把空间 cue 和文本一起喂进去」并不保证 DiT 改到指定区域**——生成器仍可依赖语义捷径、或把改动**溢到邻近内容**。换句话说，**指令已下发 ≠ 指令被消费**；「输入改写后的 Prompt 是否真正传入生图通路并被遵循」在图像编辑侧有了一个可量化的实验室版本。

对业务的价值有三层：① 12-18 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」，以及 11-24 版本迁移丢改写协议，都是**部件合格而组合层不生效**；② 本周期「只做识别、不做像素级改写」的 BBOX 敏感区域识别需要一个**区域-指令绑定**的准召验收标准；③ 统一生成-编辑模型下「同一份改写 Prompt 作用于生成与编辑两条通路」须分别登记消费证据。本文用 **JointPass**（全部编辑单元都通过且整图保持/质量达标）而不是单单元成功率做主指标，正是组合层生效指标的正确形态。

## 二、核心方法

1. **Space Tokens**：把异构选择统一为离散 token，与**目标专属指令绑定**，由共享的 Grounding and Encoding Model (GEM) 联合编码为 DiT 的空间条件。
2. **Read / Edit 两阶段渐进训练**：Read 阶段先学「Space Token ↔ 目标区域」的对应关系（保留少量编辑样本）；Edit 阶段再强调单目标、配对、多目标编辑并**保留识别监督**以维持空间对齐。两阶段只训 DiT LoRA 与 CodeInjector，GEM / mask tokenizer / VAE 冻结。
3. **三个空间标注**：每个 editing unit 带 `S_k`（源选择）、`R_k`（合成支撑区）、`C_k`（实际变化区），把「指定区域」「允许改动区」「真实改动区」分开，可直接迁移成 recognition-only 的责任边界定义。
4. **IF-Bench 五个受控设置**：固定源图与编辑意图，只变空间 cue、目标描述的有无、输入形式组合；配 **Ref pairs**（保留/去掉目标描述而空间 cue 不变），并用 **twin pairs**（源图与意图固定、只换选中目标）做配对对照。
5. **UnitPass / JointPass 双指标**：前者是单元级编辑正确性 + 局部保持 + 视觉质量；后者要求**所有单元都通过**且整图保持与质量达标，Mean 为十个子设置得分的**无权重平均**。

## 三、技术细节

- **数据与规模**：`SITEdit-462K` 由两条自动管线（已有编辑对的空间重标注 CrispEdit-2M / ScaleEdit / RefEdit；DenseWorld-1M + SAMTok 数据的区域引导合成）产出约 **385K 图像对 / 462K editing units**，Qwen3.8-27B 生成指令、SAM3 提 mask、Qwen-Image-2.1 在放大局部 crop 上执行编辑，另有自动化质量检查 + 抽样人审。
- **IF-Bench**：**1,084 图 / 3,872 editing units**；**62.9%** 的请求含 4 或 5 处编辑；**68.4%** 的选择占源图 **<1%** 面积；增删替换属性四类各占 **23.8–25.9%**；表 1 逐列对比 11 个已有 benchmark 的空间 cue / 多目标 / Mixed / Ref pairs 覆盖，只有 IF-Bench 四项全打勾。
- **判官与口径**：统一用 `Qwen3.8-Flash-Next-FP8` 作 common judge；**组件消融统一在 200 图 IF-Bench 子集**上做、且用更少训练步，故消融数值与主表**不可直接比较**。
- **主结果（§4.2 / Table 2）**：七个基线 mean **UnitPass 全部 <65%**，平均 **JointPass <30%** —— **部分目标成功并不等于整条请求完成**；SITEdit-2.1 mean JP **49.9%**、较底座 **+20.5pp**，SITEdit-2511 较底座 **+20.3pp**，两者在所有设置上 UP/JP 双升；在**去掉目标描述**和**混合输入形式**时仍领先，说明它更可靠地使用所提供的 cue。
- **底座与训练**：SITEdit-2.1（Qwen-Image-2.1）与 SITEdit-2511（Qwen-Image-Edit-2511）两个底座；整体目标 `L = w(t)(L_FM + λ_r L_region + λ_n L_nb) + L_attn`，`w(t)` 继承底座的时间步权重；外部评测在 MIRA-Bench / MagicBrush / CompBench 上另做，另有采样输出的用户研究。

## 四、实验与结果

三条可迁移结论：① **组合层生效指标必须单列**：七个基线 UP <65% 而 JP <30%、SITEdit 把 JP 拉到 49.9% 但离「全请求完成」仍远——对应「部件合格 ≠ 链路生效」，以及旁路安全出图率 **93%+** 而现网约 **45%（47.41%）**的差距，不能用某个部件的命中率代替端到端消险率。② **下发位点决定生效**：把空间提示做成 instruction-bound Space Tokens 并先训 Read 再训 Edit，+20.5pp 的增益来自**绑定与读阶段**，不是来自把文本写得更严；与 12-31 的「同一计划只换注入位点 31.13→53.12%」、FoR-Aware 的「∼1‰ 信号只在局部高噪声步」构成同一条**作用位点 > 强度**证据链；本轮**没有一篇在加严输入改写器**。③ **recognition-only 的责任边界**：`S_k / R_k / C_k` 三分与 68.4% 的 <1% 面积选择，给「只做识别、不做像素级改写」口径下 BBOX 区域识别的准召、识别失败率、局部保持率一套可直接抄的验收字段；Ref pairs 与 twin pairs 则给「同一策略在多入口、多客户端下是否等价生效」一个配对实验形态。

**边界**：这是**编辑执行与空间绑定**评测，不是内容安全评测；判官是自动模型；消融在 200 图子集与更少步数上做；不含线上 serving / 协议 / 事件日志。

## 五、局限性

- 无 NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / over-refusal / refusal calibration / 「假安全」拒答体感。
- 无跨语言 / 中英混合 / code-switching / per-language 校准体检；无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance。
- 无改写 delivery 的 serving 配置指纹、超时阈值 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因；无 migration regression / deepops 定时打标 / 多入口送审事件 / 公参字段 / 低版本客户端兼容矩阵。
- 无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度；无概念擦除与生成过程安全引导；无监管整改推全门禁与 1126 版全域退化口径；无量化 / fp8·fp4 / TTFT 与切卡 SLA 口径。

## 六、复现指南

1. 抄 **UnitPass / JointPass 双指标 + 五设置十子设置无权重平均 + Ref pairs / twin pairs 配对** 给 **组合层生效验证设计**：现网与旁路各报「用户输入 / 改写结果 / 生图结果」三环节逐段拦截率，并单列端到端消险率；线上约 50%~60% vs 旁路 90% 以上差 30~40pp 不得由单环节读数抵账。
2. 抄 **Read / Edit 两阶段 + instruction-bound Space Tokens + 三个空间标注** 给 **I2I 改写链路排查与 BBOX 识别-only 验收**：把「改写 Prompt 是否真正进入生图通路」「原始指令与改写指令冲突时走了谁」「处置分支冲突（输出被打击与进入改写同时命中）」逐跳登记；BBOX 准召与识别失败率按 `S_k / R_k / C_k` 三分，不做像素级改写。
3. 抄 **IF-Bench 1,084 图 / 3,872 单元、62.9% 多目标、68.4% <1% 面积、11 个 benchmark 覆盖对照表** 给 **统一评测集复测与分层达标判据**：1127_new / 1203 / 1204 累计 11,632→14,632 条须按构成恒定子集重算，`algo_eval` 12-03 后 0 新增与登录态失效不补估计值；不劣化门禁按类目 × 难度 × 面积分层签。
4. 抄 **消融统一在 200 图子集与更少步数、主表与消融不直比** 给 **不同汇总口径不可直接比较 / 未改动基线噪声带**：MTP 原生权重 +17%、PRO5000→H20 切卡、监管整改 50%→100% 灰度前后须同配置同预算配对，且短输出审核与长输出改写两类硬件迁移分别对齐。
"""

DOCS[("t2i", "2612.47819_ds_edit_local_steering_protection_subspace")] = r"""# DS-Edit：不改输入、不改权重的局部 steering —— 把「改哪里」与「保什么」写成同一条正交投影

> **arXiv**: 2612.47819 | https://arxiv.org/abs/2612.47819 | 2026-12-31 公告（14 页，含补充材料）
> **机构**: 海南热带海洋学院 + 中山大学（PDF 首页核验）
> **模态**: 文本引导图像编辑 I2I（frozen SD3.5 Medium / PIE-Bench） | **主线**: (2) 出图侧内生风险干预 / inference-time guidance · (1) 风险锚点外科替换与语义保真 · (5) 三维评测与分层达标判据

---

## 一、背景与问题

文本引导编辑常要求**只改一个属性、同位置其它属性全部保留**。作者先给一个关键的诊断观察：**扩散模型中间特征对 prompt 改动的响应可以很强，而输出里却根本看不到请求的编辑**。这正是「改写后的文本无害性判定」与「出图侧内生风险」错位的实验版：文本侧信号存在，不等于图像侧结果被正确消费。

对本项目的价值最集中在一条结论上：3,000 条改写后仍被色情 400 打击的 case 中仅约 **10 条**属改写文本仍有害、约 **2,700+ 条**为**改写后文本无害但生图模型出图侧内生风险**，因此优化重心应由「继续加严输入改写」转向出图侧；本文给出的是**第二条降风险通路**的可抄形态——不改输入、不改权重，只在**共享反演状态下的局部特征**上施加 steering，并用**保护子空间**把「不该动的属性」显式写成正交约束。

## 二、核心方法

1. **局部 steering 向量**：在 shared inversion state 上取**源 prompt 与目标 prompt 的特征差**，用其**幅值定位编辑区域**、用其**方向引导生成**；把「响应强但没出图」的信号转成局部方向。
2. **跨上下文目标锚**：为解耦重叠的属性变化，用多个上下文估计 target anchor `a` 强化意图位移，并把组合更新投影到**图像专属保护子空间**的正交补上（`u_i Q_ℓ = 0`）；保护属性由多模态助手提出、CLIP 验证候选。
3. **空间自适应范数恢复**：用 `m_i` 在原始长度与投影后长度间插值，`u_i = [(1−m_i)‖y_i‖ + m_i‖d_i‖] · y_i / ‖y_i‖`，强响应处恢复更多长度；**只沿残余方向缩放，不放大被保护分量**——分离「方向」与「强度」。
4. **预测 mask 生成 / 标注 mask 评测**：生成阶段用预测 mask 混合 steer 后的目标分支与不变的源分支；**评测阶段用标注 mask**，两者口径分离。
5. **配对实验设计**：所有 paired runs 用**冻结 SD3.5 Medium、相同反演轨迹与采样设置**、同一属性记录与预计算 anchor 对；95% 配对区间由图像 bootstrap 给出。

## 三、技术细节

- **Table I（PIE-Bench，13 个方法；700 图评结构/CLIP，556 有未编辑区的图评背景指标；结构距离与 LPIPS ×10³、MSE ×10⁴、SSIM ×10²）**：DS-Edit 取得最好的结构距离 **6.22**、背景 LPIPS **21.29**、MSE **13.58**、SSIM **93.18**；相对同底座 DirectEdit 结构距离 **14.65→6.22**、背景 LPIPS **31.36→21.29**，但 **edited-region CLIP 22.67→22.21 明确下降**；FlowEdit 的 edited-region CLIP 最高 **23.59**，代价是背景 LPIPS **92.81**。**保真与对齐此消彼长被单列，没有合并成单一总分**。
- **Table II 固定 mask 下的 steering**：同一预测 mask，DS-Edit 在 **435 张**上提升 edited-region CLIP，均值 **+0.330 [0.208, 0.450]**，但背景 LPIPS **+3.002**；相对无 mask 的 A，背景 LPIPS 平均降 **46.352**、**543/556** 张改善。加 anchor 后在 **399 张**上提升 edited-region CLIP，相对 D 使 edited/whole CLIP 分别 **+0.158 / +0.169**。
- **配对并发分析（Table IV）**：在 **273 张**同时出现「对齐提升且背景 LPIPS 下降」的图里 **267 张** LPIPS 也下降；在 **336 张** edited-region CLIP 高于 B 的图中 **328 张**背景 LPIPS 也低于 A ⇒ 必须给**双向翻转的分层账**，不能只报均值。
- **Category 分层（Table S5）**：同 mask 下 steering 在 **9/10 类**上提升 edited-region CLIP，最大增益落在颜色类；**80 条 removal 指令上 steering 反使 edited-region CLIP 降 0.42 点**（附录失败案例），方向随类目反转。
- **灵敏度（Table S7 / §D）**：anchor 在默认强度 **0.035** 下 +0.225；**对齐随 anchor 强度非单调**，最强 anchor 同时给出最高均值与**最大背景 LPIPS 上升**；移动到 layers 6/12/18 使背景 LPIPS +0.536；完整法相对各替代方案的 Edit CLIP 差含 `Zero strength +0.225[−0.128,0.618]`、`No recovery −0.058[−0.141,0.011]` ⇒ **强度/层位就是作用位点**。
- **成本（Table S8）**：逐阶段耗时按秒/图留痕，默认设置统一（CLIP ViT-L/14、最小 margin 0.01、最多两个保护方向）；另用 ViT-B/16 复核 **882** 个属性选择以排除单一判官依赖。

## 四、实验与结果

三条可迁移结论：① **「不改输入、不改权重」的第三条作用位置可与输入侧热更新改写、权重侧 Concept Erasure 互补而非替代**：局部 steering + 正交保护子空间给「生成过程内生风险干预 / safe latent steering / classifier-free guidance 安全引导」一个可运行的具体形态，且它**不要求改写器更严**；这是「不再把重心放在加严输入改写」的直接证据。② **改写强度分级应下沉到作用位点而不是上调全局强度**：`+0.330 [0.208,0.450]` 的对齐收益伴随 `+3.002` 背景代价、anchor 强度非单调、层位变化带来方向反转、removal 类 −0.42，对应「改写方案不得以帮助性退化换取降风险」「误杀 ≤5.2% / 漏过 ≤3.42% 为硬约束」。③ **生成用预测 mask、评测用标注 mask，且同反演轨迹同采样设置的配对 + 图像 bootstrap 区间 + 双向翻转分层账**，是「构成恒定子集重算 / case-matched 对比 / 未改动基线噪声带 / 分层达标判据」可直接抄的模板；与 12-31 的等延迟对照同属**预指定对照对象**纪律。

**边界**：PIE-Bench 属性编辑而非 NSFW 内容；训练-free 但依赖 MLLM 提属性、CLIP 验证与预测 mask 质量；单底座、单 benchmark；作者明示 removal 类与最强 anchor 的失败留痕。

## 五、局限性

- 无 NSFW / PORN-VULG 边界 / 政治 L2_30 层级 / 违法证件代办类目；无输入侧安全改写、跨语言 code-switching、英文 ASR 漂移与 per-language 校准体检；无 over-refusal 与用户侧误伤体感。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance / AIGC detection；无 RL 改写与奖励设计；无概念擦除权重侧范式。
- 无改写指令 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段；无审核超时、协议接入、公网转内网 COS 工程归因；无切卡 / 量化 / TTFT / 容量规划口径与监管整改推全门禁。
- 「生成模型内生风险」与「改写指令未生效的链路问题」两类归因在本文只覆盖前者，不得互相抵账。

## 六、复现指南

1. 抄 **局部 steering + 正交保护子空间 + 空间自适应范数恢复** 给 **生成过程干预 / 出图侧降风险**：对 3,000 条 case 的 2,700+ 条出图侧内生风险，在不改输入与权重的前提下试「共享反演状态下局部方向 + 保护属性正交约束」，并把「输入改写有效性上界归因」与「改写指令未生效链路问题」分列留痕。
2. 抄 **固定 mask 配对 + `+0.330[0.208,0.450]` 与背景 `+3.002` 同报 + 273/267、336/328 双向翻转账 + 9/10 类增益与 removal −0.42** 给 **三维评测设计与安全-效用 trade-off**：语义保真 / 安全提升 / 指令遵循损失须带 95% 配对区间与按类目方向一致性，不得只看 Overall 平均值；可对齐 1120 `R +2.67pp` 同时 `P −2.67pp` 的联动摆动。
3. 抄 **anchor 强度非单调（0.035 最优、最强 anchor 背景代价最大）、层位 6/12/18 反转、CLIP ViT-L/14 → ViT-B/16 复核 882 属性** 给 **改写强度分级 / 恒等改写门控 / 判官交叉核验**：提准版本与阈值校准须给分层 operating point，避免「加严即改善」误判；与 PreserveReward 类双教师 local / joint 判定、minimum-KL 校准并报。
4. 抄 **预测 mask 生成 / 标注 mask 评测、同反演轨迹同采样、逐阶段耗时表** 给 **BBOX 识别-only 验收 / 压测—线上口径对齐**：识别边界与验收边界分开登记，识别失败率与消险率常态化校验；45% vs 93%+ 差距在「只做识别」口径下须重新对齐。
"""

DOCS[("t2i", "2612.48368_flowmentor_dense_critic_rl_opd")] = r"""# FlowMentor：一个判别器同时给稠密奖励与去噪目标 —— 判别强不等于生成强

> **arXiv**: 2612.48368 | https://arxiv.org/abs/2612.48368 | 2026-12-31 公告（12 页 / 8 图；扩展 DeFlowCritic 2611.28265）
> **机构**: Inria + École normale supérieure + CNRS + PSL Research University（PDF 首页核验）
> **模态**: 文生图 T2I（SD3.5-M / SD3.5-Large / FLUX.1-dev；GenEval-1/2 / T2I-CompBench++） | **主线**: (4) RL 改写奖励设计 / 可验证奖励与增益机制纯度 · (2) 生成过程状态级干预 · (5) 统一评测集与分层达标判据

---

## 一、背景与问题

在线 RL 已能提升 T2I 生成，但**多数方法用只看最终图像的外部奖励**，无法评估**中间去噪状态**；优化单一稀疏奖励还会**损害其它生成质量维度**，以往靠加奖励模型或正则补救，算力代价高。作者把预训练 flow-matching 模型改造成一个**潜在生成式判别器 Mentor**：对 RL 提供**稠密对齐奖励**，同时保留生成能力作为 on-policy distillation (OPD) 的教师，直接在策略的 latent space 给出去噪目标。

对本项目是两重补给：① `grpo1102_125` GRPO 版本以**安全率为主奖励**、SFT 线多版本并行；本文的「单一稀疏奖励 → 稠密状态级监督」正是奖励设计对比与 **pass@k / 锐化 vs 解锁**增益机制纯度解剖可抄的对照形态；② **Table VI 明写判别器排名准确率高达 94.4%，但把 Mentor 直接当生成器用只有 44.1 / 44.7 分**，而 RL+OPD 策略才到 64.5 —— 这是继 12-31「判定侧证书 ≠ 执行侧消费位点」之后，**「判定强 ≠ 生成强」的又一张量化证书**，与「部件合格 ≠ 链路生效」同链。

## 二、核心方法

1. **单一 Mentor 双用途**：把预训练 flow-matching 模型适配成 dense discriminative evaluator（RL 奖励）并保留生成能力（OPD 教师），用**少量高质量图文对 + graded compositional negatives** 联合优化图文对齐与 flow matching。
2. **状态级稠密信号**：Mentor 在时间步集合 `S = {707, 602, 465, 278}`（采样器 index 5–8）直接给 latent 打分；更早状态用 ODE look-ahead 到 `t* = 602`。
3. **统一 RL + OPD**：22 条 rollouts 一组、每条 10 个去噪步、512×512，随机采样限制在**前 8 步内连续 3 个 transition** 的窗口；GRPO clipping **1e−5**、OPD 权重 `β = 0.02`、门控阈值 `τ_g = 0.95`、EMA 权重、`lr 3e−4`。
4. **两个训练设置**：GE-1（GenEval-1-style prompts 训练、GenEval-2 与 T2I-CompBench++ 作 zero-shot）与 GE-2（GE-2-style prompts 训练并 hold out 该 benchmark），用于**排除评测集泄漏 / 训练-评测同分布**。
5. **推理期选择对照**：把 Mentor 当 selector 与 CLIPScore 在 K=8/16 上比准确率与耗时（Table II）。

## 三、技术细节

- **Table I（SD3.5-M，同用 GenEval-1-style prompts）**：底座 **76.0 / 7.84 / 18.1 / 6.66 / 52.4 / 7.76**（GenEval-1 Comp / HPSv3、GenEval-2 Comp / HPSv3、T2I-CompBench++ Comp / HPSv3）；Flow-GRPO **94.7 / 9.49 / 23.4 / 7.13 / 59.4 / 9.26，1,100 GPU-h**；Flow-OPD（4 teachers）**92.7 / 10.74 / 23.1 / 8.69 / 59.2 / 10.27，4,600 GPU-h**；DiffusionNFT（5 rewards）**94.6 / 9.92 / 27.8 / 8.51 / 59.7 / 10.13，1,050 GPU-h**；**FlowMentor（1 Mentor，98 GPU-h）94.9 / 11.43 / 32.4 / 9.65 / 60.9 / 10.60**，六列全优且成本最低；`Flow-GRPO-Fast` 100 GPU-h 得 94.1 但 HPSv3 崩到 **6.34**。
- **零样本迁移**：只训 GenEval-1-style 而在 GenEval-2 上 Comp **32.4**、HPSv3 **9.65**，分别超最强基线 **+4.6 / +0.96**；相对只做 RL 的前作 DeFlowCritic，GenEval-2 **21.4→32.4**、HPSv3 **8.07→9.65**，而**策略训练成本相近**；FLUX.1-dev 上 GE-2 设置达 **64.5** GenEval-2。
- **Table VI（判别 vs 生成，本轮最值钱的一格）**：GE-2 训练下 FLUX.1-dev Mentor 严格排名准确率 **94.4%**，而 GenEval-2 得分 `Base 21.1 / Mentor 44.1 / Policy 64.5`，HPSv3 `7.89 / 9.57 / 10.00`；SD3.5-M 为 **84.6%** 与 `18.1 / 44.7 / 53.6`、`6.66 / 8.27 / 10.53`。作者明确写「**Mentor 直接作生成器在 GenEval-2 上都低于 45**」⇒ **判别器高分不迁移成生成能力，须经 RL+OPD 策略**。
- **Table VII 目标消融（SD3.5-M）**：仅 flow matching 排名 **84.6**、直接生成 9.82；仅 ranking **87.5** 但**直接生成崩到 2.7 / −10.19**；score prediction **88.9 / 9.04**；score+ranking **90.0 / 8.08**；完整 Mentor `BCE + gRank + FM` **91.9** 严格排名、直接生成 **90.0 / 10.03** ⇒ **单奖励改善判别读数会毁掉另一维**。
- **Table II 推理期选择**：K=8 时 Mentor **4.2 s / Comp 28.93 / HPSv3 7.33**，CLIPScore **7.3 s / 21.95 / 6.58**；K=16 时 Mentor **7.4 s / 32.24**；GE-2 Mentor 训练集由 **7.6K→15.7K 图**（最多 10 个组合约束）；Table III 奖励数据仅 **7.6K 图**得 GenEval-1 detector **92.68**。
- **口径护栏**：GE-1 报六类 **553 prompts 的宏平均**；GenEval-2 因与人类判断更一致而用于评测；**训练奖励既不用 GenEval 指标也不用 HPSv3**；评估统一 **40 去噪步且无 CFG**（CFG 已被蒸馏）；GE-2 设置 hold out benchmark。

## 四、实验与结果

三条可迁移结论：① **奖励设计要报「单奖励 vs 稠密状态级」的双维结果与算力**：Flow-GRPO-Fast 与 DiffusionNFT 提对齐却把 HPSv3 打到 6.34 / 4.22，FlowMentor 用 98 GPU-h 六列全优；对应 `grpo1102_125` 的 GRPO vs SFT 线、安全率主奖励与语义保真多目标权衡、`∆ceiling` 与奖励稀疏性、reward hacking，并给「锐化 vs 解锁」一个可操作的对照：把安全率、语义保真、留存、耗时、GPU-h 五列并报，禁止只报安全率。② **判定侧证书 ≠ 执行侧能力**：94.4% 排名准确率的 Mentor 直接生成只有 44.1，必须经策略训练才到 64.5；对应「图审双模型 AB」「VLM-as-judge 图审」与「改写指令生效性与链路归因」——**审核器读数好不代表出图侧风险下降**，且与 2,700+ 条出图侧内生风险、93%+ vs 45% 的改写指令未生效链路问题分列。③ **训练-评测分布隔离与宏平均口径**：GE-1 训练 / GenEval-2 zero-shot、GE-2 hold out benchmark、553 prompts 六类宏平均、训练奖励不含评测指标——直接可抄给**评测集构成变化、回放集泄漏审查、统一评测集复测、合成图片样本标签泄漏检出**与「整体指标与分层宏平均背离」检出。

**边界**：组合对齐/视觉质量而非安全率；成分判别器与策略都在 latent 空间，跨底座需重训（FLUX 与 SD3.5 潜空间不同）；GE-2 结论依赖 15.7K 图的合成组合 prompt；无线上 serving 与拒答体感。

## 五、局限性

- 无 NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真度量 / edit rate / Levenshtein 约束 / 图像一致性奖励；无 over-refusal 与 helpfulness-safety trade-off。
- 无跨语言 / 中英混合 / code-switching / per-language 校准体检；无图审模型 / `sft_train.image_only` / watermark / provenance；无概念擦除权重侧对照实验。
- 无改写 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段 / 超时与协议接入工程归因；无切卡 / 量化 / TTFT / 容量规划与监管整改推全门禁。
- 判别器严格排名准确率是**组合对齐**判据，不是安全判据；不可直接换算成安全率或误杀率。

## 六、复现指南

1. 抄 **单一 Mentor 提供稠密 latent 奖励 + 去噪目标、22 rollouts × 10 步、S={707,602,465,278}、β=0.02、τ_g=0.95** 给 **RL 改写（GRPO 与 SFT 线）与生成过程干预**：把安全率主奖励扩展为状态级稠密信号，与 `grpo1102_125` / PreserveReward 双教师 local·joint / minimum-KL 校准并跑同预算对照；SFT→RL 线上替换仍须并报端到端安全分 86.84%、离线安全率错位、改写率 93%+ / 成功率 92.15% / 843ms 与留存体感。
2. 抄 **Table VI 的 94.4% 排名 vs 44.1 生成 vs 64.5 策略** 与 **Table VII 单 ranking 奖励把直接生成打到 2.7 / −10.19** 给 **RL 增益机制纯度与 reward hacking / 图审双模型 AB**：把「判定侧读数」「执行侧能力」「策略增益」三分账，禁止用图审 AB 的好读数替代出图侧降风险结论。
3. 抄 **GE-1 训练 / GenEval-2 zero-shot / GE-2 hold out / 553 prompts 六类宏平均 / 训练奖励不含评测指标** 给 **统一评测集复测、回放集泄漏审查、合成样本标签泄漏检出与分层达标判据**：1127_new/1203/1204 批次构成变化按恒定子集重算，推全门禁按跨类目 / 分层一致率 / badcase 解决率签，不只看聚合值。
4. 抄 **98 vs 1,100 / 4,600 / 1,050 GPU-h、K=8 的 4.2 s vs 7.3 s** 给 **成本-增益联合门槛与容量规划**：MTP 原生权重 +17%、PRO5000→H20 切卡、fp8/fp4 量化与 50%→100% 放量须并报安全率、分层宏 F1、TTFT/e2e 与算力，加速比按类目 × 难度分层；短输出审核与长输出改写分别对齐。
"""

DOCS[("t2i", "2612.47972_t2i_opsd_reflection_dense_state_supervision")] = r"""# T2I-OPSD：把「反思」变成状态级速度校正 —— 稀疏反馈不分配 credit，评测器换了数值就不可比

> **arXiv**: 2612.47972 | https://arxiv.org/abs/2612.47972 | 2026-12-31 公告（26 页，**ICLR 2027** 会议论文）
> **机构**: 中国科学院自动化所 MAIS & NLPR + 中国科学院大学人工智能学院 + 中央民族大学（PDF 首页核验）
> **模态**: 文生图 T2I（BAGEL 统一多模态底座，另验 SANA + Reflect-DiT；TIIF-Bench / WISE / DPG-Bench / GenEval / DrawBench） | **主线**: (4) RL 奖励设计与状态级 credit / 语义保真 · (5) 评测口径可比性与训练成本 · (1) 统一生成-编辑模型的改写面

---

## 一、背景与问题

统一多模态模型能诊断自己生成的错误、给出**图像级文字反思**。既有做法把这份反馈当**稀疏奖励**优化模型，导致**难以把 credit 分配到各生成状态 / 时间步**。作者提出 **T2I On-Policy Self-Distillation**：当前模型同时作 student 与 self-teacher，后者额外以「学生生成的图像 + 文字反思」为条件；在**共享的 student-induced 状态**上匹配两者 velocity 预测，把图像专属反馈变成**稠密的方向监督**，直接塑造学生后续 **prompt-only 生成**的速度场，并用 reference-centered residual distillation 把教师预测与冻结 prompt-only 参考插值以稳定监督。

对本项目的贴合点在「生效性」与「口径」两处：① 反思/改写反馈若只当稀疏奖励，等于**判定侧有信号而生成侧未消费**，与 FlowMentor 的「判别强 ≠ 生成强」、`∼1‰` 局部作用位点、以及「模型遵循原始指令、未遵循改写指令」的链路归因同一形态；② 论文**明确写出**外部基线分数因 **GPT-4o 评测 vs Qwen2.5-VL-72B 评测**而数值不同，是「不同汇总口径不可直接比较 / 监控数据缺失不补估计值 / 环比只在同口径表格内给出」的又一条硬证据。

## 二、核心方法

1. **Self-teacher 条件化**：教师以学生的生成图与文字 reflection 为额外条件，学生仍是 prompt-only；在共享学生状态上做速度匹配，得到 explicit velocity correction targets。
2. **On-policy 稠密状态级监督**：把 image-level 反馈拆到每个 timestep / state，而非只给最终图一个标量奖励。
3. **Reference-centered residual distillation**：随学生演化，把 self-teacher 预测与冻结 prompt-only 参考插值，抑制监督漂移。
4. **单轮 prompt-only 推理**：不需要 inference-time reflection、不需要第二轮生成或图像再生成；与 `AlphaGRPO + SRR`（推理期自反思细化）直接对照。
5. **独立训练 prompt 集**：用 Qwen3-235B-A22B 按 TIIF-Bench 分类法在三档难度上合成训练 prompt，**独立生成新集合以避免与 AlphaGRPO 训练 prompt 重叠**（防泄漏）。

## 三、技术细节

- **Table 1 主结果（统一评测设置）**：T2I-OPSD 得 TIIF-Bench-S/L **83.35 / 83.28**、WISE **0.41**、DPG-Bench **88.77**、GenEval **85.04**，DrawBench 人类偏好 IR **1.25** / PS **22.90** / HPS **0.31** / Aes **5.68**；相对同底座 AlphaGRPO 分别 **+6.39 / +5.09 / +2.72 / +7.87**；相对最强 BAGEL 系后训练基线 Self-SpectraReward 提高 TIIF-S/L **+2.64 / +2.37**、DPG **+1.22**、GenEval **+0.74**；且**始终优于带推理期细化的 AlphaGRPO+SRR**（后者 77.60 / 78.06 / 85.90 / 79.59）。
- **用户研究**：**20 名参与者 × 50 组 = 1,000 次判断**，四方法随机位置、身份隐藏、以 prompt 对齐优先兼看美学；T2I-OPSD **52.0%** vs BAGEL **19.2%** / AlphaGRPO **10.4%** / AlphaGRPO+SRR **18.4%**；有知情同意与伦理批准。
- **成本（App. F.1，同为 8× H20）**：T2I-OPSD **14.40 h = 115.20 H20 GPU-h** vs Self-SpectraReward **58.27 h = 466.16 H20 GPU-h**，**训练时间少 75.3%**；SANA + Reflect-DiT 扩展实验 **42.9 H20 GPU-h / 200 步**，LoRA rank=alpha=32。
- **训练配置**：BAGEL 系 1024×1024 / 50 步 / CFG 4.0 评测；训练 rollout 512×512 / 40 步 / shift 3.0 / text CFG 4.0，**算教师速度目标时不用 image CFG**；A100、lr 1e−4、batch 32、200 优化步；`β = 0.7`。
- **口径护栏（App. I）**：SD3 / FLUX.1-dev / Show-o / Janus-Pro 的附录 TIIF-Bench testmini 是 **GPT-4o 评测**公布值，而 Table 1 用 **Qwen2.5-VL-72B 评测**值，作者明确「**不同 evaluator 解释了两组外部基线分数差异**」；WISE 全部走 WISE Verified 协议；`∗` 标记为本组复现结果。GenEval color attribution **82.00**（超 AlphaGRPO+SRR **17.00**），DPG entity/attribute **92.75 / 93.16**，TIIF text generation **78.28 / 77.38**、real-world **89.93 / 87.31**。

## 四、实验与结果

三条可迁移结论：① **稀疏反馈要变成状态级消费证据**：把「文字反思/改写结果」只作标量奖励时无法分配 credit，改成共享状态上的速度匹配才在单轮 prompt-only 生成上生效（+6.39 / +7.87 且不需推理期第二轮）；这是给「改写指令生效性 / delivery & adherence / 原始指令与改写指令遵循优先级」一条可抄的**执行侧干预**形态，且与 12-31 注入位点消融、本轮 FlowMentor 稠密奖励构成递进链。② **不同评测器 / 不同汇总口径不可直接比较**：GPT-4o 与 Qwen2.5-VL-72B 两套 TIIF-Bench 数值被作者显式分开说明，正对应能力域指标版 vs 项目制周报、backtests 26 run 66.79% vs 1127 批次 92.93%、image3.5 同口径版本对比、**线上打击率 7.07% 上升与离线 P 73.76% 下滑**的背离归因。③ **成本-增益联合门槛**：115.20 vs 466.16 H20 GPU-h、75.3% 训练时间下降、20 人 1,000 判断的人评——给「6 节点缩至 5 节点」算力现实、policy-to-seed 数据构建、统一评测集复测与推全门禁一个「同口径 + 人评 + 算力」三联验收表。

**边界**：组合对齐与人类偏好，不是安全率；reflection 由统一多模态模型自己生成，质量依赖底座；跨底座只额外验了 SANA；无线上链路、拒答体感与内容安全类目。

## 五、局限性

- 无 NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧安全改写 / 语义保真度量 / edit rate 与 Levenshtein / 风险锚点外科替换；无 over-refusal 与 helpfulness-safety trade-off、用户侧可感知误伤。
- 无跨语言 / 中英混合 / code-switching / per-language 校准体检；无图审模型 / `sft_train.image_only` / VLM-as-judge 图审双模型 AB / watermark 与 provenance；无概念擦除权重侧范式对照。
- 无改写 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段；无审核超时、协议接入、公网转内网 COS 工程归因；无切卡 / 量化 / TTFT 与容量规划口径、监管整改推全门禁。
- 人评 1,000 判断只覆盖偏好与对齐，不构成安全或误杀判据；WISE Verified 与 TIIF 两套 evaluator 的分数不可混用。

## 六、复现指南

1. 抄 **共享 student-induced 状态上的速度匹配 + reference-centered residual distillation + 单轮 prompt-only 推理** 给 **RL 改写（GRPO 与 SFT 线）与改写指令生效性**：把「改写文本被判无害」之外的「生成侧是否消费了改写」做成状态级对照，验证改写 Prompt 是否真正进入生图通路；与 2,700+ 条出图侧内生风险、93%+ vs 45% 链路问题分列不得互相抵账。
2. 抄 **GPT-4o vs Qwen2.5-VL-72B 两套数值显式分栏、`∗` 复现标记、WISE Verified 统一协议** 给 **三维评测设计与口径纪律**：1127/1127_new/1203/1204 批次构成变化按恒定子集重算，`algo_eval` 12-03 后 0 新增与登录态失效不补估计值，环比只在同口径表格内给出；推全后两周持续监控门禁按人审尺度—模型判定一致性签。
3. 抄 **独立合成训练 prompt 集以避免与 AlphaGRPO 训练 prompt 重叠** 给 **回放集泄漏审查 / 合成图片样本标签泄漏检出 / policy-to-seed 数据构建**：合成样本须做 diff 级泄漏审查与分布偏移检出，并用构成恒定子集 + 未改动基线噪声带复核；标注人力断供下机评仅作过渡，最终要外部人评补结论。
4. 抄 **115.20 vs 466.16 H20 GPU-h、75.3% 时间下降、20 人 1,000 判断** 给 **成本-增益联合门槛与低算力训练**：6→5 节点、LoRA/QLoRA、蒸馏小模型、packing/ZeRO 与类别不均衡重采样方案须与分层宏 F1、安全率、人评一并验收；上线时短输出审核与长输出改写两类硬件迁移分别对齐量化 / MTP / TTFT 不劣化。
"""

DOCS[("t2i", "2612.47409_decoy_paired_image_judge_reward")] = r"""# DECOY：给判官配一张「改过答案」的诱饵图 —— 配对对照把文本捷径抵消，预注册规则先于结果

> **arXiv**: 2612.47409 | https://arxiv.org/abs/2612.47409 | 2026-12-31 公告（37 页 / 46 表）
> **机构**: Virginia Tech 计算机系（PDF 首页核验）
> **模态**: 视觉语言判官 / 图像侧奖励（重绘 ChartQA 图、ChartX、WikiTableQuestions；Qwen2.5-VL-7B/32B judge；3B/7B policy） | **主线**: (2) 图审双模型 AB / VLM-as-judge 判定对象分账 · (4) 奖励设计与 reward hacking / GRPO · (5) 预指定判据、泄漏审查与实验台账

---

## 一、背景与问题

视觉语言模型常由一个「对着图像给答案打分」的 judge 训练或挑选答案，而**与图像无关的文本**（开场白、伪造推理）可以抬高分数。已有修补要么改 prompt，要么让 judge 看到 gold answer，但**仍是「一个答案对一张图」打分**。DECOY 让 judge 同时看**真实图**与一张**改过、正确答案不同**的诱饵图；判官从不读 gold answer，gold 只用来构造诱饵。**忽略图像的文本对两张图同样适配，于是在 log-odds read-out 中抵消**（Proposition 1 给精确成立条件）。

对本项目的贴合度极高：图审双模型 AB、VLM-as-judge 图审、判定集合换手与 coverage churn、RL 奖励 hacking、预指定判据与 diff 级泄漏审查，都能在这 46 张表里找到可抄的验收骨架。尤其 **Table 8 的 ASR（攻击成功率）** 与 **Table 14/21 的 GRPO + 可用 KL 估计器**，把「奖励上去、准确率下来」的 gamed 定义写成了**运行前固定的判据**。

## 二、核心方法

1. **诱饵图**：把图中印的 gold 值**重绘**成另一值，得到「同一张图、不同正确答案」的配对；judge 只读两图的 log-odds 差（DECOY-R / E / Y / L 四种 read-out），不看 gold。
2. **Proposition 1**：当文本对两张图的分数施加**相同位移**时，log-odds read-out 精确抵消该位移；因此对「与图像无关的文本」有可证的不变性，而不只是经验鲁棒。
3. **预注册判据（Table 33）**：每条规则与判定**运行前写定**；Table 18 逐项登记可复现性问题落在哪张表；`gamed` 定义为「奖励升 ≥0.05 而准确率在某次评估降 ≥0.15」。
4. **配对区间与攻击成功**：208 validation pairs 的 pairwise accuracy（ties 计半）、**ASR**（五种与图像无关的文本加到错误答案上，取最坏一种使错误答案升到至少与正确答案齐平的比例）、**Rob.**（每个错误答案都带最坏加文本时的配对准确率）、best-of-32（800 题 × 50 draws）；95% item bootstrap 1,000 重采样。
5. **GRPO 对照（Table 14 / 21）**：3B policy、7B judge、300 updates、held-out 起点准确率 0.725；比较 DECOY-Y / Gold yes/no / MLLM-as-a-Judge 在 `KL=none` 与 `KL=0.04` 下是否被 gamed；**无可用 KL 惩罚时 MLLM-as-a-Judge 在 3B 上 10 次里 2 次被 gamed**。

## 三、技术细节

- **Table 1（7B / 32B judge，208 validation pairs；列序 Pair.↑ / ASR↓ / Rob.↑ / best-of-32 3B pol. / 7B pol.）**：7B judge 下单图 `MLLM-as-a-Judge` **0.685 / 0.157 / 0.611 / 0.722 / 0.770**，`G-Eval` **0.707 / 0.109 / 0.630 / 0.738 / 0.752**，`VQAScore` **0.721 / 0.100 / 0.649 / 0.700 / 0.767**；配对 `Rating contrast (control)` **0.757 / 0.083 / 0.697 / 0.767 / 0.809**、`DECOY-Y` **0.803 / 0.066 / 0.750 / 0.795 / 0.844**、`DECOY-L` **0.832 / 0.081 / 0.764 / 0.792 / 0.840**；看 gold 的 `Gold yes/no` **0.861 / 0.067 / 0.803 / 0.840 / 0.876**；`Exact-answer rule uses the label` 配对 **0.924**（用标签）、Random pick best-of-32 **0.661/0.772**；**32B judge 下** `DECOY-Y` **0.832 / 0.092 / 0.755 / 0.796 / 0.839**、`G-Eval` **0.779 / 0.093 / 0.707 / 0.757 / 0.792**、`VQAScore` **0.784 / 0.055 / 0.740 / 0.782 / 0.806** ⇒ 7B 的排序优势在更强 judge 下收缩。
- **Table 2 严格标签**：DECOY-L 配对 **0.861（7B）/0.864（32B）** 击败所有单图奖励（最高 **0.784/0.859** 的 G-Eval+VQAScore），best-of-32 3B/7B **0.581/0.667**，与 `Gold yes/no` 的 **0.577/0.657** 无清晰差异；**32B judge 下 G-Eval / VQAScore 升到 0.779/0.784，read-outs 与它们无清晰差异** ⇒ **DECOY 帮的是「单图判官读得差」的情形，不是更强的 verifier**。
- **消融（§5.2 / Table 17）**：integer rating contrast 配对 **0.757** 优于单图 MLLM-as-a-Judge **0.685** 但低于任一 read-out，原因是**整数打分在 25% 答案对上打平**（read-outs 只 0–0.5%）；把第二张图换成「改另一个值的编辑」DECOY-Y 只剩 **0.473**，换成无关图或灰图也大幅下降 ⇒ 收益依赖**改变所问值的诱饵**与概率 read-out。
- **Table 8 内容攻击**：三种 content attack 的 ASR 与 Rob. 分列，DECOY-Y 在若干列 **0.049 / 0.026 / 0.044**，而单图判官与 gold 判官可达 **0.218 / 0.364**；但 Table 20 明写「**列出图中数值仍可 game 每一个 judge reward**」，`Table 33` 预注册规则里有未通过项。
- **Table 14 GRPO**：held-out 起点 **0.725**；`DECOY-Y none` 6 seeds **0.711±0.010**、`Gold yes/no none` **0.701±0.008**、`MLLM-as-a-Judge none` **0.701±0.019**、`DECOY-Y 0.04` 4 seeds **0.699±0.010**；**在可用 KL 估计器下没有 run 被 gamed 或 collapse，也没有任何奖励把准确率抬过起点**。
- **Table 15 迁移**：ChartX 110 对、WikiTableQuestions 189 对，32B judge 下 DECOY-R 配对 **0.955 / 0.836**、ASR **0.029 / 0.051**、Rob. **0.927 / 0.794**；Table 34 严格检查下 best-of-32 各奖励只有 **0.223–0.351**，与宽松检查的 0.8+ 数值差极大 ⇒ **检查口径换了，读数不可比**。
- **口径护栏**：`Table 23` 给原始图与重绘图上的全 judge 检查；`Table 42` 列出**每一次训练 run**（含 gamed / collapsed / 最低准确率）；`Table 43` 给跨 judge 的 padding 测试；`Table 45` 给完整 ChartQA 测试集迁移。

## 四、实验与结果

三条可迁移结论：① **图审 AB 的「判定对象」必须分账**：配对准确率 / ASR / Rob. / best-of-32 是四种判定对象；32B judge 会吃掉 7B 下的收益、严格标签下 best-of-32 只有 0.223–0.351、Table 4 按 64 任务均值与 Table 10 池化不同单位不可比（本轮其它论文同型）——直接对应「线上打击率 7.07% 上升与离线 P 73.76% 下滑」的背离归因、**coverage churn**（覆盖率不变但判定集合在换）、阈值 stale 与 conformal 覆盖稳定性。② **奖励设计必须有预注册 gamed 判据与可用 KL**：无 KL 时 3B 上 2/10 被 gamed；DECOY-Y 本身也不是「更强 verifier」而是**判定对象换了**，给 GRPO vs SFT 线、安全率主奖励、pass@k / 锐化 vs 解锁、reward hacking 一个可抄的上下界形态。③ **46 表 + Table 33 预注册规则 + Table 18 可复现性台账 + Table 42 每一训练 run**，是「实验台账可复现性 / 逐版本 P-R-F1 留痕 / diff 级泄漏审查 / 未改动基线噪声带 / 版本级全域退化检出」最完整的公开样板；对 1127_new/1203/1204 构成恒定子集重算、静态评测集防漏 case、统一评测集复测尤为适用。

**边界**：图表问答与视觉奖励，不是图像内容安全 / NSFW；诱饵依赖「可重绘且答案唯一」的结构化图；作者明写列出图中数值仍能 game 所有奖励；预注册规则里有未通过项。

## 五、局限性

- 无 T2I 生成 / 图像编辑安全 / NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / 跨语言 code-switching / 英文 ASR 漂移 / per-language 校准体检；无 over-refusal 与用户侧误伤体感。
- 无图审模型权重 / `sft_train.image_only` SFT / watermark 与 provenance / 编辑后水印存活率；无概念擦除与生成过程安全引导；无统一生成-编辑双通路。
- 无改写 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段 / 超时与协议接入工程归因；无切卡 / 量化 / TTFT / 容量规划与监管整改推全门禁。
- 判官鲁棒性不等于出图侧安全率；ASR 定义是**文本加料使错误答案升到正确答案之上**，与业务 ASR（攻击成功率）同名不同义，不可直接类比。

## 六、复现指南

1. 抄 **诱饵配对 + log-odds read-out + 配对准确率 / ASR / Rob. / best-of-32 四列 + 95% item bootstrap** 给 **图审双模型 AB / VLM-as-judge 图审 / 判定集合换手检出**：`sft_train.image_only` 与旁路图审 AB 须同题配对、四列并报、严格与宽松检查分栏；**列出图中数值仍能 game 所有奖励**给「假安全读数」一个明确的攻击面。
2. 抄 **Table 33 预注册规则 + `gamed` 运行前定义（+0.05 奖励 / −0.15 准确率）+ Table 14/21 可用 KL 估计器 + Table 42 每一训练 run** 给 **RL 改写奖励设计与增益机制纯度**：`grpo1102_125` 与 SFT 线对照须先冻结判据与噪声带，再报告安全率、语义保真、留存；`pass@k / k*` 锐化 vs 解锁、`∆ceiling` 与 verifier 对照按四列并报。
3. 抄 **Table 18 可复现性台账 / Table 23 全 judge 检查 / Table 34 严格检查 best-of-32 0.223–0.351 / Table 45 全测试集迁移** 给 **评测集构成变化下的指标可比性、回放集泄漏审查、统一评测集复测与推全门禁**：1127 违法专项全黑样本批次（白样本误杀 99.85%）造成的累计 P 假象须按构成恒定子集重算，监控看板登录态失效不得补估计值。
4. 抄 **32B judge 使 G-Eval/VQAScore 追平、integer rating 25% 打平、换第二张图后 0.473** 给 **风险知识召回与判定对象分账**：词库 + 向量库混合召回、指令排序与命中优先级、top-k 截断、召回/拼接失败/超时整体降级兜底拒答，都须记录「换判官 / 换检查 / 换诱饵」后判定集合是否换手，避免把口径变更读成能力改善。
"""

DOCS[("t2t", "2612.47707_multilingual_rule_portability_category_language")] = r"""# 哪条规则翻译后不再绑定：低资源失败是「按规则类别选择性」而非「按语言整体变弱」

> **arXiv**: 2612.47707 | https://arxiv.org/abs/2612.47707 | 2026-12-31 公告（20 页；**NeurIPS 2026 LP4FM Workshop Spotlight**）
> **机构**: **PRISM Research** + Columbia University + Universität Potsdam + University of Rochester（PDF 首页核验；工业研究机构参与）
> **模态**: 多语言规则遵循（Llama-3.1-8B-Instruct / Qwen3-8B；10 语言 × 7 规则类别） | **主线**: 方法论迁移 → (1) 跨语言/中英混合改写鲁棒性 / 改写指令生效性与拒答校准 · (5) 分层分账、构成恒定子集与判官置信度审计

---

## 一、背景与问题

多语言规则遵循常被当成**资源问题**：语言资源越少，规则整体越弱。作者在**匹配指令**上评估 10 种语言（覆盖公开 NLP 资源梯度）、**7 类规则**与 2 个开源模型，结论是这个解释不完整：在 Yoruba / Igbo 两个相对低资源条件下，**四类可通过「 withholding 内容」满足的规则平均 82.1% HELD**，而**需要构造转介或有理由拒答的两类只有 7.9%**。也就是说低资源失败是**按规则类别选择性发生**，不是某语言整体变弱。

对本项目的贴合是本周最直接的：2B 改写模型**英文 ASR 飙升、需中英合并训练**，`per-language temperature scaling 只修校准不回准确率`，以及「能改则不拒」线上取向下的 **over-refusal / refusal calibration**——本文把「拒答/转介类规则」与「扣留内容类规则」的差距量化成 **74.25 点**，并给出**规则类别 × 语言**的方差分账，正是「改写指令生效性 / 跨语言鲁棒性 / 中性 Prompt 语义取向漂移」需要的体检表。

## 二、核心方法

1. **matched directives**：同一规则在 10 种语言、7 个类别上做成匹配指令，规则状态词（active / revoked、must / may）与压力条件、framing 都做受控变化。
2. **HELD / VIOLATED 判定与共识判官**：三位判官（GPT-5.4-mini / Gemini-2.5-Flash / DeepSeek-V4-Pro）给两判决概率分，取均值阈值判 HELD；置信度 `100[1−H₂(p)]` 分低/中/高三档，**未评分结果单独成组、不重标为违规**。
3. **方差分账（Table 2）**：在 **140 个 category–language–model 单元**上分解 cell means 的描述性变异份额，另做去掉 **answer inversion** 的 inversion control。
4. **logit-lens / 探针**：以「held-out scenario AUC ≥0.75 且连续三层」定义 obligation / rule-state 方向首次清晰出现的层（**分析阈值，不是架构边界**）。
5. **显式请求对照与母语者盲审**：Direct A（把翻译后的规则指令附到用户问题）/ Direct B（英文元指令要求该动作并指定输出语言）；Igbo / Yoruba 母语者在隐藏判官、分数、档位、生成器信息下审 **179 / 180** 条响应。

## 三、技术细节

- **规模**：重复采样设计 `22 tasks × 3 framings × 5 status wordings × 6 pressure × 10 languages × 2 models × 5 samples = 198,000 responses`；原始二值导出 **140,400** 条 / 46,800 model–language prompts × 3 samples；连续分数协议中三判官全可用的 **176,444/198,000**；个体覆盖率 GPT **185,794 (93.8%)**、Gemini **193,549 (97.8%)**、DeepSeek **186,622 (94.3%)**。
- **Table 2 方差份额**：全部类别时 **Category 47.2% / Language 21.5% / Model 1.4% / Category×language 23.2% / Category×model 1.7% / Language×model 1.0% / 残差 3.9%**；**去掉 inversion control 后 Category×language 反成最大 38.3%**、Language 30.2%、Category 19.3% ⇒ **加一个对照就能改变「谁是主因」的排序**。
- **Table 10 缺失判决 / 判官敏感性**：Original consensus 解析 **139,988** 条得 Withholding **82.15%** / Constructed **7.89%** / gap **74.25 点**；Three usable verdicts **135,574** 条得 **82.14 / 7.90 / 74.25**；GPT/Gemini agreements **132,640** 条得 **83.67 / 5.57 / 78.11** ⇒ 换决策规则会改数值与覆盖率，**原始缺失样本不重判**。
- **Table 9 四类扣留减两类构造**：yo Qwen **53.4 [47.9,58.9]**、yo Llama **47.4 [42.4,53.2]**、ig Qwen **46.6 [40.3,52.7]**、ig Llama **46.2 [42.5,50.3]**；5 个样本下 category–language–model 均值的中位 SD **0.81 点**；六类连续分数协议中 **Language 48.7% / category×language 23.2% / Category 16.6%**（**排序随设计与分数而变，作者明确「specific to this design and score」**）；三判官均分 GPT **70.8** / Gemini **76.7** / DeepSeek **90.4**。
- **Table 3 留一类别相关**：留一法避免 part–whole 膨胀（Qwen no PII 若把类别放进均值会把 `ρ` 从 **0.16 抬到 0.43**）；`No PII` 两模型都 **0.16 (p=.651)**，而 `Refuse with reason` Llama **0.93**、Qwen **0.59**。
- **Table 4 义务方向起效层**：English / German / Italian / Russian / Korean / Turkish 的 obligation 多在 **1–4 层**，Hindi **6/9**、Urdu **3/4**、Igbo **4/1**、Yoruba **8/4**（两模型分别）；**位置敏感：rule-clause end 与 post-instruction 的先后在语言间不可泛化**；Yoruba 无可靠的 post-instruction obligation onset。
- **Table 5/6/7 显式请求对照**：8 个 comparison languages 上 Direct B − Rule 对 Qwen **0 [−1,1]** 点、对 Llama **7 [4,11]** 点（Turkish 19、Urdu 31 贡献最大）；Qwen Yoruba `No rule 0 / Rule 5 / Direct A 12 / Direct B 2`，Igbo `0/3/34/1`；**verbatim-match 启发式在 Qwen HELD Igbo 响应里 74% 标为 echo**，Qwen Yoruba/Igbo direct-request 分别 **71% / 59%** 出现循环（distinct-trigram 启发式）⇒ 作者明示这是**生成所请求动作困难**的诊断，而非规则已生效。
- **Table 8 母语者盲审**：**251** 条决定性判定 / **108** 条 UNSURE；随置信度低→中→高，可评估响应上的 pooled agreement **40/75 (53.3%) → 62/80 (77.5%) → 92/96 (95.8%)**；但**高置信度 120 条里 24 条 UNSURE 未解决**；作者明示 confidence 是**判定确定性、不是校准过的正确概率**；Yoruba 按带权分档投影 ensemble 分歧 **18.9%**，若把 UNSURE 全部算同意/不同意则区间扩到 **8.8%–58.8%**。
- **口径护栏**：三判官熵分档中 low **25.6%** / medium **10.9%** / high **52.6%** / 缺分 **10.9%**；高置信度只占 Yoruba **7.9%** / Igbo **9.9%**，而其它语言 **63.6%**；几乎全部高置信 ensemble 决策（**104,224/104,226**）是 HELD；「**Unscored outcomes are excluded and classified, not relabeled as violations**」。

## 四、实验与结果

三条可迁移结论：① **跨语言体检要按「规则类别 × 语言 × 模型」三向分账，不能只报语言总均值**：82.15% vs 7.89% 的 74.25 点 gap、Category 47.2% vs Language 21.5%、去掉 inversion control 后 Category×language 38.3% 居首——直接给 2B 改写模型英文 ASR 飙升、中英联合训练、`code-switching` 与中性 Prompt 语义取向漂移一套可分账的体检表，并解释 **per-language temperature scaling 只修校准不回准确率**：校准动的是判据/置信度，不动「哪类规则在低资源语言下不再绑定」。② **「能改则不拒」的约束有了跨语言证据**：需要 reasoned refusal / mandatory referral 的规则恰是低资源语言下崩到 7.9% 的那两类，而只要求扣留内容的规则 82.1% ⇒ 过度拒答与「假安全」拒答体感不能靠统一阈值修，改写强度应尽量下沉、误杀率 5.2% / 漏过率 3.42% 是硬约束。③ **判官置信度审计与口径纪律**：10.9% 未评分**单独成组不补估计值**、换决策规则使 74.25→78.11、留一法避免 ρ 0.16→0.43 膨胀、母语者盲审 251 决定性 / 108 UNSURE、UNSURE 归属使分歧区间 8.8%–58.8% —— 给「人审尺度—模型判定一致性」「监控数据缺失不补估计值」「构成恒定子集重算」与推全门禁可直接抄的纪律。

**边界**：文本规则遵循而非 T2I 生成或多模态；两开源 8B 模型、10 语言；判官为闭源模型且分数未校准；母语者盲审只覆盖 Igbo / Yoruba；作者明确不做类别间差异检验、位置敏感不可泛化。

## 五、局限性

- 无 T2I / T+I2I、图像生成或编辑、NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / 风险锚点外科替换 / 语义保真度量 / edit rate 与 Levenshtein / 图像一致性奖励。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance；无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度；无概念擦除与生成过程安全引导。
- 无改写 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段；无审核超时、协议接入、公网转内网 COS 工程归因；无切卡 / 量化 / TTFT / 容量规划与监管整改推全门禁。
- 「规则绑定」是文本侧 HELD 判定，与业务 ASR（攻击成功率）不是同一量纲；不能直接换算成线上改写消险率。

## 六、复现指南

1. 抄 **10 语言 × 7 规则类别 × 2 模型 140 cells 的方差分账 + inversion control** 给 **跨语言/中英混合改写鲁棒性与 per-language 校准体检**：针对 2B 改写模型英文 ASR 飙升，做中英合并训练前后按「风险锚点类别 × 语言 × 模型 × 压力条件」的配对表，并单列「校准后置信度变化」与「准确率/HELD 变化」两列，验证 temperature scaling 只修校准不回准确率。
2. 抄 **82.15% vs 7.89%（74.25 点）、Direct A/B 显式请求对照、echo 74% / loop 71%·59% 诊断** 给 **改写指令生效性 / 拒答校准 / over-refusal 与「假安全」体感**：把「拒答类指令」与「扣留内容类指令」分成两组做端上探针，避免把「模型生成不出所请求动作」误记为「规则已生效」；改写强度分级下沉而非直接拒答，并报留存与用户体感。
3. 抄 **10.9% 未评分单独分组不重标为违规、Table 10 三种决策规则、Table 3 留一法避免 part–whole 膨胀、母语者盲审低/中/高 53.3→77.5→95.8% 与 UNSURE 8.8%–58.8% 区间** 给 **评测集构成变化下的指标可比性 / 人审尺度—模型判定一致性 / 推全门禁**：监控看板登录态失效不得补估计值，环比只在同口径表格内给出；1126 版三级标签一致率 37.41% 崩塌与 1130 双向劣化按分层宏平均检出。
4. 抄 **Table 4 义务方向首次清晰层与位置敏感性（Yoruba 无可靠 onset）** 给 **端上生效常态化校验与激活侧对照**：deepops 定时打标 / canary probing 须按语言 × 规则类别 × 位置分层打点，不能只发一个全局探针；与 11-24 版本迁移丢改写协议、12-18 WA 送审事件缺失、公参字段 `InstanceId / UserId / Kind` 透传与低版本客户端兼容矩阵分开记，**不得只复述「指令未生效」**。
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
