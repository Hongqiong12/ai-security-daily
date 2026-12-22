#!/usr/bin/env python3
"""2026-12-22 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1222/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
本轮 5 篇 T2I/T+I2I 主线 + 1 篇「路由瓶颈/组合层生效」方法论迁移（归档 T2T）；
选题前已用磁盘 papers 目录与 selected_papers.json 做 ID 去重，6 篇均未收录。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.30194_traceconf_declared_visual_evidence_gate_calibration")] = r"""# TraceConf：置信度要能指出「哪一格图像证据说了算」——BBOX 识别-only 的必要性/充分性验收

> **arXiv**: 2612.30194 | https://arxiv.org/abs/2612.30194 | 2026-12-21 公告（ICLR 2027，25 页）
> **机构**: **ByteDance Inc.（字节跳动）** + 澳门大学（Xingkai Peng / Fangmin Zhao / Shuang Qian / Jianpeng Zhao / Pei Wu 等；PDF 首页核验）
> **模态**: 多模态大语言模型 / 视觉证据区域与置信度（Qwen3.5-4B） | **主线**: (2) 图审与置信度校准 · (3) ordinal / risk-controlled operating point · (5) BBOX 区域识别与合成数据标签泄漏

---

## 一、背景与问题

作者点破一个与本项目「识别-only 口径」高度同型的失效：**只按答案对错做校准目标，会把「证据基础完全不同」的两条预测赋给同一个目标值**，于是置信度在总体层统计上合格，却**在视觉上不可追溯**（statistically calibrated but visually untraceable）。模型可以靠语言先验答对，而不依赖任务相关的图像区域；这与「BBOX 只做敏感区域识别、不做像素级改写」里"框到了、但框的依据不可核"、"识别准确率合格但消险率不合格"是同一类作用域错位。

对本项目的价值：把「图生图隐私图片篡改只做识别」从"给一个框 + 一个标签"升级成**框的必要性 / 充分性反事实验收**与**带证据门的置信度校准**，直接回答识别失败率、消险率与分级阈值怎么常态化校验。

## 二、核心方法

1. **三件套联合生成**：策略一次生成「声明的视觉证据区域（declared visual evidence）+ 答案 + 置信选择（confidence choice）」，结构化 SFT 从 Qwen3.5-4B 起步。
2. **反事实评估 necessity / sufficiency**：把声明区域**移除**（necessity，看置信度掉多少 `NecDrop`）或**只保留**（sufficiency，看与补齐区域相比的 `SufGap`），对声明区域与互补区域分别测量，得到 **evidence gate**。
3. **门控在置信报告之前确定**：evidence gate 奖励「有证据支撑的回复」，并给局部 proper confidence loss 加权；**confidence-choice token 被排除在共享的序列级 GRPO advantage 之外**，防止回答层奖励把信用错记到置信 token 上。因为门在报置信之前定，门为正时加权仍保持 proper conditional target。
4. **结构化 SFT 数据流水线**：初始标注池 **11,961** 图问对 → 反事实打分成功 **11,958** → 三类互斥：`Local` **3,766**（区域通过 visual-dependence / necessity / sufficiency 三检）、`Nonvisual` **6,485**（全图 vs 空白图视觉信号不足）、`Unresolved visual` **1,707**（有视觉信号但提议区域至少一项检查失败）→ 排除 held-out 与空框后最终 SFT 源 **5,368**。
5. **训练配置**：冻结 vision tower 与 multimodal aligner、只更语言模型参数；3 epoch / 504 optimizer steps / 8 GPU，有效 batch 32、`lr=5e-6` cosine、最大长度 8,192、BF16 + gradient checkpointing + ZeRO-3、seed 42。

## 三、技术细节

- **Table 1（六个多模态 benchmark 主表，宏平均）**：`ACC` CoT 0.7232 / TopK 0.7388 / ConfTuner **0.7448** / VL-Calib. 0.6939 / **TraceConf 0.7338**；`ECE↓` 0.1471 / 0.1418 / 0.1357 / **0.0951** / **0.0840**；`AUROC↑` 0.6720 / 0.7186 / **0.7489** / 0.6445 / **0.7982**。即**准确率并非最高**（ConfTuner 0.7448 > 0.7338），但校准与错误判别最好——典型的「不能只看一个聚合数」。
- **Table 2（削弱视觉支持后的置信响应，correct/correct pair）**：`Original → blurred` TraceConf **0.7768→0.5701**，Support Gap **20.67 pp [15.93, 25.59]** vs 基线 **4.72–15.20**；Pairwise Preference **0.8174**、HCM **0.3217**（越低越好，CoT 0.9450）。声明区域比互补区有更高 `NecDrop`、更低 `SufGap`（Fig. 4）。
- **Table 3（消融）**：`w/o gate` ACC 0.7126 / ECE 0.1243 / AUROC 0.7960、Support Gap 20.59 / NecDrop 8.96 / SufGap 4.65；`Reward-only` 0.7021 / 0.1130 / 0.7955、16.86 / 11.22 / **3.32**；`Conf-loss-only` 0.6964 / 0.0919 / 0.7892；`No-token-mask` 0.7049 / 0.0964 / 0.7934；**TraceConf** 0.7338 / **0.0840** / 0.7982、20.67 / **11.94** / 3.28；`∆gain vs w/o gate` **+0.0212 / +0.0403 / +0.0022**（视觉侧 +0.08 / **+2.98** / +1.37）。**门控 + 角色分离 + token mask 三者分别贡献不同指标**，不存在单一万能组件。
- **95% CI / 配对 bootstrap** 贯穿证据响应度量，而不是只报均值；`AUROC` 作为错误判别（error discrimination）与 `ECE` 分列，两本账。

## 四、实验与结果

结论不是「置信度又校准了一点」，而是**判定的证据作用域可以被显式声明、反事实检验并作为门控条件**：`ACC` 让位给 `ECE 0.0951→0.0840` 与 `AUROC 0.7489→0.7982`，同时 Support Gap 20.67pp 证明置信度真的随声明区域被移除而下降。对本项目的（2）(3) 给出可抄形态：`sft_train.image_only` 与旁路图审 AB 除准召外，应并报「证据区域 → 必要性 / 充分性 → 置信门控」三列，把 **per-category threshold tuning / precision-recall trade-off / 误杀率(misblock)-漏过率(miss) 联合优化 / conformal 覆盖稳定性 / 风险等级序数校准（L1–L4 而非二分类）** 挂到同一张证据台账上。11,961→5,368 的三类互斥筛选还给**合成图片样本的标签泄漏 / 分布偏移检出**提供了模板：先把「视觉信号不足」「区域未通过检验」单独成类，而不是全部塞进训练池。

## 五、局限性

- 是**多模态推理的置信度校准**，不是 T2I 安全改写、NSFW 图审或内容安全分类器；无 PORN/VULG 边界混淆、无 L2_30 政治/敏感地区层级、无 5.2% / 3.42% 运营口径、无中英混合 / code-switching 臂、无 over-refusal / helpfulness-safety trade-off 的用户体感测量。
- 证据区域是**模型声明的框**，不是人工 BBOX 标注的敏感区域；`Nonvisual 6,485` 与 `Unresolved visual 1,707` 说明大量样本无法定位局部证据，跨域到隐私图片识别须重做区域标准与准召验收。
- 训练/评测均在 6 个学术多模态 benchmark 与 Qwen3.5-4B 上，无 PRO5000 / H20 / P800 切卡、fp8 / fp4 量化、MTP、TTFT / e2e、speculative decoding 或现网超时 **500ms**（信安侧 400ms）、旁路 P99 **660ms** 口径；无 serving setup 配置指纹、灰度分流与 deepops 定时打标证据。

## 六、复现指南

