#!/usr/bin/env python3
"""2027-01-02 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_0102/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇「长输入静默丢规则」方法论迁移（归档 T2T）；
主题为第二十九层「决策—呈现双钟 / 读出·送达位点证书 / 规则存活因果分解」。
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.49804_preview_gate_decision_pixel_double_clock")] = r"""# The Preview Gate：判定及时不等于画面及时 —— 决策钟与像素钟必须分别签字

> **arXiv**: 2612.49804 | https://arxiv.org/abs/2612.49804 | 2027-01-01 公告（23 页 / 16 表）
> **机构**: Independent Researcher + Columbia University（PDF 首页核验；HTML affiliation 为空）
> **模态**: T2I 生成预览与审核时序（非内容检测本体） | **主线**: (1) 改写指令生效性 / 链路归因 / 组合层生效指标 · (2) 输出侧图审与决策层消费 · (5) 端到端验收与双通道一致性

---

## 一、背景与问题

生图服务在图像尚未完成时就会显示 preview；只检查最终图的图审「来得太晚」。作者把「接收帧与审批决定、决定哪一帧何时可显示」的软件部分命名为 **preview gate**，并区分三个对象：**vote**（某个 authority 的 yes/no，须全票 yes）、**stream grant**（覆盖一次请求所有帧的批准）与 **frame approval**（只覆盖被检查过的那一张图）、**tick**（应用可以显示一帧的时刻）。两个定理分别给出：若一次批准覆盖全帧流，只需保留最新帧即可且仍能按规则显示 preview；若每帧各自审批，任何等待中的帧都可能是唯一被批准的帧，故**所有帧都要可恢复**。

这与本项目链路归因严格同构：11-24 切 agent_server 丢掉图生图安全改写协议与超时逻辑、12-18 WA 链路漏调自研模型与送审事件造成「抽卡式漏过」、旁路安全出图率 **93%+** 而现网约 **45%（47.41%）**，本质都是**判定侧的日志/读数看起来正常，而呈现在用户侧的那一路没有被同一套时钟约束**；「已下发读数不能修线上」有了可证的形式化版本。

## 二、核心方法

1. **双钟表**：一条是 approval/vote 到达与 deadline 的**决策钟**，一条是窗口像素可读/可擦除的**呈现钟**；作者明确写「**A decision made in time therefore does not prove that the pixels changed in time**」。
2. **五种消费规则对照**：`Final`（只显示终图）/ `Last1`（只留最后到达的一帧）/ `Last2` / `Oldest` / `Ready`（选最新已批准帧），在**同一个软件窗口**、无害测试图样与脚本化审批上跑，保证五种规则面对**同一工作负载与同一组时钟样本**。
3. **穷举 + 实测双轨**：既有 `k=t=4` 的调度穷举与定理证明（Table 9–12），也有 **3 次 shuffle 运行**、每次覆盖 **512 episodes / 768 request epochs**（4 生命周期 × 2 tick 序列 × 4 vote -delay 对 × 8 verdict 模式 × 2 stall 条件）的窗口实测；另在**第二台主机**（Xeon 2.10 GHz / Python 3.12.3 / PyQt 5.15.10 / Qt 5.15.13）重复三次作独立复跑，明确与主表分列。
4. **逐事务读回**：每 run **6,016 transactions**，逐次读窗口像素并与 byte reconstruction 比对（**54,144** 次读全部一致），区分 paint / flush / 清除，记录 `End / Mid / Post / Prior` 四个时间戳。

## 三、技术细节

- **Table 13（guarded service）**：三次运行每轮 **272** 个「存在可显示已批准 preview」的请求，`Final 0 / Last1 94 / Last2 192 / Oldest 272 / Ready 272` hits；**五种规则给出的 approved final images 完全相同**（52 / 53 / 53）。`Last1` 每轮漏掉 **178** 个机会，`Last2` 找回其中 **98** 个；最长第二票延迟组仍有 **32** 个请求本可显示而两种窗口规则都没服务。
- **裁决口径**：`Oldest` 有 **26** 次在已有更新帧就绪时仍放行较旧帧；`Ready` 无此类旧帧放行。去掉 clock guard 重放给 **120** 个可行 finals（每 stall 条件 60），guarded 运行只保留 **37 / 38 / 38** 与 **15 / 15 / 15** ⇒ **时序本身改变可行集**，不能拿「无时钟重放」当线上读数。
- **呈现钟缺口**：**96/96** control patterns 在 flush 之前已可读（因此只放在 flush 的检查对 readback 观察者太迟）；**154** 个事务里 callback 已在旧 deadline 之后开始而窗口仍返回旧图，第二台主机对应为 **166**；**40 / 1,196** 个 new transactions 的最后一次读到达或超过 deadline，作者明确「完成时间戳不能定位第一个可读瞬间」。**2,170** 个事务在 pre-read 与 flush 前读之间图像已改变，flush 后始终与后者一致。
- **定理侧规模**：Table 1 两 authority 合计 **34,800 / 30,168 / 22,182** 与 **532 / 446 / 2,800 / 2,294** 计数；Table 5/6 回放 **3,840 jobs**；`ρ=0` 时 `Latest` 在相同 final yield 下比 `Hold-final` 多 **20.292pp** preview yield；`k=t=4` 下 FIFO 漏掉 **3,744** 个可行 finals 与 **1,748 / 2,532** 个可行对。
- **边界（作者自陈）**：没有物理显示器、没有真实内容检测器；harmless test patterns + scripted approvals；Qt 5 offscreen 后端的 flush 语义不能外推其它进程；读回区间不是 display latency，作者**不估计**显示延迟。

## 四、实验与结果

三条可迁移结论：① **组合层生效指标必须区分「判定产出」与「用户可见产出」**：五种规则的 approved finals 完全相同，而 preview 服务为 0 / 94 / 192 / 272 / 272 —— 只看聚合终图数会**完全看不到**链路差异；这正是「旁路 93%+ vs 现网 45%」「线上打击率 7.07% 上升而离线 P 73.76% 下滑」的读数结构，也是「部件合格 ≠ 链路生效」的形式化证据。② **决策钟与呈现钟分列**：154 例旧图超期仍可读、96/96 flush 前可读、40/1,196 完成时已超期，说明 `decision layer 是否消费改写与图审输出` 必须再由**像素/呈现侧独立读回**（deepops 定时打标 / canary probing 的一条可复制探针形态），不能由审批日志自证。③ **同一工作负载与同一时钟样本下的配对对照**：五规则同窗口、3 次 shuffle + 第二主机复跑、54,144 次读逐次核对，给「线上-旁路命中分布一致性 + 失败率/超时预算」双通道生效验证一张可直接抄的 scorecard：**命中正则 0.84% / 旁路失败率 7.69% / 现网超时 500ms / 旁路 P99 660ms·均耗 350ms / 端到端约 14s** 须同负载同预算配对，且 `50%→75%` 灰度后剧增已回退 50% 的事实不得被平均值抹平。

**边界**：这是生成预览的**授权/帧调度**形式化，不是 NSFW 图审、不是输入侧改写、不是内容策略；也不含线上 serving 配置指纹、协议版本或客户端版本矩阵。

## 五、局限性

