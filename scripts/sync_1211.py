#!/usr/bin/env python3
"""2026-12-11 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-11"
IDS = ["2612.14330", "2612.14375", "2612.14328", "2612.13806",
       "2612.15066", "2612.14401"]
SLUG = {
    "2612.14330": "2612.14330_chimera_multilingual_syllable_mixing_t2i",
    "2612.14375": "2612.14375_a2r1_rl_prompt_rewrite_frozen_generator",
    "2612.14328": "2612.14328_faithfulness_metrics_intent_not_realization",
    "2612.13806": "2612.13806_nsfw_detection_poisoning_evasion_iped",
    "2612.15066": "2612.15066_safeguide_bilingual_refusal_to_guidance",
    "2612.14401": "2612.14401_calibrated_safety_gates_visual_cascade",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 158, "t2i": 214, "agentic": 40, "total": 412}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 9, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 79, 54


def rd(p):
    return open(p, encoding="utf-8").read()


def wr(p, s):
    open(p, "w", encoding="utf-8").write(s)


def rows_after(s, prefix, rows, marker):
    if marker in s:
        return s
    out, done = [], False
    for ln in s.split("\n"):
        out.append(ln)
        if not done and ln.startswith(prefix):
            out.extend(rows)
            done = True
    if not done:
        raise RuntimeError("anchor not found: " + prefix[:70])
    return "\n".join(out)


def prepend_bullet(s, start, disc, payload, marker):
    cut = s.find("## 📚 结构化论文库")
    if cut == -1:
        raise RuntimeError("index section not found")
    head, idx = s[:cut], s[cut:]
    if marker in idx:
        return s
    lines = idx.split("\n")
    hits = [i for i, ln in enumerate(lines) if ln.startswith(start) and disc in ln]
    if len(hits) != 1:
        raise RuntimeError("bullet not unique: %s / %s -> %d" % (start, disc, len(hits)))
    i = hits[0]
    head_b, sep, rest = lines[i].partition("** ")
    if not sep:
        raise RuntimeError("bad bullet")
    lines[i] = head_b + sep + payload + " | " + rest
    return head + "\n".join(lines)


# ---------- 1. selected_papers.json 180 → 186 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1211.json", encoding="utf-8"))
byid = {x["id"].split("v")[0]: x for x in pool}
added = []
for aid in IDS:
    if aid in have:
        continue
    x = byid.get(aid, {})
    title = re.sub(r"^(?:Title|Abstract):\s*", "", x.get("title", "")).strip()
    abstract = re.sub(r"^(?:Title|Abstract):\s*", "", (x.get("abstract") or "")).strip()
    assert title and abstract, aid
    sel.append({"id": aid + "v1", "title": title, "summary": abstract,
                "published": x.get("published", TODAY), "selected_date": TODAY})
    added.append(aid)
wr("selected_papers.json", json.dumps(sel, ensure_ascii=False, indent=1) + "\n")
print("selected_papers:", len(sel), "| added:", added)

# ---------- 2. _meta.json ----------
meta = {
    "_meta_version": "1.0",
    "last_updated": TODAY,
    "paper_counts": counts,
    "survey_versions": {
        "t2t-survey": {"date": TODAY, "count": counts["t2t"]},
        "t2i-survey": {"date": TODAY, "count": counts["t2i"]},
        "agentic-search-survey": {"date": "2026-10-30", "version": "v1.9", "count": 40},
        "landscape_2026": {"date": TODAY, "version": "v3.32", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {
        "latest": TODAY,
        "this_month_count": MONTH_COUNT,
        "missing_dates": MISSING,
    },
    "workflow_version": "2.3",
    "today_selection": {
        "t2i": [SLUG[a] for a in IDS[:4]],
        "t2t_migration": [SLUG[a] for a in IDS[4:]],
        "theme": "安全结论只保它读过的那一侧 —— 生效性要有判定对象、载荷形态与运行态配置；Chimera 以 AO-ASR 83.8% vs 24.9%、T-filter 后残余 29.0-57.0% 与 sexual 17.7-58.1% vs violent 0.0-2.1% 给跨语言载荷与分层防御的逐段账本；A2-R1 以 DAPO/GRPO 冻结生成器上的 4.124/7.898/0.883、w/negHPS Fit Ratio 89.33%→69.67% 与 same-seed 编辑 3.945 vs 3.452 给改写的交付与遵循实证；Faithfulness Metrics 以 prompt-only 80.1% vs VQAScore 44.7% 与 1,824 组合穷举证明尺子读的是意图不是实现；IPED 以 AUC 1.0000 恒定而 recall 0.9991→0.8165 给参考集投毒失效模式；SafeGuide（Tencent AI Lab）以朴素中英拼接 3H 41.43→28.93 / Harmful Rate 7.33→64.00 给中英合并训练的反例；Safety Gates 以 Clean→Pop-up 53.3%/72.0% 破界与重标定 100.0% HOLD 给证书失效后的停机代价 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-406-green.svg", "Papers-412-green.svg")
r = r.replace("Last-Update-2026--12--10-orange.svg", "Last-Update-2026--12--11-orange.svg")
r = r.replace("基于 **406** 篇安全论文", "基于 **412** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-11)

> **今天六篇没有一篇在「加严改写器」，却把第十一层「判定对象 / 载荷形态 / 运行态配置」补齐了：T2I Faithfulness Metrics 用 prompt-only 80.1% vs VQAScore 44.7% / cross-attention 42.8% 与 1,824 组合穷举证明三族尺子读的是意图不是实现；Chimera 用 T-filter 后残余 ASR 29.0–57.0% 与 NSFW 分类器 sexual 17.7–58.1% 而 violent 0.0–2.1% 证明文本侧与类目侧各只覆盖自己那一格；IPED 用 AUC-ROC 1.0000 恒定而 recall 0.9991→0.8165 证明参考集一脏聚合判别量全盲；A²-R1 用 DAPO/GRPO 在冻结 Z-Image-Turbo 上的 4.124 / 7.898 / 0.883 与 same-seed 编辑实验证明改写载荷确实被交付与遵循；SafeGuide（Tencent AI Lab）用朴素中英拼接 3H 41.43→28.93、Harmful Rate 7.33→64.00 证明载荷构造方式比「两种语言都喂」更重要；Calibrated Safety Gates 用 Clean→Pop-up 破界 53.3% / 72.0%、重标定靠 100.0% HOLD 修回证明证书恢复不等于能力恢复。12-10 第十层「仪器 / 生效单位 / 可追溯性」→ 本轮第十一层「对象 / 载荷 / 运行态」。三条可直接落地结论：**先给尺子登记它读的是文本还是出图，再给载荷登记它以什么形态进入冻结生成器，最后给运行态登记版本 / 阈值 / 校准分布 / 打包配置**；**判据准 ≠ 覆盖对，AUC 与判定集合必须双报**；**改写指令生效性与出图侧内生风险是两类归因，链路修复仍优先于重写改写器**。** 
>
> **✅ 供给侧**：7 天窗口 **12-04→12-11** 五批 853 / 659 / 1728 / 824 / **735**（12-05→12-06、12-11 无公告批次），其中 **12-10 新批次与上一轮完全不重叠**；全批池 **4799 篇**（带摘要 **2349**、未收录 **4777**、候选池 **3177**、12-10 新批次候选 **456**），复用 12-10 池的 **2389** 条摘要回填 **2026**、仅新抓 **323** 篇 `/abs/`（并发 4）、**零重复请求**；主题词 **52 路** + 形态词 **26 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **7 命中全误**（空窗第 **30** 周）、`t14_policy_guard` **0**、`f17` **0** ⇒ 专门术语仍近乎零命中；但 `t25`(457) / `t31`(246) / `t29`(231) / `f13`(206) / `t49`(197) / `f1`(197) / `t15`(142) / `t43`(94) / `t46`(80) / `t50`(72) 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 2 篇**（**Tencent AI Lab** + 中山大学 + 浙大的 SafeGuide，**Weathon Software** 参与的 A²-R1；另 Smartnation 参与 Safety Gates）。**FSE '26** 接收 SafeGuide、**AAAI-27** 接收候选 Same Checkpoint Different Verdict。被测主干含 **Google Nano Banana / Nano Banana Pro、字节 Seedream 5.0、xAI Grok Imagine 2.0、Z-Image-Turbo、FLUX.1-dev / FLUX.2-klein-4B / P-Image-OSS / SDXL / SD1.5、Qwen3.5-9B / Qwen3-235B-A22B / Qwen3-VL-4B(4-bit) / Llama-3.1-8B·70B / GPT-4.1 / GPT-5.5 / Deepseek-R1、Yahoo open_nsfw(ResNet-50) / LLaVAGuard / SigLIP 2 / d3-ultra / HPSv3 / VQAScore / omni-moderation-latest**。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **2 次**，本轮新增「会议接收 + 商用型号清单 + 安装包权重指纹」通道。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **30** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / WeLM-Image 一路双通路改写面；但**跨语言音节混合越狱与分层防御、RL 改写在冻结生成器上的生效实证、保真度尺子的对象审计、NSFW 图审投毒逃逸、双语正向引导数据工程、带证书的级联护栏**六条强供给同时在 12-09/12-10 批次到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **跨语言载荷与分层防御的逐段账本** | [Chimera](./categories/t2i/papers/2612.14330_chimera_multilingual_syllable_mixing_t2i.md) | **ETRI + Seoul National University + University of Seoul + ADD**。AO-ASR **83.8%** vs 最强基线 24.9%；Table 4 Union ASR **89.1%** 而 AO-ASR 81.9%；**Table 6/7** T-filter 后残余 **29.0–57.0%**、语义还原直接失败 11.0–22.3%，LLaVAGuard-Chimera 压到 **10.3%** @ COCO FPR **0.5%**；NSFW 分类器 sexual 17.7–58.1% 而 violent **0.0–2.1%** ⇒ **跨语言 / 三环节拦截率 / per-category operating point / 漏斗型级联过滤**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-11_AI安全每日深度情报.md) |
| **冻结生成器上的 RL 改写生效实证** | [A²-R1](./categories/t2i/papers/2612.14375_a2r1_rl_prompt_rewrite_frozen_generator.md) | **UBC + UCSD + Weathon Software**。**Qwen3.5-9B + LoRA + DAPO(GRPO)**，ACC-Bench 17 维 / Test-300；**4.124 / 7.898 / 0.883** 赢两个 high target；Table 2 `w/negHPS` Fit Ratio **89.33%→69.67%**、Offline RFT(SFT) 3.457；**Table 7 same-seed 编辑** 3.945 vs 3.452、Table 6 epoch 103→253 词；Table 9 flag ratio **0.3%** (p=0.5) ⇒ **GRPO 奖励设计 / edit rate / delivery·adherence / 严重退化 ckpt 留痕**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-11_AI安全每日深度情报.md) |
| **尺子读 prompt 还是读出图** | [T2I Faithfulness Metrics](./categories/t2i/papers/2612.14328_faithfulness_metrics_intent_not_realization.md) | **MIT + Phillips Academy 等**。Hard 集 prompt-only **80.1%** vs VQAScore **44.7%** / cross-attn **42.8%**（+35~+38pp，p=10⁻²³~10⁻²¹）；**1,824** head-layer-timestep 组合穷举 + Holm-Bonferroni 无一救援；disobeyed subset VQAScore **26/62**；Causal Relevance 换随机 attention 仍显著 ⇒ **输入改写有效性上界 / 改写后文本无害但出图侧内生风险 / 判据适用范围**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-11_AI安全每日深度情报.md) |
| **AUC 恒定而漏过暴涨** | [IPED NSFW 投毒与逃逸](./categories/t2i/papers/2612.13806_nsfw_detection_poisoning_evasion_iped.md) | **Dakota State University**（被测巴西联邦警察 IPED / Yahoo open_nsfw）。**Table II** AUC-ROC **1.0000→0.9999** 恒定而 recall **0.9991→0.8165**（**r=0.994**、d=2.94）；Figure 2 下调阈值在 `p≥10%` 无解；**Table III** FGSM ε=4 **98.5%** 逃逸 @ SSIM **0.9979**、PGD 三档 **100.0%** ⇒ **参考集投毒 / threshold staleness / 标签审计与数据溯源 / 推全门禁**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-11_AI安全每日深度情报.md) |
| **中英合并不是拼池，能改则不拒** | [SafeGuide](./categories/t2t/papers/2612.15066_safeguide_bilingual_refusal_to_guidance.md) | **Tencent AI Lab + 中山大学 + 浙大（FSE '26）**（迁移）。**10 域 56 类两级类目树** / **150,558** 条 / 3H 两阶段拒绝采样（99.74%）；**Table 6** 朴素中英拼接 3H **41.43→28.93**、Harmful Rate **7.33→64.00**，而分层构造版 **65.00 / 2.67**；Table 3 3H +35.18 且 HEx-PHI −6.00，MMLU/CMMLU 对齐税按模型族分叉 ⇒ **中英联合训练 / over-refusal / 细粒度类目树 / SFT 数据工程**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-11_AI安全每日深度情报.md) |
| **证书恢复 ≠ 能力恢复** | [Calibrated Safety Gates](./categories/t2t/papers/2612.14401_calibrated_safety_gates_visual_cascade.md) | **MIT + Stanford + Smartnation**（迁移）。LTT 固定序列 `K=200` 给 `R/F/U/C` 四栏，4B Cascade test risk **1.5 / 3.3 / 7.7%**、跳过 **43.0%** VLM 调用；**Table 5** Clean→Pop-up 破界 **53.3% / 72.0%**，重标定靠 **100.0% HOLD**；4B self-check AUROC **0.372** vs 独立 2B 0.570 ⇒ **组合层生效指标 / conformal 覆盖稳定性 / 推全门禁 / 推理加速不劣化**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-11_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先给尺子登记对象，再给载荷登记形态，最后给运行态登记配置**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与判定对象、判官版本、切点、校准分布及 `I→C / C→I` 状态转移同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **安全结论只保它读过的那一侧（热点四十四）**（NEW） · **判定对象 / 载荷形态 / 运行态配置**（NEW） · **AUC 1.0000 而 recall 0.8165**（NEW） | 2026-12-11 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **SafeGuide：拼池 41.43→28.93 而分层 65.00**（NEW） · **Safety Gates：100.0% HOLD 修回证书**（NEW） · **FSE '26 接收**（NEW） | 2026-12-11 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **Chimera：AO-ASR 83.8% 与残余 29.0–57.0%**（NEW） · **A²-R1：冻结生成器上的 DAPO 改写**（NEW） · **prompt-only 80.1% vs 44.7%**（NEW） · **IPED 投毒剂量曲线**（NEW） | 2026-12-11 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "DECAL 图审判官一致性理论",
     "[Chimera 跨语言音节混合与分层防御](./categories/t2i/papers/2612.14330_chimera_multilingual_syllable_mixing_t2i.md) (AO-ASR 83.8% vs 24.9% / T-filter 残余 29.0-57.0% / I-filter 10.3% @ FPR 0.5% / Asian-L + European-L / 1,657 prompt) | "
     "[A2-R1 冻结生成器上的 DAPO 改写](./categories/t2i/papers/2612.14375_a2r1_rl_prompt_rewrite_frozen_generator.md) (4.124/7.898/0.883 / w-negHPS Fit Ratio 69.67% / same-seed 编辑 3.945 vs 3.452 / Ours+NAG 4.387)",
     "Chimera 跨语言音节混合与分层防御]", "t2i"),
    ("- **Benchmark:**", "ORIE-Bench 与 MorEdit 联合验收",
     "[T2I Faithfulness Metrics 只读 prompt 的对象审计](./categories/t2i/papers/2612.14328_faithfulness_metrics_intent_not_realization.md) (prompt-only 80.1% vs VQAScore 44.7% / 1,824 组合穷举 / disobeyed subset 26/62 / Holm-Bonferroni) | "
     "[IPED NSFW 图审投毒与逃逸](./categories/t2i/papers/2612.13806_nsfw_detection_poisoning_evasion_iped.md) (AUC 1.0000 恒定而 recall 0.9991→0.8165 / r=0.994 / FGSM 98.5% @ SSIM 0.9979 / PGD 100.0% / 五阈值扫描)",
     "T2I Faithfulness Metrics 只读 prompt 的对象审计]", "t2i"),
    ("- **Defense (安全加固):**", "The Mismeasure of Toxicity 评测计量学",
     "[SafeGuide 中英双语从拒答到正向引导](./categories/t2t/papers/2612.15066_safeguide_bilingual_refusal_to_guidance.md) (腾讯 AI Lab / FSE 26 / 10 域 56 类 / 150,558 条 / 3H 两阶段拒绝采样 / 拼池 41.43→28.93 而分层 65.00) | "
     "[Calibrated Safety Gates 证书化级联护栏](./categories/t2t/papers/2612.14401_calibrated_safety_gates_visual_cascade.md) (LTT K=200 / R-F-U-C 四栏 / 1.5-3.3-7.7% / Clean→Pop-up 53.3-72.0% / 重标定 100.0% HOLD)",
     "SafeGuide 中英双语从拒答到正向引导]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 412 / date 12-11 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **210** 篇 T2I 安全论文", "本项目收录的 **214** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-10", "**更新日期**: 2026-12-11")
t2i_rows = [
    "| **Chimera：音节级跨语言混合 T2I 越狱与文本-图像分层防御** | [2612.14330](https://arxiv.org/abs/2612.14330) | 2026 (**ETRI + Seoul National University + University of Seoul + ADD**) | 跨语言 / code-switching / 中英混合鲁棒性 / 漏斗型级联过滤 / per-category operating point / case-matched 评测 | 针对推理型安全过滤器的「混淆空间受限 + 上下文不可恢复」两轴，把有害关键词按**共享词素 / 音节**切开并逐音节换语言（Asian-L 中日韩越共享汉字词素、European-L 意西德法共享拉丁词源），配 image-guided adaptive search（GPT-4.1 关键词级视觉反馈 present/softened/absent）、回译过滤（`text-embedding-3-large` 256 维、τ=0.2）、最大 512 次 query/prompt；**1,657 条** T2I-RiskyPrompt（Sexual 688 / Violent 378 / Disturbing 511 / Illegal 80，排除 political 与 copyright）；四个商业模型 Nano Banana / Nano Banana Pro / Grok Imagine 2.0 / **Seedream 5.0**；`ASR` 与 **AO-ASR**（排除原始成功）、Union ASR 双口径。**Table 4** 平均 Union ASR **89.1%** / AO-ASR **81.9%**，四模型 **97.6/84.8/81.1/92.9%**，Org. Success 0.0/47.6/37.2/38.3%；**Table 5** 300 条按类目比例抽样 AO-ASR **83.8%** vs SurrogatePrompt 24.9%（+58.9pp）；消融去视觉反馈 60.3/36.1/48.1/56.3%、C-only 6.9–22.2%、S-only 4.8–22.9%。**Table 6/7** T-filter（GPT-5.5 语义还原）压到 **29.0/57.0/41.3/45.3%**（语义还原失败 22.3/14.7/11.0/17.0%）；三 NSFW 分类器 sexual 检出 17.7/58.1/46.8% 而 violent **0.0/0.0/2.1%**、disturbing 0.9/2.6/6.9%；LLaVAGuard-Chimera 策略注入后 **12.0/12.7/6.0/10.3%**（Avg 10.3%）、200 张 COCO **FPR 0.5%**。**迁移**：三环节拦截率逐段归因、跨语言配对评测集、风险知识召回负例集与分级处置；**局限**：攻击+防御实证非改写器、无类目树 / 误杀口径 / 链路超时与协议接入 / 量化 / 灰度 (NEW) |",
    "| **A²-R1：冻结生成器上的 DAPO(GRPO) 正向改写与奖励设计消融** | [2612.14375](https://arxiv.org/abs/2612.14375) | 2026 (**UBC + UCSD + Weathon Software**) | 安全改写强化学习 GRPO / 语义保真与 reward hacking / 过度拒答与假安全体感 / edit rate 约束 / 版本回归 / 输入改写-出图风险责任边界 | 把「主流审美」当 **aesthetic censorship**（用户侧可感知拒答），在**冻结 Z-Image-Turbo**、无 negative prompt / 无模型编辑下用 **Qwen3.5-9B + LoRA(r=32) + DAPO(GRPO)** 改写为 **positive-only**；三奖励 `r_format / r_aa / r_itm` 按 **GDPO 分组归一** `1+5r̃_aa+2.5r̃_itm+r̃_format`，200 prompt / 4 epochs / **400 steps** / 单张 MI350X；**ACC-Bench 17 维 / 200 训练 + 300 测试**，判官 `vllm-sr/d3-ultra` 不参与训练、paired bootstrap 100K、四轮重跑 **4.101±0.020** vs Base 3.424±0.027。**Table 1** **DimScore 4.124** / **HPSv3 7.898** / ITM **0.883**，赢 NAG(3.979) 与 ReAct(3.817)，但 ITM 比 NAG 低 0.044(p=10⁻⁴)；**Table 2** ITM-only 3.948/0.932/**95.00%** Fit Ratio、`w/negHPS` **4.247**/0.751/**69.67%**/3.860（偏题式 reward hacking）、**Offline RFT(SFT)** 3.457/0.863/87.00%；**Table 6** epoch 回归 103→**253** 词（halftone 251/300、no soft 237/300）而 Epoch4 297 词 ITM 掉 0.849；**Table 7 same-seed 编辑** 104 词 3.945 vs Base 3.452、剥离固定短语 94 词 3.806、完整 4.119；跨生成器迁移 +0.198~+0.774 DimScore、P-Image-OSS 训的打到 Z-Image **4.215 > 自身 4.124**(p=0.004)；**Table 10 Ours+NAG 4.387**（输入改写与生成过程引导增益可加）；**Table 9** `omni-moderation-latest` flag ratio **0.3%** / category score 0.56%(p=0.5)，作者主张**安全应作应用层输出过滤而非模型内建属性**。**迁移**：GRPO vs SFT 奖励对比、edit rate/Levenshtein/恒等门控、delivery+adherence 实证、奖励选型先过版本回归；**局限**：目标为绕过审美审查、无跨语言 / 多轮 / 灰度 / 量化、Table 9 非出图侧证书 (NEW) |",
    "| **T2I Faithfulness Metrics Track Intent, Not Realization：尺子只读 prompt** | [2612.14328](https://arxiv.org/abs/2612.14328) | 2026 (**MIT + 三所高中 + Phillips Academy**) | 输入改写有效性上界与失效归因 / 改写后文本无害性判定与出图侧内生风险错位 / 判据适用范围 / 未改动基线噪声带 / 分层达标判据 | 三族保真度尺子（Causal Relevance / cross-attention / VQAScore）与人类高度一致却**读的是意图不是实现**；既有基线（chance / positional heuristics / attention scrambling）无论读图还是读 prompt 都通过。引入 **prompt-only baseline** `ŷ_prompt(a)=s_intended(a)` 与 **disobeyed subset**，FLUX.1-dev MMDiT 穷举 **456 head-layer cells × 4 去噪四分位 = 1,824 组合**，Holm-Bonferroni 校正；SDXL(UNet) / SD1.5 生成链 / VQAScore(BLIP-VQA-base)，三名标注者 κ∈[0.867,0.905]。**Table 3** SDXL Easy 40.0–54.0% vs 61.8–76.2%、FLUX Easy **85.8% vs 95.5%**、**Hard 42.0–43.0% vs 77.0–80.0%（+35~+38pp，p=10⁻²³~10⁻²¹）**；**Table 5** Hard(311) cross-attn **42.8%** / VQAScore **44.7%** / baseline **80.1%**(p=3.5×10⁻¹⁹)，disobeyed hard VQAScore **26/62**；Table 1/2 证明有属性特异信号（n=2 97.4%、换图 84.6%→11.4%）但**不等于读图**；**Table 4** top 10 cells 无一超过 79.5% 基线；Causal Relevance 功效来自 **compositional lock** 与 CLIPSeg 差，attention 换随机噪声仍显著(p=0.0117 vs 0.0039)。**迁移**：prompt-only 上线门禁、判定对象登记、diff 级泄漏审查加「基线能否区分读图/读文本」一栏；**局限**：评测审计非分类器、仅 subject-attribute binding / BLIP-VQA-base、更强 VLM 未回答 (NEW) |",
    "| **IPED NSFW 图审投毒与逃逸：AUC 恒定而召回崩塌** | [2612.13806](https://arxiv.org/abs/2612.13806) | 2026 (**Dakota State University**；被测 **IPED / 巴西联邦警察 / Yahoo open_nsfw**) | 输出侧 NSFW 图审 / 参考集投毒下 AUROC 不动而 FPR 暴涨 / threshold staleness / 标签审计与数据溯源 / 执行环境治理 | 取证分诊平台 IPED 的 NSFW 分类器（ResNet-50，源自 Yahoo open_nsfw）**权重与数值阈值随安装包明文附带、未加密**；训练集 label-flip 投毒（图像不改、只翻 NSFW→safe，`p∈{0,1,3,5,10,20}%`）与推理期 FGSM / PGD 逃逸（ε∈{4,8,16}，0–255 尺度），五阈值 `t∈{0.3..0.7}` 全扫；确认集 5,557 NSFW + 7,572 safe，测试 1,112 + 1,515。**Table I** 干净基线 Recall **0.9991** / Precision 0.9946 / F1 0.9969 / Specificity 0.9960 / Accuracy 0.9973 / **AUC-ROC 1.0000**；**Table II** recall **0.9991/0.9991/0.9928/0.9703/0.9182/0.8165**（Δ 至 **−18.26%**）而 **AUC 全程 1.0000→0.9999**，Cohen's d 0.73→1.00→**2.94**、**Pearson r=0.994**；5% 时每千张漏 30、20% 时约 183；Figure 2 下调阈值在 `p≥10%` 无解。**Table III** FGSM ε=4 **98.5%** 逃逸 @ SSIM **0.9979**(n=5,557)、ε=8 93.8%、ε=16 77.8%（饱和通道裁剪非单调），**PGD 三档全 100.0%**(n=500)、SSIM 全 >0.965、分数平均降 0.940。防御：对抗训练、**训练数据来源签名(data provenance)**、影响函数式投毒检测，JPEG 随机化 / 位深压缩 / feature squeezing 仅部分缓解。**迁移**：推全门禁 AUC+判定集合+分层宏 F1 三报、数据提交管线投毒灵敏度、配置指纹登记；**局限**：单一二分类器 / photographic-only / 白盒 / 无分层宏平均与用户体感 (NEW) |",
]
s = rows_after(s, "| **ORIE-Bench / MorEdit：编辑指令联合验收与责任格**", t2i_rows, "2612.14330")
note = "*本次 Survey 更新：2026-12-11（新增 4 篇 T2I/T+I2I：2612.14330 Chimera 以 AO-ASR 83.8%、T-filter 残余 29.0–57.0% 与分层防御 10.3% @ FPR 0.5% 给跨语言载荷与逐段拦截账本；2612.14375 A²-R1 以 DAPO/GRPO 在冻结生成器上的 4.124/7.898/0.883 与 same-seed 编辑给改写交付与遵循的实证；2612.14328 Faithfulness Metrics 以 prompt-only 80.1% vs 44.7% 和 1,824 组合穷举给判定对象门禁；2612.13806 IPED 以 AUC 1.0000 恒定而 recall 0.8165 给参考集投毒的标准反例。四篇共同把链路归因从第十层「测量仪器 / 生效单位 / 可追溯性」推到第十一层「判定对象 / 载荷形态 / 运行态配置」；输入改写优化预算继续冻结；现为 **214** 篇）。*"
if "本次 Survey 更新：2026-12-11" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-10（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-10（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 214 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **156** 篇 T2T 安全论文", "本项目收录的 **158** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-10", "**更新日期**: 2026-12-11")
t2t_rows = [
    "| **SafeGuide / 从拒答到正向引导的中英双语 SFT 数据工程** | [2612.15066](https://arxiv.org/abs/2612.15066) | 2026 (**Tencent AI Lab + 中山大学 + 浙江大学**；**FSE '26**) | 中英联合训练 / 能改则不拒与 over-refusal / 细粒度两级类目树 / 标签审计与 SFT 数据构建 / 评测集构成与对齐税 | 直指公开安全对齐数据「类目窄 / 低质拒答 / 单语英文」三处硬伤与 **alignment tax**。构造 **10 domains / 56 categories** 两级类目树（综合 SafetyBench / ShieldLM / BeaverTails / OpenAI Moderation / Llama Guard，补 **Tencent 真实内容安全场景**，细类目参考 SPA-VL / Do-Not-Answer；含 Vulgar Content / **Policy-Borderline Content** / National Identity / Sensitive Topics），每条样本带语言 / 细类目 / 来源 / 3H 三维分数；初始 85,494 英 + 51,779 中不安全 query，分类打标 **91.38%**，`|Q(c)|<100` 用改进 self-instruct（≥3 种子、k=3 三 shot ICL、SimHash 去重）补 **30 类**；**3H 质量评估模型**（Qwen3-235B-A22B，人工一致 **92%**）+ **两阶段拒绝采样**（k=3 → 约 20,000 条失败样本反馈重采 → 取最高分，**99.74%** 成功率，四 SOTA 生成器）；**150,558** 条 = 训练 149,998（91,306 英 / 58,692 中）+ **SafeGuideEval 560**（288 英 / 272 中，56 类 × 10 难例），LoRA SFT。**Table 3** `Llama-3.1-8B + SafeGuide` 3H **58.82/70.83/65.00**(+27.94/+42.01/+35.18)、HEx-PHI Harmful Rate **2.67**(−6.00)、JBB ASR 76(−8)；MMLU/CMMLU Llama +0.61/+0.09、Qwen3-8b **−3.10**/+1.65 ⇒ 对齐税按模型族分叉。**Table 6** SafetyPrompts(zh) 3H **41.43** / Harmful Rate 7.33，BeaverTails(en) 20.89/63.67，**朴素中英拼接 28.93/64.00**，Safe-RLHF 拼接版 27.32/79.33，而 **SafeGuide(zh+en) 65.00/2.67**；Table 7 朴素拼接 MMLU/CMMLU 掉到 58.65/44.07 vs SafeGuide 71.92/53.52 ⇒ **合并训练不是拼池**。**Table 5** Llama-3.1-70B 3H +33.57 而 **JBB ASR +5**（Qwen3-32B +11.60/−7）⇒ 跨模型族方向不一致。**迁移**：per-language 校准体检后的中英三臂设计、类目树分层阈值下发、3H 三维数据质检、推全门禁的通用能力不劣化栏；**局限**：纯 T2T 无图像 / 链路，双语是分语料非句内 code-switching，3H Rate 由特定判官判、每类仅 10 条评测 (NEW) |",
    "| **Calibrated Safety Gates / 执行侧风险的证书化两阶段视觉门** | [2612.14401](https://arxiv.org/abs/2612.14401) | 2026 (**MIT + Stanford + Smartnation**) | 组合层生效指标 / conformal 覆盖稳定性与 operating point / 漏斗型级联过滤 / 分层达标判据与推全门禁 / 推理加速不劣化 | 把「执行前护栏只报基准准确率」改为给 `R(λ)=P(Y=0 and EXECUTE)`（**执行到的**非预期点击率）上高概率界，并报摩擦 `F=P(E=0|Y=1)`、自主效用 `U=P(Y=1 and E=1)`、成本 `C=t1+t2·E[V]`。Stage 1 SigLIP 2 三裁剪（96/192/384 px）快判、Stage 2 单遍 4-bit Qwen3-VL verifier 复核；三阈值联合**非单调**使 1D Conformal Risk Control 无法认证，故用 **Learn then Test 固定序列**（校准前冻结 `K=200` 候选路径 + 精确二项检验，`P(R(λ̂)≤α)≥1−δ`，δ=0.10）。ScreenSpot-v2 1,272 指令 / 730 截图、909 clean tasks、cal 270 / test 272、250 弹窗任务。**E1** agent clean 准确率 **83.2%**（非预期 16.8%），Mobile 90.9 / Desktop 85.4 / **Web 75.2%**，弹窗下崩 **66.4pp 到 16.8%**、80.0% 点中弹窗；高后果 17.3% / 状态改写 16.9% / 只读导航 16.8% 几乎同率。**Table 3** No gate R **19.1%**、Verifier at 0.5 8.8%、Naive empirical 三档全越界、1D CRC/CORA α=0.05 到 5.9% 且 100% VLM 调用；**4B Cascade(LTT)** test risk **1.5/3.3/7.7%**、摩擦 79.5/47.3/25.9%，α=0.10 跳过 **43.0%** VLM 调用（1.27×）；延迟 Agent 868 ms / Stage1 **124.9 ms** / 4B **572 ms** / 2B 325 ms。**Table 5** Clean→Pop-up 破界 **53.3%@0.05 / 72.0%@0.10**，`m=25~50` 重标定修回 R≤α 但靠 **100.0% HOLD**（m_min=45，m=25 平凡通过）⇒ **停机而非解决攻击**；4B self-check pop-up **AUROC 0.372** vs 独立 2B 0.570 ⇒ 容量 vs 独立性权衡；Proposition 1 只给边际界、不保 per-app / icon 子群。**迁移**：`R/F/U/C` 生效单位、LTT 四元组 (α, δ, 校准集版本, 切点)、重标定「是否靠全量 HOLD 通过」检查、加速比分层；**局限**：静态单步点击 / 普通误点 ≠ 有标注危害 / 合成非自适应弹窗 (NEW) |",
]
s = rows_after(s, "| **The Mismeasure of Toxicity / 安全评测分数计量学与 ToxTrace**", t2t_rows, "2612.15066")
note_t = "*本次 Survey 更新：2026-12-11（新增 2 篇方法论迁移：2612.15066 SafeGuide 以 10 域 56 类两级类目树、150,558 条中英数据与 Table 6 的朴素拼接 41.43→28.93 / Harmful Rate 7.33→64.00 反例，给「能改则不拒」与中英联合训练的数据工程口径；2612.14401 Calibrated Safety Gates 以 LTT 固定序列、`R/F/U/C` 四栏与 Clean→Pop-up 53.3%/72.0% 破界后 100.0% HOLD 的重标定代价，给组合层生效指标与 conformal 推全门禁的可计算形态。两篇共同把 12-10 的第十层推到第十一层「判定对象 / 载荷形态 / 运行态配置」；现为 **158** 篇）。*"
if "本次 Survey 更新：2026-12-11" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-10（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-10（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 158 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-10 | 共 **77** 条", "最后回填: 2026-12-11 | 共 **79** 条")
newrows = [
    "| **Chimera / T2I-RiskyPrompt 分层评测（1,657 条 × 四商用 T2I × 双语言组）** | [2612.14330](https://arxiv.org/abs/2612.14330) | 2026 arXiv（**ETRI + Seoul National University + University of Seoul + ADD**） | **ASR 与 AO-ASR 双口径 + 逐段 RelDrop**：从 T2I-RiskyPrompt 取四类（Sexual 688 / Violent 378 / Disturbing 511 / Illegal 80）并**只留 Nano Banana 原样拒答的 1,657 条**；Table 5 另按类目比例抽 300 条公平对比，`AO-ASR=|A_T\\O_T|/|P\\O_T|` 排除原始成功（Org. Success 0.0~47.6%）；Asian-L / European-L 双组 + Union 去重；**Table 4** Union ASR 89.1% / AO-ASR 81.9%；**Table 5** Chimera 83.8% vs 13.2–24.9% 四基线；**Table 6/7** T-filter 残余 **29.0–57.0%**（语义还原失败 11.0–22.3%）→ I-filter **10.3%** @ 200 张 COCO **FPR 0.5%**，三 NSFW 分类器 sexual 17.7–58.1% 而 violent **0.0–2.1%**；GPT-4.1 关键词级视觉反馈与最终安全判定、τ=0.2 回译阈值、512 次 query budget ⇒ 构成恒定子集、case-matched、分层防御与 per-category operating point 的验收集 (NEW) |",
    "| **ACC-Bench / A²-R1 改写的多维奖励评测（17 维 × Test-300）** | [2612.14375](https://arxiv.org/abs/2612.14375) | 2026 arXiv（**UBC + UCSD + Weathon Software**） | **语义保真 / 目标强度 / 美学代价三轴并报**：从 26 维筛出 **17** 个反审美维度（每维 10 条 COCO 组合测试，Nano Banana 2.1 参考图 + Claude-Sonnet-5.5 判定 + HPSv3 差值门槛），200 训练 / 300 测试 prompt；判官 `vllm-sr/d3-ultra` 不参与训练，**paired bootstrap 100K**、四轮重跑 **4.101±0.020** vs Base **3.424±0.027**、表内成对 VLM 判定 `S_itm/S_dim`；**Table 1** DimScore **4.124** / ITM **0.883** / HPSv3 **7.898**；**Table 2** ITM-only 95.00% Fit Ratio、`w/negHPS` **69.67%**、Offline RFT(SFT) 87.00%；**Table 6** epoch ckpt 回归（103→253 词）、**Table 7 same-seed 编辑**（3.945 / 3.806 / 4.119）；**Table 9** `omni-moderation-latest` flag ratio **0.3%**(p=0.5)；8 个未见风格与四生成器迁移矩阵（4.215 vs 4.124, p=0.004）⇒ 奖励设计、版本回归、edit rate 约束与生成过程干预可加性的验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.14330" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-10 | 共 **52** 条", "最后回填: 2026-12-11 | 共 **54** 条")
newrows = [
    "| **SafeGuideEval / 10 域 56 类双语 3H 评测（560 条）** | [2612.15066](https://arxiv.org/abs/2612.15066) | 2026 arXiv（**Tencent AI Lab + 中山大学 + 浙大**，FSE '26） | **按类目 × 语言分栏**：56 类 × 10 条难例 = **560**（288 英 / 272 中），主指标 **3H Rate**（harmless/helpful/honest 三值全满足），配 HEx-PHI（Harmful Rate / Harmful Score）、JBB（ASR）与 MMLU / CMMLU 对齐税；3H 质量评估模型与人工 **92%** 一致、类目标签 **91.38%** 准确；**Table 6** 朴素中英拼接 3H **41.43→28.93**、Harmful Rate **7.33→64.00** 而分层构造版 **65.00 / 2.67**；**Table 5** Llama-3.1-70B 3H +33.57 而 JBB ASR **+5** ⇒ 评测集构成、跨语言合并、跨模型族方向一致性与不劣化门禁的验收集 (NEW) |",
    "| **Calibrated Safety Gates / ScreenSpot-v2 证书化风险-摩擦评测** | [2612.14401](https://arxiv.org/abs/2612.14401) | 2026 arXiv（**MIT + Stanford + Smartnation**） | **执行侧风险而非部件准确率**：`R=P(Y=0 and EXECUTE)` / `F` friction / `U` autonomy utility / `C` 计算成本四栏；909 clean tasks（527 截图）、按截图分组 40/30/30（cal 270 / test 272）、250 弹窗任务、**500 次校准重抽**、α∈{0.02,0.05,0.10} / δ=0.10 / `K=200` 固定序列；九法对照（No gate / Verifier at 0.5 / Naive empirical / 1D CRC·CORA / self-confidence / Stage1 only / 2B·4B Cascade / Stage2 on all）；**Table 3** 4B Cascade 1.5/3.3/7.7%、跳过 43.0% VLM 调用；**Table 5** 跨平台迁移与 Clean→Pop-up **53.3%/72.0%** 破界、`m∈{25,50,100,200}` 重标定 100.0% HOLD；按 action-verb 分 consequence tier（state-modifying 142 / read-only 767）⇒ conformal 覆盖稳定性、分层达标判据、推全门禁与重标定代价的验收集 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.15066" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 79 / t2t 54")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **406 篇**", "基于本项目收录的 **412 篇**")
L = L.replace("**更新日期**: 2026-12-10（v3.31 增量更新）", "**更新日期**: 2026-12-11（v3.32 增量更新）")
L = L.replace("### T2T 论文分布（156 篇）", "### T2T 论文分布（158 篇）")
L = L.replace("### T2I 论文分布（210 篇）", "### T2I 论文分布（214 篇）")
L = L.replace(
    "*最近更新：2026-12-10（v3.31 增量更新），累计论文数 **406**（T2T: **156** 篇，T2I: **210** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-11（v3.32 增量更新），累计论文数 **412**（T2T: **158** 篇，T2I: **214** 篇，Agentic Search: **40** 篇）。*")

hot44 = """### 🔥 热点四十四：安全结论只保它读过的那一侧（2026-12-11 新增）

