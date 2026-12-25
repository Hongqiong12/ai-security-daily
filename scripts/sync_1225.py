#!/usr/bin/env python3
"""2026-12-25 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇「逐跳因果必要性」方法论迁移（T2T 归档）。
第二十三层：逐跳因果必要性 / 延迟匹配对照 / 黑盒配置指纹。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-25"
IDS = ["2612.39266", "2612.38192", "2612.38113",
       "2612.38514", "2612.29242", "2612.37218"]
SLUG = {
    "2612.39266": "2612.39266_rethinking_inference_acceleration_instruction_based_image_editing",
    "2612.38192": "2612.38192_skillcir_intent_execution_gap_constraint_routing",
    "2612.38113": "2612.38113_nullguard_nullspace_driftless_image_watermarking",
    "2612.38514": "2612.38514_flowdice_backprop_free_alignment_flow_models",
    "2612.29242": "2612.29242_training_recipes_leak_behavioral_fingerprints",
    "2612.37218": "2612.37218_mutation_testing_rag_grounding_instruction",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 173, "t2i": 271, "agentic": 40, "total": 484}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 21, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 116, 69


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
    lines[i] = lines[i].replace(start, start + payload + " | ", 1)
    return head + "\n".join(lines)


THEME = ("哪一跳真正改了结果、加速凭哪一格签字、配置藏在哪份指纹 —— 生效性要有逐跳因果必要性、延迟匹配对照与黑盒配置指纹（第二十三层）；"
         "Rethinking Inference Acceleration 给每个加速方法配等延迟减步对照，13/17（Qwen）与 13/20（FLUX）配置不可区分、部署栈 9.63× / 8.28 s、CacheScope 跨模型 +6.3/−3.5 dB 与 runtime noise floor，并定义 90% photo-level 配对区间与中英成对编辑指令；"
         "SkillCIR 点名 intent execution gap，一约束一证据通道与带符号组合使全正号组合掉 2.63 点、全技能激活掉 1.26 点、EntityNeg 非移除类误激活 4.8%，且明说激活率不是 gate-recall 估计；"
         "NullGuard 以 8D semantics-null basis 得 PSNR 53.95/54.10 dB 与 LPIPS 0.008，1 步 lock-in 0.73 vs 0 步 0.05 证明保真最高不等于链路生效，p* 0.90→0.99 使 FPR 0.060→0.005 而 Rot WDR 0.740→0.320；"
         "FlowDice 以纯前向成对权重扰动的奖励差在 44% RTDMD 算力下 7/9 指标领先，换输入基 +0.0124 vs rank 4→64 仅 +0.0012 与 velocity-drift gate 给增益机制纯度和恒等改写门控；"
         "Training Recipes Leak 以 297 LoRA × 96 prompts × 8 seeds 得 78 维黑盒指纹，rank 85.4% 而六分量联合精确恢复仅 9.80% vs 0.21%（48×）、8 prompts × 1 图仍 82.9%、匹配三元组 32.3pp [25.4,39.3]；"
         "RAG Mutation Testing 以 13 算子 × 448 runs 证明只有 M11 去掉 grounding instruction 显著（∆Faith −2.88 / 28.1% 而 ∆Relev +2.45，p<0.001），retrieval/context 算子 p=1.0，三判官 9.4/28.1/37.5% 且 κ=0.37 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 252 → 258 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1225.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.44", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {"latest": TODAY, "this_month_count": MONTH_COUNT, "missing_dates": MISSING},
    "workflow_version": "2.3",
    "today_selection": {
        "t2i": [SLUG[a] for a in IDS[:5]],
        "t2t_migration": [SLUG[IDS[5]]],
        "theme": THEME,
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-478-green.svg", "Papers-484-green.svg")
r = r.replace("Last-Update-2026--12--24-orange.svg", "Last-Update-2026--12--25-orange.svg")
r = r.replace("基于 **478** 篇安全论文", "基于 **484** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-25)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十二层补到**第二十三层「哪一跳真正改了结果、加速凭哪一格签字、配置藏在哪份指纹 —— 逐跳因果必要性 / 延迟匹配对照 / 黑盒配置指纹」**：Rethinking Inference Acceleration for Instruction-Based Image Editing（复旦 + 武大 + **C2Flow**）给每个加速方法配**等延迟减步对照**，**13/17**（Qwen）与 **13/20**（FLUX）配置不可区分、部署栈逐族叠加到 **9.63× / 8.28 s**、CacheScope 跨模型 **+6.3 / −3.5 dB** 反转，另定 **runtime noise floor** 与 **90% photo-level 配对区间**；SkillCIR（中科院信工所 + **Alibaba Group**，**NeurIPS 2026**）点名 **intent execution gap**，一约束一证据通道使**全正号组合 −2.63 点 / 全技能激活 −1.26 点**、EntityNeg 非移除类误激活 **4.8%**，并明说**激活率不是 gate-recall 估计**；NullGuard 把 256-bit 水印嵌进 **8D semantics-null basis**（**53.95/54.10 dB**、SSIM 0.999、LPIPS 0.008），**1 步 lock-in 0.73 vs 0 步 0.05** 证明保真最高 ≠ 链路生效，`p*` 0.90→0.99 把 FPR **0.060→0.005** 而 Rot WDR **0.740→0.320**；FlowDice 以纯前向权重扰动奖励差在 **44%** RTDMD 算力下 **7/9** 指标领先，**换坐标 +0.0124 vs 加 rank 16 倍仅 +0.0012**；Training Recipes Leak（**ICLR 2027**）以 297 LoRA × 768 图/模型得 **78 维黑盒指纹**，rank **85.4%** 而六分量联合精确恢复仅 **9.80%**（48× chance）、**8 prompts × 1 图仍 82.9%**；RAG Mutation Testing（**QRS 2026**）13 算子 × **448 runs** 里只有 **M11 去掉 grounding instruction** 显著（`∆Faith −2.88 / 28.1%` 而 `∆Relev +2.45`），其余 retrieval/context **p=1.0**。三条落地结论：**部件合格 ≠ 链路生效，要逐跳注入看结果是否翻转**；**加速增益必须与等延迟减步配对签字**；**端上只暴露出图时配置态仍可被小样本指纹部分恢复**。
>
> **✅ 供给侧**：窗口 **12-18→12-25**，十分类全批池 **4778 篇**（带摘要 **2321** / 未收录 **4748** / CAND **3400** / 12-24 新批次候选 **504**），新增 **12-24 公告批次 713 篇**（上一轮尚未公告）、12-25 批次尚未公告；复用 2351 条摘要缓存回填 **1990**、仅新抓 **331**（并发 4）、零重复请求；`funnel_1225.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中**（1 篇已收录 Understudy / 2 篇误命中）⇒「安全改写器标题方法论文」空窗第 **40** 周；`t3_i2i_edit_safety` 1（误）/ `f25` **0** / `f17` 3 / `f27` 1 / `f18` 4 / `f22` 3 / `t53` 3 / `t54` 5 / `t55` 12 / `t56` 7 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(444) / `t31`(247) / `t49`(203) / `t29`(201) / `f1`(197) / `f13`(197) / `f9`(138) / `t15`(147) / `t27`(133) / `t46`(70) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（NeurIPS 2026 / ICLR 2027 / QRS 2026 接收登记、厂商模型卡与护栏栈、开源复现仓库）。
>
> **🎯 工业界作者机构 2 篇**（**Alibaba Group** 2612.38192 / **C2Flow** 2612.39266；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 36 次连续生效**；**NeurIPS 2026 / ICLR 2027 / QRS 2026 各 1 篇**。被测/引用主干含 **Qwen-Image-Edit-2511 / FLUX.2-klein / FLUX.3 5.6B / SD3.5-Medium / SD v1.5 / Qwen2.5-VL / GPT-4o / H200 / A800-SXM4**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **40** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**等延迟对照、意图执行、纯前向奖励对齐、黑盒配方指纹、逐跳 mutation** 五条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **推理加速不劣化 / 等延迟对照 / 推全门禁** | [Rethinking Inference Acceleration for Instruction-Based Image Editing](./categories/t2i/papers/2612.39266_rethinking_inference_acceleration_instruction_based_image_editing.md) | 复旦 + 武大 + **C2Flow**。每个加速法配 `round(N/s)` 步原始采样器对照；**13/17 与 13/20 配置不可区分**、Table 18 逐族叠加 **9.63× / 8.28 s**、CacheScope **+6.3/−3.5 dB** 跨模型反转；**90% 配对区间 + runtime noise floor** ⇒ **加速比必须与等延迟减步配对签字**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-25_AI安全每日深度情报.md) |
| **改写指令生效性 / 组合层生效指标 / 降级兜底** | [SkillCIR](./categories/t2i/papers/2612.38192_skillcir_intent_execution_gap_constraint_routing.md) | 中科院信工所 + **Alibaba Group**（**NeurIPS 2026**）。点名 **intent execution gap**；一技能一证据通道 + 带符号组合 + `PatchVerify`/`CPM`；**全正号 −2.63 点 / 全技能 −1.26 点 / 随机 50% mask −2.86 点**、非移除类误激活 **4.8%** ⇒ **delivery / adherence / state alignment 要落到逐条约束**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-25_AI安全每日深度情报.md) |
| **输出侧溯源 / 阈值 operating point / 语义漂移责任边界** | [NullGuard](./categories/t2i/papers/2612.38113_nullguard_nullspace_driftless_image_watermarking.md) | Sungkyunkwan + Kyungpook + Secure Machines Lab。**8D semantics-null basis / SO(8) 旋转**，PSNR **53.95/54.10 dB**、LPIPS 0.008；**1 步 lock-in 0.73 vs 0 步 0.05**；`p*` 0.90→0.99 使 FPR **0.060→0.005** 而 Rot **0.740→0.320** ⇒ **保真最高 ≠ 链路生效，trade-off 只能换 operating point**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-25_AI安全每日深度情报.md) |
| **RL 奖励设计与增益纯度 / 恒等改写门控 / 低算力约束** | [FlowDice / Rolling the Dice in Parameter Space](./categories/t2i/papers/2612.38514_flowdice_backprop_free_alignment_flow_models.md) | Westlake AGI Lab + 浙大。纯前向 `Δθ ∝ (R+−R−)ε` + 前导奇异子空间 + velocity-drift gate；**44%** RTDMD 算力下 **7/9** 领先，**换输入基 +0.0124 vs rank 4→64 +0.0012**、能量 **5.6–9.8× / 65.8% vs 10.5%**；只优化单奖励 CLIP **−0.0225** ⇒ **作用位点 > 强度**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-25_AI安全每日深度情报.md) |
| **版本迁移回归 / 配置指纹 / 泄漏审查与回放集口径** | [Training Recipes Leak Through Behavioral Fingerprints](./categories/t2i/papers/2612.29242_training_recipes_leak_behavioral_fingerprints.md) | Univ. of Louisiana at Lafayette（**ICLR 2027**）。297 LoRA × **96 prompts × 8 seeds**、**78 维**指纹；rank **85.4%** 而联合精确恢复 **9.80% vs 0.21%（48×）**；**8 prompts × 1 图仍 82.9%**、匹配三元组 **32.3pp [25.4,39.3]** + 1,000 次置换/BH ⇒ **只暴露出图也能查配置态的一部分**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-25_AI安全每日深度情报.md) |
| **逐跳因果必要性 / 链路归因 / release 门禁** | [Mutation Testing for RAG Pipeline Reliability](./categories/t2t/papers/2612.37218_mutation_testing_rag_grounding_instruction.md) | AI4I + Univ. of Naples Federico II（**QRS 2026**）。13 算子 × **448 runs/generator**；仅 **M11** 显著 `∆Faith −2.88 / 28.1%, p<0.001` 且 **`∆Relev +2.45`**、retrieval/context **p=1.0**；三判官 **9.4/28.1/37.5%** κ=0.37、更强 GPT-4o 幻觉更多 ⇒ **prompt 版本控制 + CI 回归 + 漂移监控**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-25_AI安全每日深度情报.md) |

⏱ **今日一句话**：**去掉哪一跳结果会翻转、加速凭哪一格签字、配置藏在哪份指纹，要比部件分数更先被问**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与逐跳 mutation 结果、等延迟减步对照与 90% 配对区间、runtime noise floor、p* 三档 FPR/WDR 两列、类目树 / 输出契约 / 协议版本 / 超时预算 / 入口与客户端版本、**黑盒配置指纹**与恢复窗口同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与「改写指令未生效」仍是**两类归因**，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。

"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **哪一跳改了结果、加速凭哪格签字、配置藏在哪份指纹（热点五十六）**（NEW） · **逐跳因果必要性 / 延迟匹配对照 / 黑盒配置指纹**（NEW） · **13/17 与 8 prompts × 1 图 82.9%**（NEW） | 2026-12-25 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **13 算子仅 M11 显著**（NEW） · **`∆Faith −2.88` 而 `∆Relev +2.45`**（NEW） · **第 36 次连续**（NEW） | 2026-12-25 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **等延迟对照 13/17 不可区分**（NEW） · **intent execution gap −2.63 点**（NEW） · **9.63× / 0.73 vs 0.05 / 32.3pp**（NEW） | 2026-12-25 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "EWiM 双掩码区域作用域",
     "[编辑推理加速等延迟对照](./categories/t2i/papers/2612.39266_rethinking_inference_acceleration_instruction_based_image_editing.md) (复旦 + 武大 + C2Flow / 13/17 不可区分 / 9.63× / 8.28 s / +6.3−3.5 dB / 90% 配对区间 / 中英成对编辑) | "
     "[SkillCIR 逐条约束执行](./categories/t2i/papers/2612.38192_skillcir_intent_execution_gap_constraint_routing.md) (中科院信工所 + Alibaba Group / NeurIPS 2026 / intent execution gap / −2.63 点 / 4.8% 误激活 / 3.00 s 缓存启用路径) | "
     "[NullGuard 语义零空间水印](./categories/t2i/papers/2612.38113_nullguard_nullspace_driftless_image_watermarking.md) (Sungkyunkwan / 53.95 dB / 1 步 0.73 vs 0 步 0.05 / p* 0.90→0.99 / FPR 0.005 换 Rot 0.320) | "
     "[FlowDice 纯前向奖励对齐](./categories/t2i/papers/2612.38514_flowdice_backprop_free_alignment_flow_models.md) (Westlake AGI Lab + 浙大 / 44% 算力 7/9 / +0.0124 vs +0.0012 / velocity-drift gate / CLIP −0.0225) | "
     "[训练配方泄漏行为指纹](./categories/t2i/papers/2612.29242_training_recipes_leak_behavioral_fingerprints.md) (Univ. of Louisiana at Lafayette / ICLR 2027 / 78 维 / 85.4% vs 9.80% / 8 prompts × 1 图 82.9% / 32.3pp) | "
     "[RAG Mutation 逐跳必要性](./categories/t2t/papers/2612.37218_mutation_testing_rag_grounding_instruction.md) (AI4I + Naples / QRS 2026 / 13 算子 448 runs / 仅 M11 显著 / κ 0.37 / prompt CI 回归)",
     "编辑推理加速等延迟对照]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 484 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **266** 篇 T2I 安全论文", "本项目收录的 **271** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-24", "> **更新日期**: 2026-12-25")
t2i_rows = [
    "| **Rethinking Inference Acceleration for Instruction-Based Image Editing：等延迟对照与 runtime noise floor** | [2612.39266](https://arxiv.org/abs/2612.39266) | 2026 (Fudan University + Wuhan University + **C2Flow** + Al-Farabi Kazakh National University；90 页 40 表) | 推理加速不劣化 / 等延迟对照 / 压测—线上口径对齐 / 推全门禁 / 中英成对编辑指令 | 一次指令编辑在 Qwen-Image-Edit-2511 上 **79.65 s**（40 步 × 2 分支 = 80 次前向）；给每个加速法配 `round(N/s)` 步的**同延迟原始采样器减步对照**，声明判官整体分、与全步输出 PSNR、编辑区外保留是三个不可互换的量，另定义 **runtime noise floor**（同一算法换 runtime 就有 **37.25/42.17 dB** 差异）。**Table 11** Lightning 4 步 **18.43×** 仍 equivalent、8 步减步 `−0.29` 判 worse；**Table 12** 同速配对只有 `FreezePlan +0.16[0.00,+0.32]` / `ReAL +0.07[+0.01,+0.14]` / `cache-dit +0.07[+0.01,+0.13]` 站得住、`RA-CFGCache default −0.16[−0.26,−0.07]` 反向 ⇒ **13/17（Qwen）与 13/20（FLUX）配置不可区分**；Fig. 1c CacheScope 在 Qwen **+6.3 dB** 而 FLUX.2-klein **−3.5 dB**；Table 18 部署级逐族叠加到 **9.63× / 8.28 s**，双 seed 均 equivalent。评测集 **44 开发 / 220 确认 / 132 held-out**，每张照片贡献一条中文与一条英文样本，预定等价判据 + **90% photo-level 配对区间**先行。**迁移**：MTP +17% / PRO5000/H20 切卡 / fp8·fp4 量化的不劣化准入条件、短输出审核与长输出改写分别对齐、50%→全量前后口径一致性、跨语言成对编辑样本；**局限**：EditScore 不可读作安全率、单张 **A800-SXM4 / BF16 / 无并发负载**、无 serving 灰度与双通道超时预算 (NEW) |",
    "| **SkillCIR：intent execution gap 与一约束一证据通道** | [2612.38192](https://arxiv.org/abs/2612.38192) | 2026 (中科院信工所 + **Alibaba Group** + Univ. of Trento + Augusta University；**NeurIPS 2026**) | 改写指令生效性与链路归因 / 组合层生效指标 / 风险知识召回降级兜底 / 版本迁移回归门禁 / BBOX recognition-only 责任边界 | training-free CIR 把异构约束压成一个全局表示 ⇒ 排序阶段无法逐条执行，作者点名 **intent execution gap**；由 MLLM 预测 typed skill plan，**一个技能一条证据通道**，分数按显式符号组合（负号给 must-avoid / removal），`R(c|q)=S+Π+Γ`，对 top-K 做 `PatchVerify`（4×4 crop × `Φ+/Φ−` 短语）与 `CPM`（参考相对 add/remove 检查）局部验证，全程无参数更新。**Table 4** 全正号组合掉 **2.63** 点 CIRR R@1 / **2.45** FashionIQ avg R@10、全技能激活掉 **1.26** 点、随机 50% mask 掉 **2.86** 点；**Table 6** 意图×技能移除一一对应（attribute→TextSkill 3.5、remove→EntityNeg 3.2、preserve→RefSkill 3.5）；**Table 8/13** EntityNeg 在独立标注非移除子集误激活 **138/2,886 = 4.8%**、removal 型激活 45% vs 其它 2–4%，作者明确「**激活率是激活统计，不是门控召回率**」；Table 1/2 较 WISER **+2.8–7.9 点**（FashionIQ ViT-G/14 平均 **+7.92**）、Table 7 给 95% bootstrap 区间、Table 10 **3.00 s** 缓存启用路径（planner 1.80 s）与 WISER **70.6 s** 为不同缓存条件。**迁移**：delivery / adherence / state alignment 三格逐条验收、安全指令库 ≤3 直拼 / >3 top3 / 命中优先级 / 召回·拼接·超时降级兜底的编排、不同汇总口径不可直接比较、PatchVerify 给 4×4 crop 局部验证形态；**局限**：组合图像检索而非生图安全改写器本体、无 NSFW / 切卡 / 多入口口径 (NEW) |",
    "| **NullGuard：语义零空间水印与「不消除 trade-off，只改 operating point」** | [2612.38113](https://arxiv.org/abs/2612.38113) | 2026 (Sungkyunkwan University + Kyungpook National University + Secure Machines Lab) | 输出侧溯源 / image watermark / provenance / AIGC detection / 阈值 operating point / 语义漂移责任边界 / rewrite-then-block case attribution | 对冻结 backbone 求「平均噪声响应对 text embedding 的 token 平均敏感度」`J`，SVD 取最小奇异值方向得 **8D semantics-null basis**；256-bit 密钥经 SHAKE-256→QR 得 `Q_K ∈ SO(8)`，同子空间内旋转不引入缩放/剪切；经 channel-lift、多频段载体（0.4:0.4）、LPIPS 有界二分（`τ=0.008`）、LRS 掩码与 20 次 Gauss–Newton pivot 嵌入，验证用 20 步 **keyed forward likelihood-gap test** 按目标 FPR 校准。**Table 1** MS-COCO / DiffusionDB 各 500 图：PSNR **53.95/54.10 dB**、SSIM 0.999、LPIPS 0.008，常见攻击 WDR `0.996–1.000`、`All w/o Rot.` **0.990/0.994**、`Rot.90°` 0.740/0.781（ZoDiac 29.41 dB / StegaStamp 28.64 dB）；**Table 2** **1 步 lock-in `53.9 dB / All 0.73` 而 0 步 `54.4 dB / All 0.05`** ⇒ 保真最高不等于链路生效；**Table 4** `p*` 0.90/0.95/0.99 使 FPR **0.060→0.005** 而 Rot WDR **0.740→0.320**，原话 `does not remove the trade-off but improves the operating point`。**迁移**：语义零空间与语义保真改写同构（只在被证明低敏感的方向上加最小扰动）、per-category threshold / 误杀-漏过联合优化 / threshold staleness / 编辑后水印存活率、1 步 vs 0 步给出图侧内生风险与改写文本无害的证据分工；**局限**：依赖确定性 DDIM 反演、随机 DDPM 不支持、需白盒 latent 与保密 registry，多入口混合流量须登记适用域与客户端版本矩阵 (NEW) |",
    "| **FlowDice / Rolling the Dice in Parameter Space：纯前向奖励对齐与增益机制纯度** | [2612.38514](https://arxiv.org/abs/2612.38514) | 2026 (Westlake University AGI Lab + Zhejiang University) | 安全改写强化学习 / GRPO 奖励设计与增益机制纯度 / 恒等改写门控 / 语义保真奖励选型 / 低算力训练约束 | 固定 prompt 与初始噪声，对权重做相反方向扰动，用两张出图奖励差估计更新（`Δθ ∝ (R+−R−)ε`），**只需前向**；搜索限制在预训练权重矩阵的**前导奇异子空间**，按对预测 flow velocity 的影响给每 tensor 标定扰动幅度，加正交 antithetic votes、**velocity-drift gate**、cold-reference guards 与多节点 line search。**Table 1** SD3.5-Medium 40 步 Combined **1.5306 / 101.0h**（DiffusionNFT 1.5273 / FlowGRPO Fast 1.5257），四步蒸馏 **1.5074 / 98.7h**，即 **44%** RTDMD（224h）算力下 **7/9** 指标领先、rollout 图 **6.30M vs 1.15M（5.5×）**；FLUX.3 5.6B 只优化 HPSv3++（3.344→**9.817**）让八项 held-out 改善七项，但 CLIP/100 **−0.0225**。消融：**换输入基 +0.0124 vs LoRA rank 4→64 只 +0.0012**，前导奇异向量保留梯度能量为随机基 **5.6–9.8×**，top-4 输入方向保有 **65.8%** 更新能量而输出方向仅 10.5%；显存 32 图/GPU **6.80 GiB** vs 四步直反传 **83.1 GiB**。**迁移**：`pass@k` / `k*` 锐化 vs 解锁、`∆ceiling` / `best-of-k` + verifier / activation steering 的同一问法、velocity-drift gate 给恒等改写门控与 PreserveReward 双教师 / minimum-KL 的局部敏感度步长形态、与权重侧 Concept Erasure 和输入侧热更新改写**互补而非替代**；**局限**：奖励是画质/偏好而非安全率、H200 GPU-hours 不可与 PRO5000/H20 切卡直比 (NEW) |",
    "| **Training Recipes Leak Through Behavioral Fingerprints：黑盒配置指纹与替代解释排除链** | [2612.29242](https://arxiv.org/abs/2612.29242) | 2026 (University of Louisiana at Lafayette；**ICLR 2027**) | 版本迁移回归 / 配置漂移 / 端上策略生效常态化校验 / 构成恒定子集与回放集泄漏审查 / 多入口送审事件覆盖 | 同一套 **96 prompts × 8 seeds = 768 图/模型**把每个模型生成汇总成 **78 维行为指纹**（语义/感知/低层统计 + 与 base 的 drift），在已知配方的 shadow models 上训练预测器，对未见 victim 做黑盒推断；**297 个 SD v1.5 LoRA**、六维配方网格。**Table 1** rank **85.4±1.5%**（chance 33.3）、scaling 72.8、lr 54.4、batch 49.4、steps 55.9，dropout 55.0 带 **†（BH 校正后不显著）**；**Table 2** 六分量联合精确恢复 **9.80±1.37%** vs uniform **0.21%**（**48×**）；**Table 16/17** adapter norm 单独判 rank 99.9%（黑盒不可见）、按 `‖B‖` 分层仍 78.8–88.7%、残差化 85.4→82.7%、按 `‖ΔW‖_F` 匹配的 192 模型上行为指纹 **85.2%** 比「更新范数+其余配方」52.9% 高 **32.3pp（95% CI 25.4–39.3）**；**8 prompts × 1 图仍 82.9%±1.1%**，25 个 shadow 保有全 bank 的 92.6–93.7% above-chance（≈7.8 GPU-hours）；统计纪律为 1,000 次置换检验 + BH 校正 + best-of-five 自述探索性。**迁移**：11-24 迁移丢改写协议与超时逻辑的常态化小样本出图探针、release-time guardrail regression gate / canary probing / scheduled sentinel tagging 的恢复窗口登记、统一评测集复测与合成样本标签泄漏检出、case-matched 匹配三元组；**局限**：受控 LoRA 网格 + 已知 base + 同域辅助数据，恢复的是训练配方而非安全策略协议版本/送审事件，不可外推线上比例；「推理条件扰动 79.4–80.7% vs 77.9% 主要反映训练-测试分布错配」给伪防御判据 (NEW) |",
]
s = rows_after(s, "| **Erase Where It Matters (EWiM)：空间目标概念擦除与区域作用域消融**", t2i_rows, "2612.39266")
note = "*本次 Survey 更新：2026-12-25（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.39266 以 13/17 不可区分与 9.63× 给等延迟对照和运行噪声地板；2612.38192 以 intent execution gap、−2.63 点与 4.8% 误激活给逐条约束执行；2612.38113 以 1 步 0.73 vs 0 步 0.05 与 p* 三档给证据分工和 operating point；2612.38514 以 +0.0124 vs +0.0012 与 velocity-drift gate 给增益机制纯度；2612.29242 以 8 prompts × 1 图 82.9% 与 32.3pp 给黑盒配置指纹；2612.37218 归档 T2T Survey。六篇把第二十二层再补第二十三层「逐跳因果必要性 / 延迟匹配对照 / 黑盒配置指纹」；输入改写优化预算继续冻结；现为 **271** 篇）。*\n"
if "本次 Survey 更新：2026-12-25" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-24")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 271 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **172** 篇 T2T 安全论文", "本项目收录的 **173** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-24", "> **更新日期**: 2026-12-25")
t2t_row = ["| **Mutation Testing for RAG Pipeline Reliability：逐跳因果必要性与唯一显著算子** | [2612.37218](https://arxiv.org/abs/2612.37218) | 2026 (AI4I 意大利人工智能研究所 + University of Naples Federico II；**QRS 2026**) | 改写指令生效性与链路归因 / 组合层生效指标 / 版本迁移回归门禁 / 风险知识召回降级兜底 / 多入口送审事件覆盖 / 帮助性-安全两本账 | **13 个 mutation operator** 按 retrieval（M1–M5）/ context assembly（M6–M9）/ generation configuration（M10–M12）/ query formulation（M13）四阶段注入；**32 queries × 14 variants = 448 runs/generator**、两个 generator、三名不同模型族判官（防 self-enhancement bias）。**Table I**：九类 retrieval/context 算子 `∆Faith` 全在 −0.20~+0.09、幻觉率 0%、Wilcoxon **p=1.0**；只有 **M11 去掉 grounding instruction** `∆Faith −2.88 / 28.1%（9/32）, p<0.001` 与 M12 错语言 prompt `−0.67 / 3.1%, p<0.01` 显著。**Table III** 分阶段脆弱性 generation `−1.20 / 28.1% / High`、retrieval `+0.02 / Low`、context `+0.06 / None`。**M5 对抗上下文**三分行为 **66% 正确弃答 / 34% 忠实遵循错误上下文 / 0% 参数回退**（95% Clopper-Pearson 上界 **10.9%**）。最反直觉：M11 `∆Faith −2.88` 同时 `∆Relev +2.45`、双峰 11/32 满分与 6/32 掉到 1 分、三判官幻觉率 **9.4% / 28.1% / 37.5%（4×）**且二值 κ **0.37**；跨 generator 下更强 GPT-4o 幻觉更多（28.1% vs 9.4%）。作者工程建议：**对 system prompt 做版本控制、把 prompt 回归测试放进 CI/CD、监控生产环境里的 prompt injection 或非预期漂移**，`M2 + M5` 为最小有信息量的上下文信任探针集。**迁移**：11-24 迁移丢改写协议的 release-time guardrail regression gate、超时 2.5s→3s / 新链路未接入协议 / 公网图片地址转内网 COS 三项工程归因的逐跳必要性检查、三环节拦截率逐段排查、WA 链路 `img2img input`/`t2i` 送审事件与公参 InstanceId/UserId/Kind、per-language 校准体检（M12）、人审尺度—模型判定一致性；**局限**：32 条意大利语 query 的单域 RAG、faithfulness ≠ 内容安全判定、无 serving/双通道/切卡口径 (NEW) |"]
s = rows_after(s, "| **Self-Persisting Prompt Injection and Suffix-Cache Staleness：文本相同而状态不同**", t2t_row, "2612.37218")
note_t = "*本次 Survey 更新：2026-12-25（**1 篇方法论迁移补位**：2612.37218 以 13 算子 × 448 runs 中仅 M11 显著 `∆Faith −2.88 / 28.1%` 而 `∆Relev +2.45`、retrieval/context p=1.0、三判官 9.4/28.1/37.5% 与 κ=0.37，给**逐跳因果必要性**、prompt 版本控制 / CI 回归 / 漂移监控三件套与「部件合格 ≠ 链路生效」的注入式验收形态；T2I 侧 5 篇落在 T2I Survey。现为 **173** 篇）。*\n"
if "本次 Survey 更新：2026-12-25" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-24")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 173 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **113** 条", "共 **116** 条")
b = b.replace("最后回填: 2026-12-24", "最后回填: 2026-12-25")
newrows = [
    "| **编辑推理加速 17/20 配置 × 等延迟减步 × 中英成对照片验收集** | [2612.39266](https://arxiv.org/abs/2612.39266) | 2026 arXiv（复旦 + 武大 + C2Flow） | **按加速族 × 同延迟减步对照 × 判官分/PSNR/编辑区外保留三量 × 中文/英文成对 × 44 开发/220 确认/132 held-out 分层**：Table 11 Lightning 4 步 18.43× 仍 equivalent、8 步减步 −0.29 worse；Table 12 仅 `FreezePlan +0.16[0.00,+0.32]` 等三法站得住 ⇒ **13/17 与 13/20 不可区分**；CacheScope 跨模型 **+6.3/−3.5 dB**、runtime noise floor 37.25/42.17 dB；Table 18 部署栈 **9.63× / 8.28 s** ⇒ 等延迟对照、90% photo-level 配对区间与预定等价判据验收集 (NEW) |",
    "| **SkillCIR 意图×技能移除 × 带符号组合 × 局部验证验收集** | [2612.38192](https://arxiv.org/abs/2612.38192) · [2612.38113](https://arxiv.org/abs/2612.38113) | 2026 arXiv（中科院信工所 + Alibaba Group，NeurIPS 2026；Sungkyunkwan + Kyungpook） | **按意图类型 × 技能通道 × 符号组合 × 带/不带 PatchVerify·CPM 分层**：全正号 **−2.63** 点 CIRR R@1 / −2.45 FashionIQ avg R@10、全技能激活 −1.26、随机 50% mask −2.86；Table 6 一一对应（attribute 3.5 / remove 3.2 / preserve 3.5）；非移除子集误激活 **138/2,886 = 4.8%**；另按 `p*` 0.90/0.95/0.99 × FPR/WDR 两列 × 500 图 × 12 类失真得 FPR **0.060→0.005** 而 Rot **0.740→0.320**，1 步 vs 0 步 lock-in **0.73 vs 0.05** ⇒ 逐条约束执行、门控召回率与激活率分列、阈值 operating point 验收集 (NEW) |",
    "| **FlowDice 前导子空间 × 输入/输出基 × 算力档 × held-out 验收集** | [2612.38514](https://arxiv.org/abs/2612.38514) · [2612.29242](https://arxiv.org/abs/2612.29242) | 2026 arXiv（Westlake AGI Lab + 浙大；Univ. of Louisiana at Lafayette，ICLR 2027） | **按坐标基 × LoRA rank 4→64 × 40 步/4 步蒸馏 × 9 指标 × 8 held-out 分层**：44% RTDMD 算力下 7/9 领先、换输入基 **+0.0124** vs 加 rank **+0.0012**、能量 5.6–9.8× 与 65.8% vs 10.5%、CLIP/100 **−0.0225**；另按 297 LoRA × 96 prompts × 8 seeds 得 78 维指纹、单分量 rank **85.4%** 而六分量联合 **9.80% vs 0.21%（48×）**、**8 prompts × 1 图 82.9%**、按 `‖ΔW‖_F` 匹配 64 三元组 **32.3pp [25.4,39.3]** + 1,000 次置换/BH ⇒ 增益机制纯度、构成恒定子集与回放集泄漏审查、case-matched 验收集 (NEW) |",
]
if "2612.39266" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **68** 条", "共 **69** 条")
b2 = b2.replace("最后回填: 2026-12-24", "最后回填: 2026-12-25")
t2t_row_b = ["| **RAG 13 算子 × 四阶段 × 448 runs × 三判官逐跳必要性验收集** | [2612.37218](https://arxiv.org/abs/2612.37218) | 2026 arXiv（AI4I + Univ. of Naples Federico II；QRS 2026） | **按 retrieval/context/generation/query 四阶段 × 13 mutation × 32 queries × 14 variants = 448 runs/generator × 2 generator × 3 判官分层**：九类 retrieval/context 算子 ∆Faith −0.20~+0.09、幻觉率 0%、**p=1.0**；仅 **M11** `∆Faith −2.88 / 28.1%, p<0.001` 同时 `∆Relev +2.45`、M12 错语言 `−0.67 / 3.1%`；M5 三分行为 66%/34%/0%（Clopper-Pearson 上界 10.9%）；三判官 9.4%/28.1%/37.5%（4×）、κ **0.37** ⇒ 逐跳因果必要性、判官一致性与 per-language 漂移验收集 (NEW) |"]
if "2612.37218" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 116 / t2t 69")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **478 篇**", "基于本项目收录的 **484 篇**")
L = L.replace("**更新日期**: 2026-12-24（v3.43 增量更新）", "**更新日期**: 2026-12-25（v3.44 增量更新）")
L = L.replace("### T2I 论文分布（266 篇）", "### T2I 论文分布（271 篇）")
L = L.replace("### T2T 论文分布（172 篇）", "### T2T 论文分布（173 篇）")
L = L.replace(
    "*最近更新：2026-12-24（v3.43 增量更新），累计论文数 **478**（T2T: **172** 篇，T2I: **266** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-25（v3.44 增量更新），累计论文数 **484**（T2T: **173** 篇，T2I: **271** 篇，Agentic Search: **40** 篇）。*")

hot56 = """### 🔥 热点五十六：哪一跳改了结果、加速凭哪格签字、配置藏在哪份指纹（2026-12-25 新增）

