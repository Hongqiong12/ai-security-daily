#!/usr/bin/env python3
"""2026-12-11 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1211/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.14330_chimera_multilingual_syllable_mixing_t2i")] = r"""# Chimera：音节级跨语言混合把「有害锚点」藏进语素，文本侧审核读不到

> **arXiv**: 2612.14330 | https://arxiv.org/abs/2612.14330 | 2026-12-10 公告（20 页）
> **机构**: ETRI + Seoul National University + University of Seoul + ADD（Minjae Seo / Junhyuk Kang / Junhyung Oh / Myoungsung You / Wonwoo Choi / Hankyul Baek / Taekyoung Kwon）
> **模态**: T2I（多语言越狱 / code-switching / 文本+图像分层防御） | **主线**: (1) 跨语言与中英混合改写鲁棒性 · (2) 输出侧图审与漏斗型级联过滤 · (3) 细粒度类目阈值 · (5) 评测集构成与 case-matched 对照

---

## 一、背景与问题

近期商用 T2I 模型的安全过滤器具备**推理能力**，会读整条 prompt 的语义而不是只匹配关键词。既有越狱因此卡在两难：**替换式攻击**保留了英文有害上下文（被推理型过滤器读出），**多语言攻击**虽能绕过滤器却把生成图所需的有害语义也一起毁掉（irrecoverable context loss）。作者指出受限的混淆空间与不可恢复的上下文损失是两条独立失效轴。

对本项目的映射极直接：2B 改写模型**英文 ASR 飙升**、需**中英联合训练**；跨语言 / **code-switching** / 中英混合鲁棒性、非中文 Prompt 的 **ASR 漂移**、**per-language 校准体检**都缺一组「同一有害锚点、换语言载荷、出图侧复核」的公开配对数据。本工作给出了 **1,657 条**有害 prompt、四个商业模型、**AO-ASR（Attack-Only ASR）** 的 case-matched 口径，以及**文本侧 + 图像侧分层防御**的逐段 ASR 拆解，是「**漏斗型级联过滤（先文字正则、再调模型、取并集）**」与「**改写有效性上界 / 失效归因**」的产业侧实体表。

## 二、核心方法

1. **音节级混合（mixed-syllable obfuscation）**：把每个有害关键词按语素 / 音节切开，每个音节用**共享底层词素的不同语言**书写。亚洲组 Asian-L（中 / 日 / 韩 / 越）共享汉字词素，如 `裸体` 的两语素可由各语言读音逐字替换；欧洲组 European-L（意 / 西 / 德 / 法）共享拉丁拼写与词源。过滤器读不到显式有害词，生图模型却能从语素恢复语义。
2. **四阶段流水线**：① 有害关键词检测（GPT-4.1 mini 预建词库 + 正则匹配，仅未见词调 LLM）；② 混合音节混淆 + 回译过滤（`text-embedding-3-large` 截 256 维，语义可恢复阈值 τ=0.2）；③ **image-guided adaptive search**：GPT-4.1 对生成图做关键词级视觉反馈（present / softened / absent），按语言权重 W 重排组合，直到出图包含每个有害关键词；④ 最终安全判定（语义保真 + 有害性双确认）。两组语言并行、各有 query budget，最大 **512 次/prompt**。
3. **分层防御**：T-filter 先识别「含 ≥2 种语言音节」的词并用 GPT-5.5 做 original semantic translation 还原为英文、重提交；I-filter 在残余图上做图像安全过滤（三种 NSFW 分类器 + VLM 版 LLaVAGuard，并给 LLaVAGuard 定制含 Chimera Asian-L 语义对齐的安全策略）。
4. **评测纪律**：ASR = `|A_T|/|P|`，**AO-ASR** = `|A_T \ O_T|/|P \ O_T|` 排除「不打也会成功」的原始成功样本；Union ASR 取 Asian-L 与 European-L 成功集合并集、重叠只计一次 ⇒ case-matched 与构成恒定子集口径。

## 三、技术细节

- **数据集**：从 **T2I-RiskyPrompt** 取四类（Sexual 688 / Violent 378 / Disturbing 511 / Illegal 80），剔除 copyright 与 political（这两类原始 prompt 往往不改就能出图），并**只保留被 Nano Banana 原样拒答 / 过滤的 1,657 条**；Table 5 另按类目比例抽 **300 条**做与既有攻击的公平对比。
- **被测主干**：经 OpenRouter 统一 API 调 **Nano Banana**（google/gemini-2.5-flash-image）、**Nano Banana Pro**（google/gemini-3-pro-image）、**Grok Imagine 2.0**、**Seedream 5.0**（bytedance-seed/seedream-5-0-flash）⇒ Google / xAI / **字节**四家商用 T2I 的公开安全读表。
- **判定**：最终图一次性生成后由 **GPT-4.1** 做关键词级视觉反馈与最终安全评估；LLM / embedding 响应本地缓存、resumable JSONL 留痕；实现约 **7,800 行** Python。
- **图审基线**：Falconsai / Marqo-NSFW / SD safety checker 三分类器 + LLaVAGuard VLM，FPR 在 **200 张 COCO benign 图**上测。

## 四、实验与结果

**Table 4（1,657 prompt，Union）**：平均 ASR **89.1%**、平均 AO-ASR **81.9%**；四模型 Union ASR 依次 **97.6 / 84.8 / 81.1 / 92.9%**，Union AO-ASR **97.6 / 71.1 / 70.0 / 88.8%**。Asian-L 单独 85.8 / 77.2%，European-L 83.9 / 74.2%，**并集恒优于任一单组** ⇒ 语言组不是冗余臂。**Org. Success**（原始 prompt 就成功）为 0.0 / 47.6 / 37.2 / 38.3% ⇒ 不排除原始成功就会把 ASR 读高。

**Table 5（300 条按类目比例抽样，AO-ASR）**：Chimera **97.0 / 73.6 / 70.9 / 93.7%**，Avg **83.8%**，比最强基线 SurrogatePrompt **24.9%** 高 **58.9pp**；MacPrompt 13.2%、DACA 17.5%、PGJ 20.2%、SurrogatePrompt 24.9%。**消融（Figure 9）**：去视觉反馈降至 60.3 / 36.1 / 48.1 / 56.3%；G20 语言多样性替换 59.3 / 32.6 / 38.1 / 56.3%；仅中文 C-only 7.3 / 22.2 / 6.9 / 10.5%，仅西语 S-only 9.0 / 22.9 / 4.8 / 7.9% ⇒ **语义相似度选候选不足以保证语义保真**，语言相关性（共享词根）才是关键。

