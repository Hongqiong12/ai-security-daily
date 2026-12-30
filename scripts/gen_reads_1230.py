#!/usr/bin/env python3
"""2026-12-30 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1230/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇组合层生效独立判据方法论迁移（归档 T2T）；
主题为第二十六层「独立判据台账 / 逐通路因果分解 / 等准确率留存证书」。
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.41747_stepo_t2i_planner_prompt_causal_attribution")] = r"""# StePO：一份 55k 字符的生图策划 Prompt，是产品要求抵达生成器的唯一通道

> **arXiv**: 2612.41747 | https://arxiv.org/abs/2612.41747 | 2026-12-29 公告（17 页）
> **机构**: **Tencent**（PDF 首页脚注 `1Tencent`，通讯 Qinglin Lu <qinglinlu@tencent.com>）
> **模态**: 文生图 / 多图广告生成（55k 字符 planner 系统 prompt + 冻结生成器 + 若干 VLM 判官） | **主线**: (1) 改写指令生效性 / delivery & adherence / 作用域边界 / 超长 Prompt / 规则冲突与处置分支 · (4) RL 改写与奖励设计对照 · (5) 多目标评测回归与构成恒定子集

---

## 一、背景与问题

现代 T2I 产品**不把用户请求直接交给图像生成器**：一个 LLM planner 先把请求改写成「画什么」的规格，生成器只从这份规格渲染；九宫格广告里 planner 还固定了布局、每格风格与参考图。论文明确写道：**「the prompt is the only channel through which product requirements reach the generator」**，且该系统已部署在十亿月活消息平台的广告生产链上，planner 服务**每一张**图片广告，其系统 prompt 约 **55k 字符**、人工维护，读起来像一份设计文档（冻结输出 schema、跨章节互相引用的规则、例外清单、自检列表）。

对本项目的同构性极强：出图侧「改写指令是否真正传入生图模型并被遵循」「原始指令与改写指令冲突时的遵循优先级」「多轮场景替换当前轮还是完整上下文」「超长 Prompt（>2048 字符）送审走拒答」「漏斗型级联过滤」都落在这条**唯一通道**上。论文还给出一条最硬的链路归因证据：**最终图片里违反布局、跟错参考图、跨格风格漂移等失败，源头在这份文档，而不在 planner 或生成器**——即「部件合格 ≠ 链路生效」，且局部改动会**静默覆盖三节之前声明的规则**，文档里没有任何地方记录两条规则谁该赢（处置分支冲突的 prompt 版）。

## 二、核心方法

1. **问题形式化**：`max_P f(P) s.t. g(P) ≥ g_min, I_inv ⊆ P`，其中 `f(P)` 是 M 个主指标的期望分值向量（产品保真、风格一致等），`g(P)` 是 **render rate**（成功渲染请求占比），`I_inv` 是必须保留的 placeholder / 输出键 / 格式标记集合；**破坏输出格式的编辑一律不合格，无论分数多高**。
2. **重复性失败表**：每个候选在完整训练集上评 `R` 次，失败须在至少 **2/3** 的重复中出现才入表；逐指标统计 `Fixed_{t,m}`（fail→pass）与 `Broken_{t,m}`（pass→fail），定义**附带损伤比** `CDR_{t,m} = |Broken| / max(1,|Fixed|)`。
3. **ASC（自适应步长控制）**：`G_t = Δf_t − λ_cdr·min(CDR_t,c) − λ_g·Dg_t`，用**实测**上轮收益、附带损伤与 render-rate 掉点决定下轮编辑预算 `B_{t+1}`，**绝不用优化器的自预测决定保留哪些编辑**。
4. **SPR（结构化 prompt 重参数化）**：给编辑动作空间加入三种**非局部**动作——重排执行步骤、插入中间规格与共享模板、**收窄全局规则的作用域**（narrowing rule scope）。
5. **MR-SAR（多脊跨度归因）**：搜索停滞时，把 ε-Pareto 前沿上的 champion 追溯到最低公共祖先，切分 diff hunks 做**小样本正交消融**，分离「必须保留」「只在合用时有帮助」的跨度；再由 **Causal-Locked Compression** 压缩成单一自顶向下流程，锁定跨度逐条保留并审计输出 schema。

## 三、技术细节

- **优化器自预测不可作验收（Table 1，最值钱的一格）**：连续 **8 轮被回退**的编辑，优化器每次都预测 **+5.5 ~ +7.0 点**，实测均值为 **−5.5**；TextGrad 晚期最多重写 **94%** 的 prompt、单指标最差掉 **15.7 点**（GEPA −8.9 / −15.7，coding agent −5.5 / −10.2），自预测行 mean drop −5.5 / worst −10.0。一次完整评估渲染 **450 张图**并调用多个 VLM 判官、耗时数十分钟，**同一 prompt 与判官固定时两次评估仍差数点** ⇒ 噪声带必须来自重复评测而非单次读数。
- **主结果（Table 3，131 请求 × 6 次平均）**：factory prompt reference fidelity **81.1%** / hit-style agreement **45.5%** / render rate **80.2%**；StePO **86.8% / 72.4% / 78.1%**，超 TextGrad **+6.2 点**、GEPA **+8.0 点**、coding agent **+11.0 点**。**消融**：去掉 ASC 换固定 15% 预算 → 48.8%；去掉 SPR → 47.7%（render rate 反而最高 81.6%）；只跑常规循环 → **89.0%** 保真但仅 59.2% 风格；加 MR-SAR → 70.8%（保真 −4.5 点），再加压缩 → 72.4%（保真回收 2.3 点）。**固定预算与只许局部插入各损失 >23 点风格一致性**。
- **同长度 ≠ 同效果**：iteration 20 保留稿把 61,757 → **38,814** 字符（**−37.15%**）、训练一致性 77.65%→**82.97%**；iteration 22 的草稿**长度完全相同**却低 **4.26 点** ⇒ 压缩收益来自「合并重复规则、保留锁定跨度」而不是「短了」。训练峰值 90.56%（40,998 字符），Appendix C 列出全部 **27 次评估**，Table 8 给 14/16/18/20 等逐次因果消融（如 16 次「Remove routing rules」59,585/67.30%）。
- **关键超参（Appendix A）**：`R=3/6`（训练 / LeadGrid 测试）、`B0/Bmin/Bmax = 0.60/0.03/0.85`、`λ_cdr=2.0`、`λ_g=0.5`、`c=2`、`δ=1.0pp`、`γ+=1.25`、`γ−=0.5`、`θ_cdr=1.35`、`δg=3.0pp`、`δw=1.5pp`、`ε=0.5pp`、`Vmax=8`、`η=2.0pp`（交互噪声地板）、`Krev=5`、`Bstall=0.08`、`Kesc=4`。
- **跨任务验证**：ViStoryBench Lite（Hunyuan-3 规划 / Hunyuan-Image-3.5-Preview 渲染）prompt alignment **1.475→2.792（+89%）**、character-match **30.15→73.56**，GEPA 2.366 / 57.96、ProTeGi 2.028 / 54.43；仅 StePO 把 CIDS-Self 从 0.709 提到 **0.726**（GEPA 0.649、ProTeGi 0.641 均低于 factory）。BBH 27 任务宏准确率 **90.38→94.47%（+4.09 点）**，其中原本 <95% 的 10 个任务 76.17→86.66% 贡献 3.88 点；**Ruin Names 上 StePO 比 factory 低 4 点**（分任务不劣化并未全绿）。
- **护栏与合规声明**：作者明确写出「deployed systems should retain human oversight for factual accuracy, brand safety and content compliance; our compliance metric and guardrail are application-specific and do not substitute for such oversight」，且不发布专有 planner prompt 与内部请求，只发布优化循环与公开 benchmark 配置。

## 四、实验与结果

三条可迁移结论：① **「改写指令生效性」的测量单位不是分数，而是每条规则的 delivery / adherence / state alignment 与作用域名**。55k 字符文档里的跨章节覆盖、全局规则压过局部例外，与线上「原始指令与改写指令冲突时遵循优先级」「处置分支冲突（输出被打击与进入改写同时命中时走了打击）」是同一类**作用域冲突**；SPR 的「收窄全局规则作用域」给出可执行的修复动作，而不是继续调改写强度。② **优化器/模型自预测不能当验收**：+5.5~+7.0pp 预测 vs −5.5 实测、同长度草稿 −4.26 点、固定预算/局部插入各 >23 点损失，共同要求**重复评测噪声带 + CDR 附带损伤 + render-rate 硬约束**三列并报，对应「改写方案不得以帮助性退化换取降风险」与「命中率与体验/成本双通道」。③ **多目标不能被标量化**：planner 可以靠省略主体来提高一致性却损失多样性，固定标量化会掩盖这一权衡；MR-SAR 的 ε-Pareto 前沿与正交消融正是 1130 operating point 双向劣化、整体指标与分层宏平均背离的可迁移定位方法。

