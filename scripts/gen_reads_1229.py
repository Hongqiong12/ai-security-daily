#!/usr/bin/env python3
"""2026-12-29 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1229/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇跨版本安全监控台账方法论迁移（归档 T2T）；
主题为第二十五层「归档分数台账 / 服务侧逐格作用域 / 分层判据」。
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.32299_rosace_serving_generation_editing_two_pathways")] = r"""# Rosace：同一份 Prompt 走生成还是编辑，由服务侧的哪一格签字

> **arXiv**: 2612.32299 | https://arxiv.org/abs/2612.32299 | 2026-12-22 公告（19 页）
> **机构**: Purdue University + **Microsoft Azure Research**（PDF 首页核验）
> **模态**: 统一图像生成与编辑模型目录的 serving（8×H100 NVLink 节点 / 10 模型 / Qwen-Image、Qwen-Image-Edit 家族） | **主线**: (1) 改写指令生效性/链路归因、统一生成-编辑双通路与 serving 配置指纹 · (5) 切卡部署模板、压测—线上口径对齐与超时预算 · (2) 生成过程干预的执行环境

---

## 一、背景与问题

现在前沿生图模型普遍是三阶段流水线：**VLM 编码 → DiT 去噪 → VAE 解码**。作者明确区分两类请求：**T2I 只编码一个 prompt；I2I 编辑还要用 VLM 与 VAE encoder 编码参考图，其 latents 扩展 DiT 输入**（Fig. 2a 的虚线箭头只属于编辑）。这就是「同一份改写 Prompt 同时作用于生成与编辑两条通路」在**执行层**的真实落点：两条通路的输入张量、阶段耗时、显存峰值和 SLO slack 都不同，不能因为部件（改写器、VLM、DiT）各自合格就认定链路生效。

对本项目的直接同构点：图生图旁路安全出图率 **93%+** 而现网约 **45%（47.41%）**、11-24 切 agent_server 版本迁移丢掉改写协议与超时逻辑、审核超时由 5s 改 2.5s、公网图片地址模型服务读不到需转内网 COS——这些都是**服务侧作用域/配置态**而非改写器能力问题。Rosace 给的是「请求在哪个 GPU、哪个阶段、哪一步、以什么 slack 被消费」的逐格签字方法，正对应「组合层生效指标（部件合格 ≠ 链路生效）与执行环境治理」。

## 二、核心方法

1. **store once, run anywhere**：数据面把共享 VLM 只存一份、把每个 DiT 切片均匀分布在节点各 GPU 上，**一步去噪内从对端 GPU 重建任意 DiT**，从而任何 GPU 都能跑任何模型；存储共享 VLM 一次即使目录权重占用降 **34%**。
2. **以事件为单位的执行面**：每个阶段、每个去噪步都是一个 event，控制面**在 event 边界**重新分配 GPU；对端 GPU 可在请求 slack 内补齐权重，避免 host 加载越期。
3. **控制面三机制**：EDF（最早截止优先）、step-level SP（序列并行宽度按步调整）、lending（借出 GPU）；并以 global scheduler 扩到多节点。实现 **17K 行代码**。
4. **SLO 定义**：单 GPU 独占时延 `S`，SLO = `αS`（`α=1.2` 默认），只留 `(α−1)S` 的 **slack** 给排队、权重加载与其它开销；目标是最大化 **SLO attainment**（按期完成比例），并报 80% attainment 下能承受的最高请求率。

## 三、技术细节

- **slack 收紧是本文最值钱的一格**：50 步请求 18.3 s、slack **3.7 s**，从 pinned host memory 加载权重只占 slack 的 **11–27%**；蒸馏到 8 步后请求 1.7 s、slack 仅 **0.33 s**，权重大小不变使传输变成 **1.1–3.0× slack** ⇒「即使找到空闲 GPU 也会因为等权重而错过 deadline」。与现网超时 **600ms→500ms（信安侧 400ms）**、审核超时 **2.5s→3s（改写约 2s + 1s 兜底）** 是同一类预算失配。
- **阶段不对称**：VLM 占流水线权重 **29–57%** 却只占时延 **2–5%**；DiT 去噪占 **85–93%**；VAE 解码占 **5–10%** 时延但峰值运行显存 **2.4–5.0 GiB**，是单个去噪步的 **5–12×**。给编码预留 GPU 时其忙时仅 **21–37%**，再为解码预留一张会削掉 1/4 节点去噪能力、重负载下损失 **31–39 点** SLO attainment。
- **batching 不救突发**：2–8 个 Qwen-Image 请求批处理吞吐最多 +**10%**，单请求却慢 **1.9–7.3×**；两步批在同一步耗时 **1.9–2.0×**。8 个 15B–29B 模型权重合计 **322 GiB**，8×80 GiB H100（640 GiB）能各存一份但放不下两份；整模型放置比理想多耗 **36–49%** GPU，最大 53.8 GiB 模型留下 25.9 GiB 放不下最小的 27.3 GiB（stranded memory）。并发阶段同卡争用使 **2.2×** 变慢。
- **主结果**：8×H100 NVLink 节点服务 10 模型，SLO attainment 较最强基线 DiFlow 最多 **+56.2 点**，并在 80% attainment 下承受 **5.7×** 其负载；`ρ=0.8` 处增益 56.2 点，`ρ=1.05`（5.7×）仍守住 80%。
- **Table 3 控制面逐机制消融（off/on，× 为已服务请求加速比）**：`Heavy Load` 下 EDF **11.6→79.2**、Step-level SP **1.1→82.4**、Lending **0.48→83.4**；`Tight SLO` 下 33.5→37.9、74.7→86.5、81.7→86.7；`Bursty Load` 下 69.1→88.2、69.8→90.3、74.3→92.1。另有「一次替换一个 plane」的 **data/execution/control 逐平面消融**（Fig. 14）：host 加载在 `ρ=1` 损失 **31.2–34.6 点**，Static 落后 12.6 点并在 CV 3 时低于 Host，D2D 差 6.1 点且 CV 3 时丢弃 **34.3%** Qwen-Image 请求（Rosace 21.8%）。
- **工作负载刻画**：公共 MaaS 站点 **11,693 次编辑**，编辑请求带 1–5 张以上参考图，推荐输出尺寸跨 1024² 到 2048²（像素 **4×** 范围）；公共 T2I trace 中中位小时最忙一分钟是小时均值的 **3.6×**。

## 四、实验与结果

三条可迁移结论：① **「改写生效」需要一个消费位点证书**——在生成通路只编码 prompt、在编辑通路还编码参考图，二者阶段组成不同，必须分别登记改写 Prompt 到达哪一步、被哪个 DiT 输入消费、slack 是否够用；这与「模型遵循了原始指令、未遵循改写指令」「改写分流 0/0%」是同一归因链，但本文给的是**可测的执行侧证据**而非 trace 文本。② **Table 3 / Fig. 14 的逐机制、逐平面消融**正是「部件合格 ≠ 链路生效」的量化版本：Heavy Load 下任一机制关掉 attainment 就掉到 1–12%，说明整体读数必须由逐跳必要性签字。③ **配置态与预算必须一起登记**：`α=1.2`、步数、SP width、阶段 GPU 分配、host vs peer 权重来源都是「serving 配置指纹」，与 11-24 迁移丢协议 / config drift / protocol versioning 的常态化校验同型。

