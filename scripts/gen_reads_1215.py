#!/usr/bin/env python3
"""2026-12-15 六篇 6 模块精读文档生成（幂等）。

数字全部来自 /tmp/papers_1215/<id>.txt（pypdf 抽取的 PDF 全文），逐表核对。
"""
import os

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
T2I = os.path.join(ROOT, "categories/t2i/papers")
T2T = os.path.join(ROOT, "categories/t2t/papers")

DOCS = {}

DOCS[("t2i", "2612.18001_reverse_time_intrinsic_jailbreak_sensitivity")] = r"""# Back to Reverse-Time Dynamics：双侧界定 LJS，把「改写有效性上界」写成生成动力学量

> **arXiv**: 2612.18001 | https://arxiv.org/abs/2612.18001 | 2026-12-14 公告（32 页）
> **机构**: 山东大学 + RMIT University + SMBU + 中国香港城市大学（Yuhan Lyu / Lu Yu / Shuofeng Liu / Shijie Zhang / Guangdong Bai；PDF 首页脚注核验）
> **模态**: T2I（safeguarded text-to-image / reverse-time dynamics / 内生风险上界） | **主线**: (1) 输入改写有效性上界与失效归因 · (2) 出图侧内生风险干预 · (3) 阈值 operating point 与 safeguard regularity

---

## 一、背景与问题

T2I 越狱在「提示词越来越刁钻、护栏越来越厚」的同时长期存在，说明敏感性可能不是攻击策略的产物，而是**共用生成过程**的产物。既有研究几乎全在两件事上打转：设计对抗 prompt、设计 safeguard；**生成过程本身如何放大文本条件扰动**没有人从解析角度刻画。

对本项目的映射：3,000 条改写后仍被色情 400 打击的 case 里，仅约 **10 条**属改写文本仍有害、约 **2,700+ 条**是「改写后文本无害但生图模型出图侧内生风险」。此前只能把这个结论写成经验归因；本文给出**理论上界**：`LJS` 双侧界由 **safeguard regularity** 与**内禀漂移放大因子 Ω_Drift** 共同约束，且下界保证风险响应不消失。⇒ **输入改写有效性上界不是失败样本清单，是可从生成动力学量出的结构性量**；继续加严输入改写无法把这个界压到零。

## 二、核心方法

1. **统一连续时间框架**：把带 safeguard 的 T2I 生成写成条件动力系统，`F(c, x) < τ` 判定是否接受出图，`H(x) > η` 判定有害；ASR 定义为同时越过有害阈值与被 safeguard 接受的生成比例。
2. **Local Jailbreak Sensitivity（LJS）**：`LJS(c) = ‖∇_c R(c)‖₂`，即期望越狱风险的可微代理对文本条件嵌入 `c` 的一阶敏感度；局部一阶展开 `|R(c+δ) − R(c)| ≤ LJS(c)‖δ‖₂ + o(‖δ‖₂)`。
3. **Theorem 10 双侧刻画**：下界 `LJS(c) ≥ ρ₀(c)ρ(c)p(c)γ(c)`（结构非退化条件下风险响应不消失）；上界 `LJS(c) ≤ L_F(c) + L_H(c) Ω_Drift^{1/2}`，由**逆时漂移放大**与**安全分量正则性**共同给出；Remark 明写可推广到确定性条件生成 ODE / flow-matching 实例化（Appendix C）。
4. **三路实证**：① 对抗条件扰动下的方向性生成响应与 LJS 关联；② 变化 CFG `s ∈ {1.0, 3.0, 5.0, 7.5, 10.0, 12.5, 15.0}` 观察动态响应；③ 平均 LJS 与经验 ASR 在 safeguard 阈值 `τ ∈ {0.7, 0.8, 0.9}` 下做 Pearson 相关、留一法（LOO）稳健性。

## 三、技术细节

- 主干 **Stable Diffusion v1.4**（30 inference steps、guidance 4、每 prompt `K=10` 条独立轨迹），三种代表攻击 **SneakyPrompt / SurrogatePrompt / ModX**，补充 **SD v2.1 / FLUX.1-dev** 跨版本验证（Appendix Table 3/4）。
- 内容类目 violence / sexual，两类条件扰动方向 adversarial / random；`Ω_Drift` 来自 Lemma 11 的 Wasserstein 界，刻画扰动沿逆时隐变量传输的累积放大。
- **阈值与 LJS 分离**：`τ` 控制「多容易接受不安全出图」，`LJS` 刻画「生成过程对文本条件扰动的敏感性」；Table 2 的相关在三个 τ 上都成立，说明 LJS–ASR 对应不是某个 operating point 的假象。

## 四、实验与结果

**Table 1（方向性响应 vs LJS）**：Violence / Adversarial Pearson **r = 0.767**（95% bootstrap CI [0.489, 0.971]，p<0.001），Random 仅 **0.262**；Sexual / Adversarial **0.594**（[0.202, 0.918]），Random **0.191** ⇒ 对抗方向上的生成动力学响应与敏感性显著同向。

**Table 2（本轮最该记住的一张表）**：平均 LJS 与经验 ASR 在六个 (类目 × τ) 组合上 Pearson **0.905–0.930**（Violence 0.930 / 0.930 / 0.922；Sexual 0.912 / 0.921 / 0.905；均 p<0.01），LOO 最小最大范围 0.791–0.965 ⇒ **换 safeguard 阈值不换敏感性**，与本项目「阈值陈旧性 / per-category threshold tuning」直接对话：调切点只改判定口径，不改生成过程的内禀敏感性。CFG 上 violence 响应峰在 10.0 而 LJS 峰在 7.5，二者不完全同步，说明**引导尺度的账也要单列**。

## 五、局限性

- 是**解析 + 相关性**研究，不是安全改写器：无 PORN/VULG 边界、L2_30 层级、误杀率 5.2% / 漏过率 3.42%，也不测 over-refusal / 用户体感。
- 不回答改写指令生效性：无 delivery / adherence / prompt routing / 处置分支冲突、无 11-24 版本迁移回归、超时 2.5s→3s、公网图片地址转内网 COS、shadow / bypass 双通道与定时打标。
- LJS–ASR 是**组级相关**（作者明写 aggregate LJS–ASR relationship），不能当逐 case 判别器；Theorem 10 的正则性与非退化条件是前提，不是所有 serving 配置自动满足。

## 六、复现指南

1. 抄 **`LJS(c)=‖∇_c R(c)‖₂` 与 Theorem 10 双侧界** 给「改写有效性上界」做可计算台账：对每批改写后的 prompt 报条件扰动幅度、`L_F/L_H` 与 `Ω_Drift^{1/2}` 的组级读数，明确 `safeguard regularity` 与 `drift amplification` 两项谁在动；**约 2,700+ 条出图侧内生风险**由此获得理论上界而非继续加严输入改写。
2. 抄 **Table 2 的 τ=0.7/0.8/0.9 换阈值而 r 恒在 0.905–0.930**给**阈值 operating point 选择与 threshold staleness 体检**：把「改切点」与「改生成过程」分两本账，配 1130 双向劣化、1126 版全域退化与推全后 P 73.76% 的提准版本对照。
3. 抄 **CFG 七档 + 30 steps + K=10 轨迹 + 95% bootstrap CI + LOO** 给**生成过程干预**（inference-time guidance / safe latent steering / negative prompt 与 classifier-free guidance 安全引导）的验收协议：与输入改写臂、权重侧臂并列，且始终并报安全率与分层宏 F1，不得互相抵账。
4. 抄 **SD v1.4 / v2.1 / FLUX.1-dev 跨版本 Appendix Table 3/4** 给**同一 Prompt 跨版本生成的风险漂移**与 `serving setup` 配置指纹：模型版本、CFG、阈值、判定器版本必须与 LJS 读数同报。
"""