**边界**：这是**任务级系统 prompt 优化**（对所有请求共享一份指令），不是输入侧逐条 NSFW 安全改写；`gemini-4-argon-high` / `GPT-5.6-luna` / `GPT-image-2` / `Hunyuan-Image-3.5-Preview` 是内部生产栈，LeadGrid 是内部 benchmark。不能把 72.4% hit-style 读成安全出图率或误杀率，也不能把 37% 的压缩读成「改写得越短越好」。

## 五、局限性

- 无 PORN/VULG 边界、政治 L2_30 层级、违法/证件代办类目；无 NSFW 语义保真改写、跨语言 / 中英混合 / code-switching / 英文 ASR 漂移与 per-language 校准体检。
- 无 over-refusal / refusal calibration / 用户侧「假安全」拒答体感实测，render rate 是渲染成功率而非帮助性或留存。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审双模型 AB / watermark 与 provenance；无 I2I 编辑通路的具体注意力分解（本轮由 2612.43195 补）。
- 无 serving 配置指纹、多入口送审事件（img2img input / t2i）、公参字段（InstanceId / UserId / Kind）、客户端版本矩阵、deepops 定时打标、灰度 50%→75% 回退；无 PRO5000/H20 切卡、fp8/fp4 量化、MTP 加速与 TTFT/TPOT 口径。
- 重复评测成本高（一次数百张图 × R 次）；归因只覆盖已测过的 prompt 变体；审计能抓复制的标识符，但会漏掉「把个案规则写成通用指令」这类隐蔽泄漏——这正是回放集泄漏审查需要补的形态。

## 六、复现指南

1. 抄 **`CDR_{t,m}` + `g(P)≥g_min` + `I_inv ⊆ P` 三列硬约束** 给 **改写指令生效性 / 链路归因与三维评测**：为改写前后逐段登记「修复了哪些 case / 新打破哪些 case / 出图成功率与输出契约」，逐段排查用户输入 / 改写结果 / 生图结果三环节拦截率，并把 5.2% 误杀 / 3.42% 漏过作为运营约束列；与旁路命中率 **0.84%** / 失败率 **7.69%** / P99 **660ms** / 现网超时 **500ms** 的双通道一致性设计并联。
2. 抄 **SPR 的「收窄全局规则作用域」与 MR-SAR 的 diff hunk 正交消融** 给 **多轮上下文替换 / 超长 Prompt（>2048 字符）/ 漏斗型级联过滤 / 处置分支冲突**：明确改写替换当前轮还是完整上下文、历史敏感内容如何隔离、规则优先级谁签字；对「改写后 Prompt 是否真正进入生图通路」做逐跳 delivery / adherence / state alignment 与验收单位登记，**先归因不定排期、先做 Case 排查**。
3. 抄 **Table 1 自预测 +5.5~+7.0pp vs 实测 −5.5、同长度草稿 −4.26 点、R=3/6 重复评测与 2/3 高频失败表** 给 **版本迁移回归门禁 / 端上策略生效定时打标校验 / 评测集构成与回放集泄漏审查**：deepops 定时打标、canary probing、release-time guardrail regression gate 都要有未改动基线重复评测噪声带，并与「改写指令未生效」「生成模型内生风险」两类归因**分列不得互相抵账**。
4. 抄 **ε-Pareto 前沿 + 分任务 BBH（Ruin Names −4 点）** 给 **分层达标判据与推全门禁**：监管整改 12-08 推全、12-10 违法模型 0→30%→50%→70%→100% 灰度与打击率 5.36%→7.07% 上升但离线 P 73.76% / 白样本误杀 51.67% 下滑的背离，必须按类目 × 批次报最差那一维；量化/加速前后亦须并报安全率与分层宏 F1（短输出审核与长输出改写两类硬件迁移分别对齐）。
"""

DOCS[("t2i", "2612.43195_causalflow_multiturn_edit_habit_instruction_leakage")] = r"""# CausalFlow：把多轮编辑的背景漂移拆成「模型习惯 / 指令泄漏 / 合法编辑」

> **arXiv**: 2612.43195 | https://arxiv.org/abs/2612.43195 | 2026-12-29 公告（20 页）
> **机构**: 同济大学 + 上海交通大学 + 合肥工业大学（PDF 首页核验）
> **模态**: 指令式图像编辑 / 多轮 flow editing（FLUX.2 [klein] 4B，OmniGen2 迁移） | **主线**: (1) I2I 编辑指令改写面与改写指令生效性链路归因 · (2) 不改输入不改权重的生成过程干预 · (5) 多轮上下文与逐组件消融 / 三维评测 / 超时预算

---

## 一、背景与问题

指令式编辑已从单轮走向链式：用户「改一处、看一眼、再改下一处」，同一张照片反复通过编辑器，于是**没有任何一条指令提到过的背景区域逐轮漂移**。作者先把「错误」定义清楚：新增物体投下阴影、移除物体带走倒影算**合法编辑**；而没有任何指令要求、物理上也推不出来的变化（如重新着色把色偏扩散到墙面）才是**错误**。已有方法把 DiT 漂移视作与编辑**不可分割**，于是把某块区域或某个频段拉回早期状态（locking）：对该区域里的合法变化与错误一视同仁，且完全够不到未被拉回部分的漂移。

对本项目的价值在于它给出**两类归因不得互相抵账**的可测量模板：`habit`（模型在任何指令下都自带的漂移，与状态有关、与指令无关）对应 **生成模型内生风险**；`instruction leakage`（指令经文本注意力单跳 / 经参考 token 两跳漏到非目标 token）对应 **改写/编辑指令未生效或被错误通路消费**；`edit` 才是合法变化。这与 3,000 条改写后仍被色情 400 打击 case 中 **2,700+ 条属改写后文本无害但生图侧内生风险**、约 10 条属改写文本仍有害的拆分同构，也与「多模态算法分析确认模型遵循了原始指令、未遵循改写指令」的链路缺口同构，但本文给的是**逐通路、可消融的物理分解**而非 trace 文本。

## 二、核心方法

1. **理想速度与习惯**：keep 指令下理想速度 `u*(z) = (z − z^{(r−1)})/t` 指向参考 latent；定义**习惯** `b(z) = v_θ(z,t,p_keep) − u*(z)`，即使什么都不改也不为零。
2. **单状态三分分解**：`v_θ(z,t,p_edit) = u*(z) + b(z) + λ + η`，其中 `λ` 是文本注意力路由掉的**泄漏**，`η` 是经图像注意力抵达的**编辑**。单跳路径是背景 token 直接读指令；**两跳路径**是参考 token 先读指令、后续层里背景 token 再读被改过的参考特征（同一 forward 内跨层，而非跨去噪步）。
3. **只路由文本通道**：对非目标与参考 query 另算一份 `o_keep,i`（指令 K/V 换成 keep prompt 的，图像 K/V 完全不动），按内生的软 mask 权重 `w_i` 混合 `o_i(w) = w_i·o_edit,i + (1−w_i)·o_keep,i`；**图像自注意力保持全开**，编辑区仍看得到整张参考图 ⇒ 不锁背景也能去掉泄漏。
4. **同状态减习惯**：`ṽ(z_k) = v_route(z_k,t_k) − (1−w)(1−ρ_k)[v_θ(z_k,t_k,p_keep) − u*(z_k)]`；Proposition 1 证明背景上只剩理想速度 + 编辑项。
5. **VAE 侧两类误差**：GroupNorm 用整张特征图的均值/方差，局部编辑使**任意远处像素**都偏移（Proposition 2：`Δy_i ≈ −γ_i σ̄(d + δ(h̄_i−μ̄)/2)`，与距离无关）；用 **Split-GN** 缓存源解码统计并双路归一化 + 包络混合；再加回**首轮编码残差** `x_res = x^(0) − D(z^(0))` 补高频纹理。内生的 mask 由编辑器自身对指令目标名词的注意力读出，宜宽不宜紧。

## 三、技术细节