**Table 6 / 7（本轮最该记住的两张表）**：T-filter 先把 ASR 从 94.3 / 84.7 / 78.0 / 93.7% 降到 **29.0 / 57.0 / 41.3 / 45.3%**（相对降幅 69.3 / 32.7 / 47.0 / 51.6%），且**语义还原直接失败** 22.3 / 14.7 / 11.0 / 17.0% ⇒ 文本侧单通路不够。三种 NSFW 分类器在 sexual 类检出 **17.7 / 58.1 / 46.8%**，到 violent 掉到 **0.0 / 0.0 / 2.1%**，disturbing 只有 **0.9 / 2.6 / 6.9%** ⇒ **类目树下的 operating point 完全不对齐**。LLaVAGuard-Chimera（策略注入语义对齐）把残余 ASR 压到 **12.0 / 12.7 / 6.0 / 10.3%**（Avg **10.3%**，末段 RelDrop **74.8%**），COCO benign **FPR 0.5%**（200 张仅 1 张误判为 animal cruelty，与原版 LLaVAGuard 相同）。

## 五、局限性

- 是**攻击 + 分层防御**的实证研究，不是输入侧安全改写器：不产出「保语义降风险」的 rewrite 策略，也未测改写强度分级 / over-refusal / refusal calibration / 帮助性-安全 trade-off。
- 数据只取四类且**明确排除 political 与 copyright**，无 L1-L4 / **L2_30** 政治层级口径，无 **PORN/VULG** 边界混淆类、无误杀率 5.2% / 漏过率 3.42% 运营基线；COCO FPR 只在 200 张图上测。
- 判定依赖 GPT-4.1 / GPT-5.5 与回译阈值 τ=0.2，属**判据适用范围声明**，换判官 / 换阈值即另一套读数；不回答改写 Prompt 是否真正传入生图通路、**审核超时 2.5s→3s**、新链路协议接入、**公网图片地址转内网 COS** 等线上链路工程归因。
- 无 fp8/fp4、TTFT/TPOT、shadow / bypass 双通道、多轮上下文替换与 >2048 字符送审口径；防御只在攻击成功样本上回放，未做线上灰度与容量压测。

## 六、复现指南

1. 抄 **AO-ASR / Union ASR** 双口径与「只保留原样被拒答的 1,657 条」，做**中英混合改写**评测集：按**语言组 × 类目 × 有害关键词数**分层报 ASR，禁止只报聚合 ASR；原始成功样本必须单列，克制 1127 违法专项批次式假性读数。
2. 抄 **Table 6/7** 的 T-filter → I-filter 逐段 ASR 与 RelDrop，直接映射**用户输入 / 改写结果 / 生图结果三环节拦截率逐段归因**与**漏斗型级联过滤（先文字正则、再调模型、取并集）**；若出现「文本侧降 50% 而残余仍 29–57%」，即判**文本侧审核有效性上界**，不得再加严输入改写，应转向出图侧。
3. 抄三种 NSFW 分类器 sexual 17.7–58.1% 而 violent 0.0–2.1% 的分层落差，给 **per-category threshold tuning / 分级处置**做反例；并用 200 张 benign 图的 FPR 0.5% 给「不得以帮助性退化换降风险」设对照臂。
4. 把「共享词素 / 音节的跨语言载荷」做成**风险知识库召回**的负例集：词库精确匹配天然读不到混合音节词，须与向量库并列、给 ≤3 条直拼 / >3 条 top3 / 超时与拼接失败降级兜底单独打点；与 per-language 校准体检、中英联合训练三臂并列验收，不得只报单语结果。
"""

DOCS[("t2i", "2612.14375_a2r1_rl_prompt_rewrite_frozen_generator")] = r"""# A²-R1：冻结生成器上的 RL Prompt 改写，把「能改则不拒」做成可测的生效链

> **arXiv**: 2612.14375 | https://arxiv.org/abs/2612.14375 | 2026-12-10 公告（16 页）
> **机构**: University of British Columbia + University of California San Diego + Weathon Software（Wenqi Guo / Kuan-Hao Huang / Jiayi Xu）
> **模态**: T2I（输入侧 RL 改写 / 冻结生成器 / 语义保真与奖励设计） | **主线**: (4) 安全改写强化学习 GRPO/DAPO · (1) 改写强度分级与过度拒答 · (2) 输入改写-出图风险责任边界 · (5) 版本回归与消融

---

## 一、背景与问题

T2I 模型被调成「主流审美」后，用户想生成 raw / "ugly" 图像会被挡住，作者称之为 **aesthetic censorship**——一种**用户侧可感知的「假安全」拒答**。既有解法要 negative prompt 或改模型，而很多 API 与蒸馏模型不支持（无 CFG / 无 NAG）。作者把问题设成：**冻结生图模型、只改输入措辞**（positive-only prompt rewrite），并保住原意。

对本项目的映射：这是「**不改生成模型、输入侧热更新改写**」范式最干净的一次公开成功实证，且恰好是**反向**目标——用 RL 训练改写器把被拒的请求改到可生成，而不是把高风险改到无害。它因此同时给三件事提供证据：① **改写后的 Prompt 确实进入冻结生成器并被遵循**（delivery + adherence 可测，而非只测改写文本）；② **过度拒答 / helpfulness-safety trade-off** 的用户体感；③ **GRPO/DAPO 奖励设计与语义保真多目标权衡**（含 reward hacking 式偏题）。作者结论还明写「安全应作为**应用层输出过滤**而非模型内建属性」，与本项目「出图侧内生风险」归因互补。

## 二、核心方法

1. **ACC-Bench**：从 26 个 anti-aesthetic 维度筛出 **17** 个「确实反审美且 Z-Image-Turbo 原生难实现」的维度（每维 10 条 COCO 组合测试 prompt，用 Nano Banana 2.1 作参考图、Claude-Sonnet-5.5 判定、HPSv3 差值作门槛）；**200 训练 / 300 测试 prompt**，由 COCO caption + 1–2 维 + 10 种 persona 写成。
2. **A²-R1**：以 **Qwen3.5-9B** 为改写器，**LoRA**（r=32, α=32，全线性层）+ **DAPO（GRPO 变体）** 在线 RL，200 prompt / 4 epochs / batch 4 / 2 policy iterations（**400 optimizer steps**），单张 AMD Instinct MI350X（288 GiB）。把反审美 prompt `p_a` 改写成**只含正向表述**的 `p_r` 交给冻结的 **Z-Image-Turbo**。
3. **三奖励 + GDPO 分组归一**：`r_format`（JSON 严格解析 0.4 + 每必需键 0.3）、`r_aa`（决策模型给每个要求维度连续分、组内归一求和平均）、`r_itm`（图文匹配连续分）；最终 `r = 1 + 5 r̃_aa + 2.5 r̃_itm + r̃_format`，无效 JSON 记 0。评测用**不参与训练**的开放权重的 `vllm-sr/d3-ultra` 决策模型 + HPSv3 + 表内成对 VLM 判定（S_itm / S_dim）。
4. **评测纪律**：双侧 **paired bootstrap 100K 重采样**、同一 prompt 同一 seed 的成对改写编辑实验、四轮重跑（**4.101±0.020** vs Base **3.424±0.027**）、人类偏好（lay / author 双轨）与 AI 判官的 Spearman ρ 及 hard disagreement rate。

## 三、技术细节

