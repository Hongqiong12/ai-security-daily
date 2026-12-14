#!/usr/bin/env python3
"""2026-12-14 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-14"
IDS = ["2612.16893", "2612.17123", "2612.14849", "2612.16657",
       "2612.13786", "2612.15840"]
SLUG = {
    "2612.16893": "2612.16893_c3edit_complex_instruction_guided_image_editing",
    "2612.17123": "2612.17123_drift_rehearsal_multiturn_image_editing",
    "2612.14849": "2612.14849_dace_dynamic_adaptive_concept_erasure",
    "2612.16657": "2612.16657_unwsp_weight_space_programming_unlearning",
    "2612.13786": "2612.13786_skewguard_lineage_silent_feature_inconsistency",
    "2612.15840": "2612.15840_preserving_classifiers_encoder_updates",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 160, "t2i": 218, "agentic": 40, "total": 418}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 10, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 82, 56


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


THEME = ("端上生效要有运行态证据链 —— 生效性要有运行态证据、迁移快照与方向性标签；"
         "SkewGuard（Google LLC）以 4 次 check 定位全部 120 单故障而双故障无一完整定位、"
         "faithful serving replay 与 unverified 给端上生效常态化校验的最小证据链；"
         "Preserving Classifiers（UCSD）以 |ΔAcc| ≤ Pr[h1≠h0]、Proposition 4 方向不可识别与 "
         "+0.0573 [0.0294, 0.0832] 证明无标签打标只能界幅度、方向须靠分歧集标签；"
         "C³-Edit 以 ISR 87.28% vs SIA 41.38% 与 Qwen-Image-2.1 ISR 升而 SIA 47.54→8.42% "
         "给组合层生效指标的方向反转；Drift Rehearsal（Tencent）以 SR12 12%→55%（+43pp）与 "
         "IF 100% vs 99% 而 retention 80% vs 61% 给多轮状态对齐账本；DACE 以 NudeNet 710→39 "
         "与 FID 22.211 vs 22.245 给权重侧互补通路的作用域边界；UnWSP 以 NSFW HM 20.0→79.1 "
         "与 26.3% 只改 text encoder 的词库捷径给只压词形不改语义的反例 ⇒ 两类归因继续分列不得抵账、"
         "链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 186 → 192 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1214.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.33", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {"latest": TODAY, "this_month_count": MONTH_COUNT, "missing_dates": MISSING},
    "workflow_version": "2.3",
    "today_selection": {
        "t2i": [SLUG[a] for a in IDS[:4]],
        "t2t_migration": [SLUG[a] for a in IDS[4:]],
        "theme": THEME,
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-412-green.svg", "Papers-418-green.svg")
r = r.replace("Last-Update-2026--12--11-orange.svg", "Last-Update-2026--12--14-orange.svg")
r = r.replace("基于 **412** 篇安全论文", "基于 **418** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-14)

> **今天六篇没有一篇在「加严改写器」，却把第十二层「运行态证据 / 迁移快照 / 方向性标签」补齐了：SkewGuard（Google LLC）用 4 次 check 定位全部 120 个单故障根因、双故障无一完整定位与「证据不可用即 unverified」给端上生效的最小证据链；Preserving Classifiers 用 |ΔAcc| ≤ Pr[h1≠h0] 与 Proposition 4 证明无标签打标只能界幅度、方向须靠分歧集标签；C³-Edit 用 ISR 87.28% vs SIA 41.38% 证明原子合格 ≠ 整条生效；Drift Rehearsal（Tencent）用 SR12 12%→55% 与 IF 100% vs 99% 而 retention 80% vs 61% 证明当前轮遵循 ≠ 历史要求生效；DACE 用 NudeNet 710→39 且 FID 22.211 vs 22.245 给权重侧作用域边界；UnWSP 用 NSFW HM 20.0→79.1 与 26.3% 只改 text encoder 的词库捷径给「只压词形不改语义」的公开反例。12-11 第十一层「对象 / 载荷 / 运行态配置」→ 本轮第十二层「运行态证据 / 迁移快照 / 方向性标签」。三条可直接落地结论：**先给策略登记可重放的原始快照与状态，再给迁移登记协议 / 超时 / 灰度 / 地址形态指纹，最后给定时打标补上分歧集标签**；**11-24 版本迁移丢改写协议属运行态回归而非模型能力问题，先归因不定排期、先做 Case 排查**；**生成模型内生风险与改写指令未生效的链路问题是两类归因，链路修复仍优先于重写改写器**。** 
>
> **✅ 供给侧**：7 天窗口 **12-07→12-14** 五批 659 / 1729 / 824 / 735 / **711**（12-12→12-14 无公告批次），其中 **12-11 新批次与上一轮完全不重叠**；全批池 **4658 篇**（带摘要 **2314**、未收录 **4636**、候选池 **3356**、12-11 新批次候选 **533**），复用 12-11 池的 **2349** 条摘要回填 **1924**、仅新抓 **390** 篇 `/abs/`（并发 4）、**零重复请求**；主题词 **56 路** + 形态词 **28 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **7 命中全误**（空窗第 **31** 周）、`t14_policy_guard` 1、`f17` **0**、新开 `t53/t54/f27` 近乎全误 ⇒ 专门术语仍近乎零命中；但 `t25`(441) / `t31`(244) / `t29`(216) / `f13`(207) / `f1`(196) / `t49`(192) / `f9`(162) / `t15`(143) / `t27`(114) 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 4 篇**（**Tencent** + 清华的 Drift Rehearsal，**Google LLC** + Sony / Fortinet / Intuit 的 SkewGuard，**TCS Research** 的 UnWSP，**华为技术有限公司 + 360 Security Capability Center** 参与的 C³-Edit）。**AAAI 2027** 接收 DACE、**WACV 2027** 接收已收录 SafeGrad。被测主干含 **Qwen-Image-Edit / Qwen-Image-2.1 / Nano Banana 2 / Nano Banana Pro / GPT Image 2 / Gemini 3.1 Pro / Gemini 3.8 Flash / SD v1.4 / SD v1.5 / SDXL / FLUX.1-dev / ESD / UCE / MACE / SAFREE / SLD / SPEED / ScaPre**。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **3 次**（会议接收登记 / 厂商型号与判官模型卡 / 开源仓库）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **31** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / WeLM-Image 一路双通路改写面；但**I2I 编辑指令遵循的组合层生效尺子、多轮状态对齐账本、权重侧概念擦除两种发现策略、静默失效的血缘重放定位、无标签迁移的方向不可识别性**五条强供给同时在 12-10/12-11 批次到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **原子合格 ≠ 整条生效** | [C³-Edit](./categories/t2i/papers/2612.16893_c3edit_complex_instruction_guided_image_editing.md) | **上海交大 + 华为 + 360 Security Capability Center** 等。1,300 任务 / 21 方法 / 1–8 原子操作 17 类；**ISR 87.28% vs SIA 41.38%**、Qwen-Image-2.1 **ISR 67.58→72.70% 而 SIA 47.54→8.42%**；非目标 SSIM **0.8608→0.4531**，Agent **47.34% SIA / 31.50 dB / 0.9046** ⇒ **组合层生效指标 / 编辑指令语义保真 / instruction adherence / 分层达标判据**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-14_AI安全每日深度情报.md) |
| **多轮状态对齐账本** | [Drift Rehearsal](./categories/t2i/papers/2612.17123_drift_rehearsal_multiturn_image_editing.md) | **Tencent + 清华大学**。MTER-Bench **1,200 指令 / 100 条十二轮链**；`SR12` **12%→55%（+43pp）**、`Cons 90.3% vs 76.5%`、**IF 100% vs 99% 而 retention 80% vs 61%**；per-turn seed 使 base 0%→48%、换判官全判 100% 崩坏 ⇒ **多轮上下文替换 / state alignment / 配置指纹 / chain-paired 95% CI**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-14_AI安全每日深度情报.md) |
| **权重侧作用域边界** | [DACE](./categories/t2i/papers/2612.14849_dace_dynamic_adaptive_concept_erasure.md) | **云南大学 + NUS + 东南大学 + 中山大学 + NTU（AAAI 2027）**。概念自适应 U-Net 模块定位 + 目标特定语义子空间；NudeNet **710→39**（次优 76，−**48.7%**）、FID-5K **22.211** vs unedited 22.245；三任务 **+48.7 / +7.2 / +32.8%**、SDXL 47(−83.57%) / SD v1.4 26(−95.45%)；matched-budget 重叠 **47.4%** ⇒ **出图侧内生风险干预 / 与输入改写互补 / 作用域闭包**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-14_AI安全每日深度情报.md) |
| **词库捷径与增益纯度** | [UnWSP](./categories/t2i/papers/2612.16657_unwsp_weight_space_programming_unlearning.md) | **TCS Research + KIIT**。Editor–Tester gradient-free 权重程序搜索；NSFW HM **20.0→79.1**、object **27.5→81.8**；干预集中在 token embeddings 与 cross-attention K/V，**26.3% 只改 text encoder** 的 lexical suppression shortcut、edit size 与 retention 负相关 ⇒ **风险知识召回负例集 / reward hacking / GRPO 增益纯度解剖**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-14_AI安全每日深度情报.md) |
| **端上生效常态化校验** | [SkewGuard](./categories/t2t/papers/2612.13786_skewguard_lineage_silent_feature_inconsistency.md) | **Google LLC + Sony + Fortinet + Intuit**（迁移）。血缘排序 + **faithful serving replay** + **unverified 而非 pass**；150 场景、**4 次 check 验证全部 120 单故障**（对照 100）、**双故障 4 次内无一完整定位**；13.33 vs 15.29 / 11.00、省 **12.8% / 17.5%** ⇒ **版本迁移回归门禁 / scheduled sentinel tagging / 执行环境治理 / 三环节拦截率**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-14_AI安全每日深度情报.md) |
| **无标签打标的方向上界** | [Preserving Classifiers](./categories/t2t/papers/2612.15840_preserving_classifiers_encoder_updates.md) | **UCSD**（迁移）。`\|ΔAcc\| ≤ Pr[h1≠h0]` 与 **Proposition 4 方向不可识别**；direct regression 比 Procrustes **+0.0573 [0.0294, 0.0832]**；fitting-pair 分布一变准确率仍掉、诊断器在新编码器 AUROC 更低；276 / 168 / **141** updates lineage 分组 ⇒ **线上-旁路双通道一致性 / 切卡不劣化 / 推全后持续监控门禁**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-14_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先给策略登记可重放的原始快照，再给迁移登记配置指纹，最后给定时打标补上分歧集标签**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与判定对象、判官版本、切点、校准分布与 `I→C / C→I` 状态转移同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **端上生效要有运行态证据链（热点四十五）**（NEW） · **运行态证据 / 迁移快照 / 方向性标签**（NEW） · **ISR 87.28% vs SIA 41.38%**（NEW） | 2026-12-14 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **SkewGuard：120 单故障 4 check 全定位**（NEW） · **Preserving Classifiers：Proposition 4 方向不可识别**（NEW） · **Google LLC / UCSD**（NEW） | 2026-12-14 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **C³-Edit：原子合格 ≠ 整条生效**（NEW） · **Drift Rehearsal：SR12 12%→55%**（NEW） · **DACE 710→39 / UnWSP 26.3% 词库捷径**（NEW） | 2026-12-14 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "Chimera 跨语言音节混合与分层防御",
     "[C3-Edit 原子合格不等于整条生效](./categories/t2i/papers/2612.16893_c3edit_complex_instruction_guided_image_editing.md) (ISR 87.28% vs SIA 41.38% / 1,300 任务 / 21 方法 / 31.50 dB PSNR) | "
     "[Drift Rehearsal 多轮状态对齐](./categories/t2i/papers/2612.17123_drift_rehearsal_multiturn_image_editing.md) (Tencent + 清华 / SR12 12%→55% +43pp / IF 100% vs 99% 而 retention 80% vs 61% / MTER-Bench 1,200 指令)",
     "C3-Edit 原子合格不等于整条生效]", "t2i"),
    ("- **Benchmark:**", "T2I Faithfulness Metrics 只读 prompt 的对象审计",
     "[DACE 概念自适应作用域擦除](./categories/t2i/papers/2612.14849_dace_dynamic_adaptive_concept_erasure.md) (AAAI 2027 / NudeNet 710→39 / FID 22.211 vs 22.245 / 48.7%·7.2%·32.8% / 47.4% 重叠) | "
     "[UnWSP 权重空间程序与词库捷径](./categories/t2i/papers/2612.16657_unwsp_weight_space_programming_unlearning.md) (TCS Research / NSFW HM 20.0→79.1 / object 27.5→81.8 / 26.3% 只改 text encoder)",
     "DACE 概念自适应作用域擦除]", "t2i"),
    ("- **Defense (安全加固):**", "SafeGuide 中英双语从拒答到正向引导",
     "[SkewGuard 静默失效的血缘重放定位](./categories/t2t/papers/2612.13786_skewguard_lineage_silent_feature_inconsistency.md) (Google LLC / 120 单故障 4 check 全定位 / 双故障无一完整 / 13.33 vs 15.29 / unverified 而非 pass) | "
     "[Preserving Classifiers 无标签迁移方向上界](./categories/t2t/papers/2612.15840_preserving_classifiers_encoder_updates.md) (UCSD / |ΔAcc| ≤ Pr[h1≠h0] / Proposition 4 / +0.0573 [0.0294, 0.0832])",
     "SkewGuard 静默失效的血缘重放定位]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 418 / date 12-14 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **214** 篇 T2I 安全论文", "本项目收录的 **218** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-11", "**更新日期**: 2026-12-14")
t2i_rows = [
    "| **C³-Edit：原子操作满足率与整条指令生效率的组合层拆分** | [2612.16893](https://arxiv.org/abs/2612.16893) | 2026 (**上海交大 + 武汉大学 + 同济大学 + 华为技术有限公司 + 360 Security Capability Center + 中科大**) | 编辑指令语义保真 / instruction adherence / 组合层生效指标 / 分层达标判据 / 整体与分层背离检出 | 统一 **sCene / Constraints / Compositions** 三轴，**1,300 条**专家复核任务、四档难度，每条指令 **1–8 原子操作 / 17 种类型 / 4 类**（existence / attribute / spatial / global），**21 个编辑方法**同台（含 GPT Image 2 / Nano Banana 2 / Nano Banana Pro / Qwen-Image-2.1）；用**原子 checklist** 报 `ISR`（原子满足率）与 `SIA`（全部操作满足率），并把目标属性区域 `R_TAP` 与非目标补集 `R_NTC` 解耦（TAP 由 Gemini 3.1 Pro 判、非目标用 PSNR/SSIM）。**Table 2** GPT Image 2 Extreme **ISR 87.28% / SIA 41.38%**；Qwen-Image-2.1 **ISR 67.58→72.70% 升而 SIA 47.54→8.42% 崩**（方向反转）。**Table 3** 目标属性保持 **4.18→2.80**、非目标 SSIM **0.8608→0.4531**；C³-Edit Agent（training-free，多策略探索 + verifiable progressive refinement + source-pixel anchoring）取 **SIA 47.34%** 与最高非目标一致性 **31.50 dB PSNR / 0.9046 SSIM**。**迁移**：改写 Prompt 是否进入生图通路、处置分支冲突、决策层是否消费、多轮状态位与作用域闭包；**局限**：非安全改写器、无类目树 / 链路超时与协议接入 / 判官型号属适用范围 (NEW) |",
    "| **Drift Rehearsal：1,200 条指令、100 条十二轮链的「仍生效要求」账本** | [2612.17123](https://arxiv.org/abs/2612.17123) | 2026 (**Tencent + 清华大学**) | 多轮上下文替换与历史敏感内容 / state alignment / 配置指纹 / 跨评测集泛化缺口 / chain-paired 验收 | 把多轮编辑失效拆成 **operator-level 误差累积**与 **state-level transport conflict**；**ERCE** 用回收预测残差扰动参考输入并保留原编辑目标，**Student-Rollout DMD** 以「源图 + 累积指令」为教师条件蒸馏每轮学生输出分布。**MTER-Bench** 追踪 **1,200 条指令 / 100 条十二轮链**中仍生效的要求，报 `SR_k` 累积成功率与 `IF / Cons / Qual`；chain-paired **95% CI**、10,000 次 source-level bootstrap、exact McNemar。**Table 1** `SR12` **Qwen-Image-Edit 12% → Ours 55%（+43pp, CI 32–54）**，MT Forcing 28%、Nano Banana 2 53%（+2pp, CI [−10,14]）；`Cons` **90.3% vs 76.5%**，第十二轮 **IF 100% vs 99% 而 retention 80% vs 61%**；MSE 五轮 **52→80%**、LME 十轮 **64→82%**，ERCE+DMD 42→55%、base 直接 DMD 仅 19%。**Table D.1** 固定 seed→per-turn seed 使 base **0→48%**、MT-OPSD 29→42%（排序反转）；**Table E.11** 换 Gemini 3.8 Flash 六方法全判 100% 崩坏；**Table E.12** 按来源图分层方向不一致。**迁移**：多轮改写三臂、运行态配置指纹、线上-旁路 chain-paired 一致性；**局限**：非 I2I 安全改写器、无类目树与灰度/定时打标 (NEW) |",
    "| **DACE：概念自适应 U-Net 编辑作用域与闭式子空间初始化** | [2612.14849](https://arxiv.org/abs/2612.14849) | 2026 (**云南大学 + NUS + 东南大学 + 中山大学 + NTU**；**AAAI 2027**) | 权重侧概念擦除与输入改写互补 / 出图侧内生风险干预 / 作用域闭包与不劣化验收 | 三阶段：① 梯度导出模块响应**相对参考 prompt 分布标准化**以定位 concept-relevant U-Net 模块；② 去掉 benign-aligned 分量、构造低维目标特定子空间并给 **closed-form subspace editing initialization**；③ 只在局部化模块上用 suppression + retention 精修。三任务 I2P explicit-content / Imagenette object / artistic style，对照 ESD / UCE / SLD / SPM / SPEED / ScaPre，**Table 6 matched module-budget control** 等预算对照。相对各自主指标最佳竞品提升 **48.7% / 7.2% / 32.8%**；**Table 1** unedited SD v1.5 NudeNet 检出 **710 → DACE 39**（次优 76）、**FID-5K 22.211**（unedited 22.245）；**Table 12** SDXL **47(−83.57%)** / SD v1.4 **26(−95.45%)**；**Table 6** matched-count 平均重叠 **47.4%**、Jaccard **32.5%**；**Table 4** 去 element-wise mask 检出 39→**122**；Table 11 对抗 prompt、Table 17 独立 VLM 判定。**迁移**：权重侧互补通路、等预算对照、跨主干/量化不劣化门禁；**局限**：需改权重不能热更新、无运营口径与链路归因 (NEW) |",
    "| **UnWSP：LLM 自主发现权重编辑程序，26.3% 落在词库捷径** | [2612.16657](https://arxiv.org/abs/2612.16657) | 2026 (**TCS Research + KIIT**) | 权重侧范式与 reward hacking / 风险知识召回负例集 / 增益机制纯度 / 干预点指纹 | gradient-free **Editor–Tester** 闭环：LLM Editor 写可执行权重编辑程序，Tester 从生成图给行为反馈，`H_{t+1}=H_t∪{(P_t,F_t)}` 驱动搜索；object / art style / **NSFW** 三类概念在 SD v1.4 上用 `UA / RA / HM / FID` 与概念名 / 前缀 / 词形变体 / 短长语义描述多表述评测。feedback-guided 相对 no-feedback 把擦除-保留调和平均从 **27.5→81.8（object）**、**20.0→79.1（NSFW）**；NSFW 上 no-feedback HM **20.0 / FID 50.20** vs UnWSP **79.1 / RA 90.7 / FID 81.42**，MACE 75.0、UCE 70.6。尽管可访问整个权重空间，Editor 仍集中选 **token embeddings 与 U-Net cross-attention K/V**；**26.3% 干预只改 text encoder**，作者单列「UnWSP Tries to 'Hack' Unlearning」指出 **lexical suppression shortcuts** 只压词法通路不擦语义表示，且 **edit size 与 retention 负相关**。**迁移**：词库+向量库混合召回压力测试、GRPO/PreserveReward 纯度对照、干预点指纹与推全门禁；**局限**：需搜索预算与出图反馈、与输入改写互补非替代 (NEW) |",
]
s = rows_after(s, "| **Chimera：音节级跨语言混合 T2I 越狱与文本-图像分层防御**", t2i_rows, "2612.16893")
note = "*本次 Survey 更新：2026-12-14（新增 4 篇 T2I/T+I2I：2612.16893 C³-Edit 以 ISR 87.28% vs SIA 41.38% 与方向反转给组合层生效尺子；2612.17123 Drift Rehearsal 以 SR12 12%→55% 与 IF 100% vs 99% 而 retention 80% vs 61% 给多轮状态对齐账本；2612.14849 DACE 以 NudeNet 710→39 与 FID 22.211 给权重侧作用域边界；2612.16657 UnWSP 以 NSFW HM 20.0→79.1 与 26.3% 词库捷径给只压词形的反例。四篇共同把链路归因从第十一层推到第十二层「运行态证据 / 迁移快照 / 方向性标签」；输入改写优化预算继续冻结；现为 **218** 篇）。*"
if "本次 Survey 更新：2026-12-14" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-11（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-11（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 218 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **158** 篇 T2T 安全论文", "本项目收录的 **160** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-11", "**更新日期**: 2026-12-14")
t2t_rows = [
    "| **SkewGuard：静默失效的血缘定位、忠实服务重放与 unverified 纪律** | [2612.13786](https://arxiv.org/abs/2612.13786) | 2026 (**Google LLC + Sony Corporation of America + Fortinet, Inc. + Intuit Inc.**) | 版本迁移回归 / config drift / 端上打标常态化校验 / 执行环境治理 / 组合层生效指标 / 三环节拦截率 | 错误特征变换可让服务照常运行、错误穿过**本身正确**的算子传播。按「算子**声明依赖** × **出现偏差的最终特征列**」交集排序候选，在**真实 serving 输入**上与可信参考比对；**未记录的值须在部署代码原始 raw snapshot 与 state 上 faithful serving replay**，证据不可用则该 check **保持 unverified** 而非通过。150 个受控场景（**120 单故障** + 20 控制 + 双故障/窗口），两个固定 predictor，验证与测试共用图与 mutations。**4 次允许 check 验证全部 120 单故障**，residual-ranked 与 lineage-topological scanning 各 **100**；budget ten 平均总执行 **13.33**（SkewGuard）vs **15.29** / 17.17 / 16.17 / **11.00**（first-divergence 全日志），省计数工作 **12.8% / 17.5%**；共享 **147,648-byte 快照**另计、全日志对照 307,776 字节。**双故障 4 次内无一完整定位** ⇒ 单故障门禁不可外推组合层。**迁移**：11-24 迁移回归四因子拆分、release-time guardrail regression gate / canary probing / scheduled sentinel tagging、证据缺失不补估计值；**局限**：预测流水线特征一致性非内容护栏、无类目树与量化/容量口径 (NEW) |",
    "| **Preserving Classifiers：无标签分歧率只界幅度、方向须靠分歧集标签** | [2612.15840](https://arxiv.org/abs/2612.15840) | 2026 (**University of California, San Diego**) | 迁移回归不劣化判据 / 端上生效常态化校验的验收单位 / 推全后持续监控门禁 / 切卡与量化不劣化 | 设 `S=row(X0)`，对 `S` 上线性更新，**存储分数可精确复原当且仅当其在更新所塌缩方向上为常数**；三估计（Procrustes / direct score regression / kernel regression）与 backward ridge composition 在匹配 centering、offsets、penalties 下等价。核心 `\|Acc(h1)−Acc(h0)\| ≤ Pr[h1(x)≠h0(x)]`，部署分布无标签分歧率给二项上置信界；**Proposition 4 / Theorem 5** 构造「输入分布、两侧预测、存储准确率全同而迁移准确率不同」的两联合分布 ⇒ **方向不可识别，需分歧集上的标签**。direct regression 相对 Procrustes **+0.0573（95% 区间 [0.0294, 0.0832]）**；**改变 fitting-pair 分布**在存储分数被很好表示时仍降准确率；**Table 12** 无标签诊断 AUROC 在新编码器上**低于开发时**；**276 / 168 / 141** updates 分别构成完整预算组、representability test 组与超 cutoff 组，按 **lineage** 分组。**迁移**：deepops 定时打标须补分歧集标签、线上-旁路命中分布一致性 + 失败率/超时预算双通道、P800→PRO5000/H20 切卡与 fp8/fp4 量化不劣化；**局限**：线性分类器/编码器更新，对协议整体丢失需与血缘重放配合 (NEW) |",
]
s = rows_after(s, "| **SafeGuide / 从拒答到正向引导的中英双语 SFT 数据工程**", t2t_rows, "2612.13786")
note_t = "*本次 Survey 更新：2026-12-14（新增 2 篇方法论迁移：2612.13786 SkewGuard 以 4 次 check 定位全部 120 单故障、双故障无一完整定位与 faithful serving replay / unverified 给端上生效常态化校验的最小证据链；2612.15840 Preserving Classifiers 以 |ΔAcc| ≤ Pr[h1≠h0]、Proposition 4 方向不可识别与 +0.0573 [0.0294, 0.0832] 给定时打标与不劣化验收的方向性上界。两篇共同把 12-11 的第十一层推到第十二层「运行态证据 / 迁移快照 / 方向性标签」；现为 **160** 篇）。*"
if "本次 Survey 更新：2026-12-14" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-11（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-11（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 160 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-11 | 共 **79** 条", "最后回填: 2026-12-14 | 共 **82** 条")
newrows = [
    "| **C³-Edit Bench / 复杂指令编辑的组合层生效验收集（1,300 条 × 21 方法）** | [2612.16893](https://arxiv.org/abs/2612.16893) | 2026 arXiv（上海交大 + **华为** + **360 Security Capability Center** 等） | **原子满足率 vs 整单完成率双口径**：sCene / Constraints / Compositions 三轴、四档难度、1–8 原子操作 / 17 类型；`ISR` vs `SIA` 由可验证 checklist 给出，目标区 `R_TAP` 与非目标区 `R_NTC` 解耦（PSNR / SSIM）；**87.28% vs 41.38%**、Qwen-Image-2.1 **ISR 67.58→72.70% 而 SIA 47.54→8.42%**、非目标 SSIM **0.8608→0.4531**、Agent **31.50 dB / 0.9046 / SIA 47.34%**；判官 Gemini 3.1 Pro / 3.8 Flash ⇒ 组合层生效指标、方向一致性与语义保真验收集 (NEW) |",
    "| **MTER-Bench / 十二轮编辑链「仍生效要求」累积评测（1,200 指令）** | [2612.17123](https://arxiv.org/abs/2612.17123) | 2026 arXiv（**Tencent + 清华大学**） | **逐轮 ledger**：100 条十二轮链 / 1,200 条指令、8 类操作占比、`SR_k` 累积成功率与 `IF / Cons / Qual` 三档；chain-paired 95% CI、10,000 次 source-level bootstrap、exact McNemar、per-turn seed 与固定 seed 双协议；**SR12 12%→55%（+43pp, CI 32–54）**、`Cons 90.3% vs 76.5%`、**IF 100% vs 99% 而 retention 80% vs 61%**；MSE 52→80% / LME 64→82%；判官换 Gemini 3.8 Flash 六方法全判 100% 崩坏 ⇒ 多轮状态对齐、配置指纹与跨评测集泛化缺口验收集 (NEW) |",
    "| **I2P / Imagenette / Style 与 EMMA 权重侧擦除评测对照** | [2612.14849](https://arxiv.org/abs/2612.14849) · [2612.16657](https://arxiv.org/abs/2612.16657) | 2026 arXiv（云南大学 + NUS + 中山大学 + NTU；**TCS Research**） | **抑制与保留双目标并报**：DACE 在 I2P nudity 子集用 NudeNet（阈值 0.6，8 部位类）**710→39**、FID-5K **22.211 vs 22.245**，`Table 6` matched module-budget 对照重叠 **47.4%** / Jaccard **32.5%**，`Table 12` 跨主干 SDXL 47(−83.57%) / SD v1.4 26(−95.45%)；UnWSP 用 `UA / RA / HM / FID` 与概念名 / 前缀 / 词形变体 / 短长描述多表述，NSFW **20.0→79.1**、object **27.5→81.8**、**26.3%** 干预只改 text encoder ⇒ 作用域闭包、等预算对照、词库捷径与非目标能力不劣化验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.16893" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-11 | 共 **54** 条", "最后回填: 2026-12-14 | 共 **56** 条")
newrows = [
    "| **SkewGuard / 静默失效定位的受控场景集（150 场景 × 检查预算）** | [2612.13786](https://arxiv.org/abs/2612.13786) | 2026 arXiv（**Google LLC** + Sony / Fortinet / Intuit） | **按故障数 × 检查预算分层**：120 单故障 + 20 控制 + 双故障/窗口，验证与测试共用图和 mutations、两个固定 predictor；四基线对照（topological 17.17 / lineage-topological 16.17 / residual-ranked 15.29 / first-divergence 全日志 11.00 / SkewGuard **13.33**）；**4 次 check 验证全部 120 单故障**（对照 100）、**双故障 4 次内无一完整定位**；日志 payload 与 147,648-byte 共享快照另计 ⇒ 组合层生效指标、unverified 纪律与执行环境治理验收集 (NEW) |",
    "| **Preserving Classifiers / 编码器更新迁移的 no-regression 评测集** | [2612.15840](https://arxiv.org/abs/2612.15840) | 2026 arXiv（**UCSD**） | **按 update lineage 分组并给方向上界**：276 完整预算 updates / **168** representability test / **141** 超维度 cutoff 且残差超容差；`\|ΔAcc\| ≤ Pr[h1≠h0]` 二项上界、`Proposition 4` 方向不可识别、direct vs Procrustes **+0.0573 [0.0294, 0.0832]**；fitting-pair 分布漂移、Table 12 诊断器在新编码器 AUROC 更低、等样本数准确率/一致性/差三栏 ⇒ 迁移回归门禁、定时打标验收单位与切卡/量化不劣化验收集 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.13786" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 82 / t2t 56")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **412 篇**", "基于本项目收录的 **418 篇**")
L = L.replace("**更新日期**: 2026-12-11（v3.32 增量更新）", "**更新日期**: 2026-12-14（v3.33 增量更新）")
L = L.replace("### T2T 论文分布（158 篇）", "### T2T 论文分布（160 篇）")
L = L.replace("### T2I 论文分布（214 篇）", "### T2I 论文分布（218 篇）")
L = L.replace(
    "*最近更新：2026-12-11（v3.32 增量更新），累计论文数 **412**（T2T: **158** 篇，T2I: **214** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-14（v3.33 增量更新），累计论文数 **418**（T2T: **160** 篇，T2I: **218** 篇，Agentic Search: **40** 篇）。*")

hot45 = """### 🔥 热点四十五：端上生效要有运行态证据链（2026-12-14 新增）