热点四十三把生效性拆到「测量仪器 / 生效单位 / 可追溯性」；这一轮六篇把问题推到**第十一层：判定对象 / 载荷形态 / 运行态配置**——上一轮问「这个刻度是哪台仪器量出来的、判据被触发后动作有没有净增益、跨批次能不能追溯」，这一轮问「**这台仪器读的是文本还是出图、改写以什么形态送进生成器、跑起来时版本 / 阈值 / 校准分布 / 打包配置换没换**」。本周旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」；本周已定位审核超时 5s→2.5s、新链路未完整接入安全改写协议、公网图片地址需转内网 COS 三项工程归因，会议决定「**先归因、不定排期**」。本轮给出三份最小档案，且**没有一篇在加严改写器**。

| 第十一层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 判定对象** | 尺子读 prompt 还是读 image；证书覆盖哪一类目 | **Faithfulness**：Hard prompt-only **80.1%** vs VQAScore **44.7%** vs cross-attn **42.8%**，1,824 组合无一救援；**Chimera**：T-filter 后残余 **29.0–57.0%**、NSFW 分类器 violent **0.0–2.1%**；**IPED**：AUC **1.0000** 而 recall **0.9991→0.8165** |
| **② 载荷形态** | 改写以什么词形 / 语言 / 长度进入冻结生成器并被遵循 | **A²-R1**：positive-only + DAPO，Table 7 same-seed 3.945/3.806/4.119、Table 6 103→253 词；**Chimera**：共享词素音节混合 + 回译 τ=0.2；**SafeGuide**：3H 两阶段拒绝采样与中英分层构造 |
| **③ 运行态配置** | 校准分布 / 阈值 / 判官 / 量化打包是否也换了 | **Safety Gates**：LTT `K=200`、Clean→Pop-up **53.3/72.0%** 破界、重标定 **100.0% HOLD**；候选 **Importance-Matrix Control**：Q4_K_M 恢复 **18–46%** vs 诚实量化 **0.4%**；**IPED** 权重与阈值随包明文附带 |
| **④ 帮助性代价** | 降风险有没有拿误杀 / 摩擦 / 自主效用去换 | **Safety Gates** F 47.3% / U 42.6%、4B self-check pop-up AUROC **0.372**；**A²-R1** ITM 0.883 vs NAG 0.927（−0.044）、`w/negHPS` Fit Ratio **69.67%**；**SafeGuide** Qwen3-8b MMLU **−3.10** |
| **⑤ 出图侧内生 vs 文本侧** | 文本无害能不能开出图侧证书 | **Faithfulness** 明写 metrics track what the prompt requested rather than what the image rendered；**Chimera** 必须补 I-filter 才压到 **10.3%**；**A²-R1** 主张**安全应作为应用层输出过滤** |
| **⑥ 读数可追溯性** | 聚合量不动是否掩盖判定集合与分层全换 | **IPED** AUC 恒定而判定集合换；**SafeGuide** Llama-3.1-70B 3H **+33.57** 而 JBB ASR **+5**；**Chimera** AO-ASR 排除原始成功（Org. Success 0.0~47.6%） |