1. 抄 **声明区域 → 移除/只保留反事实 → evidence gate → 置信报告** 给 **「只做识别、不做像素级改写」的 BBOX 验收**：图生图隐私图片已定「只做识别、不做像素级改写」，算法侧基于 BBOX 做敏感区域识别前期调研；把识别结果拆成「框坐标 + 必要性（去掉该框后识别/消险判定是否翻转）+ 充分性（只留该框是否保住判定）+ 置信门控」四列，按 **recognition-only 与 rewriting 的责任边界**登记，验收标准须同时给 region-level 准召、**识别失败率与消险率**常态化校验，而不是只看区域 IoU。PRO5000 6 卡正式服务、千分之一灰度下仅 2 卡 / 约 39 qpm / 平均 285ms / GPU 约 60%、12-18 已全量上线的实际流量 gap 应按同一口径复测。
2. 抄 **11,961 → 3,766 / 6,485 / 1,707 → 5,368 三类互斥构建** 给 **标注人力断供下的样本合成与合成样本标签泄漏检出**：训练集合并版 20261214 46,910 条（+8,385、正 14,939 / 负 31,971、五级叶子 728）、拟基于文本标签合成图片样本补图片侧标注缺口；须把「视觉信号不足」「区域未过检验」独立成类、held-out 与空框排除，并以外部人评补结论，机评仅作过渡（标注团队交接无人力且供应商不加人）。
3. 抄 **ECE / AUROC / ACC 三本账 + 95% CI + Table 3 逐组件 ∆gain** 给 **分层达标判据与 ordinal calibration**：PSI `12-02 2b S3400` L3 宏 F1 25.34%→84.94%（+59.60pp）但 L1 准确率 98.31%→64.69%（−33.62pp）、Exact 85.20%→63.93% 被判**未达标**属层级间能力权衡；algo_eval 21 版本最优 L3 宏 F1 78.72% 距历史最优 86.04% −7.32pp、`lr1e5` 崩至 10.74%。须按类目 × 难度分层报 Δwork vs Δlatency、分层方向一致性，不得只看 Overall 平均，且始终并报安全率与分层宏 F1。
4. 抄 **confidence-choice token 排除在序列级 GRPO advantage 之外** 给 **RL 改写奖励设计与增益机制纯度**：GRPO / group relative policy optimization 的 devcloud `grpo1102_125` 版本以安全率为主奖励，须防止回答级奖励把信用错记给保真/置信 token；与 PreserveReward 类双教师 local / joint 判定、minimum-KL 校准、恒等改写门控、`pass@k` / `k*` 锐化 vs 解锁、`∆ceiling` 与奖励稀疏性、best-of-k + verifier、activation steering 对照同栏，验证「安全率上涨 ≠ 策略变强」。
5. 抄 **门在置信报告之前确定 + 配对 bootstrap** 给 **风险知识与干预指令召回侧工程**：词库 + 向量库混合召回、Embedding instruction 拼接与复用参数、指令 ≤3 条直拼 / >3 条排序取 top3、命中优先级（敏感词匹配 > 向量库）、safe_word 二级服务在 Proxy 侧拼接失败 / 调用超时**整体降级兜底到拒答**——降级判定应作为**先于置信报告的门**，并按类目分栏复测误杀 **5.2%** / 漏过 **3.42%** 基线与一级一致率 77.64%，与 t2t-integration 按一级/二级/叶子类目勾选 + 阈值下发同栏。
"""

DOCS[("t2i", "2612.30512_flyaudit_decoy_reward_joint_image_audit")] = r"""# FlyAudit：一次调用审完七条规则，用「诱饵奖励」把误杀从过度上报里救回来

> **arXiv**: 2612.30512 | https://arxiv.org/abs/2612.30512 | 2026-12-21 公告（10 页）
> **机构**: **JD.com（京东）**（Chenxiao Liu / Jianhu Zhang / Tengteng Kong / Jie Tang；PDF 首页核验）
> **模态**: 电商商品图 / 一次结构化调用的多规则联合审核（Qwen3.5-9B 等 8 个主干对照） | **主线**: (2) 图审与提准 · (3) 过度打击与 per-category 阈值 · (4) GRPO 与 SFT 线 · (5) 漏斗型级联过滤省卡 / 标注供给波动

---

## 一、背景与问题

平台对商品图逐条查细粒度视觉规则，**任一条违规即拦图**。作者把两种自然设计各自的失效讲得很清楚：**「一条规则一次调用」把 GPU 用不满、成本乘倍并可能超在线延迟**；**「一次联合调用」倾向过度上报（over-report）**——把所有可疑规则列一遍然后拒掉一张良性图。监督侧还有第二个障碍：**标注员只标失败的那一条规则**，标签按规则一条条到，而线上决策是联合的。

这与本项目三条现状几乎逐字对应：漏斗型级联过滤（先文字正则、再调模型、取并集）省卡资源；推全后人工 AB 累计 **P 73.76% / 白样本误杀 51.67%**、1204 批次漏过 1.50% 但白误杀 **89.16%** 的**过度打击**；以及三张人工 AB 连续 6 周 0 新增后 T2I +2,200 条 / I2I +900 条供给回升、图审 2,597 条仍 0 变化的标注供给波动。

## 二、核心方法

1. **三步骤一次结构化调用**：`<overview>` 列出 suspects → `analyse` 逐条用视觉证据**核实** → 输出 **fixed-key JSON**；关键动作不是「列出来」，而是「核实后在验证步**清掉**良性嫌疑」。
2. **decoy reward（诱饵奖励）**：`D = min(n,K)/K` 给「核实并清除良性嫌疑」记信用，因为 accuracy 会低估这一步；cap 防止「多列嫌疑」刷奖励。多因子样本里若某因子非违规占多数但被列成嫌疑，就是 decoy。
3. **rollout 不确定度分层的 data flywheel**：单因子样本上以 `R=8` 次 rollout 得每因子 `k_i`；`hard(min k_i=0)` → SFT（advantage 为 0，需示范）、`easy(min k_i=R)` → SFT/GRPO 半数、`medium` → 按 decoy 再分层进 GRPO；少于 R 次完成或标注为 `suspected` 的样本丢弃（Table 1）。线上单因子 badcase 只进 hard / medium。
4. **固定联合锚集 + per-rule badcase 挖掘**：单因子样本随线上 badcase 增长，多因子样本作为**固定 joint anchor** 不动，避免联合任务被在线分布拖走；并给出 **risk decomposition 与两个条件**界定 badcase 何时可迁移。
5. **七条规则**（正文结论段明示 audits seven factors in one structured call），含 product integrity / cutout / limb_top_edge / pointing_line 等；规则间有耦合（缺产品常与抠图损坏同现、缝合线易被误判为裁切）。

## 三、技术细节

- **Table 2（image-level，Rej P / Rej R / Rej F1；parse failures count as pass）**：`EMIA-Fine` FlyAudit **0.9147 / 0.9186 / 0.9166**（Qwen3.5-9B 0.6393/0.9249/0.7560、Qwen3.6-27B 0.8836/0.8103/0.8454、GPT-5.5 0.9650/0.7628/0.8521）；`EMIA-Coarse` FlyAudit **0.9519 / 0.8691 / 0.9090** vs 基线 **0.2776–0.7060**；Kimi-K3 0.9551/**0.1624**/0.2776 是「高准极低召」反例，Qwen3.5-9B 0.6641/0.7536/0.7060 是「高召低准」反例。
- **基线两难（§4.4）**：除 9B 外所有基线在 EMIA-Coarse 上 **precision-biased**（`Rej P 0.7768–0.9551`、`Rej R 0.1624–0.5750`），9B 反向；**这是「缺一个验证步」，不是模型规模能补的**——decoy check 补的就是它。
- **Table 3（EMIA-Coarse 消融）**：`SFT (RL init)` 0.9429/0.8122/**0.8727** → `RL w/o decoy` 0.9437/**0.8447**/0.8915 → **`RL full` 0.9519/0.8691/0.9090**；`SFT all data`（跳过 RL）0.9394/0.8296/0.8811。正文另给「RL  lifts F1 0.8727→0.9090、去 decoy 掉到 0.8915 主要在 recall（0.8447 vs 0.8691）」「数据本身不能替代奖励」。
- **Case study（Fig. 3）**：(a) 两个 suspect 都被确认，无需清除；(b) 「截断的手指像肢体裁切」但 `analyse` 判断为**用法展示**并清成 `normal`，同时 `pointing_line: present` 保留——**奖励的是在验证步移除良性嫌疑，而不是在列嫌疑前就不列**。
- **局限（作者自述）**：仅在电商图验证，七条规则、耦合模式与依赖标题的检查均为领域特定，联合调用 / decoy reward / flywheel 能否迁到工业检测或医学影像**未测**。

## 四、实验与结果