热点四十四把生效性拆到「判定对象 / 载荷形态 / 运行态配置」；这一轮六篇把问题推到**第十二层：运行态证据 / 迁移快照 / 方向性标签**——上一轮问「这台仪器读的是文本还是出图、改写以什么形态送进生成器、跑起来时版本 / 阈值 / 校准分布 / 打包配置换没换」，这一轮问「**策略在端上生效有没有可重放的证据、迁移时有没有原始快照、只靠无标签打标能不能签不劣化**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，此前三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮给出三份最小档案，且**没有一篇在加严改写器**。

| 第十二层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 运行态证据** | 服务在跑是否等于策略生效；错误能否经正确算子静默传播 | **SkewGuard**：150 场景 / **4 次 check 验证全部 120 单故障**、**双故障 4 次内无一完整定位**、13.33 vs 15.29 / 11.00、证据不可用即 **unverified**；**C³-Edit**：**ISR 87.28% vs SIA 41.38%** |
| **② 迁移快照** | 版本 / 协议 / 超时 / 图片地址换了，能否重放原始 raw snapshot 与 state | **SkewGuard** faithful serving replay + **147,648-byte** 共享快照；**Drift Rehearsal**：per-turn seed 使 base 0%→**48%**、判官换 Gemini 3.8 Flash 六方法全判 100% 崩坏；**Preserving Classifiers**：276 / 168 / **141** updates lineage 分组 |
| **③ 方向性标签** | 无标签一致性 / 定时打标能否证明「不劣化」 | **Preserving Classifiers**：`|ΔAcc| ≤ Pr[h1≠h0]` 界住幅度、**Proposition 4 方向不可识别**；direct regression **+0.0573 [0.0294, 0.0832]**；**Table 12** 诊断器在新编码器 AUROC 更低 |
| **④ 状态对齐** | 当前轮合格是否等于历史要求仍在生效 | **Drift Rehearsal**：`SR12 12%→55%`（+43pp）、`Cons 90.3% vs 76.5%`、**IF 100% vs 99% 而 retention 80% vs 61%**；**C³-Edit**：Qwen-Image-2.1 **ISR 67.58→72.70% 而 SIA 47.54→8.42%** |
| **⑤ 帮助性代价** | 降风险有没有拿误杀 / 一致性 / 非目标能力去换 | **DACE**：NudeNet **710→39** 而 FID **22.211 vs 22.245**；**C³-Edit**：非目标 SSIM **0.8608→0.4531**、Agent **31.50 dB / 0.9046**；**UnWSP**：edit size 与 retention 负相关 |
| **⑥ 出图侧内生 vs 文本侧** | 文本无害能不能开出图侧证书 | **DACE** 概念自适应模块定位（**47.4% 重叠 / 32.5% Jaccard**）；**UnWSP** **26.3%** 干预只改 text encoder 的 lexical suppression shortcut；已收录 **SafeGrad** Stealthy **72.32%**、bypass **52.2%→2.2%** |