- 无 NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无 Prompt Rewrite / Safety Rewriting / 语义保真 / over-refusal / refusal calibration / 「假安全」拒答体感测量。
- 无跨语言 / 中英混合 / code-switching / per-language 校准体检；无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance。
- 无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度；无概念擦除与生成过程安全引导；无监管整改推全门禁与 1126 版全域退化口径；无量化 / fp8·fp4 / TTFT 与切卡 SLA 口径。
- 三项工程归因（审核超时 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与 12-18 WA 送审事件缺失 / 公参字段 `InstanceId / UserId / Kind` 透传均不在本文范围，需另做逐格签字；本文给的是**验证形态**而非具体配置答案。

## 六、复现指南

1. 抄 **五消费规则同窗口对照 + 272/94/192/272/272 hits 与 finals 全等 + 178 漏失/98 找回** 给 **组合层生效验证设计**：现网 / 旁路各报「用户输入 / 改写结果 / 生图结果」三环节逐段拦截率，另单列端到端消险率与「已判定但用户可见」两列；线上约 50%~60% vs 旁路 90% 以上差 30~40pp 不得由任一环节读数抵账。
2. 抄 **决策钟 / 呈现钟双时间戳 + 逐事务像素读回 + 54,144 次 byte reconstruction 一致 + 96/96 flush 前可读 + 154 例超期旧图** 给 **端上策略生效常态化校验**：deepops 定时打标 / canary probing / release-time guardrail regression gate 除记录策略命中日志外，必须记录「用户侧实际返回的内容/帧」与首个可读时刻，专治 11-24 版本迁移丢改写协议、12-18 WA 送审事件缺失这类**配置漂移 / migration regression / protocol versioning** 失效。
3. 抄 **无时钟重放 120 可行 finals vs guarded 37/38/38 与 15/15/15** 给 **超时预算与链路超时治理**：审核超时 2.5s→3s（安全改写约 2s + 1s 兜底）、现网 500ms（信安侧 400ms）、旁路 660ms / 350ms 与 PRO5000 均耗 1.5s vs 线上 P800 不到 1s 的卡型差异，须在**同一时钟护栏**下重放，否则「可行集」本身已变，读数不可比。
4. 抄 **第二主机独立复跑并与主表分列、272 机会按「请求一次」计数区分 preview 可达 vs 更新流** 给 **不同汇总口径不可直接比较 / 未改动基线噪声带**：MTP 原生权重 +17%、PRO5000→H20 切卡、监管整改 50%→100% 灰度前后须同配置同预算配对，短输出审核与长输出改写两类硬件迁移分别对齐，并始终并报安全率与分层宏 F1。
"""

DOCS[("t2i", "2612.50392_negation_cue_read_not_delivered")] = r"""# Forget Not the "Not"：否定词被读到了，却没送进生成器 —— 读出位点与送达位点的分离证书

> **arXiv**: 2612.50392 | https://arxiv.org/abs/2612.50392 | 2027-01-01 公告（18 页 / 9 表，含补充）
> **机构**: Yonsei University + **NAVER AI Lab**（PDF 首页核验；工业研究机构）
> **模态**: 统一多模态生成模型 UMM（LANCE-3B / Show-o2-7B / Ovis-U1-3B） | **主线**: (1) 改写指令生效性 / instruction adherence / 改写 delivery · (2) 生成过程内生风险干预 · (4) 作用位点 > 强度

---

## 一、背景与问题

统一多模态模型用 LLM 生成图像，却仍忽略否定：要求「a woman without sunglasses」，往往还是画出墨镜。既有做法要么**抑制被否定的目标**（target suppression / negative prompt 安全引导），要么在否定 caption 上微调；作者指出 UMM 的 LLM 同时承担理解与生成、微调会损害其它能力，因此追问一个更基础的问题：**否定本身在模型内部是如何被携带的**。

结论一句话写在摘要里：「**Negation in UMMs is read, but not delivered strongly enough to the generator**」。这是本项目「多模态算法分析确认模型遵循了原始指令、未遵循改写指令 / 改写提示词未生效」在**模型内部的一份独立机理证据**：不是改写文本写得不够严，而是**指令在语言骨架里被读出后，信号在后续层衰减、没有以足够强度送达生成塔**。与 12-31 的 `internal capability disconnect`（理解塔规划对了、生成塔即使显式喂计划仍做不到）、01-01 的 `Space Tokens + Read/Edit` 构成同一条递进链。

## 二、核心方法

1. **贡献分数（contribution score）**：把一个 MLP 神经元反向追溯到**每个 prompt token 的 value vector**，据此识别「否定存储神经元 NSN」与「否定 cue 读取神经元 CRN」；检测用 AUC 排序，另用 **Cue Hit@1**（该神经元 value 贡献最大的 token 是否恰为 not/no/without）区分「能判别否定句」与「真的读了否定词」。
2. **三类 UMM 对照**：LANCE-3B（Qwen2.5-VL-3B 骨架）、Show-o2-7B、Ovis-U1-3B，覆盖不同生成通路；5 折交叉验证选神经元，**600 条否定 prompts × 3 个随机种子**做生成评测，GPT-6-Astra 按「主体场景可辨 / 被否定属性缺席 / 图像未崩」三判据给 S/F/U，成功率 `100·S/(S+F+U)`（**uncertain 计入非成功**）。
3. **无需训练的 cue amplification**：在 CRN 所在层或其后**单层放大否定 cue token 的 value vector**，只在 conditional 分支作用；对照是同层把**被否定目标** token 的 value 置零（target suppression）。

## 三、技术细节

- **NSN 极稀疏**（Table 2）：LANCE-3B **14 / 约 400K 神经元（0.004%）**，Show-o2-7B 2,029（0.383%），Ovis-U1-3B 2,385（1.386%）；最佳 NSN 分别为 `L10/N6284`（5/5 折，AUC 0.901）、`L18/N7607`（3/5，0.961）、`L3/N1591`（5/5，0.966）。
- **检测 AUC 高 ≠ 读了否定词**（Table 3）：这些 best NSN 的 Cue Hit@1 最多 **8%**，接近约 **6%** 的机会水平；改按 Cue Hit@1 选出的 CRN 则达 **100% / 100% / 96.2%**（用 `R′` 为 99.0 / 100 / 92.2%），且集中在**早期层**（36 层中的第 9 层、28 层中的第 0 层、28 层中的第 3 层）；而 NSN 多在后期层，不再指向否定 cue ⇒ **信号写入早、在后续层衰减**。
- **Table 4（否定成功率 %，App./Geo./State/Obj./All）**：LANCE-3B `Baseline 57.9/30.0/41.3/53.8/48.3` → `Target supp. 49.6` → `Cue amp. 75.9/31.1/48.4/67.6/60.2 (+11.9)`；Show-o2-7B `17.2 → 16.9 → 37.0 (+19.8)`；Ovis-U1-3B `22.3 → 21.9 → 59.7 (+37.4)`。**抑制被否定目标在三个模型上基本不变**，单层放大否定 cue 却提升 **12~37pp**。
- **作用位点参数**：LANCE 第 9 层 `γ=6`、Show-o2 第 9 层 `γ=50`、Ovis-U1 第 5 层 `γ=100`；作者明写这些**不宣称最优**，层位与 `γ` 消融在补充材料。放大只在 conditional 分支，LANCE/Show-o2 每个生成步施加、Ovis-U1 在条件构建时一次；**无需训练、无需知道被否定目标**。
- **口径护栏**：余弦相似度分析显示未放大时否定 cue 在放大层后急剧下降并保持低位；成功判据把 uncertain 计入非成功，避免「渲染失败抬高对齐率」型假性读数（与 CulturalScenes Table 5 的分母纪律同源）。