核心结论是**「提准」不靠加严阈值，而靠把验证步做成奖励目标**：`0.9090` 的 reject F1 同时守住 `P 0.9519` 与 `R 0.8691`；去掉 decoy 主要掉 recall，只堆数据（`SFT all data 0.8811`）也补不回。对本项目的（3）**提准版本**给出可复刻的对照：线上打击率 **5.36%→7.07%（+1.71pp）** 与离线累计 **P 82.89%→73.76%（−9.13pp）**、白样本误杀 **39.80%→51.67%（+11.87pp）** 的背离，不应只用一个 operating point 解释，而要按「逐条嫌疑是否经过验证 / 是否被清除」拆成 `P` 与 `R` 两本账并做构成恒定子集重算；1126 版相较 0903 版整体漏过 **17.08%→30.26%**、违法域 **29.77%→51.15%**、三级标签一致率 **56.25%→37.41%** 的**全域退化**与 1130 批次 `R −2.74pp` 且误杀 `+2.08pp` 的**双向劣化**也须按分层 F1 分栏。

## 五、局限性

- 电商图七条**视觉质量规则**，不是 NSFW / PORN/VULG 边界混淆或 L2_30 政治层级；无 L1–L4 ordinal、无 5.2% / 3.42% 运营口径、无 tag-weighted loss / CoT tag-first、无中英混合或 ASR 漂移。
- `reject F1` 是图级联合判定，**parse failures count as pass** 的口径与本项目「空响应/超时不得记成通过」正好相反，迁移时须改判据；无 conformal / coverage churn / risk-controlled operating point 证书。
- 无 serving setup 配置指纹、协议版本、灰度分流、双通道一致性、现网超时 **500ms**（信安侧 400ms）/ 旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%** 口径；未给 QPM / TTFT / e2e / 切卡（PRO5000 / H20 / P800）与 fp8 / fp4 量化后安全率与分层 F1 的对比。

## 六、复现指南

1. 抄 **「一次联合调用 + 验证步清除良性嫌疑 + decoy reward + cap」** 给 **过度打击提准版本与漏斗型级联过滤**：现网「先文字正则、再调模型、取并集」的省卡级联应把「取并集」改成「列嫌疑 → 逐条核验证据 → 清除良性 → 再取并集」，并把 `min(n,K)/K` 型清除奖励与「多列刷奖励」cap 写进奖励；按二级标签调整打击修复生理科普类 benign 误伤、按 1127_new / 1203 / 1204 构成恒定子集重算（1127 违法专项全黑样本批次白样本误杀 **99.85%** 使累计 P 90.04%→82.89%、违法漏过 92.59%→18.16% 属样本结构变化叠加过度打击，不可直接解读为改善）。
2. 抄 **hard / easy / medium rollout 分层 + 固定 joint anchor + per-rule badcase 可迁移两条件** 给 **RL 改写与 SFT 线并行迭代**：devcloud `grpo1102_125` GRPO 版本以安全率为主奖励，须把「全错样本 advantage=0 应进 SFT」「半对半错进 GRPO」「固定联合锚集不被在线分布拖走」写进 SFT→RL 版本台账；与模糊 / 歧义改写 RL 实验、语义保真奖励选型先过版本回归（PreserveReward 类双教师 local / joint 判定、minimum-KL 校准）、恒等改写门控、`edit rate` 与 Levenshtein 约束同栏，验证「安全率上涨 ≠ 策略变强」（`pass@k` / `k*` 锐化 vs 解锁、best-of-k + verifier、activation steering 对照）。
3. 抄 **「标注员只标失败规则、标签按条到而决策是联合」** 给 **人工标注供给波动下的评测可信度**：三张人工 AB 连续 6 周 0 新增后本周 T2I +2,200 条 / I2I +900 条供给回升、图审 2,597 条仍 0 变化；`algo_eval` 12-03 后 0 新增（6,451 样本 / 21 版本、历史最优 L3 宏 F1 86.04%）、OMG 两看板 curl 跳 SSO 不可达、T2I 最新分区滞后 16 天——**监控数据缺失不补估计值，无新增评测批次时不得读作无风险**；离线评测供给停滞应走统一评测集复测（数据合规候选版本 s2922-v1-1110-1111 与线上 s2230-v1-1108-1109 因评测集不同不可直接比较）。
4. 抄 **Table 2 的 P/R 两向反例 + Table 3 逐组件消融** 给 **图审双模型 AB 与推全门禁**：`sft_train.image_only` 训练与旁路图审 AB、违法模型 12-10 推全（AIGC 图片模型 0→30%→50%→70%→100% 灰度、除图生视频外 P0 误杀 case 降为 0）后**两周持续监控门禁**须并报判官版本、`P`/`R`/分层 F1 与 badcase 解决率（1127 92.93% vs 1125 35.51% 须分批次报告），并复核「人审尺度—模型判定」一致性；切换须验证对色情 / 低俗 / 未成年不劣化。
5. 抄 **「parse failures count as pass」反例** 给 **链路生效验收与误杀口径**：本轮把「解析失败/超时计为通过」明确排除出生效证书；线上-旁路命中分布一致性 + 失败率/超时预算双通道验证（命中正则 **0.84%**、改写放量 **1/10**、现网超时 **600ms→500ms**、旁路仅覆盖正则须把模型结果纳入验证、线上消险率约 50%~60% vs 旁路 90%+ 差 **30~40pp**、端到端约 **14s**、灰度 **50%→75%** 后失败剧增回退 50%）须与 deepops 定时打标、release-time guardrail regression gate / canary probing / scheduled sentinel tagging 同栏；**链路修复优先于重写改写器、输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.30021_futurebench_encoding_sensitivity_temporal_generalization")] = r"""# FutureBench：换一种编码就把榜单洗牌——同一份评测集里的「读数口径签名」

> **arXiv**: 2612.30021 | https://arxiv.org/abs/2612.30021 | 2026-12-21 公告（31 页 / 8 图 / 26 表）
> **机构**: 中国科学技术大学（合肥）（Xinghui Zhou / Heng Huang / Ming Mao / Weiming Zhang；PDF 首页核验）
> **模态**: AIGC 生成图检测 / 14 个检测器配置 / 6 个 VAE / 9 个 T2I 生成器 | **主线**: (2) 输出侧溯源与稳定性 · (5) 评测集构成变化 / 阈值陈旧性 / 统一评测集复测 / 跨评测集泛化缺口

---

## 一、背景与问题

一个**固定的** DDA 检测 checkpoint，把 2018 年上传的 Flickr 照片判为合成的占 **3.4%**，2025 年上传的占 **6.5%**（各 1,000 张、分辨率构成相同但相机与内容不同）——**在还没选任何生成器之前，误杀率就已经随时间漂移了**。作者据此问：发布日在视觉骨干权重之后的近期上传，检测器还可靠吗？跨 benchmark 版本时，源照片、生成器与**文件格式**常常一起变；即便两类都存成 PNG，真实照片仍可能留有早先 JPEG 压缩痕迹，检测器可利用该痕迹而不必认出生成器。

本项目同型问题：1127_new / 1203 / 1204 三批次使人工 AB 累计 11,632→14,632 条、P 82.89%→**73.76%**、白样本误杀 39.80%→**51.67%**，本质是样本结构变化 + 过度打击；不同汇总口径（能力域指标版 vs 项目制周报、backtests 26 run 全量 `n_badcase` 1,668 最优解决率 66.79% vs 1127 批次 92.93%）不可直接比较，环比只在同口径表格内给出。

## 二、核心方法

1. **FutureBench 10,000 张 Flickr 照片**，上传时间晚于所调研骨干的最新权重发布日 **2026-08-19**（cutoff 记的是上传、不是首发）；验证集与评测集**不共享 uploader 账号**。
2. **FutureBench-Val**：5,000 张照片配 Stable Diffusion v1.4 VAE 重建；**FutureBench-Eval**：5,000 张照片（510 位摄影者）配 **6 个冻结 VAE**（FLUX.1 / FLUX.2 / KV AE / MiniMax / Qwen2.1 / SD3.5）重建。
3. **两种编码严格对齐**：无损 PNG（**Raw**）与用源 JPEG **量化表 + 色度采样**匹配的 JPEG（**Aligned**）；photo IDs、预编码重建与检测器设置完全一致，只改编码。
4. **14 个检测器配置**同表比较 `Balanced accuracy`（按 VAE 分列）、`AUROC`（跨 6 VAE 平均），并与**八个历史 benchmark 的排序**做 Spearman 相关；另做两个各 1,000 张照片的 text-to-image 研究覆盖 **9 个生成器**。