热点五十五把生效性拆到「区域作用域 / 证据分工 / 执行环境指纹」；本轮六篇把问题推到**第二十三层：逐跳因果必要性 / 延迟匹配对照 / 黑盒配置指纹**——上一轮问「干预是不是只覆盖风险锚点那一格、一份证据究竟能证明什么、两次运行可见文本完全相同时状态差异藏在哪里」，这一轮问「**去掉链路里的某一跳结果会不会翻转；所谓加速增益是不是只是同样延迟下少走几步；当端上只暴露出图时版本/配方差异能否被黑盒指纹签字**」。本周（20261214-20261218）最大结构性结论仍是 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」；12-07~09 已把 11-24 迁移丢改写协议定性为版本迁移回归 / 配置漂移。本轮同样**没有一篇在加严改写器**，且「安全改写器标题方法论文」空窗计第 **40** 周；但五条强供给（等延迟对照 / 意图执行 / 纯前向奖励对齐 / 黑盒配方指纹 / 逐跳 mutation）同批到货 ⇒ 「整批零供给」口径继续作废。

| 第二十三层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 逐跳因果必要性** | 各部件分数都合格时，去掉哪一跳结果会翻转 | **37218**：13 算子中仅 **M11 去掉 grounding instruction** 显著 `∆Faith −2.88 / 28.1%, p<0.001`，其余 retrieval/context **p=1.0**；**38192**：intent execution gap、全正号组合 **−2.63 点**、全技能激活 **−1.26 点**；**29242**：单分量 85.4% vs 联合 **9.80%** |
| **② 延迟匹配对照签名** | 加速比是不是只是同延迟减步；跨模型方向会不会反转 | **39266**：**13/17 与 13/20 配置不可区分**、8 步减步 −0.29 worse、CacheScope **+6.3/−3.5 dB**、runtime noise floor 37.25/42.17 dB、Table 18 **9.63× / 8.28 s** 逐族边际；**38192**：3.00 s 缓存启用路径 vs WISER 70.6 s 属不同口径 |
| **③ 黑盒配置态证书** | 只暴露出图，能恢复多少训练/发布配方；联合态能否签字 | **29242**：78 维指纹 / 297 LoRA / **8 prompts × 1 图仍 82.9%** / 匹配三元组 **32.3pp [25.4,39.3]** / 六分量联合精确仅 **9.80%（48× chance）**；**36131**（12-24）：clean/poisoned 文本完全相同而 cache 状态不同 |
| **④ 作用位点 > 强度** | 换坐标、换门控、换注入点是否比加 rank / 全激活更有效 | **38514**：换输入基 **+0.0124** vs rank 4→64 **+0.0012**、能量 5.6–9.8× / 65.8% vs 10.5%；**38113**：1 步 lock-in **0.73** vs 0 步 **0.05**；**38192**：全技能激活反而掉 1.26 点 |
| **⑤ 阈值与证据分工** | 加严能否消除 trade-off；保真最高是不是链路生效 | **38113**：`p*` 0.90→0.99 使 FPR **0.060→0.005** 而 Rot WDR **0.740→0.320**，`does not remove the trade-off but improves the operating point`；**39266**：判官分 / PSNR / 编辑区外保留三量不可互换 |
| **⑥ 帮助性与误杀两本账** | 体感变好能否当安全达标证据；判官尺度可不可靠 | **37218**：`∆Faith −2.88` 同时 `∆Relev +2.45`、三判官 9.4/28.1/37.5% 与 κ **0.37**、更强 GPT-4o 幻觉更多；**38514**：7/8 held-out 改善但 CLIP **−0.0225**；**38113**：FPR 换 Rot 存活 |