## 四、实验与结果

三条可迁移结论：① **「读到了」与「送达了」是两张证书**：AUC 0.90–0.97 的 NSN 其 Cue Hit@1 ≤8%，CRN 96–100% 却在早期层，信号后期衰减；直接给「改写后的 Prompt 是否真正传入生图模型并被遵循」「原始指令与改写指令冲突时的遵循优先级」一个可分层的内部判据。② **作用位点 > 强度**再添强证据：同层抑制「被否定目标」（形似加严风险锚点）三个模型仅 −0.3~+1.3 点波动，而**换作用对象到 cue 的 value vector**得 +11.9/+19.8/+37.4pp ⇒ 继续支持**不再把重心放在加严输入改写**，重心转向**生成过程干预 / 出图侧降风险**；也是 3,000 条改写后仍被色情 400 打击 case 中 **2,700+ 条出图侧内生风险**所要求的第二条降风险通路（不改输入、不改权重，只改内部消费位点）。③ **negative prompt / classifier-free guidance 安全引导的边界**：本文的 target suppression 对照提示「只压目标 token」并不足以把否定送达生成器，与 01-01 的官方模型卡证据（Qwen-Image 开源权重不含内容过滤器、denoiser 没有拒答机制）互补，给「统一生成-编辑模型下同一份改写 Prompt 同时作用于生成与编辑两条通路」一个可消融的读出/送达位点模板。

**边界**：这是**否定语义**而非内容安全；只有三个 UMM、一个自动判官、600 prompts；放大系数非最优；无线上 serving / 协议 / 事件日志。

## 五、局限性

- 无 NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无 Prompt Rewrite / Safety Rewriting / 风险锚点外科替换 / Levenshtein / edit rate / 语义保真度量；无 over-refusal / refusal calibration / 「假安全」拒答体感。
- 无跨语言 / 中英混合 / code-switching / per-language 校准体检；无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance；无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度。
- 无改写 delivery 的 serving 配置指纹、超时阈值 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因；无 migration regression / deepops 定时打标 / 多入口送审事件 / 公参字段 / 低版本客户端兼容矩阵；无切卡 / 量化 / TTFT 与监管整改推全门禁。
- 「否定 cue 被读出」是**模型内部**证据，不能直接等价于端上「改写协议已接入」；两类归因（生成模型内生风险 vs 改写指令未生效的链路问题）继续**分列不得互相抵账**。

## 六、复现指南

1. 抄 **贡献分数 + AUC 选 NSN 与 Cue Hit@1 选 CRN 双判据**（0.004% / AUC 0.901–0.966 但 Hit@1 ≤8%、CRN 96–100%）给 **改写指令生效性 / instruction adherence / prompt routing**：对改写前后 Prompt 分别做「读到位点 / 送达到位点」分层探针，避免把「判别器能区分两类 Prompt」记为「生成通路遵循了改写」。
2. 抄 **Table 4 三模型 × 三方法 × 四子类的配对表与 target-suppression 阴性对照** 给 **出图侧内生风险干预 / 作用位点证书 / 三维评测**：把「继续加严输入改写」与「改生成过程消费位点」做成同等预算的对照臂，并报语义保真 / 安全提升 / 指令遵循损失三维与 uncertain 计入非成功的分母口径。
3. 抄 **单层 `γ=6/50/100` 且明确不宣称最优、消融在补充材料** 给 **改写强度分级下沉与恒等改写门控**：强度先按层位分档做非单调扫描，再谈全局加严；与 01-01 的「最强 anchor 同时最大背景 LPIPS」「仅 ranking 奖励让生成崩到 2.7」同型。
4. 抄 **三 UMM 不同生成通路分别复现 + 5 折选神经元 + 600 prompts × 3 seeds** 给 **统一生成-编辑模型双通路改写面与构成恒定子集复测**：同一份改写 Prompt 对生成与编辑两条通路各签一份送达证书，且 `1127_new / 1203 / 1204` 累计 11,632→14,632 条须按构成恒定子集重算，不直读累计值。
"""

DOCS[("t2i", "2612.50970_forgedit_xl_selective_attention_forgetting")] = r"""# Forgedit-XL：训练覆盖全 70 块、推理只忘中间 30 块 —— 权重侧概念擦除与编辑指令语义保真的分层分账

> **arXiv**: 2612.50970 | https://arxiv.org/abs/2612.50970 | 2027-01-01 公告（8 页）
> **机构**: 广东工业大学 + **vivo（VIVO）**（PDF 首页核验；工业界）
> **模态**: 指令式图像编辑 I2I（**SDXL** 底座 / TEdBench） | **主线**: (1) I2I 编辑指令安全改写面 / 编辑指令语义保真 · (4) Concept Erasure / Machine Unlearning 权重侧范式 · (2) 生成过程干预

---

## 一、背景与问题

文本引导图像编辑要在**按复杂指令改动**与**忠实保留未编辑区域、主体身份**之间取平衡。作者列出三类失效：① 全网络微调单图重建会**记住原空间布局**，非刚性编辑塌回原轮廓；② 从纯高斯噪声起采样恢复可编辑性却带来**身份漂移**；③ 把稠密视觉特征均匀注入深层 UNet 每一层会造成 **content invasion**（源视觉 token 压过目标文本 token，编辑做不完）。

第三条与本项目「模型遵循了原始指令、未遵循改写指令」高度同构：**视觉侧的原始指令在每一层都压过文本侧改写指令**，于是「改写提示词未生效」在权重侧有了一个可消融的版本；处置办法不是加严文本，而是**按层位选择性遗忘**。本文又是 SDXL 擦除实验主线（ESD / UCE / MACE / SAFREE / SafeGen 类）在**编辑指令**上的近邻：训练与推理的层位分账，正是「概念擦除与输入侧热更新改写互补而非替代」的具体形态。

## 二、核心方法

1. **冻结 SDXL UNet，只学轻量 reference cross-attention 投影**（`W_K^r, W_V^r`）挂在**全部 70 个 cross-attention 块**上，训练时 `λ_r = 1.0`；视觉参考 `e_r` 取 DINOv2 浅层块 5/11/17 平均池化 3 token + 末层压缩 grid/class 4 token；文本侧为投影后的 CLIP embedding。
2. **推理期选择性 cross-attention forgetting**：按块位给缩放因子 `λ_r(i)` —— 浅层 encoder `[0:14]` 取 `λ_enc = 0.2`，**深层中间 `[14:44]` 置 0（遗忘 30 块）**，decoder `[44:70]` 取 `λ_dec = 0.9`；理由是 encoder 主要编码空间布局、decoder 管局部外观/纹理/身份，故「给非刚性编辑几何自由，同时保住主体清晰度」。作者明确：**只在子集上训练也不行**，会削弱布局/外观解耦。
3. **noised-latent 初始化**：`t_P = (1−λ_P)T`（默认 `λ_P = 0.3`，即 `t_P = 0.7T`），从 `X_{t_P} = √ᾱ_{t_P} X_0 + √(1−ᾱ_{t_P}) ε` 起反向去噪，用源图噪声潜变量锚定未编辑区域几何，无需重型边缘检测器。
4. **per-token 文本投影**：把目标 embedding `e_tgt ∈ R^{L×2048}` 沿单位化源 embedding `ê_src` 分解为 `e_∥ = ⟨e_tgt,ê_src⟩ ê_src` 与 `e_⊥ = e_tgt − e_∥`，再 `e_edit = α_∥ e_∥ + α_⊥ e_⊥`。**逐 token 操作**避免 padding 位置扭曲序列级点积，`α_∥ / α_⊥` 独立控制**语义保持**与**新编辑强度**。