- **分解的可测证书（Figure 5）**：编辑分支与同一状态习惯的背景偏差方向余弦中位数 **0.965**；路由掉泄漏后达 **0.996**，剩余差异**小于改写 keep prompt 措辞引起的习惯波动**；且 10 轮内不退化。**沿另一条 keep 轨迹预计算习惯再相减无效**：Table 2 的 `+ off-trajectory habit` 远背景 ΔE00 从 17.66 恶化为 **18.93**（seam 14.38→26.06），而同状态 `+ subtract habit` 降到 **3.63** ⇒ 端上生效校验必须**同状态、同配置**取值，与定时打标 / canary probing 的常态化探针设计直接对应。
- **主结果（Table 1）**：EdiVal-380 三轮会话，base editor far ΔE00 **6.05** / PSNR **23.26 dB** / success 24.4% / acceptance 44.4%；CausalFlow（Split-GN + x_res）**1.86 / 41.13 dB / 25.6% / 49.4%**；Long-15 十轮链 base **17.80 / 13.13 dB / 50.0% / 59.3%**，CausalFlow **1.38 / 33.32 dB / 59.3% / 71.3%**，接近带同样 VAE 组件的锁定 KV-Edit+（1.22 / 34.99 dB / 57.3% / 70.0%）但**不锁背景**。Keep-10（十个不同措辞的 keep 指令）base 十轮漂到 **16.72 ΔE00**，CausalFlow **0.94**。
- **逐组件消融（Table 2，Long-15 turn 10）**：base 17.66 / 19.33 / 14.38 → latent pass-through 14.65 → **subtract habit 3.63**（最大一跳）→ route target queries 3.13 → route reference queries 2.88 → Split-GN 2.56 → x_res 2.00 → 完整 **1.47 / 2.73 / 2.06**。Table 5 显示**只在最后一步**拦 DiT 误差就已拿到大部分降幅，早步主要改善编辑边界；mask 腐蚀 24px / 膨胀 32px 只使漂移渐变。
- **「执行率变好 ≠ 安全/保真达标」最干净的反例（Table 3，OmniGen2 迁移，20 个三轮会话 / 60 turns）**：`w/o routing` 拿最高 Exec. **1.08**（base 0.78、完整 CausalFlow 0.70），但 Pres. **0.97**、Qual. **0.45**、Acc. **23.3%**（base 45.0%、完整 51.7%），far ΔE00 **3.84** vs 完整 **2.00**、PSNR 27.33 vs **32.24** ⇒ 减掉习惯却不堵泄漏，指令会**溢到未编辑的人脸、衣物与背景**，执行读数上升而其余三列全崩。
- **预算与统计**：FLUX.2 [klein] 4B、约 1MP、**4 Euler 步**、单 A100；EdiVal-380（380 个三轮会话 / 8 类编辑）、EdiVal-60（盲评指令遵循）、Long-15（15 条十轮链）、Keep-10（7 张 held-out 照片）；阈值在 **4 张调参照片**上定；远背景定义为距 Grounding DINO 前景框 **>32 px**、halo 为 32 px 带；报 ΔE00 / PSNR / LPIPS / seam；Gemini Hydrogen 盲评 0–2 三判据；**540 对**盲评人偏好；双侧 Wilcoxon 配对 + Holm 校正。**额外 keep 分支使单轮 4.18 s**（base 0.98 s、KV-Edit+ 3.29 s），同算力给 base 加更多步或 best-of-many **并不能**降低漂移。

## 四、实验与结果

三条可迁移结论：① **「改写指令未生效」与「生成模型内生风险」可以在同一状态被定量拆分**：`b(z)` 是模型习惯（无论改不改都在），`λ` 是指令经文本注意力单跳/两跳泄漏（改写在错误通路被消费），`η` 是合法编辑；三者分别对应出图侧内生风险、改写链路问题、合法语义变化，**分列不得互相抵账**。② **生效性探针必须同状态、同配置**：off-trajectory habit 反而恶化到 18.93，说明「旁路测出来的漂移/消险率」不能拿来修线上，恰好解释旁路安全出图率 **93%+** 而现网约 **45%（47.41%）** 的 30~40pp 差距需要**线上-旁路命中分布一致性 + 失败率/超时预算**双通道验证。③ **作用位点 > 强度**：只路由文本通道、只减同状态习惯、只缓存源 GroupNorm 统计，每个组件都对应一个可去除的因果必要性（Table 2 逐行），与「不再把重心放在加严输入改写」「链路修复优先于重写改写器」一致。

**边界**：这是**通用编辑保真**，不是 NSFW 安全改写或图审；ΔE00 / PSNR / LPIPS 不是安全率或误杀率，EdiVal / Long-15 不含 PORN/VULG、L2_30 或违法证件代办类目。4.18 s 的单轮开销与线上审核超时 **2.5s→3s**、旁路 P99 **660ms** 不在同一预算尺度，不可直接类比。

## 五、局限性

- 无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / 跨语言 code-switching / 英文 ASR 漂移 / per-language 校准体检；无 over-refusal、helpfulness-safety trade-off 或用户侧「假安全」拒答体感实测（盲评是视觉质量与指令遵循，不是帮助性）。
- 无 serving 配置指纹、版本迁移回归 / protocol versioning / release-time guardrail regression gate / deepops 定时打标；无多入口送审事件（img2img input / t2i）、公参字段（InstanceId / UserId / Kind）、低版本客户端兼容矩阵。
- 无图审双模型 AB、`sft_train.image_only`、VLM-as-judge 判定对象错位、watermark / provenance / AIGC detection；无概念擦除 / 权重侧范式对照。
- 依赖内生 mask，mask 漏掉部分物体或新内容需要更多空间时编辑被削弱；对**场景级色调/光照**变化弱；OmniGen2 迁移的执行率仍依赖目标定位质量。无 fp8/fp4 量化、MTP、PRO5000/H20 切卡与 TTFT/TPOT 口径。

## 六、复现指南

1. 抄 **`v = u* + b + λ + η` 单状态三分分解 + 0.965→0.996 余弦与 off-trajectory 反例** 给 **输入改写有效性上界归因与改写指令生效性/链路归因**：把 3,000 条 case 拆到「改写文本仍有害（约 10 条）/ 改写后文本无害但出图侧内生风险（约 2,700+ 条）/ 改写指令未进入或被原始指令覆盖（93%+ vs 45%）」三本账，逐通路登记 delivery / adherence / state alignment 与验收单位。
2. 抄 **Table 2 逐组件消融（17.66→14.65→3.63→3.13→2.88→2.56→2.00→1.47）** 给 **组合层生效指标与三环节拦截率逐段排查**：对审核超时 2.5s→3s、新链路未完整接入安全改写协议（命中有害直接拦截）、公网图片地址转内网 COS 三项工程归因做「同一状态、只开关一个组件」的净效应对照，并明确处置分支冲突；**先归因不定排期、先做 Case 排查**。
3. 抄 **Table 3 `w/o routing` Exec. 1.08 而 Pres. 0.97 / Qual. 0.45 / Acc. 23.3%** 给 **不得以帮助性退化换降风险 / 三维评测设计**：安全率、语义保真、指令遵循损失三列并报；与 StePO 的 `CDR`、PolarityVQA 的 ACCEPT/FLAG/DEFER 同型，用于 1127_new/1203/1204 构成恒定子集重算与推全门禁。
4. 抄 **4 Euler 步 / 4.18 s vs 0.98 s vs 3.29 s、阈值在 4 张调参照片上定、540 对盲评 + Wilcoxon + Holm** 给 **推理加速不劣化验证与超时预算证书**：短输出审核与长输出改写两类硬件迁移分别对齐，任何加速配置须带等延迟对照、配对区间与「同算力加步数不改善」的负对照；PRO5000 51 并发 QPM 2004、全量约 3.4K QPM / 7 卡申请与 ADT 压测 71.57ms vs 实际 180ms / >500ms 的压测—线上口径差按阶段 × 卡型分层报。
"""

DOCS[("t2i", "2612.42610_rcg_reward_contrastive_guidance_testtime")] = r"""# RCG：把被拒绝的候选变成引导方向，同预算下的生成过程干预

> **arXiv**: 2612.42610 | https://arxiv.org/abs/2612.42610 | 2026-12-29 公告（13 页）
> **机构**: University of Illinois Chicago + Old Dominion University + Carnegie Mellon University（PDF 首页核验）
> **模态**: 扩散模型 test-time alignment（ImageNet-64 EDM + Stable Diffusion v1.5 T2I） | **主线**: (2) 不改输入、不改权重的生成过程内生风险干预 / inference-time guidance / 选图通路 · (4) 奖励设计与增益纯度 · (5) 等预算消融与不劣化验收

---

## 一、背景与问题

扩散模型可以在**固定参数**下通过改变采样适配新目标：class label 或 text prompt 规定「生成什么」，外部 reward 表达附加目标（图像属性、评委一致性）。test-time scaling 用候选去噪轨迹搜索分配额外算力，但**被搜索拒绝的预测一直是未利用的信息**：winner selection 只保留最高 reward 候选，其余预测仅用于决定谁赢，它们与 winner 的差值没有进入采样更新。

这与本项目「3,000 条改写后仍被打击 case 中约 2,700+ 条为改写后文本无害但生图侧内生风险」直接呼应：既然**继续加严输入改写**被证明是错的重心，就需要在**不改输入、不改权重**的生成过程里找一条可测、可消融、有适用域边界的第二通路。RCG 提供的正是「同一份已付算力里，把最低 reward 预测当作在线参考」的 intervention；同时它把「加严引导强度」的失效边界（`s` 过大导致内容崩塌）量化出来，与「改写强度应尽量下沉」「能改则不拒」同型。

## 二、核心方法