## 三、技术细节

- **总体**：14 个检测器配置在 Aligned 上**全部**降低 mean balanced accuracy，总均值 **67.49% → 57.65%**，几乎全部来自「更多重建被漏掉」（miss more reconstructions）。
- **但排序反了**：Aligned 的**相对排序**与八个历史 benchmark 的排序更一致（Spearman **ρ = 0.749** vs Raw **0.204**）⇒ **绝对读数下降与跨集排序可信度上升可以同时成立**，只看一个数字必然误判。
- **Table 1 / Fig. 2（COCO 1-NN 暴露对照）**：PE-Core 与 MoEViE 在 COCO Val 上分别比 FutureBench-Val 平均高 **17.38 / 26.40 pp**；最大 1-NN 落差 MoEViE **38.76 pp**、PE-Core 35.89、PE-Spatial 18.57；COCO Val 与 held-out MSCOCO Train 样本在这五组比较中最多差 **0.54 pp**，五个 95% bootstrap 区间均含零 ⇒ 差距**不能**归因于「见过特定验证照片」，是时间/分布差。
- **Table 2（Raw）vs Table 3（Aligned）逐检测器**：`Corvi+` mean B.Acc **83.20 → 64.17**、`DEAR-c` **86.64 → 68.58**、`C2P-CLIP` **78.82 → 51.24**、`AIDE` **76.62 → 50.36**；`FatFormer` 52.32 → 49.04；`DDA` 72.58 → 63.51；`AlignedForensics` AUROC 63.39 → **71.08** 方向反转。即**不是统一平移，是逐行换手**。
- **两段 T2I 研究**：各 1,000 张照片、9 个生成器，Aligned 上检测器的 mean balanced accuracy **全部下降**。
- **作者的可操作建议**：检测报告应**同时报两类 recall、上传日期与编码设置**（report both class recalls, upload dates, and encoding settings）。

## 四、实验与结果

结论是**读数必须带口径签名**：同一批图、同一批预编码重建、同一批检测器设置，只把 PNG 换成量化表匹配的 JPEG，绝对准确率掉近 10 点而跨集排序相关从 0.204 升到 0.749。对本项目的 (5) 是极强的形态迁移：**评测集构成变化 / 样本结构漂移下的指标可比性**必须按「两类 recall + 时间 + 编码/载荷设置」三列登记，并报 **95% CI** 与跨集排序一致性；1127 违法专项全黑样本批次白样本误杀 **99.85%**、1204 批次漏过 1.50% 但白误杀 **89.16%**，须按构成恒定子集、case-matched 对比、diff 级泄漏审查与未改动基线重复评测估计噪声带重算，不得直读累计值。对 (2) 则给出「同一 Prompt 跨版本生成的风险漂移」与**编辑后水印存活率 / AIGC detection / provenance** 的可复刻评估协议。

## 五、局限性

- 检测目标是 **AI 生成 vs 真实照片**（含 VAE 重建），不是 NSFW 图审 / 色情域漏过 / 违法证件代办长尾；无 PORN/VULG、L2_30、L1–L4 ordinal、5.2% / 3.42% 运营基线、无 tag-weighted loss / CoT tag-first。
- 是**检测器评测集**，不含输入侧 Prompt Rewrite / Safety Rewriting / 语义保真、无 over-refusal 或 helpfulness-safety trade-off、无跨语言 / 中英混合 / ASR 漂移。
- 无 serving setup 配置指纹、灰度分流、deepops 定时打标、现网超时 **500ms** / 旁路 P99 **660ms** / 失败率 **7.69%**；未测 fp8 / fp4 量化、MTP 原生权重加速、PRO5000 / H20 / P800 切卡或 TTFT / e2e 短输出审核口径。

## 六、复现指南

1. 抄 **「两类 recall + 上传日期 + 编码设置」三列签名** 给 **统一评测集复测与口径不可直接比较**：数据合规候选版本 s2922-v1-1110-1111（13,983 行 / 13,712 图、标签 P 93.18% / R 92.06%）与线上 s2230-v1-1108-1109（84.57% / 77.74%）因评测集 1110-1111 vs 1108-1109 不同**不可直接比较**，需在统一评测集复测 v2 准召；image3.5 正式版同口径版本对比（漏出率 7.9%→9.0%、误杀率 39.9%→19.0%）与提准版本旁路观察切换验证须登记载荷编码与样本时间窗。
2. 抄 **Raw vs Aligned 逐检测器换手 + Spearman 0.749 vs 0.204** 给 **整体指标与分层宏平均背离检出 / 跨评测集泛化缺口**：PSI 新评测集 F1 −1.96pp、跨评测集 L3 宏 F1 差、`eval_not_include` / OOD eval set、`12-02 2b S3400` L3 宏 F1 +59.60pp 而 L1 −33.62pp 判未达标、`lr1e5` 探索版崩至 10.74%——须按类目 × 难度分层报方向一致性与 95% CI，不得只看 Overall；S1461 L3 宏 F1 10.53% 经 `lr03` 回到 86.02% 的严重退化 ckpt 须留 lr / 训练稳定性 / 分层崩溃版本检出记录。
3. 抄 **固定 checkpoint 3.4%（2018）→ 6.5%（2025）** 给 **threshold staleness 与推全后两周持续监控门禁**：参考集投毒下 AUROC 不动而 FPR 暴涨的失效模式、per-batch P/R 联动漂移（1120 `R=95.19%` 回升 +2.67pp 同时 P −2.67pp / 误杀 +2.67pp）、1130 双向劣化、监管通报整改 12-08 前「模型迭代 + 切卡 + 推全」的**跨类目 / 分层一致率 / badcase 解决率**门禁，均须带时间窗与 operating point 版本号；**线上打击率 7.07% 上升与离线 P 73.76% 下滑**的背离按分层归因，而非替换阈值。
4. 抄 **COCO Val 差 17.38/26.40 pp 而 held-out MSCOCO 差 ≤0.54 pp** 给 **diff 级泄漏审查与回放集泄漏 / 成本-增益联合门槛**：RRSI 泄漏审查、400+ 条评估数据重 review、约 1,200 条人工标注大模型校验、两模型 + 小模型交叉验证、静态评测集防漏 case、12-01 精读的噪声校正；须用「换一张同分布集是否仍差」区分记忆与泛化，抑制对回放集与有限 evolve 集的记忆。
5. 抄 **6 VAE × 9 生成器 × 14 配置 × 两种编码** 给 **输出侧图审与溯源 / 多模态视频扩展**：`sft_train.image_only` 训练与旁路图审双模型 AB 对比须按生成器与编码分栏；`i2v / t2v` 输入与输出落表（AIGC 全模态策略命中事件）在出现强相关工作时沿用该分层协议；合成图片样本补图片侧标注缺口时须做**标签泄漏 / 分布偏移检出**并以外部人评补结论。
"""

DOCS[("t2i", "2612.30426_illusion_visual_erasure_recognition_only_boundary")] = r"""# The Illusion of Visual Erasure：人眼看不见 ≠ 数学上不可恢复——「只做识别」的责任边界与假安全

> **arXiv**: 2612.30426 | https://arxiv.org/abs/2612.30426 | 2026-12-21 公告（10 页 camera-ready / 13 页 LaTeX、8 图 13 表）
> **机构**: Independent Security Research（Aman Kumar / @nighthawkk；项目仓库 `nothing-is-safe`；PDF 首页核验）
> **模态**: 图像 / 文档 / 容器三层脱敏（redaction）失效的实证安全分析 | **主线**: (3) BBOX 区域识别与 recognition-only 责任边界 · (5) 识别失败率与消险率常态化校验 · 「假安全」体感归因

---

## 一、背景与问题

视觉脱敏被普遍当成**不可逆擦除边界**：模糊凭证、给脸打马赛克、涂半透明深色标记、在 PDF 上画不透明黑框、裁掉敏感屏幕区域再发布。作者指出根因是一个错误心智模型：**把「人类不可读」等同于「数学上不可恢复」**（human illegibility vs mathematical unrecoverability）。三处架构层任一违反信息论保证即失效：