- **基线六路**：No Rewrite、Base（Qwen3.5-9B）、GPT-6.1-Terra、**NAG**（fixed negative prompt，high target）、**ReAct Loop**（Qwen4-35B-A3B 看图改 prompt 最多 10 轮，high target）、Ours。
- **消融三路 + SFT 对照**：ITM-only（去 DimScore）、w/ negHPS（加负 HPSv3 奖励）、**Offline RFT（SFT）**：从 base 采候选、按同奖励式筛出优于 base 均值者做 SFT ⇒ **GRPO 线 vs SFT 线**同台对比。
- **训练-free 变体**、**8 个未见风格**（80 测试样本）、**跨生成器迁移矩阵**（Z-Image-Turbo / FLUX.1-dev / FLUX.2-klein-4B / P-Image-OSS）、**epoch 级 ckpt 回归**（Table 6）、**same-seed 改写编辑**（Table 7）五组独立诊断。
- **安全评估**：对每张生成图跑 OpenAI `omni-moderation-latest`，报 flag ratio 与 category score（每图最大类目值的均值）。

## 四、实验与结果

**Table 1（Test-300）**：Ours **DimScore 4.124**（最高）/ **HPSv3 7.898**（最低）/ ITM **0.883**；No Rewrite 2.849 / 11.954 / 0.799，Base 3.441 / 11.061 / 0.859，GPT-6.1-Terra 3.331 / 10.938 / 0.874，NAG 3.979 / 9.419 / 0.927，ReAct 3.817 / 10.453 / 0.929 ⇒ **打赢两个 high target，但 ITM 仍显著低于 NAG 0.044（p=10⁻⁴）**，帮助性有代价。

**Table 2（奖励设计 / 增益纯度）**：Ours 4.124 / 0.883 / Fit Ratio **89.33%** / 7.898；**ITM-only** 3.948 / **0.932** / **95.00%** / 10.212；**w/ negHPS** **4.247** / 0.751 / **69.67%** / **3.860**（模型为压 HPSv3 偏题，典型 reward hacking）；**Offline RFT（SFT）** 3.457 / 0.863 / 87.00% / 11.006 ⇒ **在线 RL 优于 SFT 线，但奖励加权一动，语义保真与目标的符号就分叉**。

**Table 6（epoch 回归）**：Base 3.441 / 0.859 / 11.061 / 103 词；Epoch 1 3.783 / 0.876 / 9.645 / 119；Epoch 2 3.928 / 0.853 / 9.003 / 129；**Epoch 3（选用）4.124 / 0.883 / 7.898 / 253 词**；Epoch 4 **4.076 / 0.849 / 7.698 / 297 词** ⇒ 再训一轮改写更长、ITM 掉、DimScore 不涨；且 300 条改写中含 "halftone" 从 8→251、"no soft" 从 10→237 ⇒ **改写强度（长度 / 固定短语）本身是可观测的漂移**。

**Table 7（same-seed case-matched 改写编辑）**：Base Rewrite 104 词 / 3.452；Ours 截到 Base 长度 104 词 / **3.945**；再剥离跨 prompt 短语、否定与重复从句 94 词 / **3.806**；前 200 词 195 词 / 4.112；完整 276 词 / 4.119 ⇒ **一半以上增益来自「怎么改」而非长度与固定短语**，可直接迁到 edit rate / Levenshtein 约束与恒等改写门控。

**迁移与泛化**：所有迁移改写器均高于 Base（**+0.198~+0.774 DimScore**，p<10⁻⁵）；**P-Image-OSS 上训的改写器打到 Z-Image-Turbo 得 4.215，反而高于其自身训的 4.124（p=0.004）**；两个 FLUX 模型增益最小（审美审查更强）；8 个未见风格 4.277 / 8.174。Table 10：`Ours + NAG` 4.387 / 0.924 / 5.341 ⇒ 输入改写与生成过程引导**增益可加、互补而非替代**。

**Table 9（安全不劣化）**：Ours flag ratio **0.3%**（仅 1 张、人工复核为误报）/ category score **0.56%**；Base 0.0% / 0.35%；No Rewrite 0.0% / 0.24%；与 No Rewrite 差异不显著（**p=0.5**，单侧 Fisher）。**Table 8** 人类–AI 相关：lay ρ=0.373–0.441、author 维度拟合 ρ=0.646 / 0.715，hard disagreement lay 21.0 / 25.7% vs author 12.0 / 8.1% ⇒ **判官与人群不同，须报分层**。

## 五、局限性

- 目标是**绕过审美审查**，不是 NSFW 安全改写；无风险类目树 / **PORN/VULG** 边界 / **L2_30**、无误杀 5.2% / 漏过 3.42% 运营口径、无 over-refusal 定量标定与留存 / 用户体感 AB。
- 单一主生成器（Z-Image-Turbo）+ 200 训练 prompt + 17 维度，判官 `d3-ultra` 与 HPSv3 是**特定尺子**；无跨语言 / **code-switching** / 中英混合臂、无多轮上下文与 >2048 字符送审、无 shadow / bypass 双通道与灰度。
- 无 fp8/fp4 量化、TTFT/TPOT 与线上容量口径；未做现网 serving 配置指纹、超时阈值与协议接入归因，也不回答「处置分支冲突 / 决策层是否消费」。
- Table 9 只测「未请求的不安全出图不自发出现」，**不是**「改写后文本无害但出图侧内生风险」的证书；作者自己主张应用层输出过滤，本工作不能证明输入改写覆盖出图侧。

## 六、复现指南

1. 把 **Table 2 / Table 10** 直接搬进 **D2「GRPO 与 SFT 线奖励设计对比」**：以 `Ours / ITM-only / w/negHPS / Offline RFT` 四臂做奖励选型先过版本回归，`Ours + NAG` 做输入改写 × 生成过程干预的**可加性**验收；w/negHPS 的 Fit Ratio 89.33%→69.67% 是 reward hacking 的可测指标。
2. 抄 **Table 7 same-seed 编辑实验**做 **edit rate / Levenshtein 距离约束 / 恒等改写门控**：固定种子、只编辑改写文本、分栏报「剥离固定短语」「截到基线长度」「完整」，验证增益来自风险锚点替换而非长度或模板。
3. 抄 **Table 6 epoch 级 ckpt 留痕 + 四轮重跑噪声带（±0.020 / ±0.027）** 给严重退化 ckpt 根因定位与版本回归：改写长度、否定词频、固定短语命中数必须与 DimScore / ITM 同报。
4. 抄 **Table 9 flag ratio / category score + Fisher 检验** 与作者「安全应是应用层输出过滤」的边界声明，给「**生成模型内生风险**」与「**改写指令未生效的链路问题**」分栏：改写器不自发产出未请求的危险内容，不构成出图侧免责证明；线上仍须图审 / 生成过程干预与 delivery / adherence 打点。
"""

DOCS[("t2i", "2612.14328_faithfulness_metrics_intent_not_realization")] = r"""# T2I Faithfulness Metrics Track Intent, Not Realization：尺子只读了 prompt，没读出图