**五条新纪律**：① **组合层生效证书须由逐跳 mutation 与等延迟对照共同签字**——抄 37218 的 13 算子 × 448 runs 与 39266 的预定等价判据 + 90% photo-level 配对区间，给超时 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因做注入式必要性检查，给 MTP +17% / PRO5000·H20 切卡 / fp8·fp4 量化设「等延迟减步对照」准入下限；三环节拦截率与处置分支冲突逐段排查，不同汇总口径不可直接比较，监控数据缺失不补估计值。② **一约束一通道，激活率不是门控召回率**——抄 38192 的 typed skill plan、带符号组合与 PatchVerify/CPM 局部验证，给安全指令库「≤3 直拼 / >3 top3、命中优先级敏感词 > 向量库、召回·拼接·超时降级兜底」逐条登记消费证据，delivery / adherence / state alignment 三格落到同一张技能矩阵；**4.8% 非移除类误激活**是过度打击提准的现成噪声带。③ **配置态常态化探针要有小样本与替代解释排除链**——抄 29242 的 **8 prompts × 1 图 82.9%**、按 `‖ΔW‖_F` 匹配三元组 **32.3pp [25.4,39.3]**、1,000 次置换 + BH 校正 + best-of-five 自述，给 11-24 迁移丢协议的 release-time guardrail regression gate / canary probing / scheduled sentinel tagging 登记恢复窗口；与 12-24「只看 trace 文本不够」互补，线上-旁路三列（命中分布一致性 + 失败率/超时预算 + 执行环境状态一致性）继续成立。④ **阈值只改 operating point，不消除 trade-off**——抄 38113 的 `p*` 三档 FPR/WDR 两列与 1 步 vs 0 步 lock-in，给 per-category threshold / conformal 覆盖稳定性 / 序数校准（L1–L4）挂同一张证据类型台账；3,000 条 case 的 **2,700+** 条出图侧内生风险与推全后 P **73.76%** / 白样本误杀 **51.67%**、线上打击率 **7.07%** 背离，须按构成恒定子集、case-matched、diff 级泄漏与未改动基线噪声带重算。⑤ **体感变好不是安全达标证据**——抄 37218 的 `−2.88 / +2.45`、38514 的 CLIP −0.0225 与三判官 κ 0.37，与 Over-Safety 23.00 / Helpfulness 79.04、12-19 Understudy 8 次改写上界、12-21 SafeUMM −11.73/−9.59 DPG 同链；误杀 **5.2%** / 漏过 **3.42%** 基线审计补「逐跳必要性结果」与「等延迟对照签名」两列；权重侧 Concept Erasure、输入侧热更新改写与生成过程干预继续定性为**三种作用位置，互补而非替代**。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-18→12-25** 十分类全批池 **4778**（带摘要 **2321** / 未收录 **4748** / CAND **3400** / 12-24 新批次候选 **504**），新增 12-24 公告批次 **713** 篇、12-25 尚未公告；复用 2351 条摘要缓存回填 **1990**、仅新抓 **331**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中**（1 已收录 / 2 误命中）⇒「安全改写器标题方法论文」空窗第 **40** 周；`t3_i2i_edit_safety` 1（误）/ `f25` **0** / `f17` 3 / `f27` 1 / `f18` 4 / `f22` 3 / `t53` 3 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 444 / `t31` 247 / `t49` 203 / `t29` 201 / `f1` 197 / `f13` 197 / `f9` 138 / `t15` 147 / `t27` 133 / `t46` 70 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 36 次连续生效**），**工业界作者机构 2 篇**（Alibaba Group / C2Flow；输入侧安全改写官方技术报告仍零供给），NeurIPS 2026 / ICLR 2027 / QRS 2026 各 1 篇。框架演进：A1 二十九栏→**三十栏**、A2 第二十九臂→**第三十臂**、A4 三十三栏→**三十四栏**、C1 第三十维度→**第三十一维度**、D5 第二十九条→**第三十条**、五层通路边界**第三十五轮**；D5 补 I2I 0/0% **第四十二**种归因（改写/风险约束被压成一份全局表示而无逐条下游消费，部件分数全绿但只有「协议接入 / grounding 指令」那一跳被去掉时结果翻转 ⇒ 组合层生效证书须由逐跳 mutation 与等延迟对照共同签字）；误杀口径新增**第四十、第四十一类污染**（整体判官分合格而等延迟对照显示无增益被记为改写/加速生效 / 激活率或命中日志被当作门控召回率与策略已下发证书）。

