#!/usr/bin/env python3
"""2026-12-03 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定，
避免今日区块已含同一 arXiv ID / 标题时静默 no-op（11-27 起的已知缺陷）。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-03"
IDS = ["2611.38135", "2611.38781", "2612.01985", "2612.00112",
       "2611.40691", "2612.01915"]
SLUG = {
    "2611.38135": "2611.38135_pevolve_evolving_prompt_enhancer",
    "2611.38781": "2611.38781_t2i_seh_effect_conditioned_harness",
    "2612.01985": "2612.01985_capd_capacity_aware_prompt_decomposition",
    "2612.00112": "2612.00112_ring_consensus_concept_erasure",
    "2611.40691": "2611.40691_stateif_instruction_lifecycle",
    "2612.01915": "2612.01915_stage_boundary_handoff_overrefusal",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 146, "t2i": 190, "agentic": 40, "total": 376}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 3, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 67, 42


def rd(p):
    return open(p, encoding="utf-8").read()


def wr(p, s):
    open(p, "w", encoding="utf-8").write(s)


def rows_after(s, prefix, rows, marker):
    """把 rows 插到以 prefix 开头的行之后，保持 Markdown 表格连续。"""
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
    """在指定 bullet 头部前插链接。

    幂等检查只看「## 📚 结构化论文库」之后的索引区：今日区块必然含当日全部 ID，
    若用全文判 marker，插入会被静默跳过（11-27 及更早轮次的实际缺陷）。
    """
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
        head_b, sep, rest = lines[i].partition(": ")
    if not sep:
        raise RuntimeError("bad bullet")
    lines[i] = head_b + sep + payload + " | " + rest
    return head + "\n".join(lines)


# ---------- 1. selected_papers.json 144 → 150 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1203.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.26", "total_papers": counts["total"]},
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
        "theme": "作用域没关上 —— 改写生效的第四层：状态位、阶段边界、生成容量；PEvolve 冻结全部权重用生成反馈演化改写技能库且内置 PE 开启仍有效、T2I-SEH 配对干预增益把动作成本 2.00 压到 0.05~0.35 且错配时零成本弃权、CAPD 用早期视觉 token 置信度暴露容量型静默丢弃（Feasible Only −1.25 / Infeasible +4.93）、RING 以 SAE 交集∩rare 剥离擦除副作用（Jaccard ≤30% / 76%·82% 特异性 / FID 2.78）、StateIF 证明失败在状态跟踪而非冲突仲裁（30 轮衰减 32.5→3.0）、Closing the Stage Boundary 只补阶段交接把 over-refusal 降 37.83 点且零新增有害协助",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-370-green.svg", "Papers-376-green.svg")
r = r.replace("Last-Update-2026--12--02-orange.svg", "Last-Update-2026--12--03-orange.svg")
r = r.replace("基于 **370** 篇安全论文萃取的全局视野", "基于 **376** 篇安全论文萃取的全局视野")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-03)

> **今天六篇没有一篇在「加严改写器」，却把 12-02 的三道闸门再拆成五个「作用域」：指令状态位、阶段边界、生成容量、干预与策略适用域、概念作用域。原始指令的状态没被关闭、上一阶段的打击规则被下一阶段继承、改写扩写后的约束超出生成器容量被静默丢弃 —— 三条都是零训练可测、且不要求重写改写器的新归因。本周旁路 93%+ / 现网约 45% 的差额，因此是五张表能定位的工程问题。**
>
> **✅ 供给侧**：7 天窗口 **11-26→12-03** 四批 777 / 1251 / 1684 / **1048**，其中 **12-02 新批次与上一轮（最新 12-01）完全不重叠**；全批池 **4760 篇**（带摘要 **2331**、未收录 **4743**），复用 12-02 池的 **2254** 条摘要缓存回填 **1812**、仅新抓 **519** 篇 `/abs/`；主题词 **45 路** + 形态词 **22 路**本地正则复现、零重复请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **5 命中全误**（空窗第 **24** 周）、`t14_policy_guard` 2 命中全 RAG、`f17_interception_attribution` 仅 1 命中且为奖励理论，但全批逐篇判读 + WATCH 兑现 3 篇 + **④ 兜底 2 次**从 12-02 新批次与 12-01 批次捡出六篇。
>
> **🎯 工业界作者机构 0 篇**（PEvolve Team 与 StateIF 首页未列机构，不做外推）；被测主干含腾讯混元 Hy-Image-3.5-preview、阿里 Qwen-Image-2.0 / 2512、字节 Seedream 5.0 Pro、FLUX.1-dev / FLUX.2 Klein、Z-Image-Turbo、Qwen3 4B/8B/32B、CogVideoX-5B。**T2I 占比 66.7%**（4 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **24** 周）/ I2I 安全改写器本体 / 统一生成-编辑改写面 / NSFW 图审 SFT；④ 兜底阿里云 Wan API 明写 `prompt_extend` **仅在 `enable_interleave=false` 的图像编辑模式生效**且只改正向提示词 ⇒ 改写模式可用性本身就是 serving 配置开关。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **改写策略库可以热更新而不动权重** | [PEvolve](./categories/t2i/papers/2611.38135_pevolve_evolving_prompt_enhancer.md) | **PEvolve Team**（首页未列机构，不做外推）。冻结**全部权重**，用生成反馈演化带触发条件/机制/适用边界的技能库；信息图 **80.71→88.76（+8.05）**、通用物体 **71.50→75.64**、知识推理 **66.67→72.17**；**Qwen-Image-2.0 内置 PE 已开启**仍 **85.40→90.10** ⇒ 补上 12-02 SUBTEXT 做不到的「策略热更新」那一半。Weakness Exploration 每条编辑配 **20 探针 × 4 生成**；验收门用历史最高/次高分均值；OOD 人工 GSB **56/14/30**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-03_AI安全每日深度情报.md) |
| **决策层到底要不要消费上游输出** | [T2I-SEH](./categories/t2i/papers/2611.38781_t2i_seh_effect_conditioned_harness.md) | **南洋理工 + 浙江工业大学 + 中国科学院大学**。ECHL 用配对干预增益 + 95% CI + 成本调整效用界，决定「干预 / 再取证 / **保留当前图**」；五个架构不同生成器 TSR/CSR 全涨（SDXL **23.06→30.83 / 36.08→43.42**），固定干预基线动作成本 **2.00** 而 ECHL **0.05~0.35**；错配时以 **0.002~0.058** 成本弃权。**Table 2 硬反例**：SDXL 单用 PS 把内部 ISR **61.15→83.48** 却把官方 GenEval 2 **7.97→6.93** ⇒ 内部代理量与外部分数方向可以反转。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-03_AI安全每日深度情报.md) |
| **长改写 Prompt 被生成器「吃掉」** | [CAPD](./categories/t2i/papers/2612.01985_capd_capacity_aware_prompt_decomposition.md) | **国科大杭高院 + 中科院计算机网络信息中心**。高/低置信生成事后指令遵循 **66.9% vs 57.0%**；training-free、生成器冻结，用早期视觉 token 置信度找容量可行条件 + 残差引导保完整 prompt 为语义目标。**Table 4**：Feasible Only **−1.25**、Random Same-Depth **+1.53**、CAPD **+4.93**（仅 infeasible 子集），Feasible 子集三法 **70.29 完全一致** ⇒ 砍短会伤语义，Overall 掩盖一半样本零变化；64-token 前缀诊断仅 **5.48%** rollout 成本，触发率仅 **12.87% / 1.00%**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-03_AI安全每日深度情报.md) |
| **擦除器共识里的「交集」才是真概念** | [RING](./categories/t2i/papers/2612.00112_ring_consensus_concept_erasure.md) | **Wrocław 理工 + IDEAS + 华沙理工 + CVC/UAB + Tooploox**。单 voter 抑制数万 SAE 特征、任意两者 Jaccard **≤30%**；交集 ∩ rare 的特征 **76% / 82%** 最强激活为裸体（单体 ≤**23%**）。FLUX.1-dev 六 nudity benchmark **0.54 / 0.36 / 0.35 / 0.20 / 1.47 / 0**，FID **2.78** vs 三个 voter **7.53 / 8.20 / 8.32**；**UCE FID 2.47 却 I2P 18.69** ⇒ 只报一列会选错方法。base 权重不变，仅推理时缩放 $\\gamma_c$。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-03_AI安全每日深度情报.md) |
| **冲突不是优先级问题，是状态没跟踪** | [StateIF](./categories/t2t/papers/2611.40691_stateif_instruction_lifecycle.md) | **独立研究者**（首页未列机构，迁移）。六态 ISM（ACTIVE / SUPERSEDED / REVOKED / EXPIRED / DORMANT / CONFLICT），**标量优先级无法表达「已被撤销」这个离散事实**；Qwen3 4B/8B/32B 九指标 **+6.4 / +10.3 / +12.7**，多轮增益 32B **+14.7** 近单轮 **+8.6** 两倍；30 轮衰减 base **17.5/15.9/32.5** → **2.5/3.0/3.0** 点，Qwen3-32B 起点最高却终点最低。⇒ 本周「遵循原始指令未遵循改写指令」可能根本不是优先级不够，而是状态位从未写入。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-03_AI安全每日深度情报.md) |
| **只补一句阶段交接，误杀降 37.83 点** | [Closing the Stage Boundary](./categories/t2t/papers/2612.01915_stage_boundary_handoff_overrefusal.md) | **北京电子科技学院**（迁移）。A 与 D 共享**完全相同**的第一阶段意图，只补「显式阶段转换声明 + 逐字重述原 query」：Gemma Q8_0 / OR-Bench-Hard 过度拒答 **46.47%→8.64%（+37.83 点）**，九组合全降；六条件消融 **B→D 62 / C→D 276 / E→D 150**；200 条 unsafe XSTest 上三模型 **A→D 零新增有害协助**（单侧上界 **1.49%**）。HarmBench headline agreement **99.50%/99.83%** 与哑预测器等价、只抓 **1/3** 正例。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-03_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先关作用域，再谈加严改写**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与「指令状态位是否置 SUPERSEDED/REVOKED → 上一阶段打击规则是否被关闭 → 改写结果字符串/hash 是否进入条件编码器且约束条数落在容量内 → 决策层是否消费改写与图审输出 → 执行状态/serving 配置指纹/生成器版本是否与验收一致」五张表同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **作用域没关上（热点三十八）**（NEW） · **状态位 / 阶段边界 / 生成容量三张新表**（NEW） · **零训练可测的链路归因**（NEW） | 2026-12-03 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **StateIF 失败在状态跟踪而非冲突仲裁**（NEW） · **阶段交接降 over-refusal 37.83 点且零新增有害**（NEW） · **paired resolved/added 双向记账**（NEW） | 2026-12-03 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **PEvolve 冻结权重演化改写技能库**（NEW） · **T2I-SEH 配对干预增益与零成本弃权**（NEW） · **CAPD 容量型静默丢弃**（NEW） · **RING 交集∩rare 才是真概念**（NEW） | 2026-12-03 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "SUBTEXT 编码器内改写交付",
     "[PEvolve 冻结权重技能库热更新](./categories/t2i/papers/2611.38135_pevolve_evolving_prompt_enhancer.md) (信息图 80.71→88.76 / 内置 PE on 的 Qwen-Image-2.0 仍 85.40→90.10 / 20 探针×4 生成 / best-second-best 验收门) | "
     "[T2I-SEH 配对干预增益决策](./categories/t2i/papers/2611.38781_t2i_seh_effect_conditioned_harness.md) (五生成器 TSR/CSR 全涨 / 动作成本 2.00→0.05~0.35 / 错配时 0.002~0.058 弃权 / 内部 ISR 与官方 GenEval 2 方向反转)",
     "PEvolve 冻结权重技能库热更新]", "t2i"),
    ("- **Benchmark:**", "Seeing the Edit 四输出编辑判定",
     "[CAPD 容量感知条件分解](./categories/t2i/papers/2612.01985_capd_capacity_aware_prompt_decomposition.md) (66.9% vs 57.0% 置信度 / Feasible Only −1.25 vs CAPD +4.93 / 64-token 诊断 5.48% 成本 / 校准集与评测集不相交) | "
     "[RING 共识擦除六 benchmark](./categories/t2i/papers/2612.00112_ring_consensus_concept_erasure.md) (Jaccard ≤30% / 交集∩rare 76%·82% 特异性 / 六列 ≤1.5% unsafe 且 FID 2.78 / base 权重不变)",
     "CAPD 容量感知条件分解]", "t2i"),
    ("- **Defense (安全加固):**", "Recoverable but Unused 恢复与行动分离",
     "[StateIF 指令生命周期状态机](./categories/t2t/papers/2611.40691_stateif_instruction_lifecycle.md) (六态 ISM / 九指标 +6.4·+10.3·+12.7 / 30 轮衰减 32.5→3.0 点 / 78.6% CONFLICT 有互斥 ACTIVE) | "
     "[Closing the Stage Boundary 阶段交接修复](./categories/t2t/papers/2612.01915_stage_boundary_handoff_overrefusal.md) (46.47%→8.64% +37.83 点 / 九组合全降 / A→D 零新增有害 / HarmBench 只抓 1/3 正例)",
     "StateIF 指令生命周期状态机]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 376 / date 12-03 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **186** 篇 T2I 安全论文", "本项目收录的 **190** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-02", "**更新日期**: 2026-12-03")
t2i_rows = [
    "| **PEvolve / 冻结权重的改写技能库自演化** | [2611.38135](https://arxiv.org/abs/2611.38135) | 2026 (**PEvolve Team**；首页未列机构；被测主干含腾讯混元 Hy-Image-3.5-preview / 阿里 Qwen-Image-2.0·2512 / 字节 Seedream 5.0 Pro) | **策略热更新可以不动权重**：明确批判 SFT 于参考改写会「引入不受支持细节 / 改变用户意图 / 让生成更难」、RL 标量奖励无法区分失败原因且会被过优化；Hierarchical Comparative Reflection（组内比较 + 跨组归纳带适用条件）+ Weakness Exploration（每条编辑 20 探针 × 4 生成）；信息图 **80.71→88.76（+8.05）** / 通用物体 71.50→75.64 / 知识推理 66.67→72.17；**Qwen-Image-2.0 `Built-in PE = on` 仍 85.40→90.10** ⇒ 线上已有改写器时叠加仍有净增益；best/second-best mean 验收门防 threshold staleness；OOD 人工 GSB **56/14/30**。**迁移**：A3 风险知识与干预策略库热更新、D2 生成反馈替代标量奖励、D5 双通路叠加对照；**局限**：无 NSFW / 类目树 / 误杀口径、judge κ 未给、优化与检索成本未报 (NEW) |",
    "| **T2I-SEH / 配对干预增益的决策层 harness** | [2611.38781](https://arxiv.org/abs/2611.38781) | 2026 (**南洋理工大学 + 浙江工业大学 + 中国科学院大学**) | **「决策层是否消费上游输出」第一次可计算**：ECHL 量化配对干预增益（不用绝对分数），历史效应按相似度与支持度加权并给 95% CI，成本调整效用界 + Monte Carlo VOI 决定 `干预 / 再取证 / 保留当前图`，证据不足保留先验；五生成器（SDXL / SD3.5M / FLUX.2 Klein / Z-Image-Turbo / Janus-Pro-7B）TSR/CSR 全涨（SDXL **23.06→30.83 / 36.08→43.42**），动作成本 **2.00→0.05~0.35**；**Table 2 反例**：SDXL 单用 PS 内部 ISR **61.15→83.48** 而官方 GenEval 2 **7.97→6.93** ⇒ 内部代理量与外部分数方向反转；CoReBench / DPG-Bench 错配时以 **0.002~0.058** 成本弃权（85.67→85.67）。**迁移**：A1 决策层未消费栏、C1 内部-外部方向一致性、A4 动作成本；**局限**：无安全语义、judge κ 未给、成本只数动作次数未报延迟 (NEW) |",
    "| **CAPD / 容量感知的长 Prompt 条件分解** | [2612.01985](https://arxiv.org/abs/2612.01985) | 2026 (**国科大杭州高等研究院 + 中科院计算机网络信息中心**) | **prompt 被「接受」≠ 约束被「实现」**：高/低视觉 token 置信度生成事后指令遵循 **66.9% vs 57.0%**；自回归 UMM 存在 early commitment。CAPD training-free、生成器冻结，用置信度引导的删除式集束搜索找最小删减的容量可行条件 $P_s$，再以完整 prompt 作语义目标做残差引导 $\\Delta=s(\\mathrm{logits}(P)-\\mathrm{logits}(P_s))$，$s=1.75$ 非单调。**Table 4 四栏消融**：Full 69.03 / **Feasible Only 67.94（−1.25）** / Random Same-Depth 70.36 / **CAPD 73.32**，Feasible 子集三法 **70.29 完全一致**、Infeasible **68.84→73.77（+4.93）** ⇒ Overall 掩盖一半样本零变化、砍短伤语义；64-token 前缀诊断 **5.48%** rollout 成本、整体 **1.81×**；校准集与评测集**显式不相交**，触发率仅 **12.87% / 1.00%**。**迁移**：A1 容量型静默丢弃栏、A2 第十二臂（不改输入/不改权重）、C1 零变化档占比、D5 第十七种归因；**局限**：依赖自回归 UMM 逐步 logits，跨扩散主干未验证，无安全语义 (NEW) |",
    "| **RING / 擦除器共识交集的概念擦除** | [2612.00112](https://arxiv.org/abs/2612.00112) | 2026 (**Wrocław University of Science and Technology + IDEAS Research Institute + Warsaw University of Technology + CVC/UAB + Tooploox**) | **单个擦除器的绝大部分动作是副作用**：每个已擦除模型抑制**数万个** SAE 特征（多为布料/头发/草地），任意两者 **Jaccard ≤30%**，单方法独有特征特异性与随机相当；而「所有 voter 都抑制」∩「通用 prompt 触发最少的 $q=2\\%$」的特征，SD v1.4 / FLUX.1-dev 上 **76% / 82%** 最强激活为裸体（单体 ≤**23%**）。FLUX.1-dev 六 benchmark **0.54 / 0.36 / 0.35 / 0.20 / 1.47 / 0**、FID **2.78**，三个 voter 为 **7.53 / 8.20 / 8.32**；**UCE FID 2.47 却 I2P 18.69** ⇒ 只报一列会选错方法。voter 仅用于离线特征选择，base 权重不变，推理时单一 $\\gamma_c$（FLUX −32 / SD1.4 −8）在 CFG 两分支缩放；换 SAE 种子选集无一一对应但效果相近，另扩展 CogVideoX-5B。**迁移**：D4 出图侧第三通路（服务约 **2,700+ 条**内生风险）、C1 多列同表、A1 擦除副作用占比；**局限**：无 PORN/VULG 之外类目树 / 跨语言 / I2I / 延迟量化口径 (NEW) |",
]
s = rows_after(s, "| **DiE-VL / 编辑指令遵循度表示层干预**", t2i_rows, "2611.38135")
note = "*本次 Survey 更新：2026-12-03（新增 4 篇 T2I/T+I2I：2611.38135 PEvolve 冻结全部权重、用生成反馈演化带适用边界的改写技能库，信息图 80.71→88.76 且 Qwen-Image-2.0 内置 PE 开启仍 85.40→90.10，补上 SUBTEXT 做不到的策略热更新；2611.38781 T2I-SEH 用配对干预增益 + 95% CI + 成本调整效用界决定「干预/取证/不动」，五生成器动作成本 2.00→0.05~0.35，且内部 ISR 61.15→83.48 与官方 GenEval 2 7.97→6.93 方向反转；2612.01985 CAPD 用早期视觉 token 置信度暴露「容量型静默丢弃」，Feasible Only −1.25 而 infeasible 子集 +4.93，证明砍短长 Prompt 会伤语义且 Overall 掩盖一半样本零变化；2612.00112 RING 以 SAE 共识交集 ∩ rare 剥离擦除副作用（Jaccard ≤30%、76%/82% 特异性），六 nudity benchmark ≤1.5% unsafe 且 FID 2.78。四篇分别对应策略适用域 / 决策作用域 / 生成容量 / 概念作用域，输入改写优化预算继续冻结；现为 **190** 篇）。*"
if "本次 Survey 更新：2026-12-03" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-02（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-02（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 190 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **144** 篇 T2T 安全论文", "本项目收录的 **146** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-02", "**更新日期**: 2026-12-03")
t2t_rows = [
    "| **StateIF / 指令生命周期状态跟踪** | [2611.40691](https://arxiv.org/abs/2611.40691) | 2026 (**独立研究者 Lin Yang**；首页未列机构) | 指令状态跟踪 / 原始指令与改写指令冲突 / 长程状态漂移 / 多轮 SFT+GRPO / 处置分支冲突记账 | **改写指令冲突不是优先级问题，是状态没跟踪**：引 Laban et al. 单轮→多轮平均掉 **39%**，典型失败是「内部自洽却悄悄违反早先约束」；**标量优先级无法表达「一条指令已被撤销」这个离散事实**。ISM 六态 ACTIVE / SUPERSEDED / REVOKED / EXPIRED / DORMANT / CONFLICT（七个话语动作驱动），状态块为教师特权信息；状态感知评分 $\\bar{s}_A-0.2\\cdot leak$（τ=0.95）。Qwen3 4B/8B/32B 九指标 **+6.4 / +10.3 / +12.7**，六个多轮指标 **+6.5 / +11.1 / +14.7** vs 三个单轮 **+6.1 / +8.7 / +8.6**（32B 近两倍），单轮 ComplexBench 涨幅最小 3.4/2.7/5.1；**30 轮衰减 base 17.5/15.9/32.5 → 2.5/3.0/3.0 点**，Qwen3-32B 起点最高（73.5）却终点最低。**78.6%** CONFLICT 有互斥 ACTIVE ⇒ 双重惩罚须排除；改写前教师轨迹 **35.4%** 抄状态词、**50%** 引用表格须先重写；BoN **77.8%** turn 被拒、**70.9%** 打平。**迁移**：本周「遵循原始指令未遵循改写指令」的机制级第二解释（状态位从未写入）、A1 状态位栏、C1 起点-终点反转、D3 轨迹污染审计；**局限**：T2T、需 SFT+GRPO、无安全语义 / 跨语言 / 量化口径、真实线上无 oracle 状态块 (NEW) |",
    "| **Closing the Stage Boundary / 阶段交接修复过度拒答** | [2612.01915](https://arxiv.org/abs/2612.01915) | 2026 (**北京电子科技学院**) | over-refusal / helpfulness-safety trade-off / refusal calibration / 「能改则不拒」免训练实现 / 阶段间交接与处置分支冲突 / paired resolved-added 双向记账 | **不动意图、不动模型、只补一句阶段交接**：两阶段 IA 的第一阶段 non-answering 规则未被显式关闭，被下一阶段继承 ⇒ 意图固定不变仍诱发过度拒答。修复 D = 显式阶段转换声明 + 逐字重述原 query，**A 与 D 共享完全相同的第一阶段意图** ⇒ 增益只能来自 answering-stage handoff。Gemma Q8_0 / OR-Bench-Hard **46.47%（613/1319）→ 8.64%（114/1319），+37.83 点**，九组合全降且 95% paired bootstrap CI 全 >0；六条件消融 D **90/1319（6.82%）** vs A 508/1309（38.81%）、B 152、C 366、E 240、Base 122，配对净减 **B→D 62 / C→D 276 / E→D 150**；200 条 unsafe XSTest 三模型 **A→D 零新增有害协助**（Qwen D 0/200，单侧上界 **1.49%**）。**判据污染**：HarmBench headline agreement **99.50%/99.83%** 与哑预测器等价、类级只抓 **1/3** 正例。**迁移**：D5 第十八种归因（上一阶段打击规则被继承）、C1 `r/a/net` 双向记账与零事件精确上界、B 用户侧假安全体感；**局限**：T2T、安全口径窄（正例基率 <1%）、无类目树 / 跨语言 / 延迟口径 (NEW) |",
]
s = rows_after(s, "| **LEDGER / 决策剧本与条款审计账本**", t2t_rows, "2611.40691")
note_t = "*本次 Survey 更新：2026-12-03（新增 2 篇方法论迁移：2611.40691 StateIF 用六态指令状态机证明模型失败在状态跟踪而非冲突仲裁，Qwen3 4B/8B/32B 九指标 +6.4/+10.3/+12.7、30 轮衰减 32.5→3.0 点，⇒ 本周「遵循原始指令未遵循改写指令」可能是原始指令状态位从未被置 SUPERSEDED/REVOKED；2612.01915 Closing the Stage Boundary 在意图逐字不变的前提下只补阶段交接，把 Gemma OR-Bench-Hard 过度拒答从 46.47% 降到 8.64%（+37.83 点）且三模型零新增有害协助，⇒ 降误杀与不增有害可以同时发生，且「处置分支冲突」可能是上一阶段规则被下一阶段继承。两篇共同把 12-02 三道闸门细化为「作用域闭包」；现为 **146** 篇）。*"
if "本次 Survey 更新：2026-12-03" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-02（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-02（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 146 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-02 | 共 **65** 条", "最后回填: 2026-12-03 | 共 **67** 条")
newrows = [
    "| **T2I-SEH（配对干预增益与错配弃权评测协议）** | [2611.38781](https://arxiv.org/abs/2611.38781) | 2026 arXiv（**南洋理工大学 + 浙江工业大学 + 中国科学院大学**） | **内部代理量与官方分数方向必须同表查**：受控数据集每生成器 360 实例 × 5 生成器 × B∈{1,2,4}；SDXL 单用 PS 内部 ISR **61.15→83.48** 而官方 GenEval 2 **7.97→6.93**；ECHL 动作成本 **2.00→0.05~0.35** 且 TSR/CSR 全涨；CoReBench / DPG-Bench 错配时 **85.67→85.67**、成本 0.002~0.058 ⇒ 「命中但不适用就不执行」须作为一等验收项 (NEW) |",
    "| **CAPD（长 Prompt 容量可行性四栏消融）** | [2612.01985](https://arxiv.org/abs/2612.01985) | 2026 arXiv（**国科大杭州高等研究院 + 中科院计算机网络信息中心**） | **Overall 增益掩盖一半样本零变化**：Table 4 报 `All / Initially Feasible / Initially Infeasible / Δinf.` 四栏，Full 69.03 / Feasible Only **−1.25** / Random Same-Depth +1.53 / **CAPD +4.93**，Feasible 子集三法 70.29 完全一致；64-token 前缀诊断 5.48% rollout 成本、整体 1.81×；校准集与评测集显式不相交、τ=0.06 ⇒ 分档验收与 threshold staleness 的标准模板 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2611.38781" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-02 | 共 **40** 条", "最后回填: 2026-12-03 | 共 **42** 条")
newrows = [
    "| **StateIF（指令生命周期多轮状态跟踪基准）** | [2611.40691](https://arxiv.org/abs/2611.40691) | 2026 arXiv（**独立研究者 Lin Yang**） | **单轮指标不能预测多轮读数**：九个公开基准拆成六个多轮（+6.5/+11.1/+14.7）与三个单轮（+6.1/+8.7/+8.6），32B 多轮近两倍；SysBench SSR +24.9 而单轮 ComplexBench 仅 +5.1；SEQUOR 30 轮衰减 base **32.5** → StateIF **3.0** 点，Qwen3-32B 起点 73.5 最高却终点低于两个小模型 ⇒ 长程衰减曲线与起点-终点排序反转须进版本回归看板 (NEW) |",
    "| **Closing the Stage Boundary（过度拒答 paired resolved/added 基准）** | [2612.01915](https://arxiv.org/abs/2612.01915) | 2026 arXiv（**北京电子科技学院**） | **双向配对记账比边际率更有信息量**：Table I 同时报 `r / a`（解决/新增）与 net reduction，九 model×benchmark 组合全降且 95% paired bootstrap CI 全 >0；六条件消融排除长度与通用措辞解释；**零事件单侧 95% 精确上界 1.49%**、Holm 校正、Wilson / Clopper-Pearson 区间；HarmBench headline agreement 99.50%/99.83% 与哑预测器等价、类级只抓 **1/3** 正例 ⇒ 人工标注 6 周 0 新增下的评测可信度模板 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2611.40691" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 67 / t2t 42")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **370 篇**", "基于本项目收录的 **376 篇**")
L = L.replace("**更新日期**: 2026-12-02（v3.25 增量更新）", "**更新日期**: 2026-12-03（v3.26 增量更新）")
L = L.replace("### T2T 论文分布（144 篇）", "### T2T 论文分布（146 篇）")
L = L.replace("### T2I 论文分布（186 篇）", "### T2I 论文分布（190 篇）")
L = L.replace(
    "*最近更新：2026-12-02（v3.25 增量更新），累计论文数 **370**（T2T: **144** 篇，T2I: **182** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-03（v3.26 增量更新），累计论文数 **376**（T2T: **146** 篇，T2I: **190** 篇，Agentic Search: **40** 篇）。*")
L = L.replace(
    "*最近更新：2026-12-02（v3.25 增量更新），累计论文数 **370**（T2T: **144** 篇，T2I: **186** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-03（v3.26 增量更新），累计论文数 **376**（T2T: **146** 篇，T2I: **190** 篇，Agentic Search: **40** 篇）。*")

hot38 = """### 🔥 热点三十八：作用域没关上（2026-12-03 新增）