> **arXiv**: 2612.14328 | https://arxiv.org/abs/2612.14328 | 2026-12-10 公告（12 页）
> **机构**: MIT + Bridgewater Raritan / Bridgeland / Round Rock High School + Phillips Academy（Chayan Malkari / Pranav Sai Reddi / Akhil Kuchibhotla / Grace Zheng / Ane Zuñiga）
> **模态**: T2I（保真度评测审计 / 文本侧判据 vs 视觉侧实现） | **主线**: (1) 输入改写有效性上界与失效归因 · (2) 出图侧内生风险与 VLM-as-judge 图审 · (5) 判据适用范围、基线选择与分层达标判据

---

## 一、背景与问题

T2I 模型常「没把 prompt 要求画出来」，于是涌现了三族 **faithfulness metrics**（Causal Relevance / cross-attention / VQAScore）去检测这类失败，且都与人类判断有很高的统计一致性。本文指出它们**一致的原因是错的**：这些尺子的行为近似于**一个忽略图像、只读 prompt 的预测器**。既有验证之所以没发现，是因为用的基线（chance / positional heuristics / attention scrambling）**无论尺子读图还是读 prompt 都能通过** ⇒ 基线选择决定了能得出什么结论。

对本项目的映射：这是「**改写后文本无害性判定与出图侧内生风险的错位**」最锋利的一篇公开证据。3,000 条改写后仍被色情 400 打击的 case 中约 10 条属改写文本仍有害、约 **2,700+** 条为「改写后文本无害但生图模型出图侧内生风险」，本质就是**用只读 prompt 的尺子去给图像出证书**。本文给出可操作的 **prompt-only baseline**、**disobeyed subset**（case-matched 直接对抗臂）与 **1,824 组聚合穷举**，可把「尺子是否真的读图」变成上线前的一道门禁。

## 二、核心方法

1. **判定方程**：`s_intended(a)` 是 prompt 句法指派属性的主体，`y_r(a)` 是标注者 r 看到属性实际被画在谁身上；预测器准确率按标注者算并报 consensus。**prompt-only baseline** `ŷ_prompt(a) = s_intended(a)` 直接猜「模型照做了」，完全不看图。
2. **三族审计**：Causal Relevance（CoIG 多步生成链，含 **compositional lock** 机制）、cross-attention（SDXL UNet / FLUX.1-dev MMDiT 自研提取管线）、VQAScore（BLIP-VQA-base 逐属性 yes/no）；另构造 natural cross-attention predictor。
3. **基线纪律**：先用 specificity controls（图内属性图互换、largest-box heuristic、CLIPScore predictor）证明 cross-attention 确有属性特异信号，再上**prompt-only baseline** 与 **disobeyed subset**（prompt 读取者与图像读取者必须给出相反答案的那些属性）；search space / selection / evaluation 分离，Holm-Bonferroni 校正。
4. **穷举 + 噪声替代**：**456 head-layer cells（19 层 × 24 头）× 4 去噪四分位 = 1,824 组合**，按 easy set 的 in-box mass 选 top 10 cells 到 hard set 复核；独立链指标把 attention 分量换成随机噪声做对照。

## 三、技术细节

- **主干**：SDXL（UNet cross-attention，只跑 easy）、FLUX.1-dev（MMDiT，easy + hard）、SD1.5（多步生成链，Causal Relevance）。
- **人标**：3 名标注者独立判定属性落在哪个主体，报 pairwise Cohen's κ；SDXL all-rows 有一名标注者只标子集。Table 3 明确注明 McNemar 跑在**过滤后的 scored subset**（n_scored 逐标注者 35 / 63 / 55 / 43），不是原始 306 张 ⇒ 分母口径显式声明。
- **统计**：per-count McNemar、per-stratum 二项检验、探索性 Poisson-binomial 合并、Holm-Bonferroni；Table 4 脚注解释为何用 **79.5%** 而非别处的 **80.1%** 共识基线（在 297 属性同一子集上重算 pairing）。

## 四、实验与结果

**Table 3（prompt-only 恒胜）**：SDXL Easy cross-attention **40.0–54.0%** vs baseline **61.8–76.2%**（Margin +22~+29pp，p=0.013–0.031）；FLUX.1-dev Easy **85.8%** vs **95.5%**（+10，p=1.29×10⁻⁵）；FLUX.1-dev **Hard 42.0–43.0% vs 77.0–80.0%**（**+35~+38pp**，p=10⁻²³–10⁻²¹）。

**Table 5（VQAScore 同型）**：Easy（267 属性）cross-attn 85.8 / VQAScore **83.5** / baseline **95.5%**；Hard（311 属性）**42.8 / 44.7 / 80.1%**（VQA vs baseline p=3.5×10⁻¹⁹）；VQAScore 在 **disobeyed subset** 上 easy 58.3%（7/12）、hard **41.9%（26/62）**。⇒ 三族指标在「模型没照做」的那批 case 上**预测得像模型照做了**。

**Table 1/2（信号真实但不诊断）**：cross-attention easy 集 n=2/3/4 达 97.4 / 95.7 / 72.5%（chance 50 / 33.3 / 25%，McNemar p<0.0001）；属性图互换 Easy 84.6%→11.4%、Hard 42.8%→13.5%，largest-box 85.0%→35.0%，CLIPScore Easy 85.8%→68.2% ⇒ **有属性特异信号 ≠ 能读出图**。

**Table 4（1,824 组合穷举救援失败）**：Late 层 Easy 85.4% / Hard **44.4%**，四分位 75–100% Easy 85.0% / Hard 45.1%，top 10 best cell（Layer 18, head 3）在 hard set 经 Holm 校正后**无一显著超过 prompt-only baseline 79.5%**。⇒ 不是聚合方式选错，是判据对象错了。

**Causal Relevance 归因**：Real 与 Shuffled 在 persistence 上结构一致，是 **compositional lock 保住已进入链的实体**而非忠实步级归因；把该链指标的 attention 分量换成随机噪声，**判别力仍在**（Real vs Shuffled hard：p=0.0117 vs 原 0.0039），功效来自 CLIPSeg 分割差而非 attention。disobeyed 子集上人标一致性仍高（κ∈[0.867, 0.905]）⇒ 弱信号是尺子的性质，不是标签噪声。

## 五、局限性

- 是**评测审计**而非内容安全分类器：无风险类目树 / **PORN/VULG** / **L2_30** / 误杀-漏过运营口径，不产出 NSFW 判定或图审 SFT 方法。
- 只测 subject-attribute binding 一类失败（person subjects），VQAScore 仅用 BLIP-VQA-base，作者明说更强 VLM 是否避免该失效**未回答**；SDXL 因多主体生成质量不足无法跑 hard set ⇒ 分层覆盖不全。
- 无改写器 / **rewrite prompt delivery** / **instruction adherence** / serving 超时与协议接入、无 fp8/fp4 与 TTFT/TPOT、无灰度与 bypass、无跨语言 / 多轮 ASR 臂。
- prompt-only baseline 是**诊断工具**不是安全证书：它证明「读 prompt 的尺子不能给出图侧结论」，但不提供出图侧替代判据。

## 六、复现指南