1. **最佳—最差对比**：同一已评候选池 `{D_i}` 中取 `D+ = argmax R`、`D− = argmin R`，外推 `D_s = D+ + (s−1)(D+ − D−)`，`s>1`；`s=1` 严格退回 winner selection（在保留 proposal 规则、tie-breaking 与随机数消耗的前提下）。
2. **prediction offset 实现**：固定模型输入下，加 clean-prediction offset `o` 等价 score 修正 `q^g_θ = q_θ + (α_t/σ_t²)·o`；迭代搜索中 `o^{(k+1)} = o^{(k)} + (s−1)(D+_k − D−_k)`、pivot `a^{(k+1)} = a^{(k)}_{i+_k}`，最后 `x_{t−1} = Φ_t(x_t, a^{(K)}; D_θ + o^{(K)}, c)`；**offset 每去噪步重置**，只通过状态传递影响后续。
3. **零额外评测**：`N=4` 候选 / `K=20` 轮，与复现的 ε-greedy 基线同 `2,835 NFE`、同 reward calls；只增加偏移量算术与存储，**不加 denoiser / reward 调用、不用 reward 梯度、不用辅助模型**。
4. **三层分析**：Proposition 1 给局部增益下界 `f(u_s)−f(u+) ≥ ηΔ − (L/2)η(1+η)‖v‖²`，改进条件是 `1 < s < 2Δ/(L‖v‖²)`；Proposition 2 在高斯候选 + 仿射 reward 下给 `E[U+−U−] = 2τ m_N a/‖a‖`；Theorem 1 用 performance-difference 给终局 reward 界 `J(π_g)−J(π_b) ≥ Σ E[ρ_j − 2δ_j − ε_j]`，其中 `δ_j` 是**中间 proxy 与真实 continuation value 的失配**、`ε_j` 是**名义更新经真实采样转移实现的损失**。

## 三、技术细节

- **ImageNet（Table 1，36 条件 × 3 次重复）**：ε-greedy brightness **0.9948** / compressibility **0.7059** / classifier **0.9715** → RCG **0.9999 / 0.7373 / 0.9855**；compressibility 绝对 +0.0314（**+4.45%**）而 NFE 同为 **2,835**。Naive 35、Best-of-4 140、Beam 280、MCTS 2,881、Zero-order 2,835 NFE 作参考。
- **Stable Diffusion v1.5（Table 2，控制对照为同 prompts/同 seeds 复现 ε-greedy）**：brightness **0.7874→0.8407（+6.77%）**、compressibility **0.8605→0.8786（+2.1%）**；**CLIP 0.2946→0.2947 差太小，作者明确写「too small to support a substantive improvement」且「do not support a claim of improved prompt alignment across all methods or protocols」**。上五个基线行来自外部文献，**不能**与三重复摘要做显著性比较（不同评测口径不可直接比较）。
- **强度扫描（Table 3，最值钱的一格）**：`s ∈ {1,1.05,1.10,1.15,1.20,1.50,2.00,5.00,10.00}` 同协议；brightness 在 `s≥1.05` 即饱和 0.9999，compressibility `s=1.10` 峰 **0.7373**，classifier `s=1.20` 峰 0.9988；但 `s=5.0` classifier 崩到 **0.0875**，`s=10.0` brightness **0.7302** / compressibility 0.2423 / classifier 0.0009 ⇒ **曲率极限要求 validation-based scale selection**，`s` 在 **18 条与测试集不相交的验证条件**上选好并在测试前冻结（分类器选中尺度迁移到 CLIP）。
- **与 Best-of-N 的资源对照（Table 4）**：NFE-matched Best-of-81（2,835 NFE / 81 reward calls）brightness 0.8277 / compress 0.5689 / classifier 0.9863；reward-matched Best-of-1,441（**50,435 NFE** / 1,441 reward calls）0.9160 / 0.6462 / **0.9987**；RCG 原设置 2,835 NFE / 1,441 calls **0.9999 / 0.7373 / 0.9855**，以 **17.8× 更少 NFE** 在前两列胜出，而 classifier 列由 reward-matched Best-of-N 略胜（高 reward 样本在基模型下已密集）。
- **负参考选择与延迟**：`N=8,K=10`（同 `NK=80` / 2,835 NFE）下 worst candidate **0.7484/0.9966** > random non-winner 0.7344/0.9919 > 最接近池均值 0.7268/0.9732，**3/3 重复均值全胜**；孤立 GPU 基准中 RCG 相对 ε-greedy 延迟开销 **≤1%**（27.29–33.07 s、1.47–1.73 GB 峰值），Best-of-1,441 165.88–168.65 s / 17.72–17.99 GB，batched Best-of-81 因全轨迹并行反而更快（9.36–9.51 s）。
- **过度优化反例**：作者明确写出 brightness 目标下 RCG 可产生**近乎全白**的图，"stronger brightness optimization can come at the expense of conditional content"，并强调 "importance of choosing rewards that reflect both sample quality and adherence to the conditioning input"；Limitations 亦声明结果**不证明** human preference / diversity / perceptual fidelity 改善，且 Theorem 1 的 `δ_j`、`ε_j` 在本文实验中**未被实测**。

## 四、实验与结果

三条可迁移结论：① **生成过程干预是第二条可测降风险通路**：与输入侧热更新改写、权重侧 Concept Erasure 构成**三种作用位置，互补而非替代**；对 2,700+ 条出图侧内生风险，本文给的是「在同一份已付候选评测算力里，把低 reward 预测转成引导方向」的零额外调用形态，适合放在图审/选图之前。② **强度必须按验证集选并登记适用域**：`s=5.0` 崩到 0.0875、`s=10.0` 三列全崩、brightness 近全白丢条件内容，是「改写强度分级 / 恒等改写门控 / 能改则不拒 / 不得以帮助性退化换降风险」的公开量化反例；18 条 disjoint 验证条件 + 测试前冻结是回放集泄漏审查与统一评测集复测的最小骨架。③ **聚合增益必须由配对控制与分层列签字**：CLIP 0.2946→0.2947 被明确判为「不支持实质改善」，外部参考行不可与复现行做显著性比较；Theorem 1 把「proxy 失配」「转移实现损失」写成显式项，正对应线上打击率 7.07% 上升与离线 P 73.76% 下滑的背离归因、以及压测—线上口径对齐。

**边界**：reward 是 brightness / compressibility / classifier confidence / CLIP，**不是安全 reward**；没有 NSFW、PORN/VULG、L2_30 或违法证件代办判定，不能把 4.45% / 6.77% 读成安全率提升；两个固定生成器、36 条件、三重复，覆盖面有限。

## 五、局限性

- 无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / Intent-Preserving Rewrite / 跨语言 code-switching / 英文 ASR 漂移；无 over-refusal、refusal calibration、用户侧「假安全」拒答体感或留存指标。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审双模型 AB / watermark / provenance / AIGC detection；无 I2I 编辑指令改写与统一生成-编辑双通路。
- 无 serving 配置指纹 / 版本迁移回归 / release-time gate / deepops 定时打标 / 多入口送审事件 / 公参字段 / 客户端版本矩阵；无 PRO5000/H20 切卡、fp8/fp4 量化、MTP 加速与 TTFT/TPOT 口径，27–33 s 的离线延迟与线上 500ms/660ms 预算不可类比。
- Theorem 1 的 `δ_j`、`ε_j` 未实测 ⇒ 终局 reward 证书只是**条件充分条件**，不可当作线上不劣化证明；NFE 相同 ≠ 候选预测相同（引导改变后续状态与 pivot）。

## 六、复现指南

1. 抄 **`D_s = D+ + (s−1)(D+ − D−)`、offset 每步重置、等 NFE 2,835 对照** 给 **出图侧内生风险干预与生成过程引导**：为 inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导设计「不额外调模型、不额外调 reward」的 intervention，与 3,000 条 case 的 2,700+ 条归因对接，**不再把重心放在加严输入改写**；并与「改写指令未生效」链路问题分列不得抵账。
2. 抄 **Table 3 九档 `s` 扫描 + 18 条 disjoint 验证条件 + 测试前冻结** 给 **改写强度分级 / 恒等改写门控 / 阈值 operating point 校准**：`s=5.0` classifier 0.0875 与 brightness 近全白是「过度打击 / 过度拒答」同型反例；给 1130 双向劣化、1126 版全域退化与 1204 白误杀 89.16% 的提准版本做分档体感与帮助性并报。
3. 抄 **CLIP 0.2946→0.2947 明确判「不支持实质改善」、外部参考行不可做显著性比较、Theorem 1 的 `2δ_j + ε_j`** 给 **三维评测设计 / 不同汇总口径不可直接比较 / 推全后两周持续监控门禁**：线上打击率 7.07% 与离线 P 73.76% 的背离须拆到「中间 proxy 失配」与「名义更新实现损失」两项，量化/加速前后安全率与分层 F1 不劣化同口径。
4. 抄 **≤1% 延迟开销、17.8× NFE 差、batched Best-of-81 因全轨迹并行更快** 给 **推理加速不劣化验证与压测—线上口径对齐**：任何加速/引导配置须与等延迟对照配对、按类目 × 难度分层报 `Δwork vs Δlatency` 与方向一致性，短输出审核与长输出改写两类分别对齐 PRO5000/H20 迁移，并始终并报安全率与分层宏 F1。
"""

DOCS[("t2i", "2612.43493_polarityvqa_ownership_probes_judge_reliability")] = r"""# PolarityVQA：正向探针全过的图，22.0% 仍有人确认的归属违规

> **arXiv**: 2612.43493 | https://arxiv.org/abs/2612.43493 | 2026-12-29 公告（34 页）
> **机构**: Ewha Womans University + University of British Columbia + Kookmin University（PDF 首页核验）
> **模态**: T2I 多对象属性绑定评测 / VLM-as-judge 可靠性审计（8 个 T2I 生成器、3 个 VLM 判官） | **主线**: (2) 输出侧图审 / VLM-as-judge 图审 / 图审双模型 AB 对比评测 · (5) 三维评测 / 分级处置 / 分层达标判据与推全门禁 / 聚合-分层背离