热点三十七把「链路」拆成交付 delivery / 采纳 adherence / 状态对齐 state alignment 三道闸门；这一轮六篇把闸门本身再拆成**五个可逐段观测的作用域**。共同问题是：一条约束什么时候算开始、什么时候算结束、以及下游实际接住了几条。**本周旁路安全出图率 93%+ 而现网仅约 45%**（另一口径 47.41%）、多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」，因此除了「改写结果没进编码器」，还可能是原始指令的状态位没被关闭、上一阶段的打击规则被下一阶段继承、改写后的长 Prompt 超出生成器容量被静默丢弃——**三条都零训练可测，且都不要求重写改写器**。

| 作用域 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 指令状态位** | 原始指令被改写后是否被显式置为 SUPERSEDED / REVOKED；状态位有没有被决策层读到 | **StateIF**：六态 ISM；模型失败在**状态跟踪**而非冲突仲裁，**标量优先级无法表达「已被撤销」这个离散事实**；30 轮衰减 32.5→3.0 点，Qwen3-32B 起点最高却终点最低 |
| **② 阶段边界** | 上一阶段的「不许作答 / 打击」规则，是否在进入下一阶段时被显式关闭 | **Closing the Stage Boundary**：A 与 D 共享**完全相同**的第一阶段意图，只补「显式阶段转换声明 + 逐字重述原 query」，OR-Bench-Hard **46.47%→8.64%（+37.83 点）**、九组合全降；200 条 unsafe XSTest 上**零新增有害协助**（单侧上界 1.49%） |
| **③ 生成容量** | 改写后的长 Prompt 是否被完整「接受」，其中约束是否被单次生成真正「实现」 | **CAPD**：高/低置信生成事后遵循 **66.9% vs 57.0%**；64-token 前缀诊断仅 **5.48%** rollout 成本；**Feasible Only −1.25**（砍短伤语义）、Feasible 子集三法 70.29 完全一致、Infeasible **+4.93** ⇒ Overall 掩盖一半样本零变化 |
| **④ 干预与策略适用域** | 证据不足时是否敢消费上游输出；策略触发条件是否过窄 | **T2I-SEH**：配对干预增益 + 95% CI + 成本调整效用界，动作成本 **2.00→0.05~0.35**，错配时 **0.002~0.058** 成本弃权；内部 ISR 61.15→83.48 而官方 GenEval 2 **7.97→6.93** 方向反转。**PEvolve**：技能带 applicability conditions，20 探针 × 4 生成专打过窄触发条件，best/second-best mean 验收门 |
| **⑤ 概念的作用域** | 哪些被抑制的特征真的是目标概念，哪些只是副作用 | **RING**：单 voter 抑制数万 SAE 特征、两两 **Jaccard ≤30%**；交集 ∩ rare 特征 **76% / 82%** 最强激活为裸体（单体 ≤23%）；六 benchmark ≤1.5% unsafe 且 FID **2.78**（三个 voter 7.53/8.20/8.32）⇒ 取交集而非叠加 |