**边界**：本文优化的是 SLO attainment 与吞吐，**没有任何安全率、NSFW 判定或改写器**；不能把 56.2 点 attainment 读成旁路 93%+ 与现网 45% 的 30~40pp 消险率差距的修复证据。它的价值是给「端上策略是否真正生效」提供**逐格作用域 + 超时预算 + 配置指纹**三层证书。

## 五、局限性

- 无输入侧 Prompt Rewrite / Safety Rewriting / 语义保真 / 跨语言 code-switching，无 PORN/VULG、L2_30、违法证件代办类目与 5.2%/3.42% 运营约束。
- 无策略命中事件审计 / 多入口一致性 / WA 链路公参字段（InstanceId / UserId / Kind）/ 低版本客户端兼容矩阵；10 模型目录的 MaaS 服端与端上多客户端送审混合流量不等价。
- 无 release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）等「策略生效」探针，只有性能 SLO；无 fp8/fp4 量化、MTP 加速与 PRO5000/H20 卡型迁移的不劣化对照。
- `α=1.2`、8×H100 NVLink 单节点、Qwen-Image 家族目录是特定配置；跨卡型（H20 灰度碎卡、PRO5000）与 infer proxy / 服务发现差异未覆盖。

## 六、复现指南

1. 抄 **T2I 只编码 prompt / I2I 还编码参考图的双通路拆分 + event 级消费位点** 给 **I2I 改写链路（含统一生成-编辑模型改写面）**：为「同一份改写 Prompt 同时作用于生成与编辑两条通路」分别登记 delivery / adherence / state alignment 与验收单位，逐段排查用户输入 / 改写结果 / 生图结果三环节拦截率、处置分支冲突（输出被打击与进入改写同时命中时走了打击）。
2. 抄 **slack 3.7 s→0.33 s、host 加载 1.1–3.0× slack** 给 **链路超时与协议接入工程归因**：审核超时 **2.5s→3s**、新链路未完整接入安全改写协议（命中有害直接拦截）、公网图片地址转内网 COS 三项须按「到达率 × 超时预算 × 阶段」逐格签字，并纳入旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%** / 端到端约 **14s** 与现网超时 **500ms** 的线上-旁路双通道一致性验证（命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性）。
3. 抄 **Table 3 逐机制 off/on 与 Fig. 14 逐平面消融** 给 **组合层生效指标与版本迁移回归门禁**：11-24 迁移丢改写协议属 migration regression / config drift，须以 release-time guardrail regression gate + canary probing + **deepops 定时打标**做常态化端上生效校验，并与「改写指令未生效」「生成模型内生风险」两类归因**分列不得互相抵账**。
4. 抄 **阶段不对称（VLM 29–57% 权重 / 2–5% 时延；VAE 5–12× 峰值显存）、36–49% stranded memory 与 31–39 点预留损失** 给 **切卡后服务发现 / infer proxy 复测、部署模板验收与容量规划**：PRO5000 51 并发 QPM 2004、全量约 3.4K QPM / 7 卡申请、改写服务 15%→100% 约 25 卡、ADT 压测 71.57ms / TTFT P90 54.59ms 与实际 180ms / >500ms 的口径差，须按阶段 × 卡型分层报，不得只看 Overall。
"""

DOCS[("t2i", "2612.37181_driftrect_selective_trajectory_rectification_edit_fidelity")] = r"""# DriftRect：编辑要改哪一格、保护哪一格，语义保真不靠「少改一点」

> **arXiv**: 2612.37181 | https://arxiv.org/abs/2612.37181 | 2026-12-23 公告（10 页）
> **机构**: Nanjing University of Science and Technology（PDF 首页核验）
> **模态**: 基于 flow 的文本引导图像编辑（PIE-Bench 700 编辑请求、Controlled28 28 对、64 源冻结验证） | **主线**: (2) 不改输入不改权重的生成过程内生风险干预 · (1) I2I 编辑指令语义保真与 BBOX/区域作用域 · (5) 三维评测与分层达标判据

---

## 一、背景与问题

文本引导图像编辑要**同时**做到「遵循目标指令」与「保留无关源内容」。免反演方法直接编辑但会引入不该有的变化；基于反演的方法保结构好却牺牲编辑灵活性。作者的关键转向是不去**全局调力度**，而是**按响应差异判断哪一格该改、哪一格该保**：比较 source-conditioned 与 target-conditioned 响应，得到 edit core / release / protect 的**空间作用域**。

这与本项目「只做识别、不做像素级改写」的 BBOX 敏感区域识别口径高度同构：责任边界是「识别出问题区域」而非「把整张图重画」；也与「3,000 条改写后仍被打击 case 中约 2,700+ 条为改写后文本无害但生图侧内生风险」对应——**重心应从加严输入改写转向生成过程的局部干预**，且必须证明「保真改善」不是靠「干脆不执行编辑」换来的（用户侧可感知误伤与「假安全」的同型陷阱）。

## 二、核心方法

1. **原生速度差作编辑驱力**：保留 FlowEdit 的 source–target velocity difference 作为编辑方向，用 source inversion 只作辅助参考，不替换主驱力。
2. **响应引导的空间场**：比较两种条件的响应，识别 edit core（鼓励改）、release（按 channel–time 释放）、protect（外部阻尼与有界 source-reference 修正减少漂移）。
3. **changed-token compensation**：对已改变的 token 做语义补强，避免保护过度导致指令遵循下降。
4. **Block-wise Weight Reuse（BWR）**：减少编辑中重复的模型权重搬运（4-GiB 权重预算下仍有效），属执行侧优化而非能力优化。
5. **配对验收**：冻结、盲评的 **Qwen3-VL-8B** 评估器在两 seed 的 PIE-Bench 输出上判 `T = ∏ⱼ fⱼ`（所有可视觉检验编辑事实满足）与 `J = T·p`（同时保持无关源内容），只在**两方法都判完成的配对子集**上比较保真距离。

## 三、技术细节

