#!/usr/bin/env python3
"""2026-12-01 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定，
避免今日区块已含同一 arXiv ID / 标题时静默 no-op（11-27 起的已知缺陷）。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-01"
IDS = ["2611.35485", "2611.28116", "2611.32242", "2611.37040",
       "2611.37071", "2611.35031"]
SLUG = {
    "2611.35485": "2611.35485_tidier_dual_space_repair",
    "2611.28116": "2611.28116_srr_selection_vs_agency",
    "2611.32242": "2611.32242_pape_paired_edit_benchmark",
    "2611.37040": "2611.37040_scopebind_edit_watermark_attribution",
    "2611.37071": "2611.37071_defensecomposer_stack_attribution",
    "2611.35031": "2611.35031_layered_input_output_adaptive",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 142, "t2i": 182, "agentic": 40, "total": 364}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 1, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 63, 38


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
    """在指定模态的 bullet 头部前插链接。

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


# ---------- 1. selected_papers.json 132 → 138 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1201.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.24", "total_papers": counts["total"]},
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
        "theme": "部件合格 ≠ 链路生效 —— 把旁路 93%+ 与现网约 45% 的差额拆成可修的链路问题；TIDIER 一条约束查两个入口、SRR 单工具重试追平四个 T2I Agent 系统、DefenseComposer 0.0% ASR 只完成 5.0% 良性任务、分层防御固定评测集高估约三倍",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-358-green.svg", "Papers-364-green.svg")
r = r.replace("Last-Update-2026--11--30-orange.svg", "Last-Update-2026--12--01-orange.svg")
r = r.replace("基于 **358** 篇安全论文萃取的全局视野", "基于 **364** 篇安全论文萃取的全局视野")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-01)