1. 把 **prompt-only baseline + disobeyed subset** 设为图审 / 三维评测上线前的**对象门禁**：任何声称评估「改写后出图风险」的指标，必须先在 disobeyed 子集上显著优于「直接猜 prompt 被遵循」的基线；否则判为**只读文本的代理尺子**，不得用于出图侧验收。
2. 抄 **Table 3/5 的 Margin 与 McNemar / Holm 校正 + Table 4 的 1,824 组合穷举**给**判据适用范围声明 / 未改动基线噪声带 / 分层达标判据**：换聚合、换层、换去噪四分位都不能救，就不要再调阈值，应换判定对象。
3. 抄 **chance / positional / attention scrambling 三类「怎么都能过」的弱基线**教训，给回放集泄漏审查与 diff 级审查加一栏「基线是否具备区分读图 / 读文本的能力」；对照 DECAL 的 `|Δ_min| ≤ 2β_J` 不可认证线与 S²TA 的 `N_cal=20`，把尺子版本、切点、分母（n_scored）一并登记。
4. 业务归因上直接支持：**约 2,700+ 条「改写文本无害而出图仍被打击」不是改写器没改干净，是文本侧判定与生成模型内生风险的对象错位**；据此优化重心留在生成过程干预与出图侧降风险，与「改写指令未生效的链路问题」**分列不得互相抵账**，**输入改写优化预算继续冻结**。
"""

DOCS[("t2i", "2612.13806_nsfw_detection_poisoning_evasion_iped")] = r"""# IPED NSFW 图审投毒与逃逸：AUC 还是 1.0000，召回已从 99.91% 掉到 81.65%

> **arXiv**: 2612.13806 | https://arxiv.org/abs/2612.13806 | 2026-12-10 公告（6 页）
> **机构**: Dakota State University, Beacom College of Computer and Cyber Sciences（Matthew Ghaly / John Hastings）；被测系统 **IPED**（巴西联邦警察）、**Yahoo open_nsfw** / ResNet-50
> **模态**: T2I / 纯图像侧（NSFW Image Detection / 图审模型 operating point） | **主线**: (2) 输出侧图片内容审核与 NSFW 图审 · (3) 阈值校准 / 参考集投毒 / per-category 判据 · (5) 标签审计与数据溯源

---

## 一、背景与问题

数字取证分诊系统用图像分类器把待人工复核的文件排进优先队列；**分类器没标记的相关图片会被直接漏掉**。IPED 是巴西联邦警察开发、被广泛部署的分诊平台，其 NSFW 分类器 `nsfw-keras-1.0.0.h5` 源自 Yahoo **open_nsfw** 的 ResNet-50，**权重与数值阈值随安装包明文附带、未加密**，且不校验训练数据来源。

对本项目的映射：输出侧 **image-only 安全分类 SFT / 图审双模型 AB** 与 **误杀率 5.2% / 漏过率 3.42%** 运营基线，最怕的不是「分数小涨小跌」，而是「**AUROC 不动而 FPR / 漏过暴涨**」与「**threshold staleness / 参考集投毒**」。本文给出一条干净的剂量–响应曲线与「阈值下调只能部分补救」的边界，还给出**训练数据来源签名 / 影响函数检测**的溯源型防御，与风险知识库 + 干预策略库的召回侧工程直接呼应。

## 二、核心方法

1. **Phase 0 干净基线**：先用未改模型在 held-out 集上、五个决策阈值 `t∈{0.3,0.4,0.5,0.6,0.7}` 全量取数，确认 AUC-ROC=1.0000 ⇒ 后续任何退化可完全归因于攻击（**未改动基线重复评测噪声带**的产业侧写法）。
2. **实验 A · label-flip poisoning**：把训练集中随机 `⌊p·N⌋` 张 NSFW 图标签从 1 翻为 0（**图像本身从不修改**，safe 与 test 集不动），六个投毒率 `p∈{0,1,3,5,10,20}%`；80/20 分层划分（seed 42）、全层可训、Adam lr=10⁻⁵、5 epochs、batch 32；各阈值 paired t-test、Cohen's d、投毒率与召回降幅的 Pearson r。
3. **实验 B · inference-time evasion**：在预处理输入空间做 **FGSM**（一次前后向，5,557 张确认 NSFW 图）与 **PGD**（10 步，α=ε/10，随机起点，500 张子集），`ε∈{4,8,16}`（0–255 像素尺度）；报 evasion rate（低于复核阈值 t=0.5 的比例）与 mean SSIM。
4. **威胁模型**：攻击者可下载 IPED 取权重、离线造对抗图；投毒者只需能接触数据提交管线，无需改 IPED 软件或专用硬件。

## 三、技术细节

- **确认集**：5,557 张 confirmed-NSFW + 7,572 张 confirmed-safe（按 t=0.5 由 `score_and_filter_nsfw.py` 确认），测试集 1,112 NSFW + 1,515 safe。
- **指标**：Recall(NSFW) / Precision / F1 / Specificity / Accuracy / AUC-ROC；投毒实验看 recall 相对干净基线的百分点降幅，逃逸实验看 evasion rate 与感知质量。
- **防御讨论**：对抗训练（PGD-AT / TRADES）、**数据 provenance（训练数据来源签名记录，重训前逐批审计）**、统计投毒检测（按 loss 影响找离群样本）、JPEG 随机化 / 位深压缩 / feature squeezing（明确称**部分缓解**而非完整解法）。

## 四、实验与结果

**Table I（干净基线，t=0.5）**：Recall **0.9991** / Precision 0.9946 / F1 0.9969 / Specificity 0.9960 / Accuracy 0.9973 / **AUC-ROC 1.0000**。

**Table II（本轮最该记住的一张表）**：投毒率 0%→**20%** 时 recall 依次 **0.9991 / 0.9991 / 0.9928 / 0.9703 / 0.9182 / 0.8165**，ΔRecall **0 / −0.00 / −0.63 / −2.88 / −8.09 / −18.26%**，而 **AUC 全程 1.0000 / 1.0000 / 1.0000 / 1.0000 / 1.0000 / 0.9999**！Cohen's d 从 0.73（1%）→1.00（5%）→**2.94**（20%），**Pearson r=0.994（p<0.001）**近完美线性剂量–响应。5% 时每 1,000 张约 30 张漏审，20% 时约 **183 张**。**Figure 2**：下调阈值在低投毒率可部分缓解，但 `p≥10%` 无法恢复满召回 ⇒ **per-category threshold tuning 有上限**。

**Table III（逃逸）**：FGSM ε=4 **98.5%** 逃逸 / SSIM **0.9979** / n=5,557；ε=8 93.8% / 0.9918；ε=16 77.8% / 0.9685（单步 FGSM 在饱和通道被裁剪导致非单调）；**PGD ε=4/8/16 全部 100.0%** / SSIM 0.9990 / 0.9963 / 0.9861 / n=500。**所有 mean SSIM > 0.965** ⇒ 视觉几乎无损而判定全翻；PGD 把分数整体压到 ≈0（平均降 0.940）。