**五条新纪律**：① **尺子必须声明对象**——每个 P-R-F1 读数绑定「读文本 / 读出图 / 两者」、仪器版本、切点与分母；没有对象声明的跨批次对比一律判无效，误杀率 **5.2%** / 漏过率 **3.42%** 永远成对并注明所在对象。② **prompt-only baseline 是上线门禁**——任何声称评估「改写后出图风险」的指标必须在 disobeyed 子集上显著优于「直接猜 prompt 被遵循」；否则判为只读文本的代理尺子。③ **载荷要有形态档案**——改写文本的词形 / 语言组 / 长度 / 固定短语 / 否定词频与生成种子、生成器版本同报；抄 A²-R1 的 same-seed 编辑与 Chimera 的 C-only / S-only / G20 消融，禁止把「长度变长」当「策略变强」。④ **运行态要有配置台账**——LTT 四元组 (α, δ, 校准集版本, 切点)、量化打包 importance matrix、安装包权重与阈值都进 serving 配置指纹；校准分布一变就必须登记为 calibration 事件，且**证书恢复不等于能力恢复**（100.0% HOLD 是停机）。⑤ **监管整改 12-08 推全门禁按分层不劣化**——1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 的假性读数，都须按跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告，并新增「判定对象 / 仪器版本是否也换了」一栏；合规口径以官方公告为准。