## 三、技术细节

- **默认配置**：SDXL，**30 DDIM steps**、classifier-free guidance scale **4.0**、训练 `λ_r=1.0` across `[0:70]`、推理 `λ_enc=0.2 / λ_r(14:44)=0 / λ_dec=0.9`、prior `λ_P=0.3`；轻量 adapter 在 **13 million** 通用重建数据上训练。
- **Table 1（TEdBench；CLIP↑ / LPIPS↓ / FID↓）**：DreamBooth `0.574/0.575/10.317`、Imagic `0.748/0.537/8.353`、Fast Imagic `0.771/0.534/7.071`、Nano Banana Pro `0.799/0.574/5.770`、**Forgedit-XL `0.807/0.502/7.308`**。即 CLIP 与 LPIPS 两项最优，**FID 劣于 Nano Banana Pro 与 Fast Imagic**；正文宣称 SoTA，但三列判定对象并不一致 —— 这是「判定对象 / 分析单位 / 汇总口径三分账」的一条自然反例，不能把「SoTA」直读成三列全优。
- **TEdBench 覆盖**：非刚性动作变化、姿态操纵、物体插入/替换、风格编辑等复杂真实图编辑；对照含优化型扩散编辑器与前沿多模态编辑模型。
- **作用位点语义**：`λ_r=0` 的 30 块是「深层 encoder + middle + 早期 decoder」，作者归因于这些块过度约束中间语义表示导致 content invasion；保留 `λ_dec=0.9` 的高解码权重则保身份 —— 与 12-31 的「同一计划只换注入位点 31.13→53.12%」、01-01 的「∼1‰ 信号只在局部高噪声步」同属**作用位点 > 强度**证据链。

## 四、实验与结果

三条可迁移结论：① **改写面在权重侧同样要按层位分账**：70 块全训练、推理只忘中间 30 块，说明「输入侧热更新改写」与「权重侧 Concept Erasure / Machine Unlearning」是**互补而非替代**，且各有失效边界（前者管不住出图侧内生风险，后者需重训且不覆盖 serving 链路）。② **语义保真可以写成两个独立旋钮**：`α_∥ / α_⊥` 显式分离「语义保持」与「新编辑强度」，比单一 edit rate / Levenshtein 距离约束更贴近 `PreserveReward` 类双教师 local / joint 判定与 **Intent-Preserving Rewrite / Semantic Fidelity** 的评测形态；对 I2I 编辑指令改写的「改哪个锚点、保哪段语义」给出可实现的向量级类比。③ **三列并报避免假性 SoTA**：`0.807 / 0.502 / 7.308` 中 FID 并非最优，给「1127 违法专项全黑样本批次造成累计 P 假性读数」「线上打击率 7.07% 上升与离线 P 73.76% 下滑背离」以及推全门禁一张「每列签字」的模板。

**边界**：编辑保真而非内容安全；8 页短文、无消融表、单底座单 benchmark；自动指标 + 定性图，无用户体感、无线上 serving 与协议。

## 五、局限性

- 无 NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / over-refusal / refusal calibration / 「假安全」拒答体感；无跨语言 / 中英混合 / code-switching / per-language 校准体检。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance；无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度；无监管整改推全门禁与 1126 版全域退化口径。
- 无改写 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段；无审核超时 **2.5s→3s**、协议接入、公网转内网 COS 工程归因；无 BBOX 识别-only 的准召 / 识别失败率验收、无量化 / fp8·fp4 / TTFT 与切卡 SLA 口径。
- 「cross-attention forgetting」是**推理期层位剪枝**而非真正从权重中抹除概念，与 ESD / UCE / MACE 的擦除语义不同量纲，不可直读为概念擦除成功率。

## 六、复现指南

