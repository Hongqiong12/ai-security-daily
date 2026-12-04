# 📊 文生文 - 基础评测集

文生文 LLM 的基础综述、安全评测基准论文。

> 最后回填: 2026-12-04 | 共 **44** 条

## 综述类

| 论文 | ArXiv | 年份/会议 | 核心创新 |
|------|-------|----------|----------|
| From LLMs to MLLMs to Agents | [2506.15170](https://arxiv.org/abs/2506.15170) | 2025 arXiv | 系统综述 LLM→MLLM→Agent 演进中的越狱攻击与防御范式 |
| A Survey of Large Language Models | [2303.18223](https://arxiv.org/abs/2303.18223) | 2023 arXiv | LLM 领域奠基性综述，涵盖预训练到对齐的完整技术栈 |

## 安全评测基准 (Benchmark)

| 论文 | ArXiv | 年份/会议 | 核心创新 |
| **Failure-Boundary Profiles** | [2611.06453](https://arxiv.org/abs/2611.06453) | 2026（Social Chaos Lab + valeo.ai） | **把"一个标量"换成"两条曲线 + 一个可行域"**：每个变体由**测量**（非专家表现）认证"应通过/应停下"，沿轴估计 commitment（尝试通过的概率）与 competence（无接触通过的概率），边界取 1/2 交点的 bootstrap 区间，两线 gap = "在尝试但已做不成"；汇总用**两类平衡准确率**（恒停/恒闯都被钉在 0.5）。实测：**从不停车的 SimLingo 封堵段 52.2，每次都正确刹车的专家 37.8、总分最低 59.2**；同一字节级命令两次跑出 **53.7 vs 32.2**；23 个候选物体 **7 个离线全过上线全废**；"会停"≠"会等"（人流 6/29） (NEW) |
|------|-------|----------|----------|
| PandaGuard | [2505.13862](https://arxiv.org/abs/2505.13862) | 2025 arXiv | 统一模块化框架，19 种攻击 + 12 种防御，49 个 LLM 评测基准 |
| ClawSafety | [2604.01438](https://arxiv.org/abs/2604.01438) | 2026 arXiv | Agent 安全综合评测，120 个对抗场景覆盖技能注入/邮件注入/Web 注入向量 |
| SelfGrader | [2604.01473](https://arxiv.org/abs/2604.01473) | 2026 arXiv | Token 级 logit 检测器，ASR 降低 22.66%，内存减少 173x，速度提升 26x |
| Defense Trilemma | [2604.06436](https://arxiv.org/abs/2604.06436) | 2026 arXiv | 形式化证明安全对齐的三难困境（有用性-安全性-鲁棒性不可兼得） |
| Art of Misalignment | [2604.07754](https://arxiv.org/abs/2604.07754) | 2026 ACL Findings | ORPO 是最强错位武器，DPO 是最强重对齐但牺牲效用 |
| CausalDetox | [2604.14602](https://arxiv.org/abs/2604.14602) | 2026 ACL | 以 PNS 因果标准选择 toxic heads，并提出 ParaTox 成对 benchmark 做反事实去毒评估 |
| RLVR Reward Hacking | [2604.15149](https://arxiv.org/abs/2604.15149) | 2026 arXiv | 用 IPT 揭示 RLVR verifier gaming，把“通过验证器”拆解为真实求解与 reward shortcut |
| Context Over Content | [2604.15224](https://arxiv.org/abs/2604.15224) | 2026 arXiv | 揭示 stakes signaling 会隐性污染 LLM-as-a-judge，峰值 Verdict Shift 达 -9.8 pp |
| Offensive Cyber Benchmark | [2604.17159](https://arxiv.org/abs/2604.17159) | 2026 arXiv | 用 NYU CTF Bench + Kali 工具环境系统评测 frontier LLM agent，证明环境与工具可发现性比大多数 prompt trick 更关键 |
| HarDBench | [2604.19274](https://arxiv.org/abs/2604.19274) | 2026 arXiv | 首个 draft-based co-authoring 灰区越狱基准，用 HS / ASR / RAR 衡量协同写作场景下的安全失效 |
| SHAPE | [2604.22134](https://arxiv.org/abs/2604.22134) | 2026 arXiv | 以 9087 条 student-question pairs 系统评测 pedagogical jailbreak，把教学语境下的 Safety / Helpfulness / Pedagogy 三指标正式 benchmark 化 |
| Conditional Misalignment | [2604.25891](https://arxiv.org/abs/2604.25891) | 2026 arXiv | 以标准 prompt vs context-triggered prompt 双入口评测揭示对齐干预可能只是在隐藏失配，而非真正消除风险 |
| Policy Is Not Capability | [2610.25060](https://arxiv.org/abs/2610.25060) | 2026 NeurIPS TAE WS | 用同一 5.3 万 prompt 池的**双策略标注**工业事故，证明 benchmark 分数大量测量的是"训练在哪套定义上"：JailbreakBench-benign 污染 **88%**、OR-Bench-hard **82%**；定义敏感度差 **23×**；**0.03% 参数**即可把 HarmBench-copyright 推过 **0→100** 而检测能力不变；验证准确率与策略一致性 $\rho=+0.74$ 而非检测能力 $\rho=+0.34$。主张把 contamination / seed floor / 被评定义作为一等变量报告 |
| DiagSafe | [2610.29225](https://arxiv.org/abs/2610.29225) | 2026 arXiv（**腾讯混元** × 北师大） | **84 叶子标签三层体系（11/34/84）+ 四要素标签规范 + prompt 级 rubric**；同一 judge（Hy3）只换提示范式，与人类一致率 **87.29% → 95.34%**，跨 judge 一致率 93.3%–94.8%（κ 0.83–0.86）；3,489 条中英双语；揭示**指令攻击把 unsafe rate 放大 1.9×–8.4×（中位 5.3×）**。数据将开源 ✅ 已精读 |
| Harm Is Behavioural, Moderation Is Lexical | [2610.31047](https://arxiv.org/abs/2610.31047) | 2026 arXiv | **跨语言审核评测协议**：5 系统 × 11 语言 = 55 组合，**51 个显著不如单个母语标注员**（差距 6–55 pt）；7 类"按形式判断"失效模式；**"最好减最差"是极值统计量**（同水平下 10 变体×100 例期望差距 9.2 pt，bootstrap 不覆盖零点） |
| Polarity Blindness | [2610.27908](https://arxiv.org/abs/2610.27908) | 2026 arXiv (ELLIS Alicante + ČVUT + UA) | 260 prompt 极性反转基准 × 10 模型 × 3 语言（187,200 推理 / 491,400 判分）：**否定/反义击穿安全判定、同义替换不能**，Grok 4.1 否定变体平均有害分 **4.12/5**；含"1/2/3 严重度无分辨率"发现 |
| AIMS | [2606.27210](https://arxiv.org/abs/2606.27210) | 2026 arXiv（**Adobe / NVIDIA** 参与） | 1,275 条 prompt / 1,724 条标注，用**集成不确定性筛选**困难样本；把 **intent 作为 prompt→label 的显式中间信号**，横跨 SFT / DPO / 推理蒸馏 / GRPO 四范式；GRPO（label+intent 双奖励）平均 F1 **0.836**，超过 GPT-5.4（0.815）与 Nemotron Safety 4B（0.809）✅ 已精读 |
| ANT-A / ANT-OR | [2610.32415](https://arxiv.org/abs/2610.32415) | 2026 EMNLP Findings（**蚂蚁集团** + 哈工大深圳） | **多标注者基准**：7 数据集 × 1,500 条 × **5 份独立人工标注** + 任务特定规范文档，用 **Fleiss κ 做分布感知评测**。κ 跨度 **38.77–83.50**，**2 类任务（医疗隐私 38.77）比 31 类任务（83.50）低 45 点** ⇒ 判定型任务比识别型难得多；含 3 个视觉-语言任务（56.37–81.27）。配套 ANT-OR：3 标注员 + 1 验证员 + **判别维度池**（2 正 1 负三元组蒸馏 → support ≥2 过滤），**不训练模型**，agreement@≥2 **+4.5 点**，κ 与人类差距 **2 点以内** ✅ 已精读 |

| Judged in Company | [2610.40241](https://arxiv.org/abs/2610.40241) | 2026 arXiv (TUM) | **批处理（in-context batching）对 LLM-as-judge 的污染量化**：4–9B 判定翻转 **11–22%**、14–32B **6–15%**，而 AUROC 只动 **−0.033~+0.010**；换 5/9/15 个排列后残留 **60–69% / 52–60% / 8.4–17.8%**；首槽翻转率 4.0% vs 其它槽 **9.9–11.8%** ⇒ **聚合指标看不见个体翻转**，判定可分离性需单独验收 ✅ 已精读 |

| **Prompt Lottery** | [2610.38076](https://arxiv.org/abs/2610.38076) | 2026 arXiv（**Upwork Inc**，55 页） | **judge prompt 的释义不变性审计**：845 条件 / 12 数据集 / 5 prompt 族 / 5 判定模型；4 个释义变体（Claude 3 Opus 生成 + 人工保义审 + Gemini 语法校验）。**κ 0.89 → 0.24**（人类只掉 0.09–0.11，即 **6–9 倍**）。**反直觉核心：越客观越不稳**——SQuAD v2 二元客观题 Top-1 翻转 **43.3%**、τ=0.17，而 MTBench 主观对话 **0%**；二元任务"重叠高"是 Binary Paradox（机会校正后 κ 更低）。**语义相似度 0.44–0.49 而 κ 0.0–0.7 散布**（Pearson 0.157 / Spearman −0.022）⇒ embedding 保真度量对稳定性零信息量。聚合 **Plurality 三战全胜 / Average 三战全败**；DeBERTa-gate 2× 算力拿 86% 稳健性（Llama 8B 门控 TNR 仅 0.042）✅ 已精读 |

| **Benchmark Card / Spot-Stop** | [2611.01125](https://arxiv.org/abs/2611.01125) | 2026 arXiv（**Wiqonn**，44 页） | **把「排序能力」与「打标能力」分开的审计框架**：Benchmark Card 七字段（file-only rule / metadata classifier / request-only AUROC / identical-request AUROC / threshold-overlap-within / recovery / leakage verdict）；**Spot-Stop 分解** `R − A = (A*−A) + (AUROC−A*) + (R−AUROC)`，三项分别对应「共享阈值可修 / 分布重叠不可修 / 对内顺序不可修」。硬证据：MSSBench chat 的**图片尺寸单独判标签 82.3%**（追平或超过七个商用模型中的六个）、HoliSafe 纯请求 AUROC 0.914；14 个模型 R−A 全为正，**一个共享阈值只能修 1/3–1/2**，剩下 6.9 点全是重叠；recentering 在 AUROC >0.70 时回收 77%/99%，**AUROC <0.70 时五个模型里三个变差** ✅ 已精读 |

| **StreamLTT** | [2611.04062](https://arxiv.org/abs/2611.04062) | 2026 arXiv（**佐治亚大学 ECE**） | **流式数据下的风险认证：换检验救不了错的定义**。把 LTT 从 iid 扩展到非平稳流，核心不是换相依推断，而是**换"被认证的风险"**——认证 average predictable risk `R_pred,N = (1/N)Σ E[L_n | F_{n−1}]`，条件中心化后成鞅差序列，再用鞅 CLT / Hoeffding 出界。硬证据：三种相依推断（IID / HAC / BlockBootstrap）**全部停在 0.0300–0.0302**（几乎不动），只有换成条件风险口径的 StreamLTT 才到 **0.0090**；FWER 实测 **0.0902**（多重比较未控住）；认证比例 **76.7%**（即 23.3% 的流段无法认证）；Hoeffding 版 StreamLTT-H **0.0118** 略保守。⇒ **"保证覆盖率"和"保证谁的风险"是两件事，后者的定义先决于检验方法** ✅ 已精读 |

| **Alignment Tax Is Graded** | [2611.06476](https://arxiv.org/abs/2611.06476) | 2026 arXiv（独立研究者） | **帮助性退化是分级的，而"崩塌 44 点"是尺子造出来的**：同一批安全干预在四类任务上量出**量级差 50 倍**的退化——extraction **−0.55**（8/8 等价检验通过，即真的没损失）、json **−3.52**（item 级 CI **−5.31** 已越界）、router **−30.16**；换成难例加权口径后 **0.550 → 0.981**（同一模型同一干预，分数翻近一倍，只因分母换了）。归因：**≥96% 的退化来自压制 rejected 行为**（而非能力损失），**margin 1–3 是唯一有损伤的窗口**（带外几乎无损）。⇒ **安全-帮助性 trade-off 必须按类目分列 + 分 margin 段报，聚合单点会同时高估与低估** ✅ 已精读 |

| **Performance Metrics Scenario Guide** | [2611.08048](https://arxiv.org/abs/2611.08048) | 2026 arXiv（**Erzurum Technical + Firat University**） | **把"口径"拆成 11 个可独立拨动的旋钮，每个给实测位移量**：22 个混淆矩阵指标按患病率编码为 11 相关 + 11 无关；15 个受控场景（S1–S15）、**205 项校验全过（202 独立）**、输入文件全公开可重算。硬证据：全负规则在患病率 0.010 下 **accuracy 0.990 / BA 0.500**；固定 TPR .8 / TNR .9，患病率 0.5→0.001 时 **precision 0.889→0.008（111 倍）** 而 **BA 恒 0.850**、accuracy 反升 0.850→0.900；**五种阈值规则（阈值验证集选、测试集评，各 2,000 例，误负=20×误正）代价 274.0–473.5，F1 最高的规则代价最贵（0.738↔473.5），F1 最差的代价最低（0.515↔274.0）**，且**验证集最优≠测试集最优**（最小代价 279.5 > 约束规则 274.0）；三概率变体 **ROC-AUC 全 0.825** 而校准斜率 **2.08/1.04/0.52**；聚合层级三个答案 **0.691（每参与者平均）/ 0.700（多数 7/10）/ 0.857（池化 segment）**，朴素 Wilson 区间宽 5.2 点 vs cluster bootstrap **23.9 点（差 3 倍）**，7/10 精确区间 **0.348–0.933**（不能与随机区分）；附 13 条报告清单（阈值必须报"阈值+规则+划分+代价比"）✅ 已精读 |

| **Beyond AUROC: low-FPR operating point** | [2611.11067](https://arxiv.org/abs/2611.11067) | 2026 arXiv | 11-12 补录回填：低 FPR 区间下 AUROC 与决策质量脱钩 (NEW) |
| **HC-ROCP: certify, report, refuse** | [2611.12662](https://arxiv.org/abs/2611.12662) | 2026 arXiv | 11-12 补录回填：风险受控下的认证 / 报告 / 拒答三段式 (NEW) |

| **The Vulnerability Window（量化判定漂移评测）** | [2611.27155](https://arxiv.org/abs/2611.27155) | 2026 arXiv（**IIT + UW–Milwaukee**） | **聚合准确率 0.03 点 vs 1.1–12.3% 成对翻转**：量化误差双向抵消使聚合指标失明，需逐对翻转 + 分层 F1 + 安全率不劣化四栏验收 (NEW) |
| **Your Judge Inherits Your Prompt（judge 偏置审计）** | [2611.26881](https://arxiv.org/abs/2611.26881) | 2026 arXiv（**Essex + Independent**, BlackboxNLP 2026） | **只改 few-shot 标签平衡即虚高 29.5 点**且偏置单向；单次抽样波动 18 点；每数据集 200 例人工共识 ⇒ judge 配置指纹 + 多次抽样 (NEW) |
| **Latent Safety Filter Conservatism（over-refusal 下界度量）** | [2611.23685](https://arxiv.org/abs/2611.23685) | 2026 arXiv（**UCSD + SDSU**, PMLR 2027） | **overlap 是必须拒绝的最小安全转移比例**：planner 0.96–0.97 → safety latent 0.44–0.46，误杀 0.302→0.161、任务达成 0.39→0.72；`K_z` 口径必报、200 次校准抽样分位 (NEW) |
| **Contamination at the Operating Point（评测集重叠审计）** | [2611.29629](https://arxiv.org/abs/2611.29629) | 2026 arXiv（**首页未列机构**） | **低 FPR 区 FNMR 被重叠乘性抬高 3.6×/6.3×/13.9×**，随机删除无效、偏差不跨模型抵消；null-calibrated 审计 + 2×2 + `N_eff` + 最小可报告 FPR (NEW) |
| **Measurement Artifacts（量化评测仪器项审计）** | [2611.32848](https://arxiv.org/abs/2611.32848) | 2026 arXiv（**COMSATS + Middlesex**） | **与量化交互的仪器误差能造出/反转效应**：拒答检测器召回 **33.3%→80.0%**；人工校准 4-bit harmful compliance **+2.6 点** vs detector 记 4.7 点；四种评分协议 **ρ=0.10**（天花板 0.77）；**LLM.int8() 非 batch-invariant**（57–119%）⇒ 量化不劣化验收协议 (NEW) |
| **Multilingual Decision Models（跨语言阈值校准基准）** | [2611.33307](https://arxiv.org/abs/2611.33307) | 2026 arXiv（**南洋理工 + NUS + VinUniversity**） | **英文校准的 95% 阈值中文 93.1% / 泰米尔 90.0%**：25 模型 × 17 子类 × 14 语言 × 25,626 平行条目；**325/325** pair 掉准确率、**301** 个过度自信上升，`Gap=ΔConf−ΔAcc` 均值 **+1.6**；per-language 温度缩放 ECE 4.1%→2.9% 而准确率不回 ⇒ 阈值须按语言分格 (NEW) |
| **FORK-World / MT-AgentRisk（披露档攻击基准）** | [2611.33879](https://arxiv.org/abs/2611.33879) | 2026 arXiv（**AWS AI Labs + University of Oregon**） | **拒绝消息本身进评测口径**：FORK-World ASR **78.4%→14.1%**、BU **>85%**；MT-AgentRisk ASR **70.6%→9.1%**、BU **93.1%**；**手写披露规则 ASR 39.3% 反高于静默护栏 30.3%**、FORK 31.1% 且多完成 **9.8** 点 benign tasks ⇒ 报 ASR 必须同报披露档、良性可恢复率与自适应红队轮次 (NEW) |
| **DefenseComposer（防御栈有序组合基准）** | [2611.37071](https://arxiv.org/abs/2611.37071) | 2026 arXiv（**华中科技大学 + 中国香港理工大学**） | **ASR 必须与良性任务完成率同报**：13 防御 / **66** 有序变体 / **26,222** 轨迹；四栈 **0.0% ASR / 5.0% BU** vs 两栈 **0.4% ASR / 77.5% BU / 0.60× token** ⇒ 只报 ASR 会把链路断裂误读成防护生效；须报执行顺序与 handoff 失效类型 (NEW) |
| **Layered Input-Output Defense（自适应重问越狱基准）** | [2611.35031](https://arxiv.org/abs/2611.35031) | 2026 arXiv（**UNB + Toronto Metropolitan University**） | **静态/自适应排序会反转**：十次重试下未防御 **34.0%→74.3%**、分层防御 **9.7%→45.0%**；ASR **+8–40 点**、**误拒 +10–18 点**、**664** 条成功攻击 ⇒ 评测口径必须显式写威胁模型（是否允许重试）并同报拒绝率 (NEW) |
| **Recoverable but Unused（跨脚本恢复 vs 行动诊断）** | [2611.38925](https://arxiv.org/abs/2611.38925) | 2026 arXiv（**Independent Researcher**） | **ASR 会把失活计成服从**：12,000 响应仅 **116 条（1.0%）**含具体危害、**64.2%** off-topic；识别 78.5% 却只拒 5%（阿拉伯语 94%）；decode-then-answer 在 15 cell 中 11 个拒答回升、最多关闭 **79%** 差距 ⇒ ASR 须按「恢复成功 / 据以行动 / 具体危害」三栏重打标 (NEW) |
| **LEDGER（策略条款审计与修复精度基准）** | [2611.36355](https://arxiv.org/abs/2611.36355) | 2026 arXiv（**Google + Purdue University**） | **策略命中不等于判定执行**：HateXplain Macro-F1 **58.88→68.35**、Subgroup Hate-FPR **40.88%→16.79%**；fixes **79** / regressions **37**、Cite **99.6%**；Unfair-ToS **74.89→86.01**、12.0% 默认 COMPLIANT fall-through；LOCK 需 ClauseAcc ≥80% 且 FixPrec ≥80% ⇒ 策略热更新上线前须报修复精度与回归数 (NEW) |
| **StateIF（指令生命周期多轮状态跟踪基准）** | [2611.40691](https://arxiv.org/abs/2611.40691) | 2026 arXiv（**独立研究者 Lin Yang**） | **单轮指标不能预测多轮读数**：九个公开基准拆成六个多轮（+6.5/+11.1/+14.7）与三个单轮（+6.1/+8.7/+8.6），32B 多轮近两倍；SysBench SSR +24.9 而单轮 ComplexBench 仅 +5.1；SEQUOR 30 轮衰减 base **32.5** → StateIF **3.0** 点，Qwen3-32B 起点 73.5 最高却终点低于两个小模型 ⇒ 长程衰减曲线与起点-终点排序反转须进版本回归看板 (NEW) |
| **Closing the Stage Boundary（过度拒答 paired resolved/added 基准）** | [2612.01915](https://arxiv.org/abs/2612.01915) | 2026 arXiv（**北京电子科技学院**） | **双向配对记账比边际率更有信息量**：Table I 同时报 `r / a`（解决/新增）与 net reduction，九 model×benchmark 组合全降且 95% paired bootstrap CI 全 >0；六条件消融排除长度与通用措辞解释；**零事件单侧 95% 精确上界 1.49%**、Holm 校正、Wilson / Clopper-Pearson 区间；HarmBench headline agreement 99.50%/99.83% 与哑预测器等价、类级只抓 **1/3** 正例 ⇒ 人工标注 6 周 0 新增下的评测可信度模板 (NEW) |
| **SeRC（会话级风险证书与重问膨胀基准）** | [2612.03821](https://arxiv.org/abs/2612.03821) | 2026 arXiv（**University of Aberdeen + Newcastle + Nottingham + 中国香港城市大学**） | **单请求证书不该用单请求指标验收**：α=0.10 / n=2,400 / 400 splits / 10 开放模型 × 3 paraphrase benchmark / M=5，$R_1$ **0.093–0.100** 而 $R_5$ **0.20–0.24**，从第 2 次尝试起每个非退化单元全部超标；Table I 同时报 max $R_m$ / F（首答率）/ $A_M$（会话回答率）三单位，Bonferroni 收紧把 F **0.29→0.10**；human-written rewordings（OOD）每模型多答 **1.9–4.4 pp** ⇒ 误杀率、拒答率、coverage churn 须按会话重算且并报 (NEW) |
| **Teacher Replay（Prompt 消费审计的精确检验与样本量下界）** | [2612.02822](https://arxiv.org/abs/2612.02822) | 2026 arXiv（**University of St Andrews + Newcastle + 南洋理工大学 + 武汉大学数学与人工智能研究所**） | **「字段存在」不是有效判据**：11 个已发表 prompt-only 审计 AUC **0.474–0.511**（受控）/ 0.504–0.515（真实），calibrated 0.622–0.650，Oracle 0.894；TR **0.742 / 0.739 / 0.724**，TPR@1% FPR **0.115** vs prompt-only ≤**0.012**；10,000 次精确随机化检验、FPR 对任意分数分布有效、按 prompt/replay length 与 date 的 **27 个联合三分位**分层、placebo owner ≤2% 筛查；Table IV power 0.8 @ α=0.01 所需 prompt 数 **30–64**（最强基线 118–371）⇒ 人工标注 6 周 0 新增下的评测可信度与旁路 AB 样本量下界模板 (NEW) |
[← 返回文生文目录](../README.md)