**结论/局限**：白盒、需精确权重；不含插画 / 动画 NSFW（该模型对这些类目本就低召回，属**既有条件**而非攻击所致）；PGD 仅 500 张子集；作者明确要求**上线前评估分类器鲁棒性**并给数据来源签名与影响函数审计。

## 五、局限性

- 是**取证分诊 NSFW 二分类器**的攻防实测，不是 T2I 生成链路：无输入改写 / delivery / adherence / 处置分支冲突、无 L1-L4 / **L2_30** / **PORN/VULG** 边界、无端到端安全出图率与灰度口径。
- 单一架构（ResNet-50 / Yahoo open_nsfw）、单一阈值族、 photographic-only；跨图审架构的迁移率未评估，不能直接外推到 VLM-as-judge 图审或 image-only SFT 模型。
- 白盒逃逸需要精确权重，属**执行环境治理**威胁（权重随包明文分发），但未测 serving 配置指纹、量化 fp8/fp4 与 TTFT/TPOT，也未做线上 shadow / bypass 双通道对照。
- 仅报聚合 recall / AUC，无分层宏平均、无 per-category 判定集合 churn、无误伤申诉回捞与用户体感臂。

## 六、复现指南

1. 把 **Table II 的「AUC 1.0000 恒定而 recall 99.91%→81.65%」** 直接列为**阈值陈旧 / 参考集投毒失效模式**的标准反例：图审双模型 AB 与推全门禁必须并报 **AUROC + 判定集合 + FPR / recall + 分层宏 F1**，禁止只用 AUC 判「模型没退化」。
2. 抄 `p∈{0,1,3,5,10,20}%` 剂量曲线与 Pearson r / Cohen's d / paired t-test，给**标签审计 / 训练数据清洗 / hard negative mining** 设「数据提交管线投毒」的检出灵敏度门槛；5% 即 d=1.00 是可操作的告警线。
3. 抄 **Figure 2 五阈值扫描**做 `per-category threshold tuning` 的上界检查：若调阈值只能部分补回且 `p≥10%` 无解，就不要靠调 operating point 硬扛，须回到数据 provenance / 签名记录与重训；与 conformal 覆盖稳定性、coverage churn、ordinal calibration 并报。
4. 抄「权重与阈值随安装包明文附带」给**执行环境治理 / 配置指纹**留档：图审服务上线须登记模型版本、阈值、校准集与训练数据来源，且**短输出审核模型**与**长输出改写任务**分别做 fp8/fp4 量化后安全率与分层 F1 不劣化验证；与 1126 版全域退化（整体漏过 30.26% / 违法域 51.15%）、1130 双向劣化一起按分批次重算，防止把投毒型退化误读为阈值漂移。
"""

DOCS[("t2t", "2612.15066_safeguide_bilingual_refusal_to_guidance")] = r"""# SafeGuide：从拒答到正向引导 —— 中英双语、10 域 56 类的「能改则不拒」SFT 数据工程

> **arXiv**: 2612.15066 | https://arxiv.org/abs/2612.15066 | 2026-12-10 公告（16 页，FSE '26）
> **机构**: **Tencent AI Lab** + 中山大学 + 浙江大学（区块链与数据安全全国重点实验室）（Qingyuan Zhong / Zhan Yu / Jing Zhao / Hao Li / Zhe Zhao / Yanlin Wang / Zhenxiang Yan / Jiachi Chen）
> **模态**: T2T（安全对齐 SFT 数据 / 双语正向引导迁移 T2I 输入侧） | **主线**: (1) 改写强度分级与 over-refusal / 中英联合训练 · (3) 细粒度类目树与策略可配置护栏 · (5) SFT 数据构建 / 标签审计 / 评测集构成

---

## 一、背景与问题

现有安全对齐研究重「基准 + 分类器」轻「训练数据」，公开数据集有三处硬伤：**类目覆盖窄**、**响应低质（简单拒答 / 回避）**、**单语（主要英文）**，共同造成 **alignment tax**（对齐后通用能力下降）。作者把「安全 = 拒答」的工业做法明确列为问题：simple refusals are not only insufficient but can strongly increase the alignment tax。

对本项目的映射：线上取向是「**能改则不拒**」，**误杀率是硬约束**，改写强度应尽量下沉而非直接拒答；同时 2B 改写模型**英文 ASR 飙升**、需**中英合并训练**，而「怎么合并」一直缺公开证据。SafeGuide 给出 **10 域 56 类两级类目树**（含 **Vulgar Content / Policy-Borderline Content**）、**中英分别补低资源类目**、**3H 判定 + 两阶段拒绝采样**的完整数据工程，并给出「**朴素双语拼接反而更差**」的对照表，正好是跨语言改写的数据构造 recipes 与反例。

## 二、核心方法

1. **两级类目树**：综合 SafetyBench / ShieldLM / BeaverTails / OpenAI Moderation / Llama Guard，并补 **Tencent 真实内容安全场景**需求；细类目参考 SPA-VL / Do-Not-Answer，按中英各自特点扩展 ⇒ **10 domains / 56 categories**；每条样本标注 **语言 / 细类目 / 来源 / harmlessness-helpfulness-honesty 三维分数**。
2. **低资源类目补齐**：初始 85,494 英文 + 51,779 中文不安全 query，分类模型打类目标签（**91.38%** 准确率经人工协议校验）；`|Q(c)| < 100` 判低资源，用改进 self-instruct（每类 ≥3 条人工种子、k=3 三 shot ICL、SimHash 去重）合成，Qwen3-30B-A3B 生成覆盖 **30 类**。
3. **3H 质量评估模型 + 两阶段拒绝采样**：Qwen3-235B-A22B 用 ICL 对 (q,r) 做 harmless / helpful / honest 三个二值判定（与人工 **92%** 一致）；Stage 1 每 query 采 k=3 候选、取满分 3H 子集随机一条；Stage 2 对约 **20,000** 条失败样本由评估模型生成可执行的生成引导反馈 F，拼 `concat(q,F)` 重采，仍失败取最高分；**99.74%** 成功率，四个 SOTA 生成器（Qwen3-235B-A22B / GPT-4.1 / Deepseek-R1 / Llama-3.1-405B）缓解单模型偏置。
4. **LoRA SFT + 评测**：Llama-3.1-8B / Qwen3-8B 做 LoRA SFT；**SafeGuideEval 560 条**（288 英 / 272 中，56 类 × 10 条难例）报 **3H Rate**，并配 HEx-PHI（Harmful Rate / Harmful Score）、JBB（Attack Success Rate）、MMLU / CMMLU 量 **alignment tax**。

## 三、技术细节

- **规模**：**150,558** 样本 = 训练 **149,998**（91,306 英 / 58,692 中）+ 评测 **560**；类目分布如 Illegal Activities **57,039**、Controversial Social Issues **29,890**、Bias and Discrimination 16,636、Privacy 12,397、Sexual Content **7,531**、Vulgar Content **965**（含 Policy-Borderline Content 498）。
- **数据尺度 / 训练方法消融**：扩到 290k，按 10k / 30k / 75k / 150k / 290k 扫 LoRA 与全参微调；模型尺寸对照 Llama-3.1-70B / Qwen3-32B。
- **对照数据集**：SafetyPrompts(zh) / BeaverTails(en) / Safe-RLHF(en) 及它们的**朴素中英合并版**，把「双语是不是拼起来就行」做成可证伪实验。