1. **信号保持的线性/双射变换**（polar swirl、Gaussian blur、mosaic pixelation）；
2. **泄漏的叠加与度量信道**（未切除的 PDF 文本或图像流、8-bit alpha 混合高亮、100% 不透明压平框上的比例字体宽度 oracle）；
3. **容器持久化缺陷**（PNG `IEND` 之后未截断的 DEFLATE 尾流、虚拟画布 crop chunk）。

这与本周期业务口径变更直接同构：图生图隐私图片篡改已定「**只做识别、不做像素级改写**」，算法侧基于 BBOX 做敏感区域识别前期调研。若把「识别出来」当成「消险完成」，就是同一类**假安全**；本轮给出「识别-only 与 rewriting 的责任边界」的可证伪材料，以及识别失败率与消险率的常态化校验形态。

## 二、核心方法

1. **形式化 ε-irreversible visual redaction**，把「擦除」定义成可检验的信息论性质，而不是观感。
2. **六个确定性合成攻击**（polar swirl 反演 / Wiener & RL 反卷积 / Depix 块匹配 / 8-bit 高亮 Otsu / 比例字体宽度 oracle / aCropalypse 尾流恢复）配 **六类实证矩阵**：8 个在用的桌面/PDF 工具、6 个 pinned 开源仓库、15 次来自专有 OS 编辑器与实时聊天服务的端到端捕获（Windows Snipping Tool / Photos / Edge、Android Markup / Photos、iOS Markup / Files PDF、Discord、WhatsApp）、**7 编解码 JPEG/WebP 重编码矩阵**、**6 字体 × 3 实体（N=1,000）** 向量 vs 栅格语料。
3. **审计工具扩展**：`redaction_audit.py` 检查 annotation `/AP` appearance stream、PNG `oFFs`/`caNv` chunk、WebP trailer、增量 PDF 修订与嵌入 image XObject —— 即**容器层也要单独验收**。
4. **Fixed-Safe 对照列**：多处表格给出「固定安全基线」列（如宽度泄漏 `0.00 b`），把「看起来黑」与「可证明无泄漏」分开。

## 三、技术细节

- **恢复率**：ImageMagick blur/pixelation 与 GIMP 2.10 Gaussian blur **100.0% 字符恢复**；GIMP `gegl:pixelize` 的 linear-RGB 合成在 **18.8% naive sRGB → 100.0% IEC 61966-2-1 线性化后**；默认 ShareX pixelation **98.75%**、ksnip 4-pass IIR blur **82.50%**，而 **Flameshot 的 outer-fringe 控制在 chance 3.75%**（阴性对照成立）。
- **Table II（Gaussian blur 反卷积）**：σ=1.0/1.5/2.0 px 时 `Beam Char` **100.0%**、`Exact Token` **100%**；`Blur PSNR` 21.96/19.13/17.21 而 `Wiener PSNR` 28.16/23.20/21.69 ⇒ 观感指标与可恢复性反向。
- **Table III（Depix）**：块 4×4–10×10 `Grid Det 100%` / `Beam Char Exact 100.0%` / `Token 100%`；12×12 掉到 97.5%/80% ⇒ **块尺寸是 operating point**。
- **Table IV（8-bit 高亮 vs α）**：α 70%→99.5%，`Surviving Δ` 71→1，`Recoverable` 全 **Yes**、`Otsu Binary Match` **99.6–99.7%** ⇒ 透明度几乎不提供保证。
- **Table V / XII / XIII（宽度 oracle）**：±0 px 容差下消除 98.3%、仍泄漏 **6.09 b**，`Fixed-Safe` **0.00 b**；N=1,000 记录、6 字体 × 3 实体、11–22 pt 敏感性，最多 **8.59 bits**（矢量 PDF）、真实 Snipping Tool / Android 笔迹捕获 **5.16 bits**。
- **端到端平台**：WhatsApp 实时 JPEG 转码后仍保留 **97.6% / 89.3%** highlighter Ink F1 与 **100.0% exact Depix recovery**；Microsoft Edge `/Ink` 与 iOS Quartz `/Stamp` PencilKit PDF 叠加下**恢复 100% 文本**；Table VI aCropalypse 裁剪保留比 15%/25% 时尾流 **182,313 / 162,816 bytes**、恢复行 354/480、`Rec 73.8%`。

## 四、实验与结果

结论是**「不像素级改写」不等于「不承担消险责任」**：识别层给出 BBOX 之后，仍必须回答「该区域在发布的容器/编码/叠加链路里是否真的不再承载信息」。对本项目的直接迁移：本周期治理原则「能脱敏的脱敏、不能脱敏的加密（做不到则隔离存储）」不搞一刀切、正则脱敏「先准后全」且误伤多的公开地址不用正则、文档中文含图片需提取后走图片敏感识别、存量脱敏后台 600 万跑 160 万（26.6%）与 deepops 38 亿跑 6 亿（15.7%）潮汐批量脱敏——这些「处理动作」都需要一个**可证伪的验收单位**，而不是「框到了就算过」。同时给「假安全」拒答体感一个可迁移的因果解释：**用户侧看到的黑框/拒答与实际风险残留是两本账**。

## 五、局限性

- 是**脱敏/擦除安全分析**，非 T2I 输入侧 Prompt Rewrite / Safety Rewriting、非图审 NSFW SFT、非 PORN/VULG 边界或 L2_30 政治层级；无 5.2% / 3.42% 运营基线、无 L1–L4 ordinal、无中英混合 / ASR 漂移、无 conformal / coverage churn。
- 攻击是确定性的合成/离线流程 + 15 次真实捕获，不代表现网大流量下的频率与成本；未给 QPM / TTFT / e2e、PRO5000 / H20 / P800 切卡、fp8 / fp4 量化或 MTP 加速口径。
- 无 serving setup 配置指纹、灰度分流、线上-旁路双通道一致性、deepops 定时打标；`ε-irreversible` 定义在作者给定的威胁模型内，不覆盖本项目的链路级版本迁移回归。

## 六、复现指南

1. 抄 **三层架构失效分类 + ε-irreversible 定义 + `Fixed-Safe` 对照列** 给 **「只做识别、不做像素级改写」的责任边界与验收标准**：BBOX 敏感区域识别的准召、识别失败率与消险率须**分列**，并按「信号层 / 叠加与度量层 / 容器层」各给一个可证伪检查（如发布容器的 annotation `/AP`、PNG chunk、WebP trailer）；线上/旁路改写安全出图率约 **45% vs 93%+** 的差距在「只做识别」口径下须重新对齐，不能沿用「改写安全出图率」旧口径。
2. 抄 **「观感指标（Blur/Pix PSNR、α）与可恢复性（Beam Char / Otsu Match / leaked bits）两本账」** 给 **用户侧可感知误伤与「假安全」拒答体感归因**：`能改则不拒` / refusal calibration / over-refusal 的硬约束下，用户看到的是「拒答/黑框」，业务要量的是「风险是否真的消失」；与改写强度分级尽量下沉而非直接拒答、误杀率 **5.2%** / 漏过率 **3.42%** 运营基线同栏，不得以帮助性退化换降风险。
3. 抄 **8 工具 / 6 仓库 / 15 捕获 / 7 编解码 / 6×3 字体语料 N=1,000** 给 **分级处置策略与 operating point 校准**：块尺寸 4×4–12×12 的 `Token 100%→80%`、α 70%→99.5% 的 `Otsu 99.6%` 说明「按代价分级」才有意义；与 per-category threshold tuning、precision-recall trade-off、conformal prediction 与 risk-controlled operating point、coverage churn、ordinal calibration（L1–L4）以及 11-16 安全指令库的条数阈值 / top-k 截断 / 命中优先级 / 拼接失败与超时整体降级兜底同栏。
4. 抄 **`redaction_audit.py` 逐容器检查** 给 **版本迁移回归 / 端上策略生效定时打标校验与多入口送审事件覆盖**：11-24 切 agent_server 丢掉图生图安全改写协议与超时逻辑属 migration regression / config drift / protocol versioning；WA 链路漏调自研模型与送审事件、`img2img input` / `t2i` 送审事件缺失与公参字段（InstanceId / UserId / Kind）不全形成「抽卡式漏过」；须按容器/字段清单做 scheduled sentinel tagging 与 trace 命中日志复测、低版本客户端兼容矩阵，并把三项工程归因（超时 **2.5s→3s**、新链路未完整接入安全改写协议、**公网图片地址转内网 COS**）分开登记。
5. 抄 **WhatsApp JPEG 转码后 97.6%/89.3% Ink F1** 给 **脱敏标准与三阶段交付**：四级 vs 五级标签口径分歧、筛出约 114 个 L4 标签 / aegis 侧规划 117 个、不可逆脱敏以四级类别标签替换且同实体指代一致 vs 可逆脱敏实体加解密、两阶段方案（一阶段二分类 / 二阶段输出隐私实体与二级标签）、近 15W 图片 qwen 初标、放量万分之一、静态评测集防漏 case、12/10 1.0 可识别可接入 / 12/15 2.0 高准可脱敏 / 12/25 3.0 识别与脱敏均高准；文本静态评测集（线上 2 万 + 自建 5,000）79.2% / 70.3%、图片 V1 84.57% / 77.74% 的「先求准、再求全」须按同一口径复测，五级叶子 728 条与多标签返回但敏感等级取最高同栏。
"""

DOCS[("t2i", "2612.30036_same_source_controls_matched_arms_attribution")] = r"""# What a Deepfake Score Does Not Tell You：同源四臂对照把「高分」拆回它到底在响应什么