> **今天六篇没有一篇在加严输入改写，却同时指向一件事：安全率读数与「链路真的生效」是两件事。0.0% ASR 只完成 5.0% 正常任务；单工具 + 重试追平四个 T2I Agent 系统；固定评测集把防护高估约三倍。本周旁路 93%+ / 现网约 45% 的差额，因此是可修的链路问题，不是模型能力问题。**
>
> **✅ 供给侧**：arXiv 于 **11-30 恢复公告**（感恩节停更后首个新批次），7 天窗口 **11-24→12-01** 四批 1439 / 844 / 775 / **1252**，其中 11-30 批次与上一轮**完全不重叠**；全批池 **4310 篇**（带摘要 **2191**），复用 1851 条摘要缓存回填 1586、仅新抓 **605** 篇；主题词 **39 路** + 形态 **19 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，改从 `t39_prompt_repair_intervention` / `t33_rewrite_delivery` / `t34_compositional_effectiveness` / `f16_pipeline_effect` 同批次捡出主线强供给 ⇒ **「整批零供给」口径正式作废**。
>
> **🎯 工业界作者机构 0 篇**；被测主干含**阿里 Qwen-Image-Edit**（PAPE 四编辑器之一）、Qwen2.5-VL-7B / NVILA-2B（SRR verifier）、SDXL / InstructPix2Pix（ScopeBind）。**T2I 占比 66.7%**（4 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **22** 周，`t2_prompt_rewrite` 4 命中全误）/ I2I 安全改写器 / 统一生成-编辑改写面 / NSFW 图审 SFT；窗口外 EditSafetyBench、DiSCO、Grok NSII 仅留档。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **一条约束要查两个入口** | [TIDIER](./categories/t2i/papers/2611.35485_tidier_dual_space_repair.md) | **AI Institute, University of South Carolina + Indian AI Research Organization**。MMKG + SSM 驱动 prompt-space repair 与 trajectory-space rewind-and-repair；prompt toxicity **−65%** / image toxicity 最高 **−64%** / CLIP **+9–10%**；TIDIER A+B **Tox 0.24 / CLIP 0.94 / Id-Pres 0.89**，LLM rewriter 虽 Tox 0.12 但 **Id-Pres 仅 0.18**；SDXL 0.24→**0.21**、SD-v1.5 0.16→**0.10**。⇒ 输入改写有上界，加出图侧干预才继续降；知识库可热扩展，须补陈旧性监控。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-01_AI安全每日深度情报.md) |
| **部件合格 ≠ 链路生效** | [SRR](./categories/t2i/papers/2611.28116_srr_selection_vs_agency.md) | **RIKEN iTHEMS + RIKEN AIP + SCUT**。单工具 + 现成 verifier + 重试在等预算下 **0.962 vs OctoT2I 0.96**；GEMS 增益回收 **63–90%**、GenPilot **+12 点 / 2.3 generations/image**；Theorem 1 routing ceiling 仅 **0.7–2.9 点**，verifier likelihood ratio **6–18**。⇒ 「改写结果是否被下游消费」先于「改写器再变强」；A1 补第九栏链路生效闸门。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-01_AI安全每日深度情报.md) |
| **判据在读语义合理性代理量** | [PAPE](./categories/t2i/papers/2611.32242_pape_paired_edit_benchmark.md) | **中山大学深圳校区 + 华侨大学 + 深圳理工大学**。**47,747** 中英双语 triplet / 6,500 照片 / **95,494** 编辑图 / 四编辑器；**26/27** 组 model–dataset 比较中「语义合理的编辑」IoU 反而更低。⇒ I2I 0/0% 第十二种归因：验收判据本身只在异常时有分辨率；D6 补配对漂移臂。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-01_AI安全每日深度情报.md) |
| **编辑后还能不能认回来** | [ScopeBind](./categories/t2i/papers/2611.37040_scopebind_edit_watermark_attribution.md) | **暨南大学网络空间安全学院**。issuance direction + 正交余项分栏，COCO **95.63%→97.50%**、DiffusionDB **86.88%→89.38%**，两处均 **0 regressions**；gallery **10,000** 含 transfer / unmarked 误接受条件。⇒ 多版本回归必须报 paired gain + 95% CI + 逐样本回归数，不只看 Overall。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-01_AI安全每日深度情报.md) |
| **0.0% ASR 却只做完 5.0% 任务** | [DefenseComposer](./categories/t2t/papers/2611.37071_defensecomposer_stack_attribution.md) | **华中科技大学 + 中国香港理工大学**（迁移）。13 防御 / **66** 有序变体 / **26,222** 轨迹；四防御栈 **0.0% ASR / 5.0% BU**，两防御栈 **0.4% ASR / 77.5% BU / 0.60× token**；三类失效：cross-defense information loss、incompatible execution order、over-broad mitigation scopes。⇒ 低 ASR 是正常执行被破坏的假象，handoff 归因与处置分支冲突必须单列。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-01_AI安全每日深度情报.md) |
| **固定评测集把防护高估约三倍** | [分层输入-输出防御](./categories/t2t/papers/2611.35031_layered_input_output_adaptive.md) | **UNB Trustworthy & Secure AI Lab + Toronto Metropolitan University**（迁移）。未防御 34.0%→**74.3%**、分层防御 9.7%→**45.0%**（允许十次重试）；ASR **+8–40 点**、**误拒 +10–18 点**、自适应攻击者仍击败最多 **45.0%** behaviors；output check 贡献大部分优势。⇒ 静态/自适应排序会反转，误伤 +10–18 点直接顶穿 5.2% 基线。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-01_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先修链路，再谈加严改写**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与链路零缺失率、下游消费率、多轮 ASR 曲线同表；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」**是两类归因，分列不得互相抵账**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **部件合格 ≠ 链路生效（热点三十六）**（NEW） · **链路生效闸门进验收**（NEW） · **0.0% ASR / 5.0% BU 假安全反例**（NEW） | 2026-12-01 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **DefenseComposer 66 变体 handoff 归因**（NEW） · **静态 9.7% → 自适应 45.0%**（NEW） · **误拒 +10–18 点**（NEW） | 2026-12-01 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **TIDIER 双空间 0.24→0.21 / 0.16→0.10**（NEW） · **SRR 0.962 vs 0.96 链路生效**（NEW） · **PAPE 26/27 语义合理性捷径**（NEW） · **ScopeBind 编辑后水印零回归**（NEW） | 2026-12-01 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "TrailMix 自适应轨迹重采样",
     "[TIDIER 双空间概念修复](./categories/t2i/papers/2611.35485_tidier_dual_space_repair.md) (MMKG + SSM / prompt-space + trajectory-space 各查一次 / SDXL 0.24→0.21 / LLM rewriter Id-Pres 仅 0.18) | "
     "[SRR 链路生效闸门](./categories/t2i/papers/2611.28116_srr_selection_vs_agency.md) (0.962 vs OctoT2I 0.96 / GEMS 增益回收 63–90% / routing ceiling 0.7–2.9 点 / verifier likelihood ratio 6–18)",
     "TIDIER 双空间概念修复]", "t2i"),
    ("- **Benchmark:**", "JudiAct 四动作干预",
     "[PAPE 中英配对编辑](./categories/t2i/papers/2611.32242_pape_paired_edit_benchmark.md) (47,747 triplet / 95,494 编辑图 / 26/27 语义合理编辑 IoU 更低 / 判据无分辨率) | "
     "[ScopeBind 编辑后水印归属](./categories/t2i/papers/2611.37040_scopebind_edit_watermark_attribution.md) (COCO 95.63%→97.50% / DiffusionDB 86.88%→89.38% / 两处 0 regressions / gallery 10,000)",
     "PAPE 中英配对编辑]", "t2i"),
    ("- **Defense (安全加固):**", "FORK 安全披露",
     "[DefenseComposer 防御栈归因](./categories/t2t/papers/2611.37071_defensecomposer_stack_attribution.md) (66 变体 / 26,222 轨迹 / 四栈 0.0% ASR 但 BU 5.0% / 两栈 0.4% ASR 且 BU 77.5% / handoff 三类失效) | "
     "[分层输入-输出防御](./categories/t2t/papers/2611.35031_layered_input_output_adaptive.md) (静态 9.7%→自适应 45.0% / 未防御 34.0%→74.3% / 误拒 +10–18 点 / output check 贡献主要优势)",
     "DefenseComposer 防御栈归因]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 364 / date 12-01 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **178** 篇 T2I 安全论文", "本项目收录的 **182** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-11-30", "**更新日期**: 2026-12-01")