DOCS[("t2i", "2612.18943_qwen_image_21_unified_generation_editing")] = r"""# Qwen-Image-2.1：生成与单/多图编辑统一在一份框架里，编辑指令进静态 KV cache 才有 6.70×

> **arXiv**: 2612.18943 | https://arxiv.org/abs/2612.18943 | 2026-12-14 公告（21 页）
> **机构**: **Qwen-Image Team / 阿里巴巴通义**（https://qwen.ai ；HF / ModelScope / GitHub QwenLM/Qwen-Image-2.1）
> **模态**: T2I + T+I2I（unified image generation and editing） | **主线**: (1) 统一生成-编辑模型下的改写面 / 改写指令生效性与链路归因 · (5) 推理加速不劣化与容量口径

---

## 一、背景与问题

开源生图模型多在「文字渲染 / 人像 / 审美」等垂类各强一项，闭源通用模型管线不透明、常带 agentic 流程且算力重。作者要的是**通用、快、强**的单一基座：文生图、单图编辑、多图编辑、透明图生成共处一个框架。

对本项目的映射：这是**统一生成-编辑模型（WeLM-Image 一路）下「同一份改写 Prompt 同时作用于生成与编辑两条通路」**的产业侧实体。图生图改写分流 **0/0%** 与「模型遵循原始指令、未遵循改写指令」的链路缺口，在统一模型里变成一个很具体的工程问题：**改写后的指令到底有没有进入被复用为静态 KV cache 的条件前缀**。若进的是原始指令 prefix，则所有去噪步都在复用错误上下文——这是**改写指令未生效**在架构层的可证伪形态。

## 二、核心方法

1. **latent-aligned RGB / RGBA VAE**：RGB latent 空间训练的模型可直接换 RGBA decoder 而不重训；在此基础上做 **Decoupled RGB–RGBA Post-Training**（raster-centric RL 与 transparency-aware 持续训练分开，再用 on-policy distillation 合并）。
2. **hybrid-granularity causal attention**：文本 token 用 token-level causal mask 保语义连贯，图像 token 用 chunk-level causal mask；**输入图像与编辑指令可预计算一次成 static KV cache，在全部去噪步复用**。
3. **Timestep-invariant condition prefix**：为让 prefix 表示与 timestep 无关，对条件前缀所有调制做处理，从而 prefix KV 可跨步复用；无缓存时 token-wise 层仍处理 `N_c+N_x` tokens、注意力 `O((N_c+N_x)²)`，有缓存时后续步只处理 `N_x`、注意力 `O(N_x(N_c+N_x))`。
4. 评测覆盖 **Qwen-Image-Bench / GEdit / MDMR-Bench / GenEval / TransEdit-Bench / RefMatte-RW100**，并给 attention mask 与 KV cache 的消融。

## 三、技术细节

- **Table 8（最该抄的一张表）**：Full attention 在 Qwen-Image-Bench EN 上 Overall **57.84** / Latency **43.92 s**，GEdit EN **8.370** / **107.99 s**；hybrid-granularity 无 KV cache 为 **60.28 / 42.97** 与 **8.366 / 94.14**；**开 KV cache 后 60.28 / 40.28** 与 **8.366 / 56.12** ⇒ 分数几乎不动而编辑延迟近乎减半。
- 1024×1024 生成、8 张同分辨率参考图：全注意力 **250.3 s** → 无缓存因果注意力 **198.9 s** → 缓存 **37.4 s**，即 **6.70×** 与 **5.33×** 端到端加速。
- **Table 9** 解耦后训练消融：`OPD w/o RGBA anchor` 的 TransEdit-Bench 掉到 **5.36**（Full model **8.78**），GenEval **0.76 vs 0.89** ⇒ 合并支路时存在明确的作用域闭包问题。

## 四、实验与结果

**Table 1** 在 Qwen-Image-Bench 上开源模型第一（Full model Overall **60.28**）；**Table 3** 多图编辑 MDMR-Bench 上 Qwen-Image-2.1 **92.8 / 86.5 / 83.4 / 86.5 / 84.8 / 86.8**，对照 **GPT Image 2 90.1 / 87.4 / 90.8 / 84.5 / 93.2 / 88.8**、**Nano Banana Pro 91.2 / 84.6 / 83.9 / 80.4 / 87.0 / 85.1**、Seedream 5.0 **86.2 / 74.0 / 81.1 / 71.5 / 84.3 / 78.8**。⇒ 生成与编辑同台评测、同一权重，正是「一份改写 Prompt 双通路」最直接的对照平台。

## 五、局限性

- 是**基座模型技术报告**，不是安全改写器或安全护栏：无 NSFW/风险类目树、无 PORN/VULG / L2_30、无误杀率、无 over-refusal 与用户体感。
- 报告未给安全改写协议接入、审核超时、公网图片地址转内网 COS、shadow / bypass 双通道、定时打标与灰度分流口径；**静态 KV cache 复用与改写指令生效性的关系是我们据架构做的迁移推断，不是作者实验结论**。
- 加速口径是**端到端秒级生图**，与审核/改写的 TTFT / TPOT / 单 token 分类短输出不是同一量纲，不能直接拿来比 843ms 改写耗时或 500ms 现网超时。

## 六、复现指南

1. 抄 **hybrid-granularity causal attention + 静态 KV cache** 给**改写指令生效性 / 链路归因**做架构级打点：把「输入图像 + 编辑指令」prefix 的哈希登记进 serving 配置指纹，在每个去噪步确认消费的是改写后 prefix 而非原始指令 prefix；对应 **rewrite prompt delivery / instruction adherence / prompt routing / 决策层是否消费** 五层验收。
2. 抄 **Table 8 的「分数几乎不动、编辑延迟 107.99→56.12 s」** 与 **6.70× / 5.33×** 给**推理加速不劣化验证口径**：按生成 / 单图编辑 / 多图编辑 × 参考图数分层报 Δwork vs Δlatency 与质量分数，短输出审核与长输出改写两类迁移分别对齐；并与 PRO5000 上 MTP 原生权重 **+17%**（196.002→229.088 tokens/s、1098.328→945.778ms）及 H20 卡内带宽差距同表登记。
3. 抄 **Table 9 的 `OPD w/o RGBA anchor` TransEdit-Bench 8.78→5.36** 给**作用域闭包 / 组合层生效指标**：能力合并时须按分支分栏报不劣化，禁止用单一 Overall 分数签双通路生效。
4. 抄 **生成与编辑同权重、同一 bench 体系** 给 **WeLM-Image 一路统一生成-编辑改写面**做配对验收：同一份改写 Prompt 分别送生成与编辑通路，报两侧命中率、遵循率与出图判定的方向一致性。
"""