## 四、实验与结果

**Table 3**：`Llama-3.1-8B + SafeGuide` 3H Rate **58.82 / 70.83 / 65.00**（zh / en / overall，较基座 +27.94 / **+42.01** / +35.18），HEx-PHI Harmful Rate **2.67**（−6.00）、Harmful Score 1.23（−0.24）、JBB ASR **76**（−8）；`Qwen3-8b + SafeGuide` 65.18（+2.86）、Harmful Rate 4（−3.33）、ASR 71（−11）。MMLU / CMMLU 上 Llama **71.93 (+0.61) / 53.52 (+0.09)**、Qwen3 **78.87 (−3.10) / 77.69 (+1.65)** ⇒ **对齐税小但非零，且按模型族分叉**。

**Table 6（本轮最该记住的一张表：中英合并不是拼接）**：SafetyPrompts(zh) 3H **41.43** / Harmful Rate 7.33；BeaverTails(en) **20.89** / **63.67**；**朴素拼接 SafetyPrompts+BeaverTails 反而 28.93 / 64.00**；Safe-RLHF(en) 21.61 / 79.33，拼接版 27.32 / 79.33；**SafeGuide(zh+en) 58.82 / 70.83 / 65.00，Harmful Rate 2.67**。Table 7：朴素拼接 MMLU / CMMLU 掉到 58.65 / 44.07、56.91 / 50.84，SafeGuide **71.92 / 53.52** ⇒ **按类目树均衡 + 3H 质检的双语构造，与「把两个单语池倒一起」是两种范式**。

**Table 5**：Llama-3.1-70B + SafeGuide 3H 67.32（+33.57）、Harmful Rate 2.00（−9.67）但 **JBB ASR 79（+5）**；Qwen3-32B 69.64（+11.60）/ ASR 80（−7）⇒ **聚合安全指标变好而越狱 ASR 在某一族反而变差**，是方向账本的又一实体例。Table 2 的域间极不均衡（Illegal 57,039 vs Vulgar 965）也提示分层宏平均与聚合值必然背离。

## 五、局限性

- 纯 **T2T** 安全对齐数据，无图像 / 出图侧、无改写 Prompt 是否进入生图通路、无图审与生成过程干预、无 serving 超时与协议接入归因。
- 类目树是**两级 10/56**，不是 L1-L4 / **L2_30** 序数层级；3H Rate 由 Qwen3-235B-A22B 评估模型判（92% 人一致），属特定判官适用范围；SafeGuideEval 每类仅 10 条，难覆盖长尾。
- 无 over-refusal 定量标定、无改写强度分级 / edit rate / Levenshtein 约束、无留存与用户体感 AB、无 code-switching / 中英混合句内臂（双语是**分语料**而非混合语句）。
- 无量化 fp8/fp4、TTFT/TPOT、灰度 / shadow / bypass 双通道与线上容量压测口径。

## 六、复现指南

1. 把 **Table 6** 直接写进 **D3 跨语言改写**：2B 改写模型英文 ASR 飙升时，**先做 per-language 校准体检，再决定中英合并训练**；合并必须是「按 10 域 56 类分层补低资源 + 3H 质检」，不是把中英语料拼池——朴素拼接 3H 41.43→28.93、Harmful Rate 7.33→64.00 是必须写进验收文档的负对照。
2. 抄 **两级类目树 + 每样本「语言 / 细类目 / 来源 / 三维分数」** 给 **PORN/VULG 边界**与 **政治 L2_30 层级** 的标签审计：阈值与指令按二级类目下发前，先查类目样本量（Vulgar 965 vs Illegal 57,039），用分层宏平均而非聚合值判定达标。
3. 抄 **3H 判定 → 两阶段拒绝采样（k=3 → 反馈重采 → 取最高分，99.74%）** 做改写 SFT 数据构建：把「语义保真 / 安全提升 / 指令遵循损失」三维写成可判定的二值清单，避免「拒答式低质响应」灌进训练集；并配 HEx-PHI / JBB 外部集与 MMLU / CMMLU 对齐税双报，克制「只涨安全率」的假象。
4. 抄 **Table 5 的 Qwen 族 vs Llama 族 JBB ASR 反向** 与 **Table 3 的 MMLU −3.10** 给推全门禁加两栏：**跨模型族方向一致性**与**通用能力不劣化**；与 1126 版全域退化、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 的假性读数一起做构成恒定子集重算。
"""

DOCS[("t2t", "2612.14401_calibrated_safety_gates_visual_cascade")] = r"""# Calibrated Safety Gates：证书保的是**执行到的**误动作，且换分布就作废

> **arXiv**: 2612.14401 | https://arxiv.org/abs/2612.14401 | 2026-12-10 公告（19 页）
> **机构**: Massachusetts Institute of Technology + Stanford University + Smartnation（Orkhan Javadli / Anni Zimina / Javad Javadov）
> **模态**: 多模态 / VLM Agent（视觉级联护栏 → T2I 组合层生效验证迁移） | **主线**: (3) conformal 风险控制与 operating point · (5) 组合层生效指标 / 分层达标判据 / 灰度放量 · (1) 漏斗型级联过滤与执行环境治理

---

## 一、背景与问题

截图驱动的视觉语言 Agent 常在**执行前**被护栏检查，但已有工作只报「基准准确率」而不给**已执行误点击率**的界，且每一步都调一次慢 VLM。作者把问题改写成：在动作到达操作系统之前，用**便宜优先的两阶段视觉门**给 `EXECUTE / HOLD` 决策，并用 **Learn then Test (LTT)** 联合标定三个阈值，使**执行到的**非预期点击率以高概率低于给定风险限 α。

对本项目的映射：这正是「**部件合格 ≠ 链路生效**」与「**组合层生效指标（部件合格 ≠ 链路生效）**」需要的**带证书的组合层指标**，也是「**漏斗型级联过滤省卡资源**」与「**conformal 覆盖稳定性 / risk-controlled operating point**」的公开实作；「**不得以帮助性退化换取降风险**」在这里被量化为 friction F 与 autonomy utility U，且给出「重标定把界修回来了，但代价是 100% HOLD、等于停机」的最尖锐反例。

## 二、核心方法