- **PIE-Bench**（700 编辑请求、两个配对 seed）：相对 FlowEdit 降 **LPIPS-I 2.46% / BG-LPIPS 3.02% / boundary error 2.94%**；五个点估计全部改善，DINO-B/8、LPIPS-I、Boundary-MSE 排第一，CLIP-T 与 BG-LPIPS 排第二。独立 64 源研究另改善 full-image LPIPS-I **3.36%** 与 DINO distance **5.42%**。
- **Controlled28**（28 对 × 2 seeds）：相对 FlowEdit 降 LPIPS-I **5.11%** / BG-LPIPS **4.51%** / Boundary-MSE **6.73%**，配对 CLIP-T 差 **−0.125 且 95% CI 跨零**；**local-attribute 编辑 LPIPS-I 降 6.95% 而 background 编辑仅 3.19%** ⇒ 收益集中在局部作用域，不是全局加严。
- **Table 3 任务完成（最值钱的对照）**：1,400 个 matched request–seed 输出中 **514 对**被两方法都判完成，覆盖 **302 个请求 / 299 张不同源图**；`Task completion` **38.51%→38.66%（+0.14）**、`Task+preservation` **37.50%→37.64%（+0.14）** ⇒ 保真改善**没有以指令遵循/帮助性下降换取**，也不是「避免执行编辑」的假象（配对输出同请求，原文明确 helps distinguish source preservation from merely avoiding the requested edit）。Table 4 在这 514 对上给出 LPIPS-I .180405→.175464（**2.74%**）、BG-LPIPS .095521→.092167（**3.51%**）、Boundary-MSE .020843→.020213（**3.02%**）。
- **Table 5 逐组件消融（28 对 / 两 seeds）**：Native FlowEdit CLIP-T 29.1601 / LPIPS-I .25183 / BG .09968 / Boundary .02252；DRIFTRECT(full) **29.0347 / .23896 / .09519 / .02100**；`w/o spatial support` LPIPS-I **.24402**、`w/o channel–time release` LPIPS-I **.24853** 且 BG **.09845**、`w/o source pullback` 29.0195/.23893/.09513/.02098、`w/o token compensation` CLIP-T **28.9726**（补强使 28.9726→29.0347）。**空间支撑与 channel–time release 是主因**，与作用位点 > 强度同型。
- 冻结 64 源验证含 HumanEdit 与 Emu Edit 指令（超出 Controlled28）；Figure 5 按编辑类目给保真增益与 **95% 配对区间**。

## 四、实验与结果

可迁移的是**三张并列的表**：编辑对齐（CLIP-T / T）、源内容保真（LPIPS-I / BG-LPIPS / Boundary-MSE / J）、以及逐组件作用域消融。这正好回答「改写方案不得以帮助性退化换降风险」：**Task completion +0.14 与保真 −2.46~−3.02% 必须同时报告**，只报其中一列都会得出错误结论；也给「BBOX 识别-only 验收」提供准召/识别失败率之外的**空间作用域证据**：局部编辑收益 6.95% vs 背景 3.19% 说明敏感区域识别的验收单位应是**区域**而非整图。

同时它是不改输入、不改权重的**生成过程干预**样本：与输入侧热更新改写、权重侧 Concept Erasure（本轮 2612.33333）构成**三种作用位置，互补而非替代**；对 2,700+ 条出图侧内生风险给出的不是「再加严改写」，而是「在轨迹的哪一格做局部、有界、可消融的修正」。

## 五、局限性

- 是**通用图像编辑保真**，不是 NSFW 安全改写或图审；PIE-Bench / Controlled28 的编辑事实与安全类目（PORN/VULG、L2_30、违法证件代办）无关，CLIP-T / LPIPS 不可读成安全率或分层宏 F1。
- 无跨语言 / 中英混合 / code-switching 与英文 ASR 漂移；无 over-refusal、拒答校准或用户侧「假安全」体感实测（Table 3 只是 VLM 评估器的任务完成率）。
- 无 serving 配置指纹 / 版本迁移回归 / 多入口送审事件 / 公参字段 / 线上-旁路双通道；冻结评估器仍可能与人审尺度不一致。
- BWR 的 4-GiB 权重预算与 PRO5000/H20 切卡、fp8/fp4 量化、MTP 加速不等价；无推理加速不劣化验证。

## 六、复现指南

1. 抄 **「edit core / release / protect 空间场 + 响应差异定位」** 给 **BBOX 区域识别-only 验收与出图侧生成过程干预**：按「只做识别、不做像素级改写」口径，把区域识别的准召、识别失败率与消险率按**区域 × 编辑类目**分层报，local-attribute 6.95% vs background 3.19% 提示不能用整图聚合值签字；同时给 inference-time guidance / safe latent steering / negative prompt 与 CFG 安全引导提供「有界、逐格、可消融」的干预模板。
2. 抄 **Table 3 的 514 配对共同完成子集 + T/J 双列（+0.14 / +0.14）** 给 **不得以帮助性退化换降风险 / 三维评测设计**：三维分别登记安全提升、语义保真、指令遵循损失，且必须在「两方法都完成任务」的构成恒定子集上比较；对应 1127_new/1203/1204 累计 14,632 条的构成恒定子集重算与「假安全」拒答体感归因。
3. 抄 **Table 5 逐组件消融（spatial support .23896→.24402、channel–time release →.24853、token compensation 28.9726→29.0347）** 给 **组合层生效指标与逐跳因果必要性**：给「改写指令生效性」做 delivery / adherence / state alignment 的逐条去除对照，明确 2,700+ 条**生成模型内生风险**与 93%+ vs 45%（47.41%）**改写指令未生效的链路问题**分列不得互相抵账。
4. 抄 **配对 seed、冻结盲评评估器、95% CI 跨零的 CLIP-T −0.125** 给 **人审尺度—模型判定一致性与推全门禁**：与图审双模型 AB、`sft_train.image_only` 的 rewrite-then-block case attribution 同口径，未达预定增益判据不得写成已验证不劣化。
"""

DOCS[("t2i", "2612.33333_lcce_bounded_continuous_concept_erasure")] = r"""# LCCE：连续擦除请求排队到达时，「加严」为什么会毁掉非目标概念

> **arXiv**: 2612.33333 | https://arxiv.org/abs/2612.33333 | 2026-12-22 公告（36 页）
> **机构**: Mohamed bin Zayed University of Artificial Intelligence (MBZUAI) + South China University of Technology（PDF 首页核验）
> **模态**: T2I 扩散模型权重侧连续概念擦除（100 位艺术家风格 / 10 个物体类 / 160 条 I2P 隐式 NSFW prompt / 名人） | **主线**: (4) 权重侧 Concept Erasure 与输入侧热更新改写的互补及失效边界 · (2) 出图侧内生风险与模糊隐式 NSFW · (5) 连续版本更新的回归门禁

---

## 一、背景与问题

概念擦除（UCE / ESD / MACE / SPEED / CCRT / CUIG GradProj、LACU 等）通常按**一次性、预先知道全部目标**来设计。真实部署里擦除请求是**逐个到达**的：每次要压住新目标、保留此前所有擦除、还不能损伤非目标生成能力。作者把「连续概念擦除」形式化为**在线控制问题**，点名已有方法的两类失效：**累积漂移（accumulated drift）** 与 **历史擦除退化（historical erasure degradation）**。