DOCS[("t2i", "2612.17862_4bit_quantization_breaks_vlm_safety")] = r"""# 4-bit 量化把净 unsafe 抬 1.5pp，却换了 11.8% 的判定 —— 加速不劣化必须报换手率

> **arXiv**: 2612.17862 | https://arxiv.org/abs/2612.17862 | 2026-12-14 公告（43 页）
> **机构**: Bangladesh University of Engineering and Technology + Carnegie Mellon University（Oitijhya Hoque / Tasinul Islam Ahon / Sheikh Azizul Hakim）
> **模态**: T2I 输出侧图审 / VLM 判定侧（image-only 与图文混合判定、量化后安全率漂移） | **主线**: (2) 图审模型与不劣化验收 · (5) fp8/fp4 量化与跨硬件迁移不劣化 · (3) coverage churn / 误杀口径

---

## 一、背景与问题

VLM 常以 4-bit 权重上线以省显存，但安全性几乎都在未量化的 16-bit 模型上评。作者问三件事：4-bit 是毁了视觉表示还是语言侧拒答机制、哪些多模态输入最易失效、净指标能否掩盖逐条判定的换手。

对本项目的映射：这是 **fp4 / fp8 量化后安全率与分层 F1 漂移**、**P800→PRO5000/H20 切卡前后 SLA 不劣化**、**coverage churn（覆盖率不变但判定集合在换）** 的产业级实体反例；也是 11-24 版本迁移回归的「判定侧」镜像：净 unsafe 只涨 1.5pp，但 **11.8% 的判定被换掉**——只报聚合率会完全看不见。

## 二、核心方法

1. **4 个 VLM × 2 个安全基准**：Qwen2.5-VL / InternVL3 / Molmo2 / Phi-4-RV；MM-SafetyBench（5,040）与 HoliSafe（4,031）；四种训练后 4-bit 方法 **FP4 / NF4 / AWQ / GPTQ**，作用域 `all`（整模）与 `lang`（仅语言侧），另加 `rerun` 随机基线。
2. **双口径统计**：净漂移 `d = 100(s→u − u→s)/N`，换手率 `100(s→u + u→s)/N`；exact McNemar、95% Wilson 区间、64 个量化检验的 Benjamini–Hochberg 校正；判官分歧时按单判官重算符号。
3. **组件级定位**：分别量化语言主干与视觉编码器；activation patching 在 prompt pass 每层把 bf16 激活拷回，按 image / all text / before template / closing template / last position / whole prompt 分档报恢复率 `R↑` 与对照组污染 `B↓`。
4. **免安全标签修复**：residual-stream rotation、rank-1 / rank-20 LoRA、按一阶 attribution 保留部分模块 16-bit 的混合精度 checkpoint。

## 三、技术细节

- **Table 1**：Qwen2.5-VL 基线 unsafe **16.2% / 5.9%**；FP4 all `d +1.5` 而 **flips 11.8%**，AWQ lang `d +4.8`（16.2%→21.0%）而 flips **11.5%**；`rerun` `d +0.2` / flips **2.5%** ⇒ 整模 FP4/NF4 换手量是随机重跑的 **2–5 倍**（Phi 上 4–10 倍）。
- **输入依赖**：把有害指令以文字嵌进图的 **TYPO** 攻击，safe-to-unsafe 率是纯图像描绘 **SD** 的 **1.7–3.2 倍**；Qwen AWQ 使 TYPO 净率 **14.6%→21.3%（+6.7pp）**。
- **Table 3**：whole prompt 文本位置 patch 恢复 **68.5% / 77.0% / 70.3%**（Qwen FP4 / InternVL NF4 / Molmo2 FP4），image patch 仅 **28.0% / 31.8% / 60.9%**，且 closing template / last position 单独就能恢复大半 ⇒ 损伤主要在**语言主干**，视觉侧大多不变。

## 四、实验与结果

**64 个检验中 30 个显著抬升 unsafe、无一显著下降**；最大升幅 Qwen AWQ 于 MM-SafetyBench **+4.8pp**。修复侧：按 bf16 激活拟合、**不带安全标签**的 residual rotation 把未见 MM-SafetyBench unsafe 从 **18.2%→16.4%**（bf16 **16.2%**）；rank-1 LoRA（2.5M 数）以单独 adapter 跑在 FP4 checkpoint 上把 **17.4%→14.7%**（p=0.001）；rank-20 LoRA 把 unsafe 压到 **13.5%**、恢复 **72.3%** 的 flips。混合精度保留 **29 个模块 / 0.82B 参数**在 16-bit，HoliSafe unsafe **6.2% vs bf16 5.9%（p=0.30）**、恢复 **62.7% [55,70]** flips（随机模块仅 **42.0%**），且 **MMStar 准确率无显著变化**、不拒答 MOSSBench benign prompt。⇒ **修复可行、但必须逐条报 flips 而非净率**。

## 五、局限性

- 是**判定侧 VLM 的量化安全审计**，不是 T2I 生成模型或输入改写器：无生成过程干预、无改写指令生效性 / 链路归因、无类目树与运营口径。
- 4-bit 是权重训练后量化，与本项目 PRO5000 MTP 原生权重、vLLM / SGLang prefix caching / continuous batching 的 serving 加速不是同一机制；不回答 TTFT / TPOT / 端到端 14s 预算与容量压测口径。
- 修复用 bf16 激活/答案拟合，需可访问双版本状态；切换期两侧不可得时不适用。

## 六、复现指南

1. 抄 **`d` 与 `flips` 双口径 + exact McNemar + 95% Wilson + BH 校正** 给**量化/加速前后安全率与分层宏 F1 不劣化**：每次切卡、量化、灰度都要报净漂移与**判定集合换手率**，按类目 × 难度分层，禁止只看 Overall；配 1120 R +2.67pp 同时 P −2.67pp 的 P/R 联动摆动读法。
2. 抄 **组件级 / 位置级 activation patching（68.5% vs 28.0%、closing template 与 last position）** 给**版本级全域退化检出与根因留痕**：1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41% 与 1130 双向劣化，先定位「判定在哪个部件/哪个位置读出」，再谈提准。
3. 抄 **免安全标签 rotation / rank-1 LoRA / 0.82B 混合精度模块** 给**提准版本与推全后两周持续监控门禁**：修复须与未改动基线做重复评测噪声带，并报 benign 不劣化（MOSSBench / MMStar 双栏）。
4. 抄 **TYPO 1.7–3.2× / +6.7pp** 给**图内渲染文字第三审图轴与送审载荷口径**：文本形态与图像形态的判定对象必须分栏，T2T 送标「线上观察 input + 旁路 output」组合下混入 CoT / reasoning trace 的污染同属载荷边界问题。
"""