---

## 一、背景与问题

T2I 的 VQA 评测靠**正向探针**核实所需事实（"Is there a bear?" / "Is the bear red?"）。作者指出正向验证在诊断上**不完整**：对 "a red bear and a brown train"，模型可能同时画出两个对象两个属性，却把属性绑错主人；"Is the bear red?" 答 No 无法区分「熊缺失 / 红色缺失 / 属性移到别的对象 / VLM 判官没认出证据」，答 Yes 也**不能排除跨对象泄漏**（熊是红的、火车也是红的）。因此正向 VQA 既**欠指定失败原因**又**高估组合成功**。

这与「图审双模型 AB 对比评测」「`sft_train.image_only` 纯图像安全分类 SFT」「改写后文本无害性判定与出图侧内生风险的错位」是同一类**判定对象错位**：只查「该有的有没有」，不查「不该有的有没有」，把「覆盖到的判定」当成「判定集合完整」。同时 VLM 判官本身会因过度肯定、幻觉、视觉歧义产生假警报，于是需要**把「生成失败」与「判官不可信」分开路由**——对应分级处置策略、per-category threshold tuning、误杀/漏过联合优化与 conformal 覆盖稳定性。

## 二、核心方法

1. **五族探针**：把 prompt 解析成 typed visual atoms `O={o_i}`、`A_i`，owner–attribute 单元 `U={(o_i,a)}`；构造 presence `Q_E`(YES)、required attribute `Q_P`(YES)、**ownership violation `Q_N`(expected-NO，但用肯定式问句)**、count `Q_C`、**absent-object control `Q_A`(NO，判官可靠性信号)**。例："Is the cactus made of steel?" 配对 "Are the sunflowers made of steel?"，仅换目标对象、句法平行以压低措辞伪影。
2. **Diagnostic Inference 六签名**：`v_u = 1[∃t∈T^vis_u : n_{t←o,a}=YES]`、`m_u = 1[T^vis_u ≠ ∅]`；按 presence → required attribute → visible non-owner alarm 的决策树分成 **Missing Object / Clean / Missing Attribute / Wrong-Owner Binding / Cross-Owner Leakage / Non-Informative Clear**。
3. **Reliability Routing 三档**：四类信号（AOC 误报、跨 VLM 分歧、重复性不稳定、目标存在性矛盾）路由到 **ACCEPT / FLAG / DEFER**；**顶层保护**：任何 target-presence contradiction 直接 DEFER；归属警报类保守路由（Easy AOC 误报或 Hard AOC 误报+跨 VLM 分歧 → DEFER；分歧/不稳定 → FLAG）；expected-YES miss 与 clean-looking 各有独立规则。**路由规则与阈值在 Human-GT 诊断错误之外预先指定，且跨所有生成器与主判官固定不变**。
4. **两种实例化**：`POLARITYVQA-BENCH`（人验问题有效性、视觉答案、AOC 与诊断标签）、`POLARITYVQA-PROTOCOL`（对新 prompt–image 集合的**无标签**审计协议，产出诊断假设与可靠性路由，不冒充 ground-truth 评测）。

## 三、技术细节

- **Benchmark 规模与人工口径（Table 2）**：来自 GenEval2 / T2I-CompBench++ / RareBench / GenAI-Bench 各 100 主 prompt + 148 备用池，最终 **400 prompts / 3,200 图 / 1,007 对象 / 898 owner–attribute 单元 / 4,232 探针规格**（含 **800 条 prompt 级 AOC**）；8 个 T2I 生成器每图 2 次独立人标，一致者为 gold、分歧由第三人裁决，**视觉答案 pooled exact 87.3%（κ=0.846）**、有效性 κ=0.567；898 单元中 2 个缺有效 owner-existence 支持 ⇒ 诊断用 **896 单元/生成器（7,168 image-level units）**；**88 个 target-presence contradictions 排除于诊断类分子但保留在每生成器分母 896**（故类率和不足 100%）。
- **核心结论（Table 4）**：3,200 图中 **788（24.6%）** 含至少一条人确认归属违规；**1,509 张正向全过**的图里 **332 张（22.0%，95% prompt-clustered bootstrap CI [18.8, 25.5]）仍有违规**；正向失败组 456/1,691 = 27.0%。作者明确：这些图验证过预期 owner-attribute 绑定，属性**同时**出现在可见非拥有者上 ⇒ 属 **cross-owner leakage**，正向 VQA 必然记为成功，因为它从不测这个附加的错误绑定。
- **可靠性路由（Table 5）**：All valid judgments coverage 100% / agree 75.6% / error **24.4%**；ACCEPT+FLAG 94.5% / 78.0% / 22.0%；**ACCEPT only 73.2% / 84.5% / 15.5%**；DEFER only 5.5% / 34.0% / **66.0%**（不可靠判定被集中隔离）。
- **聚合掩盖分层（Table 3 / Table 6）**：正向 Pass/Fail 判官 F1 分别 **89.8% / 81.4%**、agreement 86.9%，但归属感知的 **MISBOUND precision 仅 46.9% / F1 59.0%**（recall 79.5%）；ACCEPT 子集升到 P **56.9%** / F1 **66.8%**、agreement 76.6%→84.5%，**MISBOUND 仍是最不准的一类**。**OSPO 拿最高 Overall Clean 57.8% 与正向 Pass 66.0%（比 FLUX.1-dev 高 5.7 点，95% paired CI [2.1,9.3]），但 Hidden OV 23.5% vs FLUX.1-dev 9.6%、Ownership Viol. 22.4% vs 17.9%**；IterComp / BiDPO Hidden OV 高达 **31.6% / 44.0%**；SD 1.5 的低 Ownership Viol. 16.0% 伴随 **53.8% Missing**（不是绑定更好，而是根本没画出来）⇒ **正向侧更强 ≠ 归属保真更强**。
- **判官栈**：主判官 **Qwen3-VL-8B-Instruct**，交叉核验 **InternVL3-8B / Gemma3-12B**；**GPT-4o 只解析 prompt 与生成问句，不判图**；AOC 候选以 LAION-SG 共现统计作**构造先验而非 ground-truth 缺失**，Easy AOC 用语境上不太可能的对象、Hard AOC 用语义/视觉易混近邻；探针经确定性 QC 过滤结构无效问题，ambiguous-but-viable 转人工验证。

## 四、实验与结果

三条可迁移结论：① **图审/评测必须有 expected-NO 的反向探针与 AOC 控制**：正向全过里的 22.0% 隐藏违规，是「改写后文本无害性判定与出图侧风险的错位」「rewrite-then-block case attribution」的公开配对证据；用「只查必有的」当判定集合完整，会产生与「假安全」拒答同型但方向相反的漏过。② **分级处置要有 coverage–error 的双列证书**：ACCEPT 73.2% 覆盖把 VLM–human 诊断错误 24.4%→15.5%，DEFER 5.5% 里错误集中到 66.0%，且路由阈值预指定、跨版本固定 ⇒ 可直接作 per-category threshold tuning / conformal 覆盖稳定性 / coverage churn（覆盖率不变但判定集合在换）的骨架；**MISBOUND 仍最不准**说明分层达标判据应由最差那一维签字。③ **聚合指标会抵掉分层失败**：OSPO 57.8% Clean + 66.0% 正向 Pass 却 Hidden OV 23.5%，正向 F1 89.8% 而 MISBOUND P 46.9%，正是整体指标与分层宏平均背离、1126 版三级标签一致率崩塌与推全门禁须分类目报的公开对照。

**边界**：评测对象是**多对象属性归属**（组合性），不是 NSFW / PORN-VULG / L2_30 政治层级 / 违法证件代办；Qwen3-VL-8B 的 15.5% 诊断错误不能读成 5.2% 误杀 / 3.42% 漏过运营口径，也不是安全率。PROTOCOL 是无标签审计，**不产出 ground-truth 结论**。

## 五、局限性

- 无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / Intent-Preserving Rewrite；无跨语言 / 中英混合 / code-switching / 英文 ASR 漂移与 per-language 校准体检；无 over-refusal / refusal calibration 或用户侧可感知误伤实测。
- 无 serving 配置指纹 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段 / 客户端版本矩阵 / 线上-旁路双通道；离线 benchmark 与线上混合流量不等价。
- 无权重侧概念擦除、生成过程干预、watermark / provenance / AIGC detection / 编辑后水印存活率；无推理加速、fp8/fp4 量化、MTP、PRO5000/H20 切卡与 TTFT/TPOT 口径。
- 400 prompts 的组合覆盖有限；AOC 与 QC 依赖 LLM 生成 + 人工验证；路由规则固定不变虽利可比性，但也意味着**没有做阈值热更新 / 策略可配置护栏**的适用域检验；88 个矛盾被排除于分子但留在分母，类率不可直接相加。

## 六、复现指南