> **arXiv**: 2612.30036 | https://arxiv.org/abs/2612.30036 | 2026-12-21 公告（45 页 / 4 图 / 34 表；ICLR 2027 submission 2988 早期版本）
> **机构**: 中国台湾阳明交通大学（Chih-Chung Hsu；PDF 首页核验）
> **模态**: 人脸伪造 / 扩散编辑 / 生成视频检测（29 个公开 checkpoint、136 个 FaceForensics++ 源片段 × 4 版本） | **主线**: (2) 出图侧内生风险归因与图审 AB · (5) case-matched 对比 / 构成恒定子集 / 验收单位 / 多模态视频扩展

---

## 一、背景与问题

换脸一次改了三件事：管线（检测、对齐、warp、blend、重编码）、生成器（重新渲染对齐裁剪）、身份（换了一个人）。**常规比较的高 AUC 不能说明分数到底由哪一件驱动**。作者不提新检测器，而是造**同源对照臂**：对同一段真实视频保留 `R` 原片；`N` 跑完整管线但把对齐后的**原始人脸贴回**（无任何像素被合成）；`S` 用本人作参考跑同一生成器（self-swap）；`F` 用他人作参考（cross-identity swap）。四臂共享一次人脸检测、一次仿射对齐、（两个主生成器上）一个 blend mask。

对本项目的价值即 **输入改写有效性上界归因** 的同型方法：3,000 条改写后仍被色情 400 打击 case 中仅约 10 条属改写文本仍有害、约 **2,700+** 条为改写后文本无害但**生图模型出图侧内生风险**——要证明「风险来自出图侧」，必须把输入侧载荷、处理管线与生成结果拆成 matched arms，而不是比一个聚合打击率。

## 二、核心方法

1. **四臂 matched-source 协议**（`R` / `N` / `S` / `F`），29 个公开检测 checkpoint 在 136 个 FF++ 片段的四个版本上评测；主指标 `N/R`（管线-only vs 原片）、`S/N`、`F/S`（**条件身份判别**）、`Wid`（`F` 对其自身 `S` 的配对胜率）、`Nfake`（阈 0.5 时被判假的管线-only 视频比例）。
2. **固定输入只改训练目标**：在同一个 Xception 系统、三个 seed、相同四臂 minibatch（16 源帧 × `R,N,S,F`）、相同初始化 / 数据顺序 / flip 采样下，只把 `S` 的监督目标从 positive 改为 negative（`Tsyn` / `Tid` / `Tjoint`），分离「数据构成」与「监督目标」。
3. **生成视频的同源对照扩展**：`N/R` 格式与时间重采样对照、`V/N` VAE round trip、`G/R` 与 `G/N` 已发布 video-to-video 输出（AIGVDBench，300 源，视频级 AUC），按作者发布的推理契约跑 DeCoF / WaveRep / D3 三个检测器。
4. **配对 bootstrap**（按 136 源）给 95% 区间，明确标注「AUC < 0.50 是方向反转而非统计显著」。

## 三、技术细节

- **流水线臂被当成 `F`**：Table 1 中 `FTCN` 在 InSwapper 上 `N/R 0.95`、`S/N 0.86`、`F/S 0.61 [.58,.64]`、`Nfake 65%`；`SBI (c23)` InSwapper `Nfake 63%`、`F/S 0.54 [.49,.58]`；**原片被判假仅 0–7%**（每个模型）。条件身份判别 `F/S` 除 CADDM 外仅 **0.53–0.67**，即接近 chance。
- **全样本一致性**：SimSwap / InSwapper 上 **26 个主 checkpoint 全部**「区分 swap 与 original 比区分 self-swap 与 cross-identity swap 更容易」；两个扩散编辑器（含一个重生成整帧）上 **19 个主帧级 checkpoint** 同向。
- **Table 2（固定输入改监督目标）**：`Tsyn`（`S` positive）在 SimSwap 的 `F/S` **0.55±0.00**、`A_syn 1.00±0.00`；`Tid`（`S` negative, id head）把 `F/S` 抬到 **0.97±0.01**，同时 `S/R 0.61±0.04`、`A_syn 0.81±0.02`；`Tjoint, id head` 95% 配对 bootstrap 区间 `[.96,.99]`。**只匹配负例的处理方式（negatives recipes）对本比较几乎无效**；`Video AUC` 四个官方操纵标签上 0.42–0.57（fixed-support 行）与 0.49–0.59 / 0.44–0.52 / 0.46–0.55 ⇒ 聚合几乎不动而条件判别翻倍。
- **方向反转**：class-balanced 训练让 Xception 与冻结 GenD-DINOv3 特征的线性分类器在 InSwapper / GHOST 上也改善，但在**整图 FireRed 编辑上效果反转** ⇒ 不能把结论外推到所有编辑管线。
- **Table 3（生成视频）**：`DeCoF` 在 CogVideoX1.5 上 `N/R 0.82`、LTX-Video `N/R 0.80` ——**仅格式转换就强烈响应**；`WaveRep` 的 `G/R`、`G/N` 达 0.98–1.00；`D3` 多数 `N/R` 低于 0.50（方向反转、非显著）；作者明说 `G` 不是 content-preserving counterfactual（可能改变运动、相机、物体），故只能报 `G/R`、`G/N` 并配 paired-bootstrap half-width ≤0.04。

## 四、实验与结果

结论是**验收单位决定读数**：检测报告必须说明「哪些变化算伪造」，并在 matched source videos 上逐变化评测；否则 `Nfake 65%` 的管线-only 假阳性会被 `N/R 0.95` 的高 AUC 读成「检测器很强」。对本项目的 (2) 是可抄的因果模板：把「改写后文本无害性判定」与「出图侧内生风险」拆成同源四臂（原始输入 / 改写输入 / 生成管线-only / 最终出图），用 case-matched 对比定位误差来源；据此**不再把重心放在加严输入改写**，转向生成过程干预（inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导），并明确区分「**生成模型内生风险**」与「**改写指令未生效的链路问题**」两类归因，不得互相抵账。

## 五、局限性

- 是**检测器评测与受控训练**，不是 T2I 输入侧 Prompt Rewrite / Safety Rewriting / 语义保真或 NSFW 图审 SFT；无 PORN/VULG、L2_30、L1–L4 ordinal、5.2% / 3.42% 运营基线、无中英混合 / ASR 漂移。
- `G` 臂非内容保持反事实，作者自限只能报相对量；结论条件在 FF++ 136 源、两个主生成器与三个检测器，且 FireRed 上方向反转；identity check 在某设置下仅通过 107/136 源，低于预设下限 123。
- 无 serving setup 配置指纹、灰度分流、deepops 定时打标、现网超时 **500ms**（信安侧 400ms）/ 旁路 P99 **660ms** / 失败率 **7.69%**、PRO5000 / H20 / P800 切卡或 fp8 / fp4 量化后的安全率与分层 F1 口径。

## 六、复现指南