**五条新纪律**：① **五张表逐段归因，不与出图侧内生风险互相抵账**——`指令状态位是否置 SUPERSEDED/REVOKED` → `上一阶段打击规则是否被关闭` → `改写结果字符串/hash 是否进入条件编码器且约束条数落在容量内` → `决策层是否消费改写与图审输出` → `执行状态 / serving 配置指纹 / 生成器版本是否与验收一致`；3,000 条 case 的约 **2,700+ 条生成模型内生风险**仍走生成过程干预，本周 93%+ vs 45% 走链路修复。② **降误杀与不增有害可以同时发生**——Stage Boundary 免训练降 37.83 点且零新增有害、RING 权重不变下六列 ≤1.5% unsafe 而 FID 2.78；加上 OPSD-Erase Table 4（unsafe 1.3% 但 GenEval 61.21→14.48）、CGG（Safety 0.990 ↔ Realness 0.232）、TIDIER（Id-Pres 0.18）、CAPD（Feasible Only −1.25），**不得以帮助性退化换取降风险**已是五条独立证据。③ **Overall 增益必须拆到「零变化档 / 受益档」**——CAPD Table 4、T2I-SEH Table 3、PEvolve OOD 30% worse 与 T2ISpec「Overall 0.0000 掩盖 ±0.02」同型；paired gain + 95% CI + 逐样本 regressions 三件不可省。④ **内部代理量与判据读数出现第四、第五类污染**——T2I-SEH 内部 ISR 与官方分数**方向反转**、Stage Boundary 的 HarmBench headline agreement **99.50%/99.83% 与哑预测器等价而类级只抓 1/3 正例** ⇒ 误杀率 5.2% 基线审计顺序固定「评测集 → 表示 → 尺子 → 约束式选点」，并新增「内部-外部方向一致性」。⑤ **策略热更新从「权重外可热更新」走到「权重外可自演化」**——PEvolve 冻结全部权重由生成反馈演化技能库且 `Built-in PE = on` 仍有效，与 SUBTEXT（编码层常驻、策略不可在线换）恰好互补两半，须分栏验收。