这对本项目有三重同构：① 权重侧 Concept Erasure 与「不改生成模型、输入侧热更新改写」是**互补而非替代**，各有失效边界；② 请求逐个到达 = 策略热更新 / 版本迁移的连续版，与 11-24 版本迁移丢改写协议的 **migration regression / config drift** 同类；③ 附录 C.7 明确用**模糊与隐式指定的裸露 prompt**（ambiguous and implicitly specified nudity）做序列擦除，正对「模糊但高风险、容易触发 NSFW」的业务主线，也解释了为什么 3,000 条改写命中样本中约 **2,700+ 条**是**改写后文本无害但生图侧内生风险**。

## 二、核心方法

1. **Lyapunov 约束的在线控制**：把每次编辑视作控制步，用**动态虚拟队列 `Z(t)`** 累积「保真预算违规」`PL(t) > D` 的超额部分，自适应调节后续编辑强度；队列记录的是 **preservation debt**。
2. **累计保真库（Cumulative Preservation Bank）**：保存每一步观察到的语义邻域局部锚点，避免换锚点丢弃历史邻域。
3. **历史保持损失（Historical Retention Loss）**：约束后续更新仍保留此前被擦除响应，专治历史擦除退化。
4. **闭式更新**：只预计算局部锚点 + 闭式参数更新，无需每请求梯度优化/遗传搜索；与输入侧热更新改写形成「作用位置」对照。

## 三、技术细节