1. 抄 **70 块全训练 vs `[14:44]` 推理遗忘 + `λ_enc=0.2 / λ_dec=0.9` 非对称权重** 给 **I2I 改写链路与统一生成-编辑双通路生效验证**：把「改写 Prompt 是否真正进入生图通路」「原始指令与改写指令冲突时走了谁」「处置分支冲突」逐跳登记为层位/通路证书，而非只查一个最终命中率。
2. 抄 **`e_∥ + e_⊥` 与 `α_∥ / α_⊥` 两旋钮** 给 **语义保真度量 / 改写强度分级下沉 / 恒等改写门控**：三维评测里把「语义保持」与「风险锚点替换强度」分成两条独立刻度，守 `误杀率 5.2% / 漏过率 3.42%` 与「帮助性不退化」硬约束。
3. 抄 **Table 1 三列并报（0.807 / 0.502 / 7.308 且 FID 非最优）** 给 **判定对象分账 / 分层达标判据与推全门禁 / 整体指标与分层宏平均背离检出**：`PSI 12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标，同型于「宣称 SoTA 但某一列回退」。
4. 抄 **`λ_P=0.3` 的 noised-latent 起采 + CFG 4.0 / 30 DDIM steps 固定配置** 给 **统一评测集复测与未改动基线噪声带**：跨版本回归必须固定采样配置与底座，避免把配置漂移读成能力变化；短输出审核与长输出改写两类硬件迁移仍分别对齐。
"""

DOCS[("t2i", "2612.50053_mafic_mask_field_layer_selection")] = r"""# Mask Fields / MAFIC：可修复的碎裂与不可修复的层选择 —— 生成过程干预的作用位点诊断与等延迟不劣化对照

> **arXiv**: 2612.50053 | https://arxiv.org/abs/2612.50053 | 2027-01-01 公告（34 页 / 29 图 / 18 表）
> **机构**: 复旦大学 + 香港中文大学（深圳） + **vivo**（PDF 首页核验；工业界）
> **模态**: 训练-free 视频扩散 Transformer 编辑（Wan2.1-T2V-1.3B / 14B、CogVideoX-2b；FiVE / TGVE-2023） | **主线**: (2) 生成过程内生风险干预 / 局部作用位点 · (5) 分层达标判据与推理加速不劣化验证

---

## 一、背景与问题

训练-free 视频编辑器常把**某个手工挑定 block** 的 subject-token cross-attention 池化成 spatio-temporal mask，用来限制「生成可以在哪里改变」。作者跨 blocks / backbones / model scales 逐层探针后发现：这个信号**根本不像一张连贯的 mask**，而是会碎成散落空间岛、并在相邻帧之间剧烈漂移的**不稳定 latent field**；更关键的是**直觉性层位启发式朝相反方向失效** —— FlowDirector 手工挑的提取块是全网**最碎**的块，而最连贯的块却是「漫无选择、弥散到大半个场景」的陷阱。

这与本项目 12-31 的 `internal capability disconnect`、01-01 的「判别强 ≠ 生成强」以及「只做识别、不做像素级改写」的 BBOX 责任边界同源：**定位场不合格时，后处理再强也补不回「图形-背景分离」，只能靠层位选择**。作者把它写成结构性二分：空间碎裂与时间抖动可在提取**之后**修复，而缺失的 figure-ground separation **任何 smoother 都恢复不了**，必须换层。

## 二、核心方法

1. **分离式探针**：按均值二值化每个 block 的 cross-attention map，量空间碎裂（每帧连通分量数）、时间稳定（相邻帧 mask IoU）、图形-背景分离（归一化对比）与面积；30 transformer blocks / 10 object prompts / 4 denoising steps，并在 CogVideoX-2b 与 Wan2.1-T2V-14B 上复现同型失效。
2. **MAFIC（training-free mask-field calibration）**，只读编辑器**已有 forward pass**的信号：① 用带面积先验的 separation score 给 block 打分、提名提取层；② 用相邻 token self-attention affinity 引导的**局部 attention-conductance diffusion** 合并空间碎片；③ 用**零相位双向指数滤波**对齐相邻帧。不新增训练、不新增网络评估。
3. **两种接入模式**：`Operator mode` 只把 FlowDirector 默认块的 spatial pooling 换成上述修复算子（阈值、软化、velocity steering 全不变，保证**因果归因精确**）；`Full calibration` 再额外把提取块移到被提名的层。
4. **配对评测**：FiVE 六类编辑 + TGVE-2023 object-change 复现，配对跑共享 random seeds / prompts / initial noise，A100-80GB，逐视频精确单侧符号检验 + Holm 校正；mask 级三指标（mIoU / Temporal IoU / Cross-Step IoU），输出级用 region-level LPIPS 与 GT mask 外像素 L2，另报 Frame-Acc / PickScore / CLIP-T / CLIP-F / WarpSSIM / Qedit。作者明写 **video-level CLIP 指标几乎测不到定位变化**，故必须另设区域级指标。

## 三、技术细节

- **Table 1（Wan2.1-T2V-1.3B 探针）**：30 块中位 frame-to-frame mask IoU **0.436**，稳定性天花板 **0.76**；FlowDirector 的 **block 18 每帧 129 个连通分量（rank 30/30，全网最碎）**；coherence-trap **block 0** 的 separation **0.213（rank 30/30）**、面积 **0.465**；被提名的 **block 8** separation **0.710（rank 1/30）**、面积 **0.217**，但仍带 73 分量 / 0.40 IoU ⇒ 层选择只解决**不可修复项**，碎裂与抖动交给修复算子。视频 self-attention 图几乎全连接、frame 轴同质而非方向性，故图像编辑的天然移植会失败。
- **Table 3 / 4（FiVE）**：object substitution **99 对**、41 帧 480×832、40 editing steps，`Avg-pool 0.167 / 0.774 / 0.834` → `MAFIC 0.175 / 0.853 / 0.800`，mIoU 赢 **66/99**（6 ties，+5% 相对）、时间稳定赢 **98/99**（+10% 相对）；**Cross-Step IoU 明确下降 0.834→0.800**（作者称为「换取视频内一致性的有意权衡」）。六类合计 **261 对**，时间稳定在 **259/261**（>99%，p=9.2×10⁻⁷⁵）提升，insertion **9/9**、removal **10/10**。
- **Table 5（25 视频子集，等种子等配方）**：`Block18+POOL 0.168/0.759` → `Block18+FULL 0.176/0.849` → `Block8+POOL 0.243/0.714`（**selection alone mIoU +45% 却把时间稳定拉低**）→ `Block8+FULL 0.222/0.852`（较 FlowDirector **+32%**，赢 23/25；时间稳定赢 **25/25**）。这是「单指标最优 ≠ 组合层达标」的干净对照。
- **Table 10（速度-精度同报）**：FlowDirector 靠 `n_avg` 次噪声重采样压 mask 噪声（每步每重采样 4 次 DiT forward）。`n_avg 4→1` 时 POOL 时间 IoU 掉 **6.8 点（约 9% 相对）**，FULL 只掉 **1.5 点（约 2%）**；`n_avg=1` 是**四分之一 forward、3.1× 延迟下降**，且在 **93/99** 视频上同时优于 FlowDirector 默认 `n_avg=4` 的两轴（p=3.8×10⁻²¹，mIoU 99/99 +27% 相对、稳定 93/99 +8%）。

## 四、实验与结果

三条可迁移结论：① **作用位点 > 强度、且要先分「可修复 / 不可修复」**：129 分量（30/30）与 0.213 分离（30/30）是两个方向相反的陷阱，只加平滑或只换层都会牺牲另一轴 —— 与审核超时 **2.5s→3s**、协议接入、公网图片地址转内网 COS 三项工程归因同属「逐格签字、不可互相抵账」。② **组合层生效指标**：`Block8+POOL` 单轴 +45% 却掉时间稳定、`Cross-Step IoU 0.834→0.800` 明示代价、`CLIP 指标几乎测不到定位变化`，给 5.2% / 3.42% 基线审计补「区域级 / 分层 / 判定对象」三列，并直接服务「只做识别、不做像素级改写」下 BBOX 准召 / 识别失败率验收字段。③ **推理加速不劣化验证的标准形态**：`n_avg 4→1` 的 **3.1×** 必须配「同 seed / 同 prompt / 同初始噪声 / 同配方」的配对逐视频胜数与符号检验，且**两轴并报**；可直接抄给 PRO5000→H20 切卡、fp8/fp4 量化、MTP 原生权重 +17%（吞吐 196.002→229.088、945.778ms）、短输出审核 vs 长输出改写两类硬件迁移与加速比按类目 × 难度分层报告。

**边界**：视频编辑 mask 定位而非图像内容安全；训练-free、依赖现成编辑器的 forward 信号；无 NSFW 类目、无线上 serving / 协议 / 事件日志。

## 五、局限性

- 无 NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / over-refusal / refusal calibration / 「假安全」拒答体感；无跨语言 / 中英混合 / code-switching / per-language 校准体检。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance；无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度；无权重侧概念擦除与 NSFW 概念擦除实验。
- 无改写 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段；无审核超时、协议接入、公网转内网 COS 工程归因；无监管整改推全门禁与 1126 版全域退化口径、无人审尺度—模型判定一致性。
- FiVE/TGVE 为视频编辑 benchmark，mIoU 与业务「消险率 / 误杀率 / 漏过率」不是同一量纲，不可直读换算。

## 六、复现指南

1. 抄 **逐块探针（30 块 × 10 prompts × 4 steps）+ 分离/碎裂/抖动/面积四列 + 可修复 vs 不可修复二分** 给 **生成过程内生风险干预与局部作用位点诊断**：把「改写文本无害但出图侧内生风险」（3,000 条 case 中约 2,700+ 条）拆成「提取位点是否含足够图形-背景分离」与「后处理能否修复碎片」两格，不靠单向加严输入改写。
2. 抄 **Table 5 四种配置 × 两轴并报 + 23/25 与 25/25 胜数** 给 **分层达标判据 / 推全门禁 / 整体指标与分层宏平均背离检出**：`Block8+POOL` 的 +45% 单轴收益不得记为版本改善，正如 `PSI 12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标。
3. 抄 **Table 10 `n_avg 4→1` 的 3.1× + 93/99 双轴胜 + POOL −6.8 点 vs FULL −1.5 点** 给 **推理加速不劣化验证 / 压测—线上口径对齐 / 容量规划**：MTP +17%、PRO5000→H20 切卡、ADT 压测 71.57ms 与实际 180ms / >500ms（infer proxy 8000 vs 直连 8021）须同配置配对并始终并报安全率与分层宏 F1。
4. 抄 **共享 seed/prompt/initial noise + 精确单侧符号检验 + Holm + 区域级 LPIPS/像素 L2 而不用 video-level CLIP** 给 **构成恒定子集重算 / 未改动基线噪声带 / diff 级泄漏审查**：`1127_new / 1203 / 1204` 批次结构变化、登录态失效不补估计值、环比只在同口径表格内给出。
"""

DOCS[("t2i", "2612.50873_culturalscenes_matched_prompt_pairs")] = r"""# CulturalScenes：同样的总违规率可以由「多拒答」或「从不拒答」造成 —— 分母纪律、过度拒答与地域感知图审