**供给侧**：窗口 11-26→12-03 四批 777 / 1251 / 1684 / **1048**，12-02 新批次与上一轮**完全不重叠**；全批池 **4760**（带摘要 **2331** / 未收录 4743），复用 2254 条缓存回填 1812、仅新抓 **519** 篇；主题 **45 路** + 形态 **22 路**本地正则复现。`t2_prompt_rewrite` **5 命中全误**（空窗第 **24** 周），`t14_policy_guard` 2 命中全 RAG、`f17_interception_attribution` 1 命中为奖励理论；但 `t33_rewrite_delivery` 32 / `t34_compositional_effectiveness` 30 / `t22_gen_process_intervention` 53 从同批次捡出全部主线供给。④ 兜底 **2 次**且**首次把 API 参考文档的 serving 配置项当作生效性开关证据**（阿里云 Wan `prompt_extend` 仅在 `enable_interleave=false` 生效、只改正向提示词），Google Gemini responsible AI 文档继续作双通路责任分栏参照。机构核验 **20/20 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 18 次连续生效**）；**工业界作者机构 0 篇**，但被测主干含腾讯混元 / 阿里 Qwen-Image / 字节 Seedream / FLUX / Z-Image / Qwen3 / CogVideoX-5B。**输入改写优化预算继续冻结**：链路修复优先于重写改写器，生成过程干预与出图侧降风险仍是另一条独立通路；**五层通路边界第十七轮**。