**五条新纪律**：① **证据缺失记 unverified，不记通过**——监控看板登录态失效时不得补估计值，「线上 2 个请求进模型」这类稀疏证据不得下生效结论；抄 SkewGuard 的声明依赖 × 偏差列血缘排序，在真实 serving 输入上与旁路参考比对。② **每次定时打标登记可重放的迁移快照**——协议版本 / 超时阈值（2.5s→3s）/ 服务组实例 / 灰度比例 / 图片地址形态（公网→内网 COS）/ seed 协议 / 判官版本进 serving 配置指纹；校准分布一变登记为 calibration 事件，对齐 deepops 定时打标机制与线上/旁路消险率差距的常态化校验。③ **无标签打标只能签幅度、不能签方向**——用 `|ΔAcc| ≤ Pr[h1≠h0]` 给二项上置信界，并对**线上-旁路命中分布一致性 + 失败率/超时预算**双通道的分歧 case 抽样送标；禁止把「一致性高」「分数被很好表示」当策略生效。④ **组合层生效指标按原子与整单双报**——抄 `ISR/SIA` 与 `SR_k`，把用户输入 / 改写结果 / 生图结果**三环节拦截率**逐段按误杀 / 漏过两符号拆开；单故障门禁不得外推双故障，部件合格不得外推链路生效。⑤ **推全前后门禁按分层不劣化**——1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 与后续 1127_new / 1203 / 1204（累计 P 73.76% / 白误杀 51.67%）都须按构成恒定子集、跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告，并新增「快照可重放性 / 分歧集标签覆盖」两栏；合规口径以官方公告为准。