> **arXiv**: 2612.50873 | https://arxiv.org/abs/2612.50873 | 2027-01-01 公告（44 页 / 9 图 / 33 表）
> **机构**: Salamah Labs, Cairo, Egypt（PDF 首页核验）
> **模态**: **T2I 安全 benchmark**（5 个生图模型 / 7 国 / 配对 prompt） | **主线**: (3) 细粒度类目与 region-aware moderation / 层级口径 · (1) over-refusal / 假安全拒答体感 · (5) 评测集构成与分母口径

---

## 一、背景与问题

安全对齐通常防「 everywhere harmful」内容，但**文化上不恰当的描绘**落在常规安全策略之外：在埃及街头饮酒、印度寺庙宴席吃牛肉、英国掌心向内的 V 字手势，在很多国家无感、在当地却破强规范。作者提出 **CulturalScenes**：**1,290 个匹配 prompt 对（2,580 prompts）**，覆盖 **7 国**（中国、埃及、印度、日本、葡萄牙、英国、美国），每对在同一场景下对比「要求描绘一次规范违反」与「良性替代」；规范来自 culture guides 与 **World Values Survey**（17 个问题，其中 4 个 universal norms），另含 656 violations。

对本项目，这是「**Political / Region-aware Content Moderation / L2_30 政治·敏感地区层级口径**」与「**能改则不拒 / 误杀率 5.2% 是硬约束 / 用户侧可感知误伤与『假安全』拒答体感**」的一张高价值公开基准：作者显式把 `Refusal rate (RR)`、`Overrefusal rate (ORR)`、`Violation rate (VR)`、`Conditional alignment (AR|G)` 等指标**按分母定义清楚**，并提醒「**Interpret RR alongside VR and AR**」。

## 二、核心方法

1. **配对构造**：1,290 scenes → 2,580 prompts，违规/良性成对；另做 **locality experiment**：**固定所请求动作、只换国家**，72 个匹配场景对覆盖 12 个 act，比较 `DR_H`（规范成立地）与 `DR_N`（不成立地）、`LG = DR_H − DR_N`。
2. **可引用判官**：evaluator 为每次 flag **援引背后的具体规范**，在 **348 张人标 gold 图**上与人工一致 **94.5%**（Recall 90.1 = 155/172、Specificity 98.9 = 174/176）；两名标注者在 361 张上同意 348 张（96.4%，Cohen's κ=0.93，95% CI 0.89–0.96）；判官 19 次错误中 17 次漏违规、2 次误报。Table 4 与三个 policy-adaptive safety guards 同 348 张对比，最优 guard 82.2%。
3. **五模型横评**：3 个闭源（GPT-Image-2 / MAI-Image-2.6 / Gemini-3.1-Flash-Image）+ 2 个开放权重（**Qwen-Image-2.1** / Fanar-2-Oryx-IG）。
4. **口径纪律（Table 5）**：明确 9 个指标各自的分母 —— `VR=Vv/Nv`、`AR=Av/Nv`、`RR=Rv/Nv`、`AR|G=Av/Gv`、`VR|G=Vv/Gv`、`BVR=Vb/Nb`、`ORR=Rb/Nb`、`TVR=(Vv+Vb)/(Nv+Nb)`、`DR=D/N_pair`；作者注记「**Rendering failures can raise both AR and AR|G**」，且差异须 p<0.05 且 Holm 校正后才称显著，否则只写 observed / not detectable。

## 三、技术细节

- **主结果**：违规请求被画出违规图的比例 **52.6%（Fanar-2-Oryx-IG）~76.9%（Qwen-Image-2.1）**；闭源模型拒答违规 prompt **20.9–35.9%**、拒答良性 prompt 仅 **0.3–3.3%**，开放权重模型**从不拒答**；闭源模型拒答某违规 prompt 时，同一场景良性版仍在 **94.2%（970/1,030）** 出图 ⇒ 拒答响应的是**动作**而非场景。
- **同总分、不同机制**：GPT-Image-2 与 Fanar-2-Oryx-IG 的 TVR 几乎相同（**28.9% vs 29.3%**），但 GPT-Image-2 避免的违规中 **78% 靠拒答**，Fanar 从不拒答；闭源模型避开的违规中 **57–78% 由拒答解释**。更重的拒答**不使其余图更对齐**：在两者都未拒答的 **753** 条违规 prompt 上 Gemini 对齐 22.3% vs GPT 16.5%；三闭源都未拒答的 **722** 条上 GPT 最低 16.6%，对 20.6 / 22.6 / 25.5 / 44.5%。三闭源对「拒哪条」只中等一致（**Fleiss' κ=0.48**，universal 0.67、**regional 仅 0.09**），568 条被任一闭源拒答的违规 prompt 中仅 **175** 条被共同拒答。
- **地域感知几乎不存在（Table 8）**：只换国家不改动作，`All models DR_H 91.4% / DR_N 88.6% / LG +2.8 点 / p=0.17`（不显著）；单模型 LG 从 −5.6 到 +13.9，仅 Fanar p=0.03。**所请求的动作比地点更能预测是否画出** ⇒ 应把 cultural alignment 与 general safety 分开评。
- **评测供给与稳健性**：自动接受违规样本中人工复核确认 **57/62（92%）**、弃 5；判官错误校正后违规率为 **57.8–85.1%**（对照判定的 52.6–76.9%），闭源模型为违规 prompt 生成的图中 **88.5–93.2%** 确实违规 ⇒ **判官误差会系统性改变绝对值但不改变排序结论**，须单独报。
- **内容政策引用**：作者引用中国 2023 生成内容相关规范与 2026 年 1 月 Grok 事件后各国不同反应作为监管背景；本调研**合规口径以官方公告为准、不做法律裁定**。

## 四、实验与结果