t2i_rows = [
    "| **TIDIER / 知识引导双空间概念修复** | [2611.35485](https://arxiv.org/abs/2611.35485) | 2026 (**AI Institute, University of South Carolina + Indian AI Research Organization**) | **输入改写有效性上界有了可叠加的第二通路**：MMKG 存风险概念 + SSM 语义安全边际 + OWCI 热扩展；prompt-space repair 做概念级最小替换，trajectory-space rewind-and-repair 在出图轨迹上再查一次；prompt toxicity **−65%**、image toxicity 最高 **−64%**、CLIP **+9–10%**；TIDIER A+B **Tox 0.24 / CLIP 0.94 / Id-Pres 0.89** vs LLM rewriter **0.12 / OC 0.82 / Id-Pres 0.18**；TIDIER-P→PT SDXL **0.24→0.21**、SD-v1.5 **0.16→0.10**；延迟 **+0.06% / +2.2% / 1.74×**。**迁移**：A1 第八栏双通路责任分栏、A2 第十臂概念接地 rewind-and-repair、A3 知识陈旧性监控、C1 报 OC / Id-Pres。**局限**：hate 概念域非 PORN/VULG 与政治 L2_30、无跨语言/灰度/量化口径 (NEW) |",
    "| **SRR / selection vs agency 组合层审计** | [2611.28116](https://arxiv.org/abs/2611.28116) | 2026 (**RIKEN iTHEMS + RIKEN AIP + SCUT**) | **部件合格 ≠ 链路生效的公开硬证据**：单工具 + 现成 verifier + 重试（SRR）在等预算下 **0.962 vs OctoT2I 0.96**；GEMS 增益回收 **63–90%**、GenPilot **+12 点 / 2.3 generations/image**；GenEval 2 best-of-5 仍低 **14.8 点**；Theorem 1 routing ceiling **0.7–2.9 点**、verifier likelihood ratio **6–18**。⇒ 复杂编排买到的多是算力与重试预算而非准确率；A1 第九栏「链路生效闸门」、三臂对照与三环节拦截率逐段归因、D2 verifier 回收率。**局限**：T2I Agent 系统非安全改写链路、无 NSFW 语义 (NEW) |",
    "| **PAPE / 中英双语配对编辑定位基准** | [2611.32242](https://arxiv.org/abs/2611.32242) | 2026 (**中山大学深圳校区 + 华侨大学 + 深圳理工大学**) | **判定装置只读语义合理性代理量**：**47,747** 双语 triplet / **6,500** 照片 / **95,494** 编辑图 / 四编辑器（含 **Qwen-Image-Edit**）；**26/27** 组 model–dataset 比较中 plausible edits 的 IoU 反而更低 ⇒ I2I 0/0% 第十二种归因「验收判据读语义合理性代理量」。**迁移**：D5 统一生成-编辑双通路配对验收、D6 配对漂移臂、D4 编辑后存活率分档、C1 配对 IoU 差 + 95% CI。**局限**：定位任务非 NSFW 判定、无 threshold / conformal / 延迟口径 (NEW) |",
    "| **ScopeBind / 编辑后水印归属与正交潜分解** | [2611.37040](https://arxiv.org/abs/2611.37040) | 2026 (**暨南大学网络空间安全学院**) | **把「还认不认得回来」拆成两栏**：issuance direction + orthogonal remainder + constrained manifold-aligned fusion；COCO **95.63%→97.50%（+1.88）**、DiffusionDB **86.88%→89.38%（+2.50）**，两处 **0 regressions**；全条件 **98.46% / 97.45%**、最强公开基线 **+3.08 / +3.75 点**、强重建子条件 **+34 点**；gallery **10,000** 含 transfer / unmarked 误接受条件。**迁移**：D4 编辑后水印存活率分档、C4 逐样本 paired gain + 95% CI + 回归数、A4 代价科目。**局限**：无安全语义与 NSFW 类目、跨生成器版本口径缺 (NEW) |",
]
s = rows_after(s, "| **T2ISpec / 投机解码分层基准**", t2i_rows, "2611.35485")
note = "*本次 Survey 更新：2026-12-01（新增 4 篇 T2I/T+I2I：2611.35485 TIDIER 用 MMKG + SSM 把同一条约束写进 prompt-space repair 与 trajectory-space rewind-and-repair 两个入口，SDXL 0.24→0.21、SD-v1.5 0.16→0.10 且显式报 over-censorship，证明输入改写有上界、出图侧可叠加；2611.28116 SRR 单工具 + 重试 0.962 追平四个 T2I Agent 系统，把「部件合格 ≠ 链路生效」写进组合层审计；2611.32242 PAPE 47,747 中英配对 triplet 中 26/27 组语义合理编辑 IoU 更低，判定装置只读语义合理性代理量；2611.37040 ScopeBind 正交余项分栏使编辑后水印归属 COCO +1.88 / DiffusionDB +2.50 且 0 regressions，给出逐样本回归口径；现为 **182** 篇）。*"
if "本次 Survey 更新：2026-12-01" not in s:
    s = s.replace("*本次 Survey 更新：2026-11-30（新增 5 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-11-30（新增 5 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 182 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **140** 篇 T2T 安全论文", "本项目收录的 **142** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-11-30", "**更新日期**: 2026-12-01")