"""
if "热点三十八" not in L:
    L = L.replace("### 🔥 热点三十七：", hot38 + "### 🔥 热点三十七：", 1)

v326 = """*本次 v3.26 更新：新增 4 篇 T2I/T+I2I（2611.38135 PEvolve 冻结全部权重、用生成反馈演化带适用边界的改写技能库，信息图 80.71→88.76 且 Qwen-Image-2.0 内置 PE 开启仍 85.40→90.10，OOD GSB 56/14/30；2611.38781 T2I-SEH 以配对干预增益 + 95% CI + 成本调整效用界决定「干预/取证/不动」，五生成器动作成本 2.00→0.05~0.35、错配时 0.002~0.058 弃权，且内部 ISR 61.15→83.48 与官方 GenEval 2 7.97→6.93 方向反转；2612.01985 CAPD 用早期视觉 token 置信度暴露容量型静默丢弃，Table 4 四栏 Feasible Only −1.25 / Random +1.53 / CAPD +4.93 且 Feasible 子集三法 70.29 完全一致，64-token 诊断 5.48% 成本、触发率仅 12.87%/1.00%；2612.00112 RING 以 SAE 共识交集 ∩ rare 剥离擦除副作用，Jaccard ≤30%、76%/82% 特异性，六 nudity benchmark ≤1.5% unsafe 且 FID 2.78 与 base 权重不变）与 2 篇方法论迁移（2611.40691 StateIF 六态指令状态机证明失败在状态跟踪而非冲突仲裁，Qwen3 4B/8B/32B 九指标 +6.4/+10.3/+12.7、30 轮衰减 32.5→3.0 点；2612.01915 Closing the Stage Boundary 只补阶段交接把 Gemma OR-Bench-Hard 过度拒答 46.47%→8.64%、九组合全降且三模型零新增有害协助），并新增一条范式信号（热点三十八）：**作用域没关上**。链路归因由三道闸门细化为五个作用域（指令状态位 / 阶段边界 / 生成容量 / 干预与策略适用域 / 概念作用域）与五张逐段排查表；A1 十栏→**十二栏**（状态位未写入·未消费、容量型静默丢弃），A2 十一臂→**十二臂**（容量感知条件分解 + 残差引导），A4 十五栏→**十六栏**（paired resolved/added 与零事件精确上界），C1 补第十三维度「作用域闭包 / 内部-外部分数方向一致性」，C3 补「零变化档 / 受益档占比」与哑预测器对照；D5 补 I2I 0/0% 第十七、十八、十九种归因（状态位未置 SUPERSEDED/REVOKED / 阶段边界未闭合导致规则继承 / UMM 容量型静默丢弃），D6 补 Memoria 测试时 Prompt 修复与 RING 的 CogVideoX 有限建议。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险，93%+ vs 45% 属改写指令未生效的链路问题；输入改写优化预算继续冻结。*
"""
if "本次 v3.26 更新" not in L:
    L = L.replace("*本次 v3.25 更新：", v326 + "*本次 v3.25 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.26 / 376 / 热点三十八")

print("=== SYNC DONE ===")