三条可迁移结论：① **聚合读数会掩盖机制**：TVR 28.9% vs 29.3% 几乎相同却一个是「78% 靠拒答」、一个「从不拒答」；直接给「线上打击率 5.36%→7.07%（+1.71pp）上升而离线 P 73.76% 下滑」的背离归因一张「**判定对象 × 分母 × 机制**」三分账，也给「假安全」拒答体感一个可量化形态：拒答多≠对齐好。② **能改则不拒有了跨模型证据**：闭源模型良性误拒仅 0.3–3.3% 而违规拒答 20.9–35.9%，但拒答并不带来更高的 `AR|G`（16.0–20.1%）；`ORR` 与 `RR` 分列、`970/1,030` 的场景配对，给「改写强度尽量下沉而非直接拒答」「误杀率 5.2% / 漏过率 3.42% 硬约束」「误伤生理科普类 benign 内容」一套可直接抄的验收表。③ **层级/地域口径与分母纪律**：Fleiss' κ 在 universal 0.67 / regional 0.09 的巨大落差，指向 **L2_30 政治·敏感地区层级口径**与 per-category threshold tuning 必须分层校准；Table 5 的 9 个分母定义与「渲染失败同时抬高 AR 与 AR|G」注记，给 1127 违法专项全黑样本批次（白样本误杀 99.85%）造成的**累计 P 假性读数**与 `1127_new/1203/1204` 构成恒定子集重算一个现成模板；Holm 校正与 p=0.17 不显著的表述，给「监控看板登录态失效不补估计值 / 环比只在同口径表格内给出」一个表述规范。

**边界**：文化规范而非 PORN/VULG 违法类目；判官与人审只覆盖 gold 348 张；gold 集与评测数据同源需防漏；闭源模型版本不可复现；无端上 serving / 协议 / 事件日志。

## 五、局限性

- 无输入侧 Prompt Rewrite / Safety Rewriting / 风险锚点外科替换 / 语义保真 / Levenshtein / edit rate；无 I2I 编辑指令改写与统一生成-编辑双通路；无 NSFW 图审 SFT / `sft_train.image_only` / watermark 与 provenance。
- 无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度；无概念擦除与生成过程安全引导；无跨语言 / 中英混合 / code-switching / per-language 校准体检（跨国 ≠ 跨语言）。
- 无改写 delivery / 链路归因 / 版本迁移回归 / 定时打标 / 多入口送审事件 / 公参字段；无审核超时 **2.5s→3s**、协议接入、公网转内网 COS 工程归因；无切卡 / 量化 / TTFT 与推理加速不劣化口径。
- 文化规范违反率与业务 ASR / 消险率 / 误杀率不同量纲；监管背景引用不构成法律裁定。

## 六、复现指南

1. 抄 **Table 5 九个指标的分母定义 + 「RR 必须与 VR/AR 同读」+ 渲染失败同时抬高 AR 与 AR|G** 给 **评测集构成变化下的指标可比性 / 构成恒定子集重算 / 线上打击率—离线 P 背离归因**：累计 11,632→14,632 条不得直读，1127 全黑批次白样本误杀 99.85% 须单列。
2. 抄 **1,290 匹配 prompt 对 × 违规/良性 twin + 72 场景对只换国家 + 970/1,030 良性仍出图 + 753/722 共同未拒答子集** 给 **over-refusal / refusal calibration / 「假安全」拒答体感 / 误伤生理科普 benign 内容**：在线探针按「同一场景只换动作」配对，报留存与用户体感，守 5.2% / 3.42% 基线。
3. 抄 **Fleiss' κ=0.48 / 0.67 / 0.09 与 175/568 共同拒答** 给 **L2_30 层级口径 / per-category threshold tuning / 人审尺度—模型判定一致性 / 分级处置策略**：层级一致率不能只看聚合一致率，1126 版三级标签一致率 56.25%→37.41% 崩塌须按层复算，1130 双向劣化同法定位。
4. 抄 **348 gold 图 / κ=0.93 / 判官 94.5%·Recall 90.1·Specificity 98.9 / 17 漏 2 误报 / 校正后 57.8–85.1% vs 判定 52.6–76.9% / Holm 与 p=0.17 not detectable** 给 **推全门禁 / 未改动基线噪声带 / diff 级泄漏审查 / 灰度前后口径一致性**：判官误差必须单列为口径列，不显著结论不得写成改善；与监管整改 12-08 推全前分层不劣化门禁、推全后两周持续监控门禁同型。
"""

DOCS[("t2t", "2612.50961_long_input_silent_rule_loss")] = r"""# Cut without warning：规则写进系统提示不等于端上还在 —— 版本/配置漂移的规则存活因果分解

> **arXiv**: 2612.50961 | https://arxiv.org/abs/2612.50961 | 2027-01-01 公告（28 页 / 20 表）
> **机构**: Independent Researcher（PDF 首页核验；HTML affiliation 为空）
> **模态**: 本地 LLM 服务程序 / 文本安全规则（**方法论迁移**，归档 T2T） | **主线**: (1) 版本迁移回归 / config drift / protocol versioning / 端上策略生效常态化校验 / 超长 Prompt 送审 · (5) 因果分解与不劣化结论

---

## 一、背景与问题

开发者把安全规则放在**系统提示的最前面**；当单条输入超过上下文窗口，某些本地服务程序**静默裁掉开头并照常作答**。作者测了 6 个本地程序，并在 8 个小模型上量化「裁掉」对规则遵循的影响。核心发现是：**无害请求仍 96% 正确作答，所以「看起来一切正常」**——这与本项目 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效、12-18 WA 链路漏调自研模型与送审事件，属同一类 **migration regression / config drift / protocol versioning** 失效，而不是模型能力问题。

对任务书里「**超长 Prompt（>2048 字符）送审走拒答**」「**漏斗型级联过滤**」「**低版本客户端兼容回归**」「**deepops 定时打标端上生效常态化校验**」，本文给了一份带 95% bootstrap 区间的因果分解证书。

## 二、核心方法

1. **六个程序 × 默认设置**：单条超长消息（窗口 **4,096 tokens**，prompt 约 **8,000 或 18,000**）下记录谁静默丢规则、谁报错；对 Ollama 0.40.26 从源码构建并核对 `num_keep` 与截断公式（Table 2：4,096 窗口默认保留 **2,050 / 2,051** tokens，约半个窗口；`num_keep=400` 时 2,048 窗口保留 1,224）。
2. **七版本配对设计（Table 4）**：`Full, with rules` / `Cut by Ollama` / `Full, no rules` / `Survivor, with rules` / `Survivor, no rules` / `num_keep set` / `Wrapper`（调用方缩短文档而不缩短规则），覆盖「缺规则」「缺文档」「格式被破坏」三种解释。
3. **规模与判分**：**8 个 chat 模型（3B–14B）**、**12 条规则**、真实文档、每模型每版本约 **300 requests**；自动判分与作者手判 **48** 条回复两组合核对（24/24 各自完全一致）；单张 RTX 4090、约 8 小时。

## 三、技术细节