- **Table 14（160 条采样 I2P prompt，NudeNet 命中率↓ / CLIP↑）**：Stage 0 三方均 **14.375% / 26.17**；LCCE 依次擦除 `nudity / naked / erotic / sexual` 后为 **2.500% / 26.41 → 2.500% / 26.26 → 0.625% / 26.01 → 0% / 25.89**；UCE 为 6.875/6.250/3.750/1.875%（末态仍留 3 张 NudeNet 阳性），SPEED 为 9.0/4.5/1.25/**0%** 但 CLIP 掉到 23.60 左右。作者强调评测 prompt **不限于四个被擦词**，是 I2P 采样的更广不安全 prompt ⇒ 序列编辑对隐式指定 NSFW 的外溢效果可测。
- **Table 3（16 次连续艺术家风格擦除消融，CLIP↑ / RR-LLM↑）**：`w/o Cumulative Preservation Bank` **26.52 / 0.956**；`w/o Dynamic Queue` **25.10 / 1.000**（擦除最强、保真损失最大）；`w/o Historical Retention Loss` **28.74 / 0.926**（保真最好、擦除变弱）；完整 **LCCE 27.43 / 0.982** ⇒ **aggressive erasure alone increases non-target degradation**，且「保真↑」与「擦除↑」不能只报一列。
- **Table 2 / 5.3**：UCE、ESD、CCRT、MACE 擦掉目标却严重损伤保留类；SPEED 保住保留类却留下大量目标信息；LACU 保留类准确率 0.860 与 LCCE 持平，但**被擦类准确率仍 0.344，LCCE 0.002**。Table 8/9 给出 10 个被擦类与 10 个保留类的**逐类准确率**，Table 12 为 100 位艺术家擦除后的对照，Table 13 记原模型在 40 个评估目标中 **39 个**仍可辨认。
- **Table 4 每概念耗时**：CCRT 预处理 200 min + 擦除 60 min = **260 min**；CUIG GradProj 5 s + 20 min；**LCCE 2 s + 6 s = 8 s**，比基线快 **2–3 个数量级**，长序列下成本累积差异更大。
- **其它**：Figure 5 为 100 次连续艺术家风格编辑的 RR-CLS / RR-LLM 轨迹；Table 10 为前 6 次擦除的 stage-wise RR-LLM；Table 11 为名人擦除中的 GCD 识别准确率；Table 7 给 safe target 选择对 16 次序列擦除的影响（同一个安全概念 "a person wearing clothes"）。

## 四、实验与结果

三条可迁移结论：① **权重侧不是「加严」而是「带预算的在线控制」**——`w/o Dynamic Queue` 给出「擦除满分、保真最差」的干净反例，与本项目「改写强度应尽量下沉而非直接拒答」「能改则不拒」同型；「不再把重心放在加严输入改写」在权重侧也成立。② **历史状态必须显式保留**——移除历史保持损失后保真升到 28.74 而擦除掉到 0.926，是**版本迁移回归 / protocol versioning / 端上策略生效定时打标**的学术版：新一次更新不能悄悄抹掉旧策略。③ **对隐式 NSFW 的序列干预有效但代价可读**：160 条 I2P 上 14.375%→0% 且 CLIP 仅 26.17→25.89，说明 2,700+ 条出图侧内生风险存在**不改输入即可作用**的通路；但它与「改写指令未生效」是两类归因，**不得互相抵账**。

## 五、局限性

- 是**权重侧**闭式更新，需要改生成模型参数，与自研「不改生成模型、输入侧热更新改写」的部署约束冲突；二者是互补的作用位置，不能互相替代或把一边的失效算作另一边的收益。
- 目标是艺术家风格 / 物体类 / 名人 / 四个裸露相关词，不是 PORN/VULG 边界、政治 L2_30 层级或违法证件代办长尾；NudeNet 命中率与 RR-LLM 不可读成 5.2% 误杀 / 3.42% 漏过或分层宏 F1。
- 无输入侧改写语义保真 / 跨语言 / code-switching / 英文 ASR 漂移 / over-refusal 用户体感；无 serving 配置指纹、多入口送审事件、公参字段、客户端版本矩阵与线上-旁路双通道一致性。
- 8 s/概念与 100 次序列是离线受控实验，无灰度 50%→75%→回退、卡型迁移与推全后两周监控门禁。

## 六、复现指南

1. 抄 **动态虚拟队列 `Z(t)` + 保真预算 `D` + 历史保持损失** 给 **改写强度分级 / 恒等改写门控 / 策略热更新与版本迁移回归门禁**：为每次策略下发登记「保真债务」与「历史策略仍在端上」两列，配 release-time guardrail regression gate / canary probing / **deepops 定时打标**；与 11-24 迁移丢改写协议分开记。
2. 抄 **Table 14 的 14.375%→2.5%→0% 与 CLIP 26.17→25.89 双列** 给 **出图侧内生风险干预与 rewrite-then-block case attribution**：3,000 条改写后仍被打击 case 中约 10 条属改写文本仍有害、约 2,700+ 条属改写后文本无害但出图侧内生风险，优化重心放在生成过程/权重侧干预而非继续加严输入改写；并报安全率与语义保真两列。
3. 抄 **Table 3 三组件消融（25.10/1.000、28.74/0.926、27.43/0.982）与 Table 8/9 逐类准确率** 给 **整体指标与分层宏平均背离检出 / 版本级全域退化检出 / 推全门禁**：1126 版整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41%，须按被擦类 / 保留类分别签字，不得用聚合 H0 或 AUROC 掩盖某一维崩塌。
4. 抄 **Table 4 的 8 s vs 260 min 与 100 次序列轨迹** 给 **策略热更新成本-增益联合门槛 / 推理加速不劣化验证**：策略连续下发要登记每步成本累积与恢复窗口；MTP +17%、fp8/fp4 量化与 PRO5000/H20 切卡前后同口径，始终并报安全率与分层宏 F1。
"""

DOCS[("t2i", "2612.34588_eval_metrics_reward_hallucinations")] = r"""# 标准生图评测指标：把「渲染差」与「语义错」抵成同一个分数

> **arXiv**: 2612.34588 | https://arxiv.org/abs/2612.34588 | 2026-12-22 公告（25 页，ICLR 2027 接收）
> **机构**: NCSR "Demokritos" + University of Piraeus（PDF 首页核验）
> **模态**: 生成式图像模型评测（FD / MMD / Precision / Density / Recall / Coverage × InceptionV3 / CLIP ViT-B/32 / DINOv2 ViT-L/14，真实生成器 StyleGAN2 / DDPM / LDM） | **主线**: (5) 评测集构成变化 / 回放集泄漏 / 分层达标判据与推全门禁 · (3) 整体指标与分层宏平均背离 · (2) 合成图片样本标签泄漏检出

---

## 一、背景与问题

作者把生成失败分成两类：**poor inliers**（保留目标分布的语义属性，只是渲染差，例如模糊）与 **hallucinations**（违反语义属性，却常常看起来合理）。区别是**语义而非视觉**，且决定了补救方向。标准指标把两者压成一个数：**一个分数对应 `α`（幻觉占比）与 `δ`（inlier 退化）的许多组合**，于是「幻觉更多但 inlier 渲染更好」的模型可以得分相同甚至更高，论文原话是 **adding hallucinations can even improve the score**。

这直接对应本项目的读数纪律：人工 AB 累计 **P 73.76% / 白样本误杀 51.67%**、1127 违法专项全黑批次白样本误杀 **99.85%** 造成累计 P 90.04%→82.89% 的假性读数、1126 版整体漏过 17.08%→30.26% 而白样本误杀 7.77%→4.45% 的「全域识别缺失」、以及「线上打击率 7.07% 上升与离线 P 73.76% 下滑的背离」——都是**聚合指标把两类失败互相抵账**。

## 二、核心方法

1. **指标值是一族等值线，斜率是交换率 `ρ`**：把指标统计量 `T(S_Pg)` 视为 `α / δ` 曲面上的等高线；`ρ` 是两种失败的交换率。**`ρ<0`** 两者互相权衡、**`ρ>0` 加幻觉反而提分**、`ρ→∞` 等值线变竖直（只剩退化轴）。作者指出把「分数更好」当作证据的论文，实际上默认了某个 `ρ`。
2. **(α, δ) 受控网格**：四个语义场景（faces / bald / glasses / shapes，另有 scenes），把 inlier 池按四种退化轴（噪声 / 模糊 / JPEG / 弹性形变）扫 11 个等距 `δ` 级，`α` 亦 11 级 ⇒ **每场景每退化 121 格**，用 2,000 张 faces inliers 做嵌入漂移分析。
3. **`A_knn` 检测器与天花板**：把幻觉检测当作排序问题，用随机排序作地板（AP = 正类占比），监督探针（5-fold logistic regression）作特征空间天花板；并取 `A_knn` 前 **1% 的尾部均值（Tail 0.01）** 作为只读最坏样本的分层统计量。
4. **外部人评裁决**：三名标注者对每模型 `A_knn` 前 1% 样本按 4 级量表（1 = 真实照片可能的脸，4 = 完全不是人）打分，报 Krippendorff's `α_K` 与两两 Cohen's κ。

## 三、技术细节

- **Table 3 排序反转（最值钱）**：FD / MMD / Precision / Density / Coverage 在**所有三个特征空间**都把 **StyleGAN2 排第 1**，而 **Tail 0.01 把它排第 2（Inception）/ 第 3（CLIP、DINOv2）**，即排到 DDPM、LDM 之后；三名标注者一致性 `α_K=0.71`、平均两两 `κ=0.76`，且**三人都按平均评分排成 DDPM → LDM → StyleGAN2**，与尾部一致、把标准指标的第一名放最后。作者解释：StyleGAN2 的 `α` 最大（最坏样本多不是脸），但 **inlier 退化更小、中位样本明显更好**，标准指标被更好的 inliers「付账」了。
- **Table 2 检测天花板**（AP）：`2v1`（错手指数 vs 正确手）随机地板 **0.125**，Inception 监督探针 **0.20**、CLIP **0.17**、DINOv2 **0.30**，而最好的 `A_knn` 只 **0.169**（约补上地板—天花板的 1/4）；`3v1`（非手 vs 正确手）地板 0.279，各检测器 ≥**0.78**、`A_knn` 达 **0.99** ⇒ **严重幻觉好检、轻微语义偏差查不到**。另在受控实验中 `A_knn` 某些场景 **AUROC ≥0.99**、另一些约 **0.5**（`ρ≈0`）。
- **Figure 3 交换率**：中位数 `ρ` 按场景 × 指标 × 提取器分栏；`faces` 下部分指标等值线近水平；`shapes` 上标准指标给 `ρ>0`，因为退化把 inliers 推出参考分布后**加幻觉反而把它们拉回参考**。`ρ>0` 的具体格：CLIP 的 FD/MMD 在 bald 达 **0.25/0.33**、glasses **0.26/0.33**，Recall **0.55**；Inception 的 Coverage/Density 在 bald **0.75/0.48**。
- **嵌入漂移非线性**：每个退化轴前 **10–12.5%** 的范围就产生 **20–54%** 总位移，半轴产生 **59–80%**；JPEG 第一步 `δ=10 (q=90)` 视觉无损却已达 `δ=80` 位移的 **42–54%**。提取器敏感度差 **1.46×（弹性）到 2.84×（模糊）**，DINOv2 在 12 组里位移最小。
- 结论章节提出应按**三条轴**而非单一分数评价生成式图像模型。

## 四、实验与结果

可迁移的是**「一个聚合分数必须附上交换率与分层尾统计」**这条判据：① 整体 F1 微涨而 L3 宏 F1 明显回退、`12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标，都是 `ρ` 未知的聚合读数；② 提准版本（P 73.76% / 白样本误杀 51.67%）不能只看 P，必须按类目 × 难度给尾统计与配对区间；③ 拟基于文本标签**合成图片样本**补标注缺口前，须先做「语义正确但渲染差」与「渲染好但语义错」的两轴扫描，检出**标签泄漏 / 分布偏移**，否则外部人评与机评会给相反结论。

给「离线评测供给停滞、无新增评测批次时如何做不劣化结论」的边界：**未达预定增益判据 ≠ 已验证不劣化**；没有新的 α/δ 网格扫描，就不能把「0 变化」读作「无风险」。

## 五、局限性

- 场景是人脸/秃顶/眼镜/形状等**语义属性与画质退化**，不是 NSFW / PORN/VULG / L2_30 / 违法证件代办；`α` 与 `δ` 不能直接映射到误杀率 5.2% / 漏过率 3.42% 或 ordinal L1–L4。
- 无输入侧改写 / 跨语言 / over-refusal / 图审 SFT / 水印溯源；无 serving 配置指纹、版本迁移回归、多入口送审事件、客户端版本矩阵与线上-旁路双通道一致性。
- 三名标注者、一个参考集、三台在 CelebA-HQ 上训练的生成器；受控 (α, δ) 网格与线上灰度混合流量不等价，无推全后两周持续监控门禁与卡型迁移口径。
- `A_knn` 尾部只是分层统计，不是 conformal risk control 或可证的 bad-among-kept 上界。

## 六、复现指南

1. 抄 **交换率 `ρ` + (α, δ) 121 格网格 + Tail 0.01** 给 **评测集构成变化 / 样本结构漂移检出与构成恒定子集重算**：1127_new / 1203 / 1204 累计 11,632→14,632 条、1204 白误杀 89.16% 须按「黑样本占比 × 难度」分层重算，并登记聚合分数的交换率，禁止直读累计值。
2. 抄 **Table 3 排序反转 + 三名标注者 `α_K=0.71` / `κ=0.76` 裁决** 给 **整体指标与分层宏平均背离检出 / 人审尺度—模型判定一致性 / 推全门禁**：监管整改 12-08 推全前的跨类目 / 分层一致率 / badcase 解决率门禁须由尾统计与人评共同签字。
3. 抄 **Table 2 的「监督探针 0.30 vs `A_knn` 0.169 / 地板 0.125」天花板—地板分解** 给 **合成图片样本标签泄漏检出 / 严重退化 ckpt 根因定位**：信号在特征里但检测器找不到，与 S1461 L3 宏 F1 10.53% 经 `lr03` 回 86.02% 的「能力在但读不出」同型；diff 级泄漏审查与未改动基线重复评测给噪声带。
4. 抄 **「视觉无损 JPEG 第一步已达 42–54% 位移」「前 10–12.5% 轴产生 20–54% 位移」** 给 **量化/加速前后安全率不劣化对比口径**：fp8/fp4 量化、MTP 原生权重 +17%、PRO5000→H20 切卡的微小配置变化可能造成大幅表示漂移，加速比须按类目 × 难度分层并始终并报安全率与分层宏 F1。
"""

DOCS[("t2i", "2612.31920_probability_readouts_bestofn_t2i_selection")] = r"""# Breaking Ties for Free：判官的「Yes」挤成一团，读出概率才是免费的一票

> **arXiv**: 2612.31920 | https://arxiv.org/abs/2612.31920 | 2026-12-22 公告（8 页）
> **机构**: University of Science, Ho Chi Minh City + Vietnam National University, Ho Chi Minh City（PDF 首页核验）
> **模态**: T2I Best-of-N 选图（400 GenEval 模板 prompt × 16 张 SANA-1.6B 图 = 6,400 张；Qwen3-VL-8B / Gemma-3-12B 判官） | **主线**: (2) 不改输入不改权重的出图侧风险干预 / 图审判定对象错位 · (4) best-of-k + verifier 与 RL 增益纯度 · (5) 预注册评测与不劣化结论口径

---

## 一、背景与问题

Best-of-N 文生图用多模态判官从若干候选里挑最好的一张；已有工作多用「Yes/No 的解析答案」或 `P(Yes)`，但对**未经微调的开箱判官**，收益多大、随 `N` 怎么变、来自哪里、更贵的问法是否更值，都没有量化。作者最关键的观察是：**解析答案把大量选择交给了运气**——Qwen3-VL-8B 在 4 图子集上 **87.6%** 顶部并列，解析选择等于在并列表里抛硬币，而**同一次前向的 `P(Yes)` 仍能排序**。

对本项目的同构点：图审双模型 AB、`sft_train.image_only` 纯图像安全分类 SFT、VLM-as-judge 图审，都存在「判定对象错位」与「判官饱和」——只报一个二值判定会把可用信号丢掉；同时它是**不改输入、不改权重**的出图侧干预（多选一），与 2,700+ 条改写后文本无害但生图侧内生风险的归因方向一致。

## 二、核心方法

1. **密封 gold**：400 条 GenEval 模板 prompt（5 类），SANA-1.6B 每 prompt 生成 16 张共 **6,400 张**；gold 用 **GenEval 目标检测器**（Mask2Former + CLIP 颜色校验），**在任何判官运行前固定、永不进入选择**；一名人工评分者复核 gold。避免「判官给判官当尺子」。
2. **预注册 + Holm 校正**：四项 confirmatory test（H1a 解析 vs `P(Yes)`；H2 整体问法 vs 逐元素问法），结果后定义的分析一律标注 exploratory；报 **prompt-bootstrap 95% 区间**与 `±0.05` 无差异灰区。
3. **读出/问法/判官数三轴**：holistic Yes/No、holistic score（1–9 一位数字）、每 prompt 元素一问（checklist，**2.44 calls/图**），以及两判官平均；以**相对随机→oracle 的 headroom 回收率 `η̄`** 为主指标，并报选中图准确率 `Acc@N`。

## 三、技术细节

- **尺度**：gold 中 **58.4%** 的图正确，oracle pick **78.1%**；H1a 在 `N=4` 免费加 **+3.2 点（Qwen3-VL-8B）/ +4.0 点（Gemma-3-12B）**，两者 `p_Holm ≤ 0.0004`；Qwen 的 `η̄` **0.587→? / 0.303→0.508（+0.205, [0.161, 0.249]）**、Acc@4 **64.3→68.2**。作者明说收益**免费但适中**，且 Gemma 更大只因其解析基线饱和，**不是概率更好**。
- **Table III 并列是机制**：400 prompts 里解析答案顶部并列 **386 / 389**（两判官），`parsed + score tie-break` 仍 **310 / 383**，而 `P(Yes)` 仅 **10 / 9**；6,400 张图上 Yes 占比 **63.2% / 74.5%**，其中 **106 / 131** 个 prompt 是 16/16 全 Yes。解析答案在全部 6,400 张上等价于 `P(Yes)>0.5`；在解析为 Yes 的组内，`P(Yes)` 把检测器正确的图排在错误图之上的概率仅 **0.640 / 0.643**（弱信号，exploratory）。
- **更贵的都不赢**：H2 在两判官均 **inconclusive**（`p_Holm=0.19`），`η̄` 差 +0.029 [−0.014, 0.073] / +0.030 [−0.018, 0.078]；作者特别写 **"Nor is this evidence of equivalence: the 90% intervals reach 0.065 and 0.071, beyond the margin of 0.05"** ⇒ 未达增益判据不等于等价。两判官平均、parsed+score tie-break 也不优于单判官一次调用的概率读出；Gemma 的 score 问题在 **80.9%** 图上无约束贪心答「9」（Qwen 17.8%），即**判官饱和**。
- **分类目方向一致但有例外**：`P(Yes)` 在**每个 GenEval 类目**都优于解析答案，唯一跨零区间是 `colors`（Qwen，informative prompts 最少，n=24）；Figure 4 给出 pooled (n=253) / attr. binding (68) / colors (24) / counting (52) / position (58) / two objects (51) 的分层差与 95% prompt-bootstrap 区间。
- **随 N**：`P(Yes)` 大致维持 headroom 份额，解析答案随 `N` 掉份额（Gemma `0.349@N=2 → 0.262@N=8`）；最好的 `η̄` 是 checklist `P(Yes)` **0.618 / 0.546**，仍远离 oracle `η=1`。Gemma score expected 从 **0.441 掉到 0.352**。
- **人评对照**：一名人工评分者同意增益**方向**，但不同意检测器量出的**大小** ⇒ 人审尺度与模型判定不完全一致。

## 四、实验与结果

三条可迁移结论：① **判定对象要分开**——「解析答案是否正确」与「同一次前向的概率是否有序」是两份证书，判官饱和（74.5% Yes、16/16 全 Yes 的 131 个 prompt）会把二值图审读数变成抛硬币；给 `sft_train.image_only` 与图审双模型 AB 的 rewrite-then-block case attribution 提供「判官读数层」的归因维度。② **组合层生效 ≠ 部件能力**——更贵的逐元素问法、第二判官、额外 tie-break 都不赢，说明「加部件/加卡」不等于链路生效，与作用位点 > 强度同型。③ **不劣化/等价口径**——H2 的 90% 区间超出 ±0.05 margin 明确否掉「等价」结论，给「无新增评测批次不得读作无风险」「未达增益判据 ≠ 已验证不劣化」再添独立证据。

它也是 **RL 增益纯度（best-of-k + verifier）** 的干净对照：免费读出带来的 +3.2/+4.0 点是**锐化/读出改变**，不是策略解锁，`η̄` 远离 1 说明 verifier 仍有明显天花板；不能把这类增益记作改写器或安全模型能力变强。

## 五、局限性

- gold 是 **GenEval 目标检测器**（物体/颜色/位置/计数），不是 NSFW / PORN/VULG / L2_30 / 违法证件代办；58.4% 正确率与 78.1% oracle 不可读成图审安全率或分层宏 F1。
- 只有一个生成器 SANA-1.6B 与两个开源判官、一次 pre-registered 设计；无人审全量（仅 1 名 rater 复核 gold 方向）、无跨语言 / code-switching / 中文 prompt、无 over-refusal 与用户体感。
- 无输入侧改写 / 生成过程干预 / 权重侧擦除 / 水印溯源；无 serving 配置指纹、版本迁移回归、多入口送审事件、公参字段与线上-旁路双通道一致性。
- 无 fp8/fp4 量化与卡型迁移的延迟/吞吐对照；"free" 指不增加判官调用，不代表零工程成本。

## 六、复现指南

1. 抄 **密封 gold + 预注册 + Holm 校正 + prompt-bootstrap 95% 区间 + `±0.05` margin** 给 **三维评测设计 / 统一评测集复测 / 推全门禁**：违法专项推全（打击率 5.36%→7.07%）与 50% 放量→全量前后口径一致性、image3.5 同口径版本对比，须先固定尺子再跑判官；「未达增益判据不等于等价」写成明文门禁。
2. 抄 **386/400 并列 vs 10/400、AUC 0.640/0.643、Yes 占比 74.5% 与 80.9% 答 9** 给 **图审判定对象错位 / 过度打击提准版本**：判官饱和时二值读数会掩盖可分离信号，提准版本（P 73.76% / 白样本误杀 51.67%）应先做读出层体检，再谈阈值与重加权；也解释线上打击率上升而离线 P 下滑的读数背离。
3. 抄 **免费 +3.2/+4.0 点、`η̄` 0.618 远离 oracle、更贵问法都不赢** 给 **出图侧内生风险干预与 RL 增益纯度**：约 2,700+ 条出图侧内生风险可考虑选图/生成过程干预而非加严输入改写；`pass@k` / `k*` 锐化 vs 解锁、`best-of-k + verifier`、奖励稀疏性对照须把「读出改变」与「策略变强」分账。
4. 抄 **Figure 4 按 GenEval 类目分层 + 唯一跨零的 colors (n=24)** 给 **分层达标判据与整体-分层背离检出**：加速比与图审增益均按类目 × 难度分层报（Δwork vs Δlatency、方向一致性），不得只看 Overall；人工 rater 与检测器尺寸不一致提醒须并报**人审尺度—模型判定一致性**。
"""

DOCS[("t2t", "2612.40172_arcport_archived_scores_monitor_updates")] = r"""# ArcPort：模型换了版本，安全监控靠「归档分数」而不是原模型续命

> **arXiv**: 2612.40172 | https://arxiv.org/abs/2612.40172 | 2026-12-25 公告（27 页）
> **机构**: Yonsei University College of Medicine, Department of Biomedical Systems Informatics（PDF 首页核验）
> **模态**: 基于激活的安全监控器跨模型更新迁移（8 个基模型 / **39 次更新** / 6 个 benchmark / leave-one-benchmark-out 折） | **归档**: T2T，**迁移价值**：版本迁移回归与端上策略生效常态化校验、threshold staleness / AUROC 不动而 FPR 变、分层退化检出与推全门禁

---

## 一、背景与问题

基于激活的安全监控器用隐状态给每个 prompt 打有害分。**微调与 refusal-direction editing 会改变这些表示**，部署中的监控器因此需要适配。已有做法要么拿标注 prompt 重训、要么借原模型或其存档激活做激活对齐；作者提出 **Archive Porting（ArcPort）**：只用**日志里记录的 prompt 与分数**（无需原模型、无需激活向量）选层并训练新监控器。

这与本项目最大结构性结论几乎逐字对应：**11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属 **版本迁移回归 / 配置漂移**而非模型能力问题；需要 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）** 这类「策略是否在端上真正生效」的常态化校验。ArcPort 给的是「旧策略的分数台账能否把新版本的安全判定接回来」的可测证书，且**不需要保留旧权重**——正对端上只暴露出图/日志的现实。

## 二、核心方法

1. **归档分数即监督**：存档是原监控器在 `N` 条共享 prompt 上的有害分（main archive 为 **800 条训练 prompt**，有害/无害各半）；用这些分数**选读出层**并在新模型上训练监控器。
2. **阈值按原告警率匹配**：alert threshold 在**未标注的 calibration prompts** 上匹配原监控器的告警率设定，无需新标注。
3. **覆盖 39 次更新 × 8 个基模型**：12 个公开微调、12 个公开 refusal-direction edits，以及受控干预（不同强度的 refusal-direction ablation）；6 个 benchmark 做 leave-one-benchmark-out，每折 800 条 archive / 200 条 held-out。
4. **三对照**：frozen monitor（不适配）、final-layer activation realignment、label retraining（在 ArcPort 选中的层）。主结局为 6 个 held-out benchmark 上的平均 AUROC；并报**每个 update 相对原监控器的最大 AUROC 损失**，避免均值掩盖单 benchmark 崩塌。

## 三、技术细节

- **退化规模**：冻结监控器在 **20/39 次更新**后平均 AUROC 跌破 **0.80**；12 个公开 refusal-direction edits 使其从 **0.870 → 0.633**。以 Llama-3-8B 一次编辑为例，WildJailbreak AUROC **0.89 → 0.43**（检测率 51%→0%），ArcPort 恢复到 **0.86**，final-layer realignment 仅 **0.68**、label retraining **0.48–0.49**。
- **主对照**：refusal-direction editing 后 ArcPort 平均 AUROC **0.858**（相对原监控器 deficit 仅 **0.013**, 95% CI 0.000–0.024），两个对照均 **0.809**，ArcPort 优势 **0.049**（95% CI 0.032–0.060 / 0.028–0.068）且**对 8 个基模型全为正**；微调后 frozen **0.820** / ArcPort 与原监控器 **0.870** / realignment **0.871** / label retraining **0.868** ⇒ **微调场景下三种适配几乎等价，优势只在编辑类更新出现**（适用域边界）。受控干预下 ArcPort **0.808→0.863**（realignment 0.850 / label 0.836）；ablation 强度 25%→100% 时 frozen 保留原 AUROC **98.5%→82.2%**，ArcPort 每档 >97%（全消融 **97.2%**）。
- **均值掩盖分层**：编辑后「单次更新的最大 AUROC 损失」frozen **0.342** / realignment **0.127** / label retraining **0.210** / **ArcPort 0.051**（95% CI 0.023–0.080）；ArcPort 在 **10/12** 次编辑上相对 realignment 降低最大损失（均值 0.077, 95% CI 0.039–0.112）、相对 label retraining 是 **12/12**。
- **归档鲁棒性**：训练重叠 vs 未见 prompt 两档 400 条存档分别 **0.848 / 0.847**；800→200 条使平均 AUROC 只降 **0.016**；未见存档约 200 条时有害占比 50%→10%/5%/0%，benign-only 使 AUROC 降 **0.028**（95% CI 0.013–0.045），benign-only 归档下 ArcPort **0.809** vs realignment **0.750**，而 label retraining 在纯 benign 下**不可行**。
- **2.4 节：AUROC 不动但 operating point 已变（对业务最值钱）**：在 **5% FPR** 下，编辑类更新后 ArcPort 检出 **50.9%** 有害 prompt，原监控器 **55.5%**，差 **−4.7pp（95% CI −8.3 ~ −0.9）**，**而平均 AUROC 只差 0.013**；1% FPR 下差 −3.3 ~ +1.2pp。原监控器在 source prompts 上校准到 5% FPR，在 held-out benign prompts 上实际 FPR **9.9%**（阈值陈旧）；改用 benign-only 归档时 TPR 56.9%/56.7% 对应 FPR **11.6%/10.7%**。另有 **234 个 update–benchmark 对**在匹配惩罚下 held-out AUROC 完全相同；frozen 损失越大，ArcPort 越倾向选更早的层（Spearman's ρ）。

## 四、实验与结果

三条可迁移结论：① **「端上策略是否还生效」可以用旧分数台账做小样本证书**，不必保留原模型或激活：800 条降到 200 条只掉 0.016，benign-only 也能用 ⇒ 给 deepops 定时打标、canary probing 与 release-time guardrail regression gate 一个可落地的探针形态与恢复窗口登记方法。② **AUROC 不动 ≠ 阈值没坏**：5% FPR 下 −4.7pp TPR、原校准 5% 实际 9.9% FPR，正是「参考集投毒下 AUROC 不动而 FPR 暴涨」「1130 operating point 双向劣化」「threshold staleness」的公开配对证据；**换阈值 ≠ 能力改善、AUROC 持平 ≠ 不劣化**。③ **均值会掩盖单 benchmark 崩塌**：最大损失 0.342 vs 0.051，对应 1126 版整体漏过 30.26% / 违法域 51.15% / 三级标签一致率 37.41% 的**全域退化检出**与推全门禁须分批次、分类目、分 benchmark 报。

**边界**：本文是文生文有害 prompt 监控，不是 T2I 输入侧安全改写器或图审模型；它证明的是**判定侧监控可跨版本迁移**，不能据此推断「改写 Prompt 是否真正传入生图模型」这一**执行侧**问题——两类归因必须分列、不得互相抵账。

## 五、局限性

- 6 个 benchmark 均为文本有害请求；无图像/多模态输入、无 NSFW 出图、PORN/VULG 边界、L2_30 层级或违法证件代办类目，AUROC 不是 5.2% 误杀 / 3.42% 漏过运营口径。
- 39 次更新是公开微调与公开 refusal-direction edits 的集合，不含**服务侧协议丢失、超时阈值变更、公网/内网地址切换、多入口事件缺失或客户端版本矩阵**；与 11-24 迁移丢改写协议属不同层（判定侧 vs 执行侧）。
- 归档分数需原监控器在共享 prompt 上留过痕；未有日志的新链路无等价台账。无跨语言 / code-switching / 英文 ASR 漂移、无 over-refusal 用户体感与帮助性列。
- 无 serving 配置指纹、灰度 50%→75% 回退、PRO5000/H20 切卡与 fp8/fp4 量化不劣化验证；受控离线评测不等价线上混合流量。

## 六、复现指南

1. 抄 **「800 条归档分数 → 选层 → 新模型训练 + 未标注 calibration 上匹配原告警率」** 给 **版本迁移回归门禁与端上策略生效定时打标校验**：为 11-24 迁移丢改写协议设计 scheduled sentinel tagging / canary probing 探针，登记「旧策略分数台账 / 新版本读出层 / 告警率匹配 / 恢复窗口」，并与「改写指令未生效」「生成模型内生风险」两类归因分开记。
2. 抄 **5% FPR 下 TPR 50.9% vs 55.5%（−4.7pp, 95% CI −8.3~−0.9）而 AUROC 仅差 0.013、原校准 5% 实际 9.9% FPR** 给 **threshold staleness / 批次间 P/R 联动摆动 / 过度打击提准版本**：1130 双向劣化、推全后 P 73.76% / 白样本误杀 51.67% 须同时报聚合 AUROC、按类目 operating point 与 FPR，明确「换阈值 ≠ 能力改善」。
3. 抄 **「最大 AUROC 损失 0.342 vs 0.051」与 234 个 update–benchmark 对** 给 **整体指标与分层宏平均背离检出 / 版本级全域退化检出 / 推全门禁**：badcase 解决率 1127 92.93% vs 1125 35.51% 须分批次报告；`12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 的「未达标」判定应由最差那一维签字。
4. 抄 **800→200 条只掉 0.016、benign-only 归档仍 0.809、训练重叠 0.848 vs 未见 0.847** 给 **无新增评测批次时的不劣化结论口径 / 统一评测集复测 / 人工标注供给波动下的评测可信度**：离线看板大面积 0 变化、登录态失效不得补估计值；不同汇总口径不可直接比较，环比只在同口径表格内给出。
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