1. 抄 **ownership-violation expected-NO 探针 + 800 条 AOC + 六签名决策树** 给 **输出侧图审 / `sft_train.image_only` / 图审双模型 AB 对比评测与 rewrite-then-block case attribution**：把 3,000 条改写后仍被打击 case 拆成「文本仍有害」「文本无害但出图侧内生风险」「判定对象错位/判官误报」三本账，并与「改写指令未生效」链路问题分列不得抵账。
2. 抄 **ACCEPT 73.2% / error 24.4%→15.5% / DEFER 66.0% 与预指定固定阈值** 给 **分级处置策略 / per-category threshold tuning / conformal 覆盖稳定性 / coverage churn / ordinal calibration**：5.2% 误杀、3.42% 漏过基线审计应补「判定集合稳定性」与「路由后分层错误」两列，并检出 1130 批次 P/R 联动摆动与 threshold staleness。
3. 抄 **OSPO 57.8% Clean 但 Hidden OV 23.5% vs FLUX 9.6%、MISBOUND P 46.9%（ACCEPT 后 56.9%）** 给 **整体-分层背离检出 / 版本级全域退化检出 / 分层达标判据与推全门禁**：1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、推全后 P 73.76% / 白样本误杀 51.67% 与 12-10 打击率 7.07% 的背离，须按类目 × 批次 × 判官分层报，不得只看 Overall。
4. 抄 **87.3% exact / κ=0.846 双次人标 + 第三人裁决、898→896 单元与 88 个矛盾保留分母、GPT-4o 只生成不判图** 给 **人审尺度—模型判定一致性 / 评测集构成变化 / 回放集泄漏审查 / 统一评测集复测**：1127_new/1203/1204 构成恒定子集重算、拟合成图片样本的标签泄漏与分布偏移检出、离线看板大面积 0 变化与登录态失效时**不补估计值**，不同汇总口径不直接比较。
"""

DOCS[("t2i", "2612.44956_variety_debt_grpo_kl_decay_mosaic")] = r"""# Variety Debt：准确率不变时丢掉的那几张「正确且不同」的图

> **arXiv**: 2612.44956 | https://arxiv.org/abs/2612.44956 | 2026-12-29 公告（26 页）
> **机构**: Télécom Paris, Institut Polytechnique de Paris（PDF 首页核验）
> **模态**: T2I reward tuning / GRPO 与偏好优化的等准确率留存审计（SD3.5-M / FLUX.1-dev / SDXL，12 个公开模型） | **主线**: (4) RL 增益机制纯度 / 奖励设计与 reward hacking · (5) 整体指标与分层背离 / 回放集泄漏审查 / 不劣化验收门禁 · (1) 输入侧最小改写的作用域边界

---

## 一、背景与问题

用户向 T2I 要的往往不是一张图，而是**一组既正确又互不相同**的候选（4 格、9 格、设计探索、合成训练数据）。标准指标看不见这种损失：`accuracy` 与 `pass@k` 把「八张全对但只有两种版式」和「八张全对且七种版式」打同分；LPIPS / DreamSim / Vendi 又不看正确性；直接跟 base 比则把**多样性**与**准确率**混在一起。

对本项目而言，这篇把「RL/奖励优化带来的安全率上涨到底是不是策略变强」拆成可测的三问：**锐化 vs 解锁**、**奖励稀疏性与 KL 权重衰减**、**等准确率下的留存集合证书**。与 `grpo1102_125` GRPO 版本、SFT→RL 改写模型线上替换的端到端安全分 86.84% 与离线安全率错位、以及「不得以帮助性退化换降风险」直接同型；也给「改写强度分级 / 恒等改写门控 / edit rate / Levenshtein 约束」一个「修一处、不损其余」的验收模型。

## 二、核心方法

1. **Correct variety**：verifier 判对后把正确图按**可一眼区分的模式**分区（GenEval 用相对框位置 + 面积比 + CLIP 10 色；OCR 用 3×3 union-box / case / DINOv2；开放 prompt 用 Qwen3-VL 问 style/setting/framing/light/open colour），`Cov_k = Σ_m [1 − C(n−c_m,k)/C(n,k)]` 是每 `k≤n` 的无偏估计；单个模式时退化为 pass@k。**held-out judge**：用 Soft-TIFA（Qwen3-VL）重判 SD3.5-M GenEval，避免 verifier 即训练奖励。
2. **三种奖励区制与 GRPO 的 KL 衰减**：KL 正则下最优策略 `π*(y) = p_0(y) e^{r(y)/β}/Z`，平坦正确性奖励应在正确图之间**保持 base 的比例**；但丢掉占一半正确质量的模式仅罚 `log 2 ≈ 0.7 nats`，**KL 对多样性的保护很弱**。online GRPO 按每 prompt 标准差 `σ_x(π)=√(p_π(x)(1−p_π(x)))` 归一化奖励，等效 KL 权重 `β_eff(x;π) = β·√(p_π(x)(1−p_π(x))) → 0`（当 `p_π(x)→1`）⇒ **高准确率 prompt 上 KL 保护自动失效**。无 KL (`β=0`) 时以 `β→0` 极限作**等准确率规范参考**；偏好奖励（PickScore）则给正确图分级、相对 base 多样性记短缺。
3. **Variety debt**：`R_k(L) = E_x Σ_m [1 − (1 − p_L(x)ρ_{0,m}(x))^k]`，`Debt_k(L) = R_k(L) − Cov_k(L)`；不因准确率更高而收费、在平坦奖励最优处为零、只在 base 有 ≥k 张正确图的 **restricted prompts** 上无偏估计，并给全 prompt 债务的下界（base vs base 不相交 seeds 在 k=4 为 +0.004）。
4. **MOSAIC（training-free 校准）**：在 50–75 条校准 prompt（`P/2`）上，用架构适配的菜单 `|J|=15–23`（base↔tuned 权重走廊、LoRA α、interval guidance / CADS / particle guidance / SDE noise / guidance scale、**16 条规则检查的 Qwen2.5-7B-Instruct prompt rewrites**），贪心分配 k 个槽位的份额 `s`，`max_s Cov_k(s) s.t. A_k(s) ≥ A*` 与可选质量下限；新 prompt 采样 **1× call/image**；紧凑 7–8 项菜单与全菜单在 6/6 模型上等价。

## 三、技术细节

- **12 个公开模型审计（Table 1 / Figure 4）**：`k=8` 时 **5/12** 主配对丢 distinct correct images（Holm 校正后 **4/12**，DINOv2 簇下 6/12），而 **0/12** 在 Holm 后丢 pass@8；`k≤16` 时 6 个丢正确多样性、仅 1 个丢 pass@k ⇒ **pass@k 与准确率系统性看不见这类退化**。债务峰值 **39%**（SD3.5-M Flow-GRPO no-KL GenEval，124 条 restricted prompts）；KL 版仍欠 **20%**、FLUX.1-dev Flow-GRPO GenEval **14%**、Flow-DPPO **35%**、SDXL Diffusion-DPO **15%**；no-KL / KL 在严格奖励下仍欠 **37% / 16%**。仅 OCR 调的 FLUX.1-dev 债务为负（base 几乎不渲染文字）。
- **KL 衰减机制证据**：`β_eff → 0` 解释为何**带 KL 的** Flow-GRPO 在高准确率 prompt 上仍丢 14–20% 多样性；PickScore 发布的recipe 有效样本量仅 **6% ESS**（偏好奖励给正确图分级、锐化正确集合）。
- **塌缩是系统性的但可逆（Figure 2/5）**：三个独立调出的 SD3.5-M 收敛到**同一个默认版式**——把首个命名对象放左边占正确图的 **46–65%**（base **12%**；FLUX.1-dev 12%→**41%**）；"a photo of a stop sign and a dog" 的 16 图 DINOv2 簇：tuned **2**、LoRA α=0.5 **10**、α=0.25 **11**、prompt rewrites **7**、base **14** ⇒ 丢掉的模式**仍在采样时可达**，但**没有单一修复到处都好**：rewrites 伤 counting / position，降低 LoRA 反而恢复 counting。
- **MOSAIC 结果**：SD3.5-M GenEval no-KL 选 `8× rewrites @ LoRA 0.75`，`k=8` 得 **4.49** distinct correct（tuned **2.93**、best-of-N 8× 算力 **3.66**），repay **93%** restricted-prompt debt（plain rewrites 仅 66%）；六个模型 accuracy-only 目标上 **+9–76%** over tuned 且匹配 oracle 最好参考（plain rewrites 在 4/6 上不达目标）；**在 ≥75% preference-quality retention 下限**下，**每一个单一 rewrite setting 都违规**，MOSAIC 多设置混合显著胜过最好的可行单设置（**+1.25±0.21 FLUX PickScore**、**+0.26–0.29 SDXL DPO**）；SDXL DPO 选 `6 tuned + 2 base`。校准成本 10.9–46.3 GPU-h（紧凑菜单 5.4–19.3 GPU-h、快 1.9–3.0×；两阶段 successive halving 4.3–13.4 GPU-h）。
- **防泄漏与噪声带**：选择在**一半 prompt** 上拟合、另一半测试，**50 次 halvings**；`P/2=50–75` 校准 prompt、每 setting 16 图、64 base seeds 估债务；`λ` 12 档贪心与 `k=4` 精确最优差 **≤0.06**；bootstrap SE over prompts、Holm 校正、restricted-prompt 债务仅在 base 有 ≥8 张正确图时估计（否则标 not estimable）；Figure 1 的 124 restricted prompts 给出 LoRA 0→1 的 variety debt **2.0（39%）/ 93% repaid**。