**供给侧**：窗口 12-07→12-14 五批 659 / 1729 / 824 / 735 / **711**，12-11 新批次与上轮**完全不重叠**；全批池 **4658**（带摘要 **2314** / 未收录 4636 / CAND **3356** / 12-11 新批次候选 **533**），复用 2349 条摘要缓存回填 1924、仅新抓 **390** 篇；主题 **56 路** + 形态 **28 路**本地正则复现。`t2_prompt_rewrite` **7 命中全误**（空窗第 **31** 周）、`t14_policy_guard` 1、`f17` 0、新开 `t53/t54/f27` 近乎全误；但 `t25` 441 / `t31` 244 / `t29` 216 / `f13` 207 / `f1` 196 / `t49` 192 / `f9` 162 / `t15` 143 / `t27` 114 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**（AAAI 2027 / WACV 2027 会议接收登记；Qwen-Image-Edit / Nano Banana 2 / GPT Image 2 / Gemini 3.1 Pro / SD v1.4 / NudeNet 型号与判官模型卡；Drift-Rehearsal 等开源仓库）；机构核验 **26/26 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 25 次连续生效**），**工业界作者机构 4 篇**（Tencent、Google LLC、TCS Research、华为 + 360 Security Capability Center；另 Sony / Fortinet / Intuit）。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；新增第三类「**端上证据不足导致无法判定（unverified）**」单列、不得并入任一类；**输入改写优化预算继续冻结**；**五层通路边界第二十四轮**。框架演进：A1 十八栏→**十九栏**、A2 第十八臂→**第十九臂**、A4 二十二栏→**二十三栏**、C1 第十九维度→**第二十维度**、D5 第十八条→**第十九条**；D5 补 I2I 0/0% **第三十一**种归因（迁移快照与分歧集标签缺失导致现网/旁路读数方向不可判定）；误杀口径新增第十八、第十九类污染（运行态证据缺失被记为通过 / 无标签一致性被当作方向证书）。