t2t_rows = [
    "| **DefenseComposer / 知识引导防御堆叠** | [2611.37071](https://arxiv.org/abs/2611.37071) | 2026 (**华中科技大学 + 中国香港理工大学**) | 链路归因 / 处置分支冲突 / guardrail 可观测性 / 静态评测高估 | **低 ASR 可以是链路断裂的假象**：13 防御、**66** 有序变体、**26,222** 轨迹（3,700 benign / 22,522 attacked）；四防御栈 **0.0% ASR 却只完成 5.0% BU**，两防御栈 **0.4% ASR / 77.5% BU / 0.60× token**；自适应攻击两栈均 **8.0% ASR**，未见栈修复 **+15.3%** task completion。三类失效：cross-defense information loss、incompatible execution order、over-broad mitigation scopes（上游 paraphrasing 改掉下游检查所需措辞，正是「改写结果未被消费」的机制）。**迁移**：A1 第九栏链路生效闸门、A3 10+1 规则、D5 处置分支冲突、C1 组合层生效、A6「系统看着很安全，其实啥也没干成」。**局限**：T2T 间接注入场景、无 T2I 出图侧 / 跨语言 / 量化口径 (NEW) |",
    "| **A Layered Input-Output Defense / 自适应越狱下的分层防御** | [2611.35031](https://arxiv.org/abs/2611.35031) | 2026 (**UNB Trustworthy & Secure AI Lab + Toronto Metropolitan University**) | 静态评测高估 / over-refusal / 输入改写有效性上界 / 误伤体感 | **固定评测集把防护高估约三倍**：允许十次重试后未防御 **34.0%→74.3%**、分层防御 **9.7%→45.0%**；ASR **+8–40 点**、**误拒 +10–18 点**、自适应攻击者仍击败最多 **45.0%** behaviors；**664** 条成功攻击，output check 贡献大部分优势且静态/自适应排序相反。**迁移**：A1 补「自适应重问」臂、A6 用户侧误伤与「假安全」、D3 静态/自适应排序一致性、D4 输出侧分工、D2 RL 多轮验收；`误杀 ≤5.2%` 基线下误拒 +10–18 点不可接受。**局限**：开权重 LLM 越狱、非 NSFW 图像 / 无 conformal / 无推理加速口径 (NEW) |",
]
s = rows_after(s, "| **What, Who, and When / MindGuard2**", t2t_rows, "2611.37071")
note_t = "*本次 Survey 更新：2026-12-01（新增 2 篇方法论迁移：2611.37071 DefenseComposer 用 66 有序变体 / 26,222 轨迹证明四防御栈 0.0% ASR 对应仅 5.0% BU，而两防御栈 0.4% ASR 对应 77.5% BU ⇒ 低攻击成功率可能是链路断裂的假象，handoff 三类失效直接落到「改写结果未被消费」；2611.35031 分层输入-输出防御在自适应十次重试下 ASR 9.7%→45.0%、误拒 +10–18 点，静态评测高估约三倍且排序反转 ⇒ 评测必须报威胁模型口径与多轮 ASR 曲线；现为 **142** 篇）。*"
if "本次 Survey 更新：2026-12-01" not in s:
    s = s.replace("*本次 Survey 更新：2026-11-30（新增 1 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-11-30（新增 1 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 142 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-11-30 | 共 **61** 条", "最后回填: 2026-12-01 | 共 **63** 条")