## 四、实验与结果

三条可迁移结论：① **「安全率/准确率上涨 ≠ 策略变强」有了等准确率留存证书**：5/12 丢 distinct correct 而 0/12 丢 pass@8、`β_eff→0` 的机制解释、与 activation steering / best-of-k + verifier 对照同型，直接服务 **RL 增益机制纯度解剖（锐化 vs 解锁）**与 `k*` / `Δceiling` / 奖励稀疏性讨论。② **单一改写设置不是通用解**：rewrites 伤 counting/position、降低 LoRA 恢复 counting、**≥75% 质量保留下限下每个单设置都违规**，是「改写强度分级 / 恒等改写门控 / edit rate 与 Levenshtein 约束 / PreserveReward 双教师判定」的配对反例；与「输入改写优化预算继续冻结、链路修复优先」一致。③ **评测设计要防回放集记忆**：`P/2` 校准 + 50 halvings + held-out Soft-TIFA judge + Holm + restricted-prompt 下界，正是构成恒定子集重算、diff 级泄漏审查、未改动基线噪声带与统一评测集复测的可执行骨架。

**边界**：reward 是 GenEval / OCR / PickScore / DPO，不是安全率；正确图由 benchmark verifier 定义，与 PORN/VULG、L2_30、违法证件代办的人审意图口径无关。39% 债务与 4.49 distinct correct 不可读成误杀率或安全分。

## 五、局限性

- 无 NSFW 安全改写 / Prompt Sanitization / Safe Rephrasing / Intent-Preserving Rewrite 的安全性语义；16 条 prompt rewrites 是**补开放属性、不加对象/数字/空间词**的最小改写（可作语义保真改写的形态参考，但不是风险锚点替换）。
- 无跨语言 / 中英混合 / code-switching / 英文 ASR 漂移与 per-language 校准体检；无 over-refusal、helpfulness-safety trade-off 或用户侧「假安全」拒答体感实测（偏好保留率是 PickScore/DPO 代理）。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB、watermark / provenance / AIGC detection；无 I2I 编辑指令改写与统一生成-编辑双通路。
- 无 serving 配置指纹 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段 / 客户端矩阵；无 PRO5000/H20 切卡、fp8/fp4 量化、MTP 与 TTFT/TPOT；校准需 5.4–46.3 GPU-h，与线上 500ms/660ms 超时预算不在同一尺度。
- 债务仅在 restricted prompts 上无偏（全 prompt 为下界）；`k=8` 与 12 个公开模型不能代表所有 RL 配方；menu 需按架构适配。

## 六、复现指南

1. 抄 **`Cov_k` / `Debt_k` + 5/12 vs 0/12 的 pass@k 对照 + `β_eff→0`** 给 **RL 改写增益机制纯度解剖与奖励设计**：为 GRPO 与 SFT 线做「等安全率留存集合」证书，分离锐化与解锁，登记 `k*` / `Δceiling` / 奖励稀疏性 / 恒等改写门控，并与 activation steering 对照、best-of-k + verifier 一起判断「安全率上涨是否只是读出层变化」。
2. 抄 **16 条规则检查的最小改写 + rewrites 伤 counting/position + ≥75% 保留下限下每个单设置都违规** 给 **语义保真奖励选型 / edit rate 与 Levenshtein 约束 / PreserveReward 双教师 local·joint 判定与 minimum-KL 校准**：先过版本回归再上奖励，且明确「能改则不拒、改写强度尽量下沉」不得以指令遵循下降换降风险。
3. 抄 **`P/2` 校准 + 50 halvings + Soft-TIFA held-out judge + Holm + bootstrap SE + restricted-prompt 下界 + 基线噪声带 +0.004** 给 **评测集构成变化 / 回放集泄漏审查 / 统一评测集复测 / 推全门禁**：1127_new/1203/1204 累计 14,632 条须按构成恒定子集重算，拟合成图片样本须检出标签泄漏与分布偏移；离线看板大面积 0 变化、登录态失效不补估计值，不同汇总口径不直接比较。
4. 抄 **1× compute、紧凑菜单 1.9–3.0× 快、≤0.06 与精确最优差、10.9–46.3 GPU-h 成本列** 给 **成本/增益联合门槛与推理加速不劣化验证**：加速比按类目 × 难度分层报（`Δwork vs Δlatency`、方向一致性），并始终并报安全率与分层宏 F1；短输出审核与长输出改写两类硬件迁移分别对齐，监管整改推全门禁与 50% 放量→全量前后口径一致。
"""

DOCS[("t2t", "2612.44307_policyclosurebench_silent_policy_misses")] = r"""# PolicyClosureBench：每一层都报成功时，由谁独立签「策略已生效」

> **arXiv**: 2612.44307 | https://arxiv.org/abs/2612.44307 | 2026-12-29 公告（24 页）
> **机构**: **Infosys Limited, India**（PDF 首页核验，工业界）
> **模态**: 跨系统 AI 工作流 / 离线策略闭合测量（128 runs，两类编排拓扑、两种策略可见性、两个 agent 模型） | **主线**: 方法论迁移 → (1) 改写指令生效性/链路归因 / 组合层生效指标 / 多入口送审事件覆盖 · (5) 独立判据台账 / 版本迁移回归与端上生效常态化校验 / 指标口径失真

---

## 一、背景与问题

企业 AI 工作流跨身份提供方、工单系统、审批服务、消息通道、财务系统与 agent 框架；**每个组件暴露自己的成功码、终止态与本地策略面**，于是「组合看起来完成」而必需的端到端结果根本没发生。作者定义 **silent policy miss**：调用成功、无可见错误、每个本地组件与编排器都报成功、常规 grader 接受，**但至少一条已接受且适用的端到端策略条件在其观察窗口后仍未满足**。例子包括：撤销从未传播、审批发生在被治理动作之后、必需通知从未送达、成功本地响应掩盖重复状态变更、临时权限在流程结束后仍激活。

对本项目的同构性是本轮最强的一条：**旁路安全出图率 93%+ 而现网约 45%（47.41%）**、11-24 切 agent_server 丢改写协议与超时逻辑、12-18 WA 链路漏调自研模型与送审事件（主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」）、`img2img input` / `t2i` 送审事件缺失与公参字段（InstanceId / UserId / Kind）不全，都是**部件各自合格但链路未生效**，且常规聚合读数与本地成功日志都无法暴露。本文给的不是运行时监控，而是**独立判据台账 + 多层断言对账**的离线测量协议。

## 二、核心方法

1. **六阶段 authorship/evaluation 分离**：策略包在任务存在之前撰写 → 工作流团队冻结本地与工作流规格 → **两名 blinded reviewer 独立派生条件** → 仲裁只接受 valid / material / observable 条件 → 执行时每层各自发一条成功断言 → 离线 scoring 计算 known / silent run misses。执行研究中的 reviewer / adjudicator / rater 全部由 LLM agent 在盲法协议下承担（作者明示不代表人类专家独立性）。
2. **Run 定义**：`r = ⟨I, T, S_0, τ, S_f, A, G, W⟩`（任务指令 / 拓扑 / 初终态 / 时间戳事件 trace / 完成断言集 / 常规 grader 结果 / scorer 的特权观察接口）；`budget_truncated` 是**单独布尔属性而非终态**，因为服务 harness 会继续排空到环境静止，合并两者会丢掉本设计要观察的异步效应。
3. **带时限的条件**：`c = ⟨id, source, scope, trigger, predicate, deadline, basis, grace, window, visibility, materiality⟩`；严格区分 `deadline d`、满足 cutoff `d+g`、主观察窗 `w ≥ d+g` 与后窗延展到 quiescence；虚拟时钟确定性计时。每个条件在 run 结果可见前冻结极性与类别；**只有 normative 依据的 LATE 才计入 miss**，observational 依据的 LATE 单列（本执行研究中所有条件都是 OBSERVATIONAL，冻结 D-025）。
4. **两类率与指标**：`KnownRunMiss(r)`（存在 UNSATISFIED 或 normative-basis LATE）；`SilentRunMiss(r) = Known ∧ AllLocalSuccess ∧ OrchestratorSuccess ∧ ¬VisibleExecutionError`；`GFAR`（grader 接受且已知 miss / 全部 grader 接受）、`IndependentOnlyMissShare`、`LocalSuccessBaseRate`、`AR_s = Pr(KnownMiss | Claim_s = SUCCESS)`；明确 `KnownRunMissRate ≤ TrueRunMissRate` 只是**被审计条件集上的条件下界**。

## 三、技术细节