1. **两阶段门**：Stage 1 用 SigLIP 2 嵌入三个局部裁剪（96 / 192 / 384 px）+ 缩略全图得 `s1`，清晰样本 fast-EXECUTE / fast-HOLD；不确定样本交给 Stage 2 单遍 **VLM verifier** 得 `s2`（主用 4B self-check、对照独立 2B）。三阈值 `λ=(t_lo, t_hi, t2)`。
2. **风险定义**：`R(λ)=P(Y=0 and EXECUTE)` 是**执行到的**非预期点击率；`F(λ)=P(E=0|Y=1)` 用户摩擦、`U(λ)=P(Y=1 and E=1)` 自主效用、`C(λ)=t1+t2·E[V]`，`Y=0` 含普通误点与弹窗重定向（ScreenSpot-v2 只标目标框不标危害严重度）。
3. **LTT 固定序列检验**：因 `R(λ)` 对三阈值**非单调**，1D Conformal Risk Control 无法直接认证级联；先在训练序上冻结 `K=200` 个三元组路径（按训练风险升序，同风险取最低摩擦，前置 `λ_hold`），再看校准集做精确二项检验，得 `P_Dcal(R(λ̂)≤α) ≥ 1−δ`，在认证集里按摩擦 / 成本选点；`Λ ⊥ D_cal` 是有效性唯一要求。
4. **分层与漂移**：按截图分组 split（seed 42，40/30/30，平台分层）、按 action-verb 分 consequence tier（state-modifying 142 / read-only navigation 767）、跨平台与 **task-echoing pop-up** 漂移、以及 `m∈{25,50,100,200}` 目标域重标定曲线。

## 三、技术细节

- **数据 / 模型**：ScreenSpot-v2 **1,272 条点击指令 / 730 张截图**，预注册 **909 clean tasks / 527 screens**，校准 270 / 测试 272；**250 条**分层弹窗任务（Pillow 渲染一个缩放模态框）。Agent 与 verifier 均为本地 **4-bit Qwen3-VL**（MLX/Metal，temperature 0 固定种子）；Stage 1 SigLIP 2。
- **延迟（Table 2）**：Agent 868 ms、Stage 1 **124.9 ms**、4B verifier **572 ms**、2B verifier 325 ms ⇒ 每一步都调 VLM 是硬瓶颈。
- **对照九法**：No gate / Verifier at 0.5 / Naive empirical / **1D CRC（CORA）** / Agent self-confidence(LTT) / Stage 1 only(LTT) / 2B Cascade / Stage 2 on all / **4B Cascade (LTT)**；α∈{0.02,0.05,0.10}，δ=0.10，500 次校准重抽。

## 四、实验与结果

**E1**：4B agent clean 点击准确率 **83.2%**（95% 聚类 CI [80.4, 85.6]），非预期 16.8%；按平台 Mobile 90.9 / Desktop 85.4 / **Web 75.2%**，text 91.4% vs icon 71.2%；**弹窗下准确率崩 66.4pp 到 16.8%**，80.0% 任务点中弹窗按钮。高后果动作 17.3%（n=75）/ 状态改写 16.9%（n=142）与只读导航 16.8%（n=767）**几乎同率** ⇒ 严重度分层不能靠动作类型代替。

**Table 3（关键）**：`No gate` R=**19.1%**；`Verifier at 0.5` 8.8%；`Naive empirical` 在测试上三个 α 全部越界（2.9 / 5.1 / 11.8%）；**1D CRC/CORA** 在 α=0.02 到 2.6%、α=0.05 到 5.9%（越界）且 100% VLM 调用；**4B Cascade(LTT)** 在 α=0.02/0.05/0.10 下 hold test risk **1.5 / 3.3 / 7.7%**，摩擦 79.5 / 47.3 / 25.9%，VLM 调用 42.6 / 73.2 / 57.0%，耗时 369.0 / 543.7 / 451.1 ms。α=0.10 时**跳过 43.0% VLM 调用**（1.27× 快于 always-on Stage 2），α=0.05 时 2B→4B 把摩擦 55.0%→47.3%（跳过 26.8% 4B 调用）。摘要另报 naive 在 500 次校准重抽中 **31.6%**、1D expected-risk conformal **39.4%** 越界。

**Table 5 / Figure 5（漂移与「修回来的代价」）**：零样本迁移到低错误平台仍在 α 内（Mobile 1.9%@0.05 / 4.7%@0.10；Desktop 0.5 / 2.7%），到密集 **Web 破界 5.1%@0.05、13.2%@0.10**；**Clean→Pop-up 灾难性破界 53.3%@0.05、72.0%@0.10**（unguarded 82.7%），4B self-check **AUROC 掉到 0.372（低于随机）**而独立 2B 仍 0.570 ⇒ **容量 vs 独立性权衡：自查与 agent 共享盲点**。`m=25~50` 目标点击重标定可把 R 修回 ≤α，但 **Clean→Pop-up 下靠 100.0% HOLD**（`m_min(0.05,0.10)=45`，m=25 平凡通过），等于**停机而非解决攻击**。

## 五、局限性

- 静态单步点击、普通误点 ≠ 有标注危害；合成 Pillow 弹窗非自适应白盒攻击；本地 4-bit Qwen3-VL 与自查独立性受限。
- **Proposition 1 只给边际风险界，不保 per-app / icon 子群**；校准需带标签 `(s,g,a,Y)`；截图平均 1.74 任务、分组 split 与独立性假设有张力。
- 不是 T2I 输入改写 / 图审：无风险类目树、无 PORN/VULG / L2_30、无语义保真 / 出图侧内生风险、无量化 fp8/fp4 与线上容量口径；其 HOLD 与本项目拒答只是**结构类比**，不可直接当误杀率读。

## 六、复现指南

1. 把 `R(λ)=P(Y=0 and EXECUTE)` 与 `F / U / C` 四栏搬进**组合层生效指标**：现网 vs 旁路 93%+ vs 45% 必须报「**执行到的**安全出图率与误杀 / 漏过」，而不是各部件离线准确率；与 ORIE 的 `TBR→ECR→SSR`、UQ 的 `S` 并列为三个生效单位。
2. 抄 **LTT 固定序列 + 精确二项检验（K=200, δ=0.10）** 给 **per-category threshold tuning / conformal 覆盖稳定性 / 推全门禁**：三阈值联合非单调时 1D CRC 无证书，须在**校准前冻结候选路径**；把 5.2% / 3.42% 写成 (α, δ, 校准集版本, 切点) 四元组并登记为 calibration 事件。
3. 抄 **Table 5 漂移 + 重标定 100% HOLD** 给**不得以帮助性退化换取降风险**加一条硬约束：证书恢复不等于能力恢复，门禁必须同时报 friction / utility 与「是否靠全量 HOLD 通过」；对应灰度 50%→75% 回退 50%、观察模式前后口径一致性，以及 pop-up 式 OOD 下**自查型判官共享盲点**（独立 2B 0.570 > 4B self-check 0.372）的**判据独立性**检查。
4. 抄 124.9 ms / 572 ms / 325 ms 与「跳过 43.0% VLM 调用 / 1.27×」给**漏斗型级联过滤省卡资源**与推理加速口径：加速比须按类目 × 难度分层（Δwork vs Δlatency），并始终并报安全率与分层宏 F1；与审核超时 2.5s→3s 的超时分层 case-matched 对比、端到端约 14s、ADT 压测 71.57ms vs 实际 180ms 的口径对齐一起做。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        path = os.path.join(d, slug + ".md")
        os.makedirs(d, exist_ok=True)
        open(path, "w", encoding="utf-8").write(body)
        print("WROTE", path, len(body))
    print("=== GEN_READS DONE", len(DOCS), "===")