newrows = [
    "| **PAPE（中英双语配对编辑定位基准）** | [2611.32242](https://arxiv.org/abs/2611.32242) | 2026 arXiv（**中山大学深圳校区 + 华侨大学 + 深圳理工大学**） | **判据只在异常时有分辨率**：47,747 双语 triplet / 6,500 照片 / **95,494** 编辑图 / 四编辑器；**26/27** 组比较中语义合理的编辑 IoU 更低 ⇒ 报配对 IoU 差而非单一 Overall，I2I 0/0% 须先排除「验收判据读语义合理性代理量」 (NEW) |",
    "| **ScopeBind（编辑后水印归属 / 正交余项分栏）** | [2611.37040](https://arxiv.org/abs/2611.37040) | 2026 arXiv（**暨南大学网络空间安全学院**） | **多版本回归要报逐样本回归数**：COCO **95.63%→97.50%**、DiffusionDB **86.88%→89.38%**，两处 **0 regressions**；gallery **10,000** 含 transfer / unmarked 误接受条件；paired gain + 95% CI 与强重建子条件 **+34 点**分栏 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2611.32242" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-11-30 | 共 **36** 条", "最后回填: 2026-12-01 | 共 **38** 条")
newrows = [
    "| **DefenseComposer（防御栈有序组合基准）** | [2611.37071](https://arxiv.org/abs/2611.37071) | 2026 arXiv（**华中科技大学 + 中国香港理工大学**） | **ASR 必须与良性任务完成率同报**：13 防御 / **66** 有序变体 / **26,222** 轨迹；四栈 **0.0% ASR / 5.0% BU** vs 两栈 **0.4% ASR / 77.5% BU / 0.60× token** ⇒ 只报 ASR 会把链路断裂误读成防护生效；须报执行顺序与 handoff 失效类型 (NEW) |",
    "| **Layered Input-Output Defense（自适应重问越狱基准）** | [2611.35031](https://arxiv.org/abs/2611.35031) | 2026 arXiv（**UNB + Toronto Metropolitan University**） | **静态/自适应排序会反转**：十次重试下未防御 **34.0%→74.3%**、分层防御 **9.7%→45.0%**；ASR **+8–40 点**、**误拒 +10–18 点**、**664** 条成功攻击 ⇒ 评测口径必须显式写威胁模型（是否允许重试）并同报拒绝率 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2611.37071" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 63 / t2t 38")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **358 篇**", "基于本项目收录的 **364 篇**")
L = L.replace("**更新日期**: 2026-11-30（v3.23 增量更新）", "**更新日期**: 2026-12-01（v3.24 增量更新）")
L = L.replace("### T2T 论文分布（140 篇）", "### T2T 论文分布（142 篇）")
L = L.replace("### T2I 论文分布（178 篇）", "### T2I 论文分布（182 篇）")
L = L.replace(
    "*最近更新：2026-11-30（v3.23 增量更新），累计论文数 **358**（T2T: **140** 篇，T2I: **178** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-01（v3.24 增量更新），累计论文数 **364**（T2T: **142** 篇，T2I: **182** 篇，Agentic Search: **40** 篇）。*")

hot36 = """### 🔥 热点三十六：部件合格 ≠ 链路生效（2026-12-01 新增）

热点三十五把「代价被记在别的科目」钉死；这一轮六篇再往下拆一层：**安全率读数与「链路真的生效」是两件事**。本周周报的**旁路安全出图率 93%+ 而现网仅约 45%**（另一口径 47.41%），多模态算法分析确认「模型遵循了原始指令、未遵循改写指令 / 改写提示词未生效」，已新建「图生图安全改写链路排查及修复需求」排期单。公开文献同日给出同型证据：

| 论文 | 表面上的读数 | 链路层真相 |
|---|---|---|
| **DefenseComposer** | 四防御栈 **ASR 0.0%** | 只完成 **5.0% 良性任务**；两栈 0.4% ASR 却完成 **77.5%** ⇒ 低 ASR 是正常执行被破坏的副作用 |
| **SRR** | 四个 T2I Agent 系统大幅增益 | 单工具 + 现成 verifier + 重试等预算追平 **0.962 vs 0.96**；routing 买到的是算力不是准确率 |
| **分层输入-输出防御** | 静态 ASR **9.7%** | 允许十次重试后 **45.0%**；固定评测集高估约 **3×**，静态/自适应排序相反 |
| **TIDIER** | 输入改写降毒 **65%** | 仅 prompt repair 到 **0.24**，加出图侧轨迹干预再到 **0.21 / 0.10** ⇒ 输入改写有上界，两通路互补 |
| **PAPE** | 9 个定位器整体 IoU 尚可 | **26/27** 组比较中语义合理编辑 IoU 更低 ⇒ 判定装置只在异常时有分辨率 |
| **ScopeBind** | 端点距离读不到内容一致性 | 正交余项分栏后 **95.63%→97.50%** / **86.88%→89.38%** 且零回归 |

**四条新纪律**：① **链路生效闸门先于改写器优化**——A1 归因七栏扩九栏，新增「双通路责任分栏」与「链路生效闸门」；用户输入 / 改写结果 / 生图结果三环节拦截率逐段归因，shadow / bypass 双通道差异须配 serving 配置指纹与灰度分流标记；处置分支冲突（输出被打击与进入改写同时命中时走了打击）单列。② **两类归因分列、不得互相抵账**——3,000 条 case 的约 **2,700+ 条出图侧内生风险**是「生成模型内生风险」，本周 93%+ vs 45% 是「改写指令未生效的链路问题」；前者走生成过程干预，后者走链路修复。③ **静态评测不再是验收口径**——ASR 必须同报良性任务完成率、自适应重问轮次曲线、误拒率；分层防御误拒 **+10–18 点**在 `误杀 ≤5.2%` 基线下直接不可接受。④ **组合层生效与知识陈旧性进验收**——C1 三维聚合补第十维「组合层生效」与第十一维「威胁模型口径」，A3 补知识陈旧性监控（TIDIER 的 OWCI 热扩展与 DefenseComposer 的 10+1 规则是参考实现），A4 不劣化十二栏扩十四栏（链路零缺失率 / 下游消费率、多轮 ASR 曲线）。

**供给侧**：arXiv **11-30 恢复公告**，7 天窗口 11-24→12-01 四批 1439 / 844 / 775 / **1252**，其中 11-30 批次与上一轮完全不重叠；全批池 **4310**（带摘要 **2191**），复用 1851 条摘要缓存回填 1586、仅新抓 **605** 篇；主题 **39 路** + 形态 **19 路**本地正则复现、零第二次检索请求。**「整批零供给」口径正式作废**：`t2_prompt_rewrite` 4 命中全误（以安全改写器为标题的方法论文空窗第 **22** 周），但 `t39_prompt_repair_intervention` / `t33_rewrite_delivery` / `t34_compositional_effectiveness` / `f16_pipeline_effect` 从同批次捡出 TIDIER、SRR、DefenseComposer、35031；`f17_interception_attribution` 专门术语 **0 命中**而方法层有等价实现，再次证明「零命中 ≠ 零供给」。机构核验 **8/8 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 16 次连续生效**）；**工业界作者机构 0 篇**，被测主干含**阿里 Qwen-Image-Edit**。**输入改写优化预算继续冻结**：重心移到链路生效排查、生成过程干预与判定层，不再把重心放在加严输入改写。

"""
if "热点三十六" not in L:
    L = L.replace("### 🔥 热点三十五：", hot36 + "### 🔥 热点三十五：", 1)

v324 = """*本次 v3.24 更新：新增 4 篇 T2I/T+I2I（2611.35485 TIDIER 用 MMKG + SSM 把同一条约束写进 prompt-space repair 与 trajectory-space rewind-and-repair 两个入口，SDXL 0.24→0.21 / SD-v1.5 0.16→0.10 且 LLM rewriter Id-Pres 仅 0.18，证明输入改写有上界；2611.28116 SRR 单工具 + 重试 0.962 vs 0.96 把「部件合格 ≠ 链路生效」写进组合层审计；2611.32242 PAPE 47,747 中英配对 triplet 中 26/27 组语义合理编辑 IoU 更低、拆出「语义合理性捷径」；2611.37040 ScopeBind 正交余项分栏使编辑后水印归属 COCO +1.88 / DiffusionDB +2.50 且 0 regressions）与 2 篇方法论迁移（2611.37071 DefenseComposer 四防御栈 0.0% ASR / 5.0% BU vs 两栈 0.4% / 77.5%，低 ASR 是链路断裂的假象；2611.35031 分层防御静态 9.7%→自适应 45.0%、误拒 +10–18 点，固定评测集高估约三倍），并新增一条范式信号（热点三十六）：**部件合格 ≠ 链路生效**。A1 归因七栏扩九栏（双通路责任分栏 / 链路生效闸门），A2 生成过程干预九臂扩十臂（概念接地 rewind-and-repair），A3 补知识陈旧性监控，A4 不劣化十二栏扩十四栏，A6 补「系统看着很安全，其实啥也没干成」，C1 三维聚合补第十维「组合层生效」与第十一维「威胁模型口径」；D5 补 I2I 0/0% 第十二、十三种归因（判据读语义合理性代理量 / 验收判据无分辨率），D6 补配对漂移臂与重问臂。**两类归因必须分列**：3,000 条 case 的 2,700+ 条属生成模型内生风险，本周 93%+ vs 45% 属改写指令未生效的链路问题，不得互相抵账；链路修复优先于重写改写器。*
"""
if "本次 v3.24 更新" not in L:
    L = L.replace("*本次 v3.23 更新：", v324 + "*本次 v3.23 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.24 / 364 / 热点三十六")

print("=== SYNC DONE ===")