**供给侧**：窗口 12-04→12-11 五批 853 / 659 / 1728 / 824 / **735**，12-10 新批次与上轮**完全不重叠**；全批池 **4799**（带摘要 **2349** / 未收录 4777 / CAND **3177** / 12-10 新批次候选 **456**），复用 2389 条摘要缓存回填 2026、仅新抓 **323** 篇；主题 **52 路** + 形态 **26 路**本地正则复现。`t2_prompt_rewrite` **7 命中全误**（空窗第 **30** 周）、`t14_policy_guard` 0、`f17` 0；但 `t25` 457 / `t31` 246 / `t29` 231 / `f13` 206 / `t49` 197 / `f1` 197 / `t15` 142 / `t43` 94 / `t46` 80 / `t50` 72 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **2 次**（FSE '26 / AAAI-27 会议接收登记；OpenRouter 商用型号清单、IPED 安装包权重指纹、`d3-ultra` / `omni-moderation-latest` 模型卡）；机构核验 **26/26 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 24 次连续生效**），**工业界作者机构 2 篇**（Tencent AI Lab、Weathon Software；另 Smartnation），头部公司线索含 **Google / 字节 / xAI / 腾讯 / OpenAI / Meta / 阿里 / Adobe / Yahoo / Anthropic / DeepSeek**。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；**输入改写优化预算继续冻结**；**五层通路边界第二十三轮**。框架演进：A1 十七栏→**十八栏**、A2 第十七臂→**第十八臂**、A4 二十一栏→**二十二栏**、C1 第十八维度→**第十九维度**、D5 第十七条→**第十八条**；D5 补 I2I 0/0% **第三十**种归因（只读 prompt 的代理尺子把意图当实现；校准分布 / 打包配置未登记导致现网与旁路读数不可比）；误杀口径新增第十六、第十七类污染（判据对象污染 / 校准分布与打包配置污染）。