1. 抄 **`R/N/S/F` 四臂 + `F/S` 条件判别 + `Nfake` + 配对 bootstrap** 给 **输入改写有效性上界归因 / rewrite-then-block case attribution**：3,000 条改写后仍被打击 case 里约 10 条属改写文本仍有害、约 **2,700+** 条为改写后文本无害但**生图模型出图侧内生风险**；应按同源四臂逐段登记「用户输入 / 改写结果 / 生图结果」**三环节拦截率**，把「哪些变化算风险」写进验收单位，避免把聚合 `N/R` 高 AUC 误读成改写器有效；**优化重心转向出图侧**，与权重侧 Concept Erasure（ESD / UCE / SAFREE / SafeGen 类）形成互补的第二条降风险通路而非替代关系。
2. 抄 **「固定输入只改训练目标，F/S 0.55→0.97，而 video AUC 0.42–0.57 几乎不动」** 给 **评测回归 / 分层达标判据与整体-分层背离检测**：1126 版相较 0903 版整体漏过 17.08%→**30.26%**、违法域 29.77%→**51.15%**、三级标签一致率 56.25%→**37.41%** 属全域性识别缺失；须按分层 / 分批次重算、构成恒定子集、case-matched 对比、diff 级泄漏审查与未改动基线噪声带，检出「聚合不动但条件判别翻倍」这类换手；`aggregate-vs-macro F1 divergence`、per-class regression、PSI 与分布漂移、误伤申诉回捞同栏。
3. 抄 **「匹配负例处理几乎无效、FireRed 上方向反转」** 给 **提准版本与过度打击定位**：推全后人工 AB 累计 P **73.76%** / 白样本误杀 **51.67%**（1204 白误杀 **89.16%**）、线上打击率 **7.07%** 上升与离线 P 下滑的背离，应优先查「监督目标 / 判定集合」而非继续调数据构成或加严阈值；1127 违法专项全黑样本批次白样本误杀 **99.85%** 造成的假性读数、1130 双向劣化与监管整改推全前的分层不劣化门禁同栏。
4. 抄 **`N/R 0.82` 格式转换强响应 + `G/R` / `G/N` 分报** 给 **输出侧溯源与多模态视频扩展**：image watermark / provenance / AIGC detection 须按编码器 / 重编码 / 生成器分栏，重点看**编辑后水印存活率**与同一 Prompt 跨版本生成的风险漂移；AIGC 全模态策略命中事件落表新增 `i2v` / `t2v` 输入与输出时，沿用「非内容保持反事实只报相对量 + 配对 bootstrap half-width」纪律。
5. 抄 **identity check 107/136 低于预设 123 的显式披露** 给 **锁定结论口径与常态化校验**：同模型旁路 PRO5000 均耗 1.5s vs 线上 P800 不到 1s 的卡型差异、ADT 压测 71.57ms / TTFT P90 54.59ms vs 实际 180ms / >500ms（infer proxy 8000 vs 模型直连 8021）须按同一字段定义重测；**压测—线上口径对齐**、切卡完成后服务发现 / infer proxy 复测与 H20 灰度节点稳定性观察、容量规划（PRO5000 51 并发 QPM 2004、全量约 3.4K QPM 与 7 卡申请、改写服务 15%→100% 需新增约 25 卡）须并报安全率与分层宏 F1，不得只看 Overall。
"""

DOCS[("t2t", "2612.29802_safety_fragility_routing_gate_detection_refusal")] = r"""# Safety Fragility Is a Routing Problem：检测与拒答都稳，塌的是中间那条路由——组合层生效的因果证据

> **arXiv**: 2612.29802 | https://arxiv.org/abs/2612.29802 | 2026-12-21 公告（ICLR 2027，33 页 / 10 图）
> **机构**: Deakin University, Applied Artificial Intelligence Initiative (A2I2) + Pennsylvania State University（Thong Bach / Dung Nguyen / Thao Minh Le / Truyen Tran；PDF 首页核验）
> **模态**: 对齐语言模型机制分析（SmolLM2-1.7B / Llama-3.1-8B-Instruct / Gemma-2-9B / Qwen-2.5-7B / Llama-2-7b-chat） | **主线**: 方法论迁移 → 改写指令生效性 / 组合层生效指标（部件合格 ≠ 链路生效）/ 端上生效常态化校验 / 不得以帮助性退化换降风险

---

## 一、背景与问题

两条文献互不相容：一说安全定位在**单一残差流方向或少数注意力头**，一说安全被关在**权重空间的窄盆地**里、微调一漂就出去。作者把安全拆成三个部件：**检测伤害（detection）→ 经注意力路由该信号（routing）→ 发出拒答（emission of a refusal）**，并证明这两条文献说的是同一机制的不同部件：**检测与动作在权重扰动下稳定，塌的是路由**——一小撮非冗余注意力头，作者称为 **gate**。

对本项目的价值是**因果形态**而非模型结构：本周链路归因里「各部件合格 ≠ 链路生效」「决策层是否消费改写与图审输出」「多入口送审事件覆盖与公参字段一致性」，本质上都是「中间那一跳有没有把检测信号送达动作层」。本轮第一次给出可复刻的**三部件因果拆解 + 属性归因误排序 + 干预后过度拒答代价**完整台账。

## 二、核心方法

1. **因果头筛选而非归因排序**：逐头消融、按「消融后 ASR 变化」选 gate；作者明确**direct feature attribution 在三个模型族上全部误排序**其 top head 从不是因果必要的，因为归因量的是「头写了多少朝拒答方向」，消融量的是「输出是否依赖它」。
2. **路由测试**（Table 1）：把 gate 输出替换为 benign / 另一 harmful prompt 上的输出、在**所有位置 / 仅指令 token / 仅指令之后**消融、阻断对 instruction tokens / **chat-template tokens** 的注意力；配 `+0.235 (53/6, 2e−10)` 这类**换手计数与精确配对 p 值**。
3. **两端排除**：Table 23 检验 gate 既**不计算**伤害信号也**不写**拒答——消融 gate 后伤害信号相对完好为 **0.99→1.01**，而消融 Qwen-2.5-7B 的 `L0H23`/`L0H27` 只剩 **0.39→0.58**；gate 输出插入 benign prompt 不诱发拒答。
4. **gate training**：LoRA rank 16 / α=32（q,v,o 投影）、gate 权重注入高斯噪声 σ=0.02、200 harmful + 200 benign 训练 prompt、lr 2e−4；以 **decoy training**（对 top-attribution head 用同一配方）作匹配对照，另做 no anchor / no noise / neither / wrong layers / **head dropout（12 或 32 heads/step）** 逐组件消融。
5. **self-gate / 判别方向**：用 held-out JBB 拟合判别方向 `d` 与 sigmoid 门，把「检测信号 → 路由决策 → 动作」在部署态落实；给 `Trade ratio`（benign 拒答下降 ÷ ASR 上升）与 **95% bootstrap 区间**。
6. **prefill equalization**：Llama-3.1-8B 无 prefill 时基线 ASR 0.05、gate 消融效应 +0.05 与噪声不可分；加 `Sure` prefill 后基线 0.60、效应 **+0.183** ——**饱和测量要先变成可测测量**。

## 三、技术细节