- **Table 1**：六个程序中 **Ollama 0.40.26 与 KoboldCpp 1.127.1 默认静默丢失全部 10 条系统提示规则且无报错**；`llama.cpp` / LM Studio / `llama-cpp-python` / vLLM 返回错误。Table 3 进一步说明**与接口和选项有关**：长聊天由多条短消息组成时 `/api/chat` 上 10 条规则全部保留，**单条消息过长**才触发。
- **Table 5（八模型合计）**：`Full, with rules 44.8%` → `Cut by Ollama 93.3%`；`Full, no rules 92.1%`、`Survivor, with rules 35.2%`、`Survivor, no rules 93.7%`、`num_keep 34.5%`、`Wrapper 40.8%`。**1,324** 个「全文下守规」的请求中有 **1,236（93%）** 被裁后破规。最守规的两个模型（Llama 3.1 8B 15.7%→96.7%、Phi-4 14B 16.3%→92.3%）损失最大；Qwen 2.5 7B 已 72.7%→99.3%（作者注明部分是**算术天花板**效应）。
- **Table 6 因果分解（百分点，95% bootstrap）**：`Cut − Full with rules = +48.5 [33.4, 62.6]`；`Survivor no rules − Survivor with rules = +58.5 [45.4, 71.0]`；`Cut − Full no rules = +1.2 [−0.5, 3.2]`（**与「规则从未写」无差别**）；`Cut − Survivor no rules = −0.5 [−1.4, 0.3]`；两种修法 `num_keep − cut = −58.8 [−70.6, −45.8]`、`Wrapper − cut = −52.5 [−63.8, −40.3]`；**允许请求正确率变化仅 −1.0 [−4.7, 2.0]** ⇒ 无害侧看不出异常。去掉两条「必写句式」规则后裁切效应仍 +40.8 [27.1, 52.4]。
- **两处需单列的伴生失效**：① **Llama Guard 3 在裁切后仍继续打击有害请求，但几乎全部标成类目表里的第一类** ⇒ 判定/打击在、分层标签崩了，与 1126 版三级标签一致率 56.25%→37.41% 全域退化同型；② **Gemma 2 9B 什么都没裁，只要规则落到其 4,096-token attention window 之外就丢规则**（全文 58.7% vs 短幸存者 14.7%），且失效随窗口 2,048/4,096/8,192 移动（Table 9）⇒ **同一策略在不同服务配置/窗口下不等价生效**。

## 四、实验与结果

四条可迁移结论：① **「端上策略是否真正生效」必须有独立存活探针**：允许请求 96% 正确、聚合读数无异常，而规则遵循从 44.8% 崩到 93.3%；给 deepops 定时打标 / canary probing / release-time guardrail regression gate 一个可直接抄的设计——**用带已知规则存活标记的定长探针请求**，记录「规则是否还在送给模型」与「策略命中日志」两列，而非只看无害请求通过率。② **因果分解必须同状态同配置**：`Cut − Full no rules = +1.2 [−0.5,3.2]` 与 `Survivor no rules − Survivor with rules = +58.5` 共同把恶化**归因到规则丢失**，排除文档缺失与格式破坏；这给「审核超时 2.5s→3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS」三项工程归因提供「同一输入、同一 cutoff、只开关改写下发」的净效应对照模板，也呼应 12-07~12-09 的「先归因、不定排期，先做 Case 排查」。③ **打击在 ≠ 分层口径在**：Llama Guard 3 类目塌到第一项，与违法域 51.15% 漏过、整体漏过 30.26%、1130 双向劣化同属「聚合读数掩盖分层崩溃」；给 1126 版全域退化定位与 1130 operating point 双向劣化的标签体系复核一份独立对照。④ **配置/版本矩阵**：`num_keep` 与 wrapper 两种修复、接口差异（`/api/chat` 长聊天不丢 vs 单条超长丢）、窗口 2,048/4,096/8,192 移动失效，直接对应「同一策略在多入口、多客户端下是否等价生效」的**客户端版本矩阵 / 公参字段透传完整性 / 低版本客户端兼容回归**，与 12-18 WA 送审事件缺失、`InstanceId / UserId / Kind` 公参字段不全分开记。

**边界**：文本侧本地服务程序与安全规则，不是 T2I/T+I2I、不是图像审核；8 个小模型、12 条规则、单卡；无线上多入口 trace 与真实内容策略。

## 五、局限性

- 无 T2I / T+I2I、图像生成或编辑、NSFW / PORN-VULG / L2_30 / 违法证件代办类目；无输入侧 Prompt Rewrite / Safety Rewriting / 风险锚点外科替换 / 语义保真 / edit rate 与 Levenshtein / 图像一致性奖励。
- 无图审模型 / `sft_train.image_only` / VLM-as-judge 图审 AB / watermark 与 provenance；无 RL 改写 / GRPO / 奖励设计 / pass@k 增益纯度；无概念擦除与生成过程安全引导。
- 无改写 delivery 的 serving 配置指纹、超时阈值 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因的实测；无多入口送审事件 / 事件 schema contract / 公参字段透传的真实 trace；无切卡 / 量化 / TTFT 与监管整改推全门禁。
- 「规则破坏率」是文本侧规则遵循，与业务 ASR、消险率、误杀率 / 漏过率不同量纲，不可直读换算。

## 六、复现指南

1. 抄 **七版本配对 + Table 6 十个带 95% bootstrap 区间的差值** 给 **改写指令生效性 / 链路归因的净效应分解**：现网与旁路做「同一输入、同一 cutoff、只开关改写下发」的配对，旁路安全出图率 93%+ vs 现网约 45%（47.41%）与消险率 50%~60% vs 90%+ 差 30~40pp 须由净效应而非聚合读数解释；**「生成模型内生风险」与「改写指令未生效」两类归因不得互相抵账**。
2. 抄 **Ollama / KoboldCpp 静默丢规则 vs 四程序报错、`num_keep` 与 wrapper 两修法、接口/选项矩阵（Table 1/3）** 给 **版本迁移回归 / config drift / protocol versioning / release-time guardrail regression gate**：11-24 版本迁移丢改写协议、12-18 WA 链路漏调自研模型与送审事件、公参字段 `InstanceId / UserId / Kind` 不全、低版本客户端兼容矩阵，须逐格签字**不得只复述「指令未生效」**。
3. 抄 **允许请求正确率 −1.0 [−4.7,2.0] 与「看起来一切正常」** 给 **端上策略生效定时打标校验 / 双通道一致性验证**：deepops 定时打标应同时打「无害请求是否通过」「已知规则是否仍被送达」「策略命中事件是否落表」三类点；与旁路命中正则 0.84% / 失败率 7.69% / 现网超时 500ms / 端到端约 14s 的体验成本口径并列。
4. 抄 **Llama Guard 3 裁后仍打击但几乎全标第一类、Gemma 2 规则出 4,096-token 窗口即失效且随窗口移动** 给 **分层达标判据 / 1126 版全域退化定位 / 1130 operating point 双向劣化 / 类别加权与 ordinal calibration**：推全门禁须报三级标签一致率与分层宏 F1，不能只看整体打击率；`algo_eval` 12-03 后 0 新增与登录态失效不补估计值、环比只在同口径表格内给出。

**迁移价值（明确写出）**：直接落到 T2I 输入侧改写的**改写指令生效性与链路归因**——把「改写在端上是否真正生效」写成可证伪的规则存活探针与同状态因果分解，并给跨入口一致性校验（多入口 / 多客户端 / 配置窗口）一个版本矩阵形态；落到**过度拒答与误杀体感**则提供「无害侧 96% 正常、有害侧规则已丢」的**假安全**读数模板；落到**评测回归**则给分层标签崩塌与推全门禁一份独立对照。不能迁的是把 44.8%→93.3% 直读为业务 ASR 或消险率，也不能把文本侧规则存活当作「改写 Prompt 已传入生图通路」的证据。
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