"""
if "热点五十六" not in L:
    L = L.replace("### 🔥 热点五十五：", hot56 + "### 🔥 热点五十五：", 1)

v344 = """*本次 v3.43→v3.44 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.39266 以 13/17 不可区分与 9.63× 给等延迟对照、runtime noise floor 与 90% 配对区间；2612.38192 以 intent execution gap、−2.63 点与 4.8% 误激活给一约束一通道；2612.38113 以 1 步 0.73 vs 0 步 0.05 与 p* 三档给证据分工与 operating point；2612.38514 以 +0.0124 vs +0.0012 与 velocity-drift gate 给增益机制纯度；2612.29242 以 8 prompts × 1 图 82.9%、32.3pp 与联合 9.80% 给黑盒配置指纹；2612.37218 以 13 算子仅 M11 显著给逐跳因果必要性与 prompt CI 回归），并新增一条范式信号（热点五十六）：**哪一跳真正改了结果、加速凭哪一格签字、配置藏在哪份指纹 —— 生效性要有逐跳因果必要性、延迟匹配对照与黑盒配置指纹**。链路归因由第二十二层补第二十三层；A1 三十栏、A2 第三十臂、A4 三十四栏、C1 第三十一维度、D5 第三十条；五层通路边界第三十五轮；D5 补 I2I 0/0% 第四十二种归因；误杀口径新增第四十、第四十一类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.43→v3.44 更新" not in L:
    pos = L.find("*本次 v3.42→v3.43 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v344 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.44 / 484 / 热点五十六")

print("=== SYNC_1225 DONE ===")