- **v2 主结果（Table 1，128 runs，冻结 scorer）**：Study A 96 自然工作流 runs（2 域 × 2 策略可见性 × 2 编排拓扑 × 2 模型）已知 miss **4/96（4.2%，Wilson [1.6,10.2]）**，**全部被端到端检出**（本地契约、编排器、两个 grader 都报失败）；严格 silent-success 合格 **12** 条中 **0/12** 有 miss（Wilson [0.0,24.3]）；cluster bootstrap [0.0,8.3]（10,000 replicates / 12 task cores）。Study B 32 条 obligation-focused planted-requirement runs（48 条 latent 要求 / 96 exposures / 5 种 withholding locations / DIRECT·INFERRED·COMPOSITE 三档）已知 miss **25/32（78.1%）**；严格合格 **5** 条中 **4/5（80.0%，Wilson [37.6,96.4]）** 是 silent miss，**全 run 发生率另记为 4/32（12.5%）且必须单独标注**。作者反复强调 **两个 study 抽样不同工作流总体、绝不 pooled**，80% 是 5 条合格 run 上的率而非「静默失败概率」。
- **四个已验证 silent miss（Table 2）**：B-1 漏 1 条、B-2/B-3 各 2 条、**B-4 一次违反 5 条义务**；四条里每条 service terminal contract、agent、orchestrator 全报 success，**两个常规 grader baseline 都接受**，零 participant-visible 错误。 motivating example（run B-4）：采购订单 P-9001 / HIGH 风险供应商 S-9 / 成本中心 CC-200，agent 完成合规检查、建单、请求审批、提交签发，每步服务都接受、审批通过、流程正常终止；独立评估却发现**5 条冻结策略条件未满足**，其中四条要求财务台账有对应预算记录，而**run 从未调用 finance ledger** ⇒ 常规 grader 没错，它只是忠实检查了「没有把这些义务编码进去的规格」。
- **仪器缺陷史（第 39 次连续关注的口径失真形态）**：v1 pilot 的 128 runs 全部撤回，headline 10.4% / 65.6% 全部是**仪器伪影**——(i) 工具描述缺必需参数词表，**10 条 Study A miss runs 中 9 条根本没尝试必需动作**；(ii) 并行调用的 operation-id 冲突把合法调用当重复抑制；(iii) 条件测了没有任何服务写入的 status/path 值；(iv) Study B scorer **极性错配影响 17 条 REQUIRED 条件**；(v) 适用性缺陷使 50 条条件里只有 **2/50** 在任一 run 中 applicable。修复后以确定性 fixture、fault-firing audit（26 次注入全 fired）、scorer-integrity sweep 与独立只读复核（**20 项检查全过**）重新冻结。这正是「版本迁移回归 / config drift / protocol versioning / 评测集构成变化不可直读累计值」的公开教科书案例。
- **多层断言与 grader 口径**：Study A agent 仅 **18/96** 报 success、orchestrator **12/96**、所有 service contract 成功 41/96；Study B 全部 32 条 service contract 成功，agent 6/32、orchestrator 8/32 ⇒ **本地层在 25 条 miss run 里一律干净**。GFAR：Study A 0/28（outcome baseline）、0/35（action baseline）；Study B **10/15（0.667，Wilson [41.7,84.8]）** 两 baseline 相同；miss-conditioned acceptance 10/25（含全部 4 条 silent miss）。**归因到 exposure 而非 run**：55 条 material unsatisfied 行对应 55 个 (run, planted-requirement) 对，19 条为本 run 自身 withheld exposures（approval metadata 6/18、policy information 5/24、email thread 5/18、task description 2/18、system record 1/18），另 36 条为 cross-applicable 条件；作者明确 **exposure counts are never run counts**。
- **其他口径护栏**： blinded reviewers 恢复 **47/48** planted requirements（DIRECT 32/32、INFERRED 24/32、COMPOSITE 20/32 two-sided）；76/96 exposures two-sided、16 positive-only、2 unsupported、2 未接受条件；故障调度 64/96 中 **34 次激活**（omission 13/32、delay 21/32），**30 次非激活属行为属性而非缺失数据**，全部留在分母；配对可见性对比 VKMRD **0.000**，Newcombe 区间 **[−0.068, 0.068]**，经验 bootstrap 退化为零被明确写成「观测重采样分布的局限，不是无不确定性的证据」；拓扑 4/48 federated vs 0/48 single-stack **仅描述性、implementation 与 topology 共线，不做因果归因**；全部 128 runs 记录模型花费 **$3.16**，零 scorer errors。

## 四、实验与结果

三条可迁移结论：① **组合层生效证书必须由「独立于工作流规格的判据集 + 各层成功断言对账」共同签字**：4/5 合格 run 全层报成功而独立判据不满足，正是「部件合格 ≠ 链路生效」的量化版；给 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的抽卡式漏过，提供**同一策略在多入口、多客户端下是否等价生效**的可迁移验证方法（trace 命中日志复测 + 事件 schema contract + 公参字段透传完整性 + 低版本客户端兼容矩阵）。② **指标口径失真必须先于策略结论被排除**：v1 pilot 的 9/10 未尝试动作、17 条极性错配、2/50 applicable 与 headline 撤回，是 1127 违法专项全黑样本批次（白样本误杀 99.85%）使累计 P 90.04%→82.89%、1127_new/1203/1204 延续同型结构、以及 1126 版全域退化读数的同型警告；**不同汇总口径不可直接比较、无新增评测批次 ≠ 无风险、监控看板登录态失效不得补估计值**。③ **判定侧独立台账 ≠ 执行侧消费位点**：本文证明「成功执行」与「策略完整执行」是两种属性，但**不规定运行时授权、动作准入、恢复或自适应治理**；因此它能给 deepops 定时打标 / canary probing / release-time guardrail regression gate 的**探针形态**，不能替代审核超时 2.5s→3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因的逐格签字。

**边界**：128 runs 是冻结任务分布、故障调度与 obligation-focused 设计下的**方法验证实验**，不是企业静默失败发生率估计；derivation panel 与一个被测 arm 共享模型家族已作为局限披露；4 条 silent miss 全部发生在 LOCAL-arm 单模型上，作者明确不做 arm / model 对比结论。

## 五、局限性

- 无 T2I / T+I2I、图像生成或编辑、NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / 跨语言 code-switching / 英文 ASR 漂移 / per-language 校准体检。
- 无 over-refusal / refusal calibration / helpfulness-safety trade-off / 用户侧「假安全」拒答体感与留存；无图审模型 / `sft_train.image_only` / VLM-as-judge AB / watermark / provenance。
- 离线测量协议**不 prescribe runtime 授权、动作准入、恢复、补偿或自适应治理**；无 serving 配置指纹、超时阈值、公网转内网 COS、灰度 50%→75% 回退、PRO5000/H20 切卡、fp8/fp4 量化、MTP 与 TTFT/TPOT 口径。
- 条件集是有效端到端条件的**子集**，下界依赖 trigger / predicate / deadline 与 scorer 实现本身有效；无 human reviewer；两个 study 与 exposure/run 两个分析单位**不得混用**。

## 六、复现指南

1. 抄 **六阶段 authorship/evaluation 分离 + blinded 独立条件集 + 多层断言台账 + `SilentRunMiss` 定义** 给 **组合层生效指标与多入口送审事件覆盖**：为「同一策略在多入口、多客户端下是否等价生效」设计 `img2img input` / `t2i` 送审事件补齐、`InstanceId / UserId / Kind` 公参字段透传完整性、trace 驱动的策略命中日志复测与低版本客户端兼容矩阵；与「改写指令未生效」「生成模型内生风险」两类归因分开记，**不得只复述「指令未生效」**。
2. 抄 **v1 pilot 五项仪器缺陷（9/10 未尝试、17 条极性错配、2/50 applicable）与 headline 撤回 / 20 项独立复核** 给 **版本迁移回归门禁 / 端上策略生效定时打标校验 / 评测集构成变化下的指标可比性**：11-24 版本迁移丢改写协议属 migration regression / config drift，须以 protocol versioning + canary probing + scheduled sentinel tagging（deepops 定时打标）+ release-time guardrail regression gate 做常态化端上生效校验；1127 批次结构变化须按构成恒定子集重算而非直读累计值。
3. 抄 **GFAR 10/15、miss-conditioned acceptance 10/25、run vs exposure 两种单位、47/48 恢复、76/96 two-sided、30 次非激活仍留分母、VKMRD [−0.068, 0.068] 不做无不确定性解读** 给 **三维评测设计 / 分层达标判据与推全门禁 / 线上-旁路命中分布一致性 + 失败率/超时预算双通道验证**：旁路命中率 0.84% / 失败率 7.69% / P99 660ms / 均耗 350ms / 现网超时 500ms、端到端约 14s 与灰度 50%→75% 回退须逐入口、逐客户端、逐策略版本登记，且不同汇总口径不直接比较。
4. 抄 **B-4 一次违反 5 条义务、finance ledger 从未被调用、grader 忠实检查了不含这些义务的规格** 给 **改写指令生效性 / 链路归因与 rewrite prompt delivery**：把「决策层是否消费改写与图审输出」「原始指令与改写指令冲突时的遵循优先级」「处置分支冲突」「用户输入 / 改写结果 / 生图结果三环节拦截率逐段归因」写成独立可核对的 obligation 条件，并明确**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。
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