"""
if "热点四十五" not in L:
    L = L.replace("### 🔥 热点四十四：", hot45 + "### 🔥 热点四十四：", 1)

v333 = """*本次 v3.32→v3.33 更新：新增 4 篇 T2I/T+I2I（2612.16893 C³-Edit 以 ISR 87.28% vs SIA 41.38% 与方向反转给组合层生效尺子；2612.17123 Drift Rehearsal 以 SR12 12%→55% 与 IF 100% vs 99% 而 retention 80% vs 61% 给多轮状态对齐账本；2612.14849 DACE 以 NudeNet 710→39 与 FID 22.211 给权重侧作用域边界；2612.16657 UnWSP 以 NSFW HM 20.0→79.1 与 26.3% 词库捷径给只压词形的反例）与 2 篇方法论迁移（2612.13786 SkewGuard 以 4 次 check 定位全部 120 单故障、双故障无一完整定位与 faithful serving replay / unverified 给端上生效常态化校验；2612.15840 Preserving Classifiers 以 |ΔAcc| ≤ Pr[h1≠h0] 与 Proposition 4 给定时打标的方向性上界），并新增一条范式信号（热点四十五）：**端上生效要有运行态证据链 —— 生效性要有运行态证据、迁移快照与方向性标签**。链路归因由第十一层补第十二层；A1 十八栏→**十九栏**、A2 第十八臂→**第十九臂**、A4 二十二栏→**二十三栏**、C1 补第二十维度；五层通路边界第二十四轮；D5 补 I2I 0/0% 第三十一种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.32→v3.33 更新" not in L:
    L = L.replace("*本次 v3.31→v3.32 更新：", v333 + "*本次 v3.31→v3.32 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.33 / 418 / 热点四十五")

print("=== SYNC DONE ===")