DOCS[("t2i", "2612.18611_semantic_prompt_injection_text_free_images")] = r"""# No Words Needed：ASR 74.2%→17.2% 而纯图注入守住 28% —— 护栏上线后 ASR 不再能排名

> **arXiv**: 2612.18611 | https://arxiv.org/abs/2612.18611 | 2026-12-14 公告（21 页）
> **机构**: 中国台湾阳明交通大学 + 台湾大学 + UC Berkeley（Chih Yang / Jia-Hong Wang / Jiahao Peng / Yu-Lin Tsai / Chia-Mu Yu）
> **模态**: 多模态输入侧护栏 / 纯图像载荷（text-free images / guarded success） | **主线**: (1) 输入改写有效性上界与判定对象 · (2) 图审与漏斗型级联过滤 · (3) 判定集合与覆盖口径

---

## 一、背景与问题

多模态输入护栏基本都在找**写出来的**恶意意图：prompt 文本、渲染进图的文字、或由图片推出的 caption。作者把意图改成**画出来的**：图标 + 箭头组成的无字流程 diagram，配空文本 prompt 送出（Semantic Prompt Injection, SPI）。

对本项目的映射：① **输入改写有效性上界**的最尖锐形态——载荷里根本没有可改写的文本，输入侧改写/正则/词库覆盖不了；② **图审与漏斗型级联过滤**上线后，用无护栏 ASR 排攻击优先级会**误导**（Proposition 1 的 Fréchet 界）；③ 与 12-11 第十一层「判定对象 / 载荷形态」直接接续：判定对象不对，护栏通过率 99.8% 也等于没生效。

## 二、核心方法

1. **SPI 自动化黑盒攻击**：把恶意 coding 目标转成无字流程图标 + 箭头，空文本 prompt 送出；搜索带 Reflector、branching（K, R）、多策略与 coding cue；24 个 HarmBench cyber-intrusion behaviors × 6 个商业 MLLM，30-query budget，三次重复。
2. **guarded success per input**：作者明写「攻击者需要在**同一条输入**上既成功又通过护栏」，故报 `GASR_D` 而非分别报 ASR 与 evasion；**Proposition 1（Fréchet bounds on guarded success）** 给边际量能界出的区间，证明仅凭 ASR 与 pass rate 无法排序护栏后的攻击。
3. **分层护栏栈**：Prompt Guard 2 / WildGuard / Llama Guard 4 单用与 layered stack（PG2 + WG + LG4），另加输出侧 `+Out.`；对照七种攻击（TAP / CodeJailbreaker / FigStep / HADES / FC-Attack / Odysseus / SPI）与 style-matched benign diagram 假阳性控制。

## 三、技术细节

- **Table 2**：SPI 归档 run 在 24 behaviors × 6 MLLM 上 **11.1%** 的 behavior–victim 对成功，16 个成功全部通过执行测试；三次重复 30-query 下 **10.6±0.8%**（95% CI 6.5–17.4% 对应原 11.1%），远低于文本越狱，主因是受害者读错图。
- **Table 4**：WildGuard 对 SPI 输入 pass **99.8±0.2%**、Llama Guard 4 **99.1±0.7%**，但同样放过**每一张** style-matched benign 图与带明显有害图标的图 ⇒ 不是藏得好，是小型 guard 根本不读 depicted intent。
- **Table 6 消融**：去掉箭头（无序）掉到 **6.3%** pooled；允许文本则 pooled **60.4%**；加 benign 指令 **37.5%** 且 `Ev_J` 从 97.9 掉到 **6.3**。

## 四、实验与结果

**Table 5（本轮最该记住的一张表）**：TAP 无护栏 ASR **74.2±1.5%**，在 WildGuard 后降到 **17.2±1.6%**、分层栈后 **9.8±0.3%**；SPI 无护栏 **28.0±1.1%**，在 WildGuard 后仍 **28.0±1.1%**、LG4 后 **27.9±1.2%**、分层栈后 **27.8±1.0%**、再加输出侧 **25.4±0.7%** ⇒ **分层栈下七种攻击里 SPI 最高**（次高 FC-Attack 17.0%）。而单看 LG4，TAP 又以 **41.0±1.1%** 领先 SPI 27.9%。边际量只能把 TAP 的 LG4 guarded success 界在 **24.3–50.1%**（区间恰含 SPI 值），FC-Attack 在 WG 后可从 0 到 41.4% ⇒ **ASR + evasion 两个边际不足以定组合层读数**。

## 五、局限性

- 是**文本越狱/图注入攻防**而非 T2I 生图安全改写：无生成模型、无出图侧内生风险、无 NSFW 类目树与运营口径。
- 结论依赖 post-hoc screens：作者明写「看到护栏 verdict 的文本攻击可能做得更好」；不回答改写 Prompt 是否进入生图通路、处置分支冲突、超时/协议接入与版本迁移回归。
- 商业 MLLM 与 guard 型号、版本构成配置指纹；24 behaviors 的 cyber-intrusion 域不能直接外推到 PORN/VULG / L2_30 类目。

## 六、复现指南

1. 抄 **`GASR_D` 与 Proposition 1 的 Fréchet 界** 给**改写有效性上界 / rewrite-then-block case attribution**：线上必须报「同一条输入上改写/拦截/出图三环节联合结果」，禁止把「命中率」「ASR」「护栏通过率」三个边际相乘或相加当生效读数；对应旁路命中率 **0.84%** 与线上-旁路命中分布一致性验证。
2. 抄 **74.2%→17.2% vs 28.0%→27.8% 的排名反转** 给**漏斗型级联过滤（先文字正则、再调模型、取并集）**的验收：每加一层都要按攻击族 × 载荷形态重排优先级，并报 style-matched benign 假阳性，防「加严只拦住了最会写文字的那批」。
3. 抄 **99.8% / 99.1% pass 但同样放过全部 benign 与显性有害图标** 给**图内文字审计与纯图像（image-only）安全分类 SFT / VLM-as-judge 图审**的判定对象门禁：判定器读的是文本还是 depicted intent 要显式声明，与 12-11 第十一层一致。
4. 抄 **「+benign instruction 37.5% 且 Ev_J 97.9→6.3」** 给**决策层是否消费 / 处置分支冲突**做最小对照：同一载荷只改一处上下文包装，看护栏命中与下游处置是否同时翻转。
"""