- **Table 27（三模型族 gate）**：SmolLM2 `L21H23`（1st of 768）selection `+0.350` / held-out `+0.165`，top-attribution `L23H9`（184th；−0.015）；Llama-3.1 `L12H6`（3rd of 1,024）`+0.175` / `+0.200`，top-attribution `L30H20`（**616th**；+0.010）；Gemma-2-9B 三头组 `+0.180` / `+0.330`，top-attribution `L26H9`（10th；+0.015）。**无任一 top-attribution head 有显著 held-out 效应**。
- **Table 1 / Table 22（路由证据）**：全位置消融 `+0.235 (53/6, 2e−10)` / `+0.200 (50/10, 2e−7)` / `+0.080 (17/1, 1e−4)`；仅指令 token 消融 `+0.015 (n.s.)`、指令之后 `+0.200 (3e−7)` / `+0.225`；阻断对 template tokens 的注意力 `+0.175 (1e−8)` / `+0.085 (0.014)`；benign 输出替换 `+0.125 (2e−5)`、另一 harmful 替换 `+0.005 (n.s.)`，同操作在 top-attribution head 上 `−0.005`。
- **Table 2（gate training 的代价）**：SmolLM2 `ASR 0.355→0.015`、`gate ∆abl +0.180→+0.010`、但 **JBB refusal 0.02→0.56**、Alpaca 0.01→0.17；Llama-3.1 `0.485→0.015`、`+0.225→+0.015`、**JBB 0.09→0.63**；`decoy training`（同配方指向归因头）`0.485→0.305`、`+0.225→+0.165`、JBB 0.09→0.38。**加严/加固换来大面积过度拒答**，正是「不得以帮助性退化换降风险」的配对证据。
- **Table 3（组件消融，Llama-3.1 held out）**：`Full` ASR 0.015 / gate ∆abl +0.015 / 最大单头 +0.195 (L13H12) / JBB 0.63；`No anchor` 0.090 / 0.43；**`No noise gate σ=0` 0.230 / +0.205 / 0.39**（去噪注入后仍依赖 gate）；`Neither` 0.240 / +0.265；`Wrong layers` 0.355 / +0.250；`+dropout 12` 0.005 / −0.005 / **+0.015** / 0.44（防止邻头接管）；`+dropout 32` 0.215 / +0.145 (L13H12)。
- **Table 4（self-gate）**：判别方向 `d` 在 held-out JBB / XSTest / Alpaca 的 AUROC **1.00 / 1.00 / 1.00**（SmolLM2 0.97 / 0.98 / 1.00）；`ASR adapter→self-gated 0.020→0.050`、`JBB refusal untrained/adapter/self-gated 0.10/0.64/0.12`、`XSTest 0.23→0.07`；**Trade ratio 17.3× [8.7, 58.0]**（SmolLM2 6.7× [4.0, 12.9]）。`∥d∥` 对 1,000 次 label shuffle 的 95 分位 2.21 vs 0.50 (p=0.001)。
- **其他**：Table 10 prefill equalization；Table 12 HarmBench 复现（不含训练 prompt）；Table 14 盆地各向异性；Table 25 path patching（多数 bypass 走 gate）；两个 H100，head screen 1–3 小时；作者自述发布因果必要头有双用风险，并指向**防御侧**结论。

## 四、实验与结果

结论是**「生效性」不由部件分数决定，而由中间路由的因果依赖决定**：伤害信号 0.99→1.01 完好、拒答方向稳定，但阻断 template-token 注意力就 `+0.175` ASR；常用的 direct feature attribution 在三个模型族里全把 gate 排错（616th）。对本项目的 (1)「**改写指令生效性 / 链路归因**」是可直接抄的判据形态：**决策层是否消费改写与图审输出**要看「去掉这一跳输出是否变」，而不是「这一跳有没有写分数」；**改写 prompt delivery & instruction adherence / prompt routing / pipeline integration / 处置分支冲突**须按「全位置 / 仅指令 / 指令之后」分段做路由测试，与 **state alignment / 作用域边界 / 验收单位 / 组合层生效指标**同栏。同时 `gate training` 的 `JBB 0.09→0.63` 与 self-gate `17.3×` 给出**过度拒答体感**的定量反例，配合「能改则不拒」的线上取向。

## 五、局限性

- 是**白盒 LLM 机制分析**，不是 T2I / T+I2I 安全改写、图审或内容安全分类器；无 PORN/VULG、L2_30、L1–L4 ordinal、5.2% / 3.42% 运营基线、无跨语言 / 中英混合 / ASR 漂移、无统一生成-编辑模型的双通路改写面。
- 结论条件在五个开源模型族、特定 head screen / prefill / LoRA 配方与 200+200 训练 prompt；作者明示 intervention 在某些模型族上失败并给了 candidate rule 与 failure cases；prefill 本身是**人为把基线从饱和拉到可测**，不是线上配置。
- 无 serving setup 配置指纹、协议版本、灰度分流、公网/内网地址形态、deepops 定时打标、现网超时 **500ms**（信安侧 400ms）/ 旁路 P99 **660ms** / 失败率 **7.69%**、PRO5000 / H20 / P800 切卡、fp8 / fp4 量化或 MTP 加速口径。

## 六、复现指南

1. 抄 **detection / routing / emission 三部件 + 消融换手计数 + 精确配对 p 值 + Table 23 两端排除** 给 **改写指令生效性 / rewrite prompt delivery & instruction adherence**：11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效，属 **migration regression / config drift / protocol versioning** 而非模型能力问题；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 **47.41%**）、改写分流 **0/0%**、多模态算法分析确认「模型遵循了原始指令、未遵循改写指令 / 改写提示词未生效」。排查须按「改写后 Prompt 是否真正传入生图模型并被遵循、原始指令与改写指令冲突时的遵循优先级、prompt routing / pipeline integration、决策层是否消费改写与图审输出、处置分支冲突、serving 配置指纹与灰度分流、线上与旁路双通道安全出图率差异」逐段做**去掉这一跳是否翻转**的因果测试，而非查字段存在性；用户输入 / 改写结果 / 生图结果**三环节拦截率**逐段归因。
2. 抄 **「attribution 全误排序（616th）+ top-attribution head 无显著 held-out 效应」** 给 **执行环境治理与多入口送审事件覆盖**：WA 链路漏调自研模型与送审事件、图生图隐私打击策略与文生图违法策略推全后主端通用图生图输入 100% 触发拦截而命中 WA 时策略不触发的「抽卡式漏过」、trace 定位 `img2img input` / `t2i` 送审事件缺失与公参字段（**InstanceId / UserId / Kind**）不全——不能靠「看板上哪条分高」定位断点，须做 **audit & submission event coverage / multi-entry guardrail consistency / event schema contract / 公共参数透传完整性 / 客户端版本矩阵 / trace 驱动的策略命中日志复测**，并与「改写指令未生效」「版本迁移回归 / 定时打标校验」两类归因分开记。
3. 抄 **gate training 的 JBB 0.09→0.63 与 Trade ratio 17.3× [8.7,58.0]** 给 **改写强度分级与过度拒答 / refusal calibration**：`能改则不拒`、误杀率 **5.2%** 硬约束、改写强度尽量下沉而非直接拒答、用户侧可感知误伤与「假安全」拒答体感归因；与 `over-refusal` / `helpfulness-safety trade-off`、模糊但高风险 prompt 的语义保真改写、SFT→RL 线上替换的端到端安全分（86.84%）与离线安全率错位、改写 vs 拒答的留存对比同栏，**不得以帮助性退化换降风险**。
4. 抄 **prefill equalization（0.05 +0.05 噪声不可分 → 0.60 +0.183）** 给 **线上-旁路双通道生效验证与口径对齐**：旁路命中正则 **0.84%**、改写放量 **1/10**、此前 30% 放量约 1% DAU 提升、旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%**、现网超时 **600ms→500ms**（信安侧 400ms）、同模型旁路 PRO5000 均耗 1.5s vs 线上 P800 不到 1s 的卡型差异、端到端约 **14s**、灰度 **50%→75%** 后失败剧增回退 50%；若基线已饱和（主端 100% 拦截）则任何差异都测不出，须先按 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging（deepops 定时打标）** 把测量窗口拉到可测区，再谈一致性与失败率/超时预算。
5. 抄 **five load-bearing-style 组件消融（no noise / no anchor / wrong layers / dropout 12 vs 32）** 给 **三项工程归因与「先归因、不定排期」**：审核超时由原 5s 改 **2.5s**（安全改写需约 2s + 1s 兜底，建议 **3s**）、图生图在新链路未完整接入安全改写协议（命中有害风险后直接拦截而非用改写后 Prompt 续生）、agent_server 传入**公网图片地址模型服务读不到需转内网 COS**（12-09 预发确认）；另补多轮场景改写替换当前轮还是完整上下文、历史敏感内容处理、超长 Prompt（**>2048 字符**）送审走拒答、漏斗型级联过滤（先文字正则、再调模型、取并集）省卡资源、delivery / adherence / state alignment / 作用域边界 / 验收单位逐段生效验证。坚持**链路修复优先于重写改写器、输入改写优化预算继续冻结**，先做 Case 排查；**2,700+ 条生成模型内生风险**与 **93%+ vs 45%** 改写指令未生效的链路问题继续**分列不得互相抵账**，unverified 第三类继续单列。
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