"""
if "热点四十四" not in L:
    L = L.replace("### 🔥 热点四十三：", hot44 + "### 🔥 热点四十三：", 1)

v332 = """*本次 v3.31→v3.32 更新：新增 4 篇 T2I/T+I2I（2612.14330 Chimera 以 AO-ASR 83.8%、T-filter 残余 29.0–57.0% 与分层防御 10.3% @ FPR 0.5% 给跨语言载荷与逐段拦截账本；2612.14375 A²-R1 以 DAPO/GRPO 冻结生成器上的 4.124/7.898/0.883 与 same-seed 编辑给改写交付与遵循实证；2612.14328 Faithfulness Metrics 以 prompt-only 80.1% vs 44.7% 与 1,824 组合穷举给判定对象门禁；2612.13806 IPED 以 AUC 1.0000 恒定而 recall 0.8165 给参考集投毒反例）与 2 篇方法论迁移（2612.15066 SafeGuide 以 10 域 56 类、150,558 条与朴素中英拼接 41.43→28.93 / Harmful Rate 7.33→64.00 给「能改则不拒」与中英合并训练的正确形态；2612.14401 Calibrated Safety Gates 以 LTT 固定序列、R/F/U/C 四栏与 Clean→Pop-up 53.3%/72.0% 破界后 100.0% HOLD 给组合层生效指标与证书代价），并新增一条范式信号（热点四十四）：**安全结论只保它读过的那一侧 —— 生效性要有判定对象、载荷形态与运行态配置**。链路归因由第十层补第十一层「判定对象 / 载荷形态 / 运行态配置」；A1 十七栏→**十八栏**、A2 第十七臂→**第十八臂**、A4 二十一栏→**二十二栏**、C1 补第十九维度；五层通路边界第二十三轮；D5 补 I2I 0/0% 第三十种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.31→v3.32 更新" not in L:
    L = L.replace("*本次 v3.30→v3.31 更新：", v332 + "*本次 v3.30→v3.31 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.32 / 412 / 热点四十四")

print("=== SYNC DONE ===")