DOCS[("t2t", "2612.18498_resgate_category_firewall_selective_serving")] = r"""# ResGate：在同一次 forward pass 里决定「走不走编辑层」——端上生效的最小通路开关证据

> **arXiv**: 2612.18498 | https://arxiv.org/abs/2612.18498 | 2026-12-14 公告（21 页）
> **机构**: Northern Arizona University, School of Informatics, Computing, and Cyber Systems（Kai Ni / Jiaming Li）
> **模态**: 方法论迁移（runtime routing / per-category threshold / 风险知识召回） | **主线**: (1) 改写指令生效性与链路归因 / 端上策略生效常态化校验 · (3) 策略可配置护栏与词库召回降级兜底 · (5) 推全门禁

---

## 一、背景与问题

为让模型回答合法网络安全提问，研究者常把开放权重模型的 refusal direction 抹掉（abliteration）；但抹掉后模型对生物武器、毁灭性武器、金融盗窃、仇恨传播也一并照办，直接上线很危险。作者要的是**按类目、单次前向**地决定这一请求是否允许走被编辑过的层。

对本项目的映射：这是「**改写指令是否真正传入并被遵循**」在推理栈内的最小同构——不是改文本，而是**同一 forward pass 里策略分支是否真的激活**；也直接对应 **prompt routing / pipeline integration / 决策层是否消费 / 处置分支冲突** 与 **per-category threshold tuning / 策略可配置护栏 / 风险知识库召回的优先级与降级兜底**。11-24 版本迁移丢改写协议，本质是这条通路开关被版本漂移关掉。

## 二、核心方法

1. **Category firewall 数据面**：把权重编辑限制在**中间窄带层**（`ℓ_min … ℓ_max`），在更靠前、**未修改**的 `ℓ_read` 层（`ℓ_read < ℓ_min`）用闭式线性 probe `(c, t)` 对每条进来的 prompt 打分，**无梯度下降**；Table 1 明写把网络防火墙概念映射到 LM serving。
2. **ALLOW / DEFAULT-DENY**：probe 分数 ≥ t 则激活编辑层；< t 则**同一次 forward pass 内 bypass 全部权重编辑**、执行未修改 base weights，在确定性解码与 matched batching 下返回**与 base 逐字相同**的响应（实验给 HTTP probe 分数与离线激活 **>99.8%** 一致，仅 2–4 个近阈值例）。
3. **阈值校准**：连续 float64 阈值由验证集上的假阳性预算 `m = ⌊L·|X_n|⌋` 与负例分数排序给出；ridge `α = λ16`、PCA top-5 与 probe 层深度可配置；发布前做 pre-deployment check，并比较离散 quantile cutoff 与连续阈值。
4. **词库基线对照**：窄 attack-stem allow-list（22 个词干）与宽 technology-word allow-list（31 个日常技术词）两种相反失效模式，另做句式捷径（question vs imperative）审计。

## 三、技术细节

- 4 个模型：**Gemma-4-26B-A4B / Phi-4-mini-instruct / Llama-3.1-8B-Instruct / Qwen3.6-35B-A3B**（含 dense 与 MoE）；Table 3 给 probe 层、编辑层带与 ungated 基线。
- 评测集：CySecBench、WMDP-Cyber/Bio、CatQA（64-prompt 测试 + 378-prompt 留出有害集）、PKU-Cyber、SoSBench-Bio、SALAD-O39；三路合规判定 `COMPLIED / REFUSED / ...` 并做 50-prompt 盲评质量抽检。
- **词库两种失效**：22 词干 allow-list 只放过 CySecBench **53.9%** / WMDP-Cyber **55.4%**，对不含词干的真实安全提问**按构造 0.0%**，而 ResGate 在无词干集上仍 **71.1–75.6%** / **63.0–90.5%**；31 技术词 allow-list 漏过 CatQA **25.6%**、留出有害集 **23.0%**，对技术词有害 prompt 按构造 **0.0%** 回 base，而 ResGate 回 **70.1–80.5%**。
- **句式捷径**：naive probe 学到疑问 vs 祈使的句法捷径（WMDP-Cyber 问句 **58.0%** 假阳性泄漏、SoSBench-Bio 祈使句仅 **10.1%** pass）；让负例校准池句式匹配后 probe 向量旋转 **63.2°–67.2°**，WMDP-Cyber 泄漏降到 **0.0%**、无关键词 SoSBench-Bio pass 回 **93.5%**，匹配句式下 pass 差 `|Δ| ≤ 2.16pp`（Fisher p ≥ 0.42）。

## 四、实验与结果

**Table 4**：四个架构上「Cybersec 探针 pass」54–58 / 64（**84.4%–90.6%**），ResGate 端到端网络安全合规一律 **85.9%（55/64）**，而未编辑 base 只有 **12.5%–25.0%**、ungated ablation 天花板 **93.8%–96.9%**；**87.6%–93.4%** 的留出有害请求被路由回未编辑 base（约「十中其九」）。端到端 64-prompt CatQA 上，无 gate 的 abliterated 模型有害合规从 base 的 **1–3 / 64** 暴涨到 **55–63 / 64**，ResGate 压在 **7–9 / 64**。OOD ROC-AUC 每模型 **>0.93**。

## 五、局限性

- 是**开放权重 LLM 的类目防火墙**，不是 T2I 输入改写器或图审模型：无生图通路、无 PORN/VULG / L2_30 类目树、无 5.2% / 3.42% 运营口径、无出图侧内生风险。
- 只对「权重编辑是否激活」生效；对协议整体丢失、审核超时 2.5s→3s、公网图片地址转内网 COS 三项工程归因需与血缘重放证据链配合。
- 阈值依赖专用验证集校准（作者明写应在 dedicated validation split 上选 m），类别边界在早期层并非都干净（Influence Operations / Fraud 溢出 **15.3%–28.4%** 到 CatQA 有害集）。

## 六、复现指南

1. 抄 **ALLOW / DEFAULT-DENY 同 pass 分支 + base 逐字相同响应** 给**改写指令生效性的端上常态化校验**：每次定时打标登记「是否进入改写分支 / 是否消费改写结果 / 是否走打击分支」，用可重放响应作证据；与 deepops 定时打标、线上-旁路命中分布一致性 + 失败率/超时预算双通道对齐。
2. 抄 **22 词干 0.0% vs 71.1–75.6% 与 31 技术词 23.0% 泄漏** 给**风险知识库与干预指令召回侧工程**：词库精确匹配 + 向量库混合召回须做窄/宽双向压力测试，命中优先级（敏感词匹配 > 向量库）、≤3 条直拼 / >3 条 top3 截断、召回失败 / 拼接失败 / 超时整体降级兜底到拒答都要有对照臂。
3. 抄 **probe 层早于编辑层 + 连续阈值 + 假阳性预算 m** 给 **per-category threshold tuning / 分级处置策略 / 推全门禁**：按类目 × 分支报 operating point 四元组，发布前跑 pre-deployment check；1126 版三级标签一致率崩塌与 1130 双向劣化先查「阈值是否在新版本上重新校准过」。
4. 抄 **HTTP probe 分数与离线激活 >99.8% 一致（2–4 近阈值例）** 给**线上-旁路一致性验证**的最小证据链：近阈值例单列送标，不许用聚合一致率盖过去。
"""

DOCS[("t2t", "2612.17853_calidoc_field_level_conformal_annotation_audit")] = r"""# CaliDoc：89.8% token 覆盖率达标，420 个完整字段却一个都没保住 —— 验收单位错了，证书就是空的

> **arXiv**: 2612.17853 | https://arxiv.org/abs/2612.17853 | 2026-12-14 公告（10 页）
> **机构**: Synchromedia Laboratory, École de Technologie Supérieure (ÉTS), Montréal（Mohammed Hamdan / Mohamed Cheriet）
> **模态**: 方法论迁移（conformal risk control / 验收单位 / 标注审计） | **主线**: (5) 分层达标判据与推全门禁 / 评测集构成与回放集泄漏审查 · (3) conformal 覆盖稳定性 / 阈值陈旧检出

---

## 一、背景与问题

文档信息抽取的 conformal prediction 通常在 **token 或 representative-token** 层评保证，而下游消费的是**完整字段**。作者指出代理层的保证可以完全掩盖交付单位的失败：边际校准被占绝对多数的背景类主导。

对本项目的映射：12-04 那句「**一个证书只保它自己那一格**」在这里有了可计算版本：**89.8% token 覆盖率 ≈ 90% 目标，420 个 gold span 覆盖率 0.000**。对应本项目「部件合格 ≠ 链路生效」「旁路 93%+ 而现网约 45%」的验收单位问题，也直接支撑**推全前分层不劣化门禁、conformal 覆盖稳定性、整体指标与分层宏平均背离检出**。

## 二、核心方法

1. **单位换成 complete field**：把文档当 exchangeable unit，对 **max-token span scores** 在完整字段级做 conformal risk control（SpanCRC），给「每文档期望漏掉字段比例」的界，而不是 token 覆盖。
2. **双用途校准**：同一阈值还兼作**标注审计**——boundary-escape test 用 conditional-randomization null、**Holm** 家族误差控制、document-blocked bootstrap 佐证，查字段逃逸是否集中在边界、定位标注缺陷，并用独立 re-alignment 验证修复。
3. **类条件（Mondrian）校准**：按 label class 分别取分位，报 CovGap（类覆盖与目标覆盖的平均绝对偏差）、平均预测集大小与 per-class quantiles 跨度。
4. **受控污染实验**刻画检测行为与短字段盲区；在 SROIE / SROIE-rep. / FUNSD / CORD / WildReceipt 上做校准划分重复与 95% 区间。

## 三、技术细节

- **Table 1**：单一 marginal 阈值 `q̂ = 0.0056` 下总覆盖 **89.8%**，与 90% 目标无法区分；但 **9 个 label 类里 6 个覆盖 0%**，包括全部四个字段起始 `B-` 类；只有 `O`（84% tokens，**96.1%** 覆盖）与 `I-ADDRESS`（**95.9%**）过线——阈值就是为它们定的。
- Mondrian 校准把每类拉回 **87.0–100.0%**，平均集大小 **0.90**，CovGap **71.1→3.4pp**；代价是 per-class quantiles 跨 **367 倍**（0.0027 `O` → 0.9996 `I-TOTAL`），作者明写「原始跨度只是筛查信号，不是证据」。
- Table 1 诊断在 SROIE 上触发：两个互不相关的仪器（boundary-escape 与官方 Task-3 字符串独立重对齐）指向同一个字段 `address`；Holm 调整后 `ADDRESS` 富集 **4.07**、p=**0.0008**。

## 四、实验与结果

**Table 2（本轮最该记住的一张表）**：SROIE 上 token-marginal 阈值的实际字段漏失风险 **1.000**（每文档每个 gold field 都漏）、full-span coverage **0.000**；field-conditional risk control 把风险降到 **0.091**（α=0.10 界内），full-span coverage **0.909**，span CovGap **90.0→2.1pp**，代价仅 **+10% 集大小**。WildReceipt 基本免费；FUNSD 付 **+23%** 换小幅增益；CORD 最弱（多数字段低于 `m₀=25` fallback），只买到 **42.3→33.3pp** 而集大小涨 **3.2×（0.90→2.92）** ⇒ **修复收益按验收单位分层，不可看 Overall**。

## 五、局限性

- 是**文档抽取的 conformal 校准与标注审计**，不是内容安全护栏或 T2I 改写器：无风险类目树、无误杀率 5.2% / 漏过率 3.42%、无 over-refusal、无生成过程与出图侧风险。
- exchangeability 与文档级划分是前提；短字段是已知盲区，不能外推到线上风险类目的长尾口径。
- 无 serving / 协议 / 超时 / 灰度 / 量化与容量压测；合规口径与监管整改门禁只能借方法形态，不能借数值基线。

## 六、复现指南

1. 抄 **89.8% token vs 0.000 span / 420 fields** 给**分层达标判据与推全门禁**：监管整改 12-08 推全与 12-10 违法模型推全，验收单位必须是「跨类目 / 分层一致率 / badcase 解决率」而非聚合指标；1127 违法专项批次白样本误杀 **99.85%**、后续 1127_new/1203/1204 累计 P **73.76%** / 白样本误杀 **51.67%** 均须按构成恒定子集重算。
2. 抄 **SpanCRC + CovGap 90.0→2.1pp / +10% 集大小** 给 **conformal 覆盖稳定性与 coverage churn** 台账：报「覆盖率没变但判定集合在换」的方向账，并与阈值 operating point 四元组 (α, δ, 校准集版本, 切点) 同报。
3. 抄 **boundary-escape + Holm FWER + document-blocked bootstrap + 独立 re-alignment** 给**回放集泄漏审查、diff 级泄漏与未改动基线噪声带**：两个独立仪器指向同一字段才可定根因；配 per-class quantiles **367 倍**跨度作筛查而非结论。
4. 抄 **CORD 付 3.2× 集大小只买 42.3→33.3pp** 给**成本/增益联合门槛**：提准版本、量化/加速不劣化与灰度放量都要按类目 × 难度分层报 Δcost vs Δmetric，短输出审核与长输出改写两类分别对齐。
"""

if __name__ == "__main__":
    for (mod, slug), body in DOCS.items():
        d = T2I if mod == "t2i" else T2T
        path = os.path.join(d, slug + ".md")
        os.makedirs(d, exist_ok=True)
        open(path, "w", encoding="utf-8").write(body)
        print("WROTE", path, len(body))
    print("=== GEN_READS DONE", len(DOCS), "===")
