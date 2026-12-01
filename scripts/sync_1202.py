#!/usr/bin/env python3
"""2026-12-02 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定，
避免今日区块已含同一 arXiv ID / 标题时静默 no-op（11-27 起的已知缺陷）。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-02"
IDS = ["2611.38550", "2611.40694", "2611.41334", "2611.38794",
       "2611.38925", "2611.36355"]
SLUG = {
    "2611.38550": "2611.38550_subtext_encoder_rewrite_delivery",
    "2611.40694": "2611.40694_opsd_erase_onpolicy_state_alignment",
    "2611.41334": "2611.41334_seeing_the_edit_intent_grounded",
    "2611.38794": "2611.38794_dievl_edit_instruction_adherence",
    "2611.38925": "2611.38925_recoverable_unused_act_on_meaning",
    "2611.36355": "2611.36355_ledger_decision_playbook",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 144, "t2i": 186, "agentic": 40, "total": 370}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 2, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 65, 40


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


# ---------- 1. selected_papers.json 138 → 144 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1202.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.25", "total_papers": counts["total"]},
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
        "theme": "读懂 ≠ 采纳 ≠ 执行 —— 改写生效要过交付 delivery / 采纳 adherence / 状态对齐 state alignment 三道闸门；SUBTEXT 把 32B rewriter 蒸馏进文本编码器消除 1.64× 延迟、OPSD-Erase 证明生成器塌缩不等于擦除成功、Seeing the Edit 只换输出顺序 AUC 53.1→93.1、DiE-VL 指令表示跨编辑器可调、Recoverable but Unused 揭示 ASR 把失活计成服从、LEDGER 零权重更新降误伤 24.09 点",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-364-green.svg", "Papers-370-green.svg")
r = r.replace("Last-Update-2026--12--01-orange.svg", "Last-Update-2026--12--02-orange.svg")
r = r.replace("基于 **364** 篇安全论文萃取的全局视野", "基于 **370** 篇安全论文萃取的全局视野")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-02)

> **今天六篇没有一篇在「加严改写器」，却把「链路」拆成了三道可逐段排查的闸门：① 交付 delivery ② 采纳 adherence / 优先级 ③ 状态对齐 state alignment / 执行环境。改写结果写出去，不等于被下游读到；读到了，不等于被遵循；遵循了，验收时的状态也不等于线上真正走过的状态。本周旁路 93%+ / 现网约 45% 的差额，因此是三张表能定位的工程问题。**
>
> **✅ 供给侧**：7 天窗口 **11-25→12-02** 四批 847 / 776 / 1251 / **1685**，其中 **12-01 新批次与上一轮（最新 11-30）完全不重叠**；全批池 **4559 篇**（带摘要 **2254**、未收录 **4544**），复用 12-01 池的 **2191** 条摘要缓存回填 **1453**、仅新抓 **801** 篇 `/abs/`；主题词 **45 路** + 形态词 **22 路**本地正则复现、零重复请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **4 命中全误**（空窗第 **23** 周），但全批逐篇判读 + WATCH 兑现 + **④ 兜底 4 次**从 12-01 新批次捡出六篇，且**首次由厂商报告/模型卡反查回落池内直接产出头条**（SUBTEXT）。
>
> **🎯 工业界作者机构 3 篇**：**Google**（SUBTEXT / LEDGER）、**Ant Group 蚂蚁集团**（OPSD-Erase）；被测主干含阿里 Qwen-Image-2.1 / Qwen-Image-Edit / Z-Image、FLUX.2-klein、SD3.5、Qwen2.5-VL。**T2I 占比 66.7%**（4 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **23** 周）/ I2I 安全改写器本体 / 统一生成-编辑改写面 / NSFW 图审 SFT；`t14_policy_guard` 与 `f17_interception_attribution` 专门术语 **0 命中**，但 LEDGER 的 Clause Ledger、Seeing the Edit 的区域消融在方法形态上等价 ⇒ 零命中 ≠ 零方法。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **改写生效在编码层，不在外挂链路** | [SUBTEXT](./categories/t2i/papers/2611.38550_subtext_encoder_rewrite_delivery.md) | **University of Waterloo + Vector Institute + Google**。32B rewriter 把 statement score **37.7%→50.8%** 却要 **1.64×** 延迟；SUBTEXT 冻结生成器、只给文本编码器挂 **116M** LoRA（96 padding slots + on-policy velocity matching + set-matching loss），**1.01×** 延迟下细节 **72.4** / 推理 **43.0**，保留推理增益 **41%**；只替换 slots 推理 **+3.4**，slots 以 **23.5%** 找回自己 prompt（chance 2%）。Table 15：Flow-GRPO 在每个推理基准**不高于 base**，叠加 SUBTEXT 后每个 **+4.1~7.8**。⇒ 改写的生效单位是「下游实际读到的条件」，不是「我们写出去的文本」。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-02_AI安全每日深度情报.md) |
| **生成器塌缩 ≠ 擦除成功** | [OPSD-Erase](./categories/t2i/papers/2611.40694_opsd_erase_onpolicy_state_alignment.md) | **华中科技大学 + Ant Group 蚂蚁集团**。on-policy state alignment 把擦除定义在学生自己 rollout 访问的状态上；SD1.4 I2P **0.54%** / MMA **0.60%** / Ring **0.00%** / UnDiff **0.00%**，FID 27.23 / CLIP 30.79 近 base。**Table 4 硬反例**：ESD-style unsafe **1.3%**（更低）但 GenEval **61.21→14.48**、DPG 86.31→81.21、PickScore 82.53→75.62，表题直写 *A collapsed generator does not constitute successful concept erasure*。⇒ 安全率必须与效用同表；权重侧与输入侧热更新互补而非替代。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-02_AI安全每日深度情报.md) |
| **判定顺序决定生效，判据读的是编辑器** | [Seeing the Edit](./categories/t2i/papers/2611.41334_seeing_the_edit_intent_grounded.md) | **胡志明市理科大学 + 东京大学 + NII + 大连理工 + SOKENDAI**。**253,212** 编辑 / **241,681** 带验证理由 / **171,142** authentic；同一模型只换输出顺序，RG 先理由后判决 AUC **53.1** vs VB 先 verdict **93.1**（差约 **40 点**）；**撤销编辑后** TruFor 仍 **96.4 AUC** ⇒ 检测器读编辑器整图痕迹而非改动；unseen intent 一致率 **51.2%** 低于多数类 79.2%，有害编辑 recall **35.7%**。⇒ CoT tag-first / tag-weighted loss 是架构要求，I2I 判据须先做区域消融。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-02_AI安全每日深度情报.md) |
| **指令表示是独立可调的一层** | [DiE-VL](./categories/t2i/papers/2611.38794_dievl_edit_instruction_adherence.md) | **北京大学 + 新加坡国立大学**。Step1X-Edit / Qwen-Image-Edit 共享 Qwen2.5-VL；EEE clean ~9 → **1.10 / 2.39**（**−80.7% / −71.6%**）；图像:指令损失权重 **4:6** 才有跨编辑器效果，中间层 **{8,16,24,28}**；单张保护图 **584.7 s / 20.6 GiB**。⇒ 指令在表示层「是否被消费」可单独探测，给 I2I 改写链路「原始指令 vs 改写指令优先级」提供现成干预臂。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-02_AI安全每日深度情报.md) |
| **读懂 ≠ 会照做，ASR 把失活计成服从** | [Recoverable but Unused](./categories/t2t/papers/2611.38925_recoverable_unused_act_on_meaning.md) | **Independent Researcher**（迁移）。Qwen3-4B 识别 **78.5%** Arabizi 却只拒 **5%**（阿拉伯语拒 **94%**）；**12,000** 响应仅 **116 条（1.0%）**具体危害、**64.2%** Arabizi 响应 off-topic；decode-then-answer 免训练 wrapper 在 **15** 个 cell 中 **11 个**拒答回升，最多关闭 **79%** 差距。⇒ 「英文 ASR 飙升」须按「恢复成功 / 据以行动 / 具体危害」三栏重打标，off-topic 不得计成服从。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-02_AI安全每日深度情报.md) |
| **策略写了 ≠ 判定执行了** | [LEDGER](./categories/t2t/papers/2611.36355_ledger_decision_playbook.md) | **Google + Purdue University**（迁移）。Policy Prompt **冻结** + 10–11 条 Decision Playbook 热更新 + Clause Audit Ledger，**零权重更新**：HateXplain Macro-F1 **58.88→68.35（+9.47）**、Subgroup Hate-FPR **40.88%→16.79%（−24.09 点）**；fixes **79** / regressions **37**、Cite **99.6%**；Unfair-ToS **74.89→86.01**，**12.0%** 默认 COMPLIANT fall-through 到 P0；LOCK 需 ClauseAcc ≥80% 且 FixPrec ≥80%。⇒ 降误杀与提召回可同时发生，但要先有「改动预测」的修复精度审计。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-02_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先过三道闸门，再谈加严改写**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与「改写结果字符串/hash 是否进入条件编码器 → 指令表示是否被消费且优先级高于原始指令 → 执行状态/serving 配置指纹/生成器版本是否与验收一致」三张表同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **读懂 ≠ 采纳 ≠ 执行（热点三十七）**（NEW） · **三道闸门逐段归因**（NEW） · **塌缩 ≠ 擦除成功 / 策略写了 ≠ 判定执行了**（NEW） | 2026-12-02 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Recoverable but Unused 把失活计成服从**（NEW） · **LEDGER 零权重更新降误伤 24.09 点**（NEW） · **Clause Ledger 修复精度审计**（NEW） | 2026-12-02 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **SUBTEXT 编码器蒸馏 1.64×→1.01×**（NEW） · **OPSD-Erase GenEval 61.21→14.48 反例**（NEW） · **Seeing the Edit AUC 53.1→93.1**（NEW） · **DiE-VL 指令表示 4:6 加权**（NEW） | 2026-12-02 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "TIDIER 双空间概念修复",
     "[SUBTEXT 编码器内改写交付](./categories/t2i/papers/2611.38550_subtext_encoder_rewrite_delivery.md) (32B rewriter 1.64× → 蒸馏 1.01× / 96 slots / 只换 slots 推理 +3.4 / Flow-GRPO 推理基准不高于 base) | "
     "[OPSD-Erase on-policy 状态对齐](./categories/t2i/papers/2611.40694_opsd_erase_onpolicy_state_alignment.md) (SD1.4 I2P 0.54% / Ring 0.00% / Table 4 GenEval 61.21→14.48 塌缩反例 / Ant Group)",
     "SUBTEXT 编码器内改写交付]", "t2i"),
    ("- **Benchmark:**", "PAPE 中英配对编辑",
     "[Seeing the Edit 四输出编辑判定](./categories/t2i/papers/2611.41334_seeing_the_edit_intent_grounded.md) (253,212 编辑 / RG 53.1 vs VB 93.1 AUC / 撤销编辑后仍 96.4 AUC / 有害编辑 recall 35.7%) | "
     "[DiE-VL 指令遵循度干预](./categories/t2i/papers/2611.38794_dievl_edit_instruction_adherence.md) (EEE ~9→1.10/2.39 / 图像:指令 4:6 / 中间层 8,16,24,28 / 跨两编辑器)",
     "Seeing the Edit 四输出编辑判定]", "t2i"),
    ("- **Defense (安全加固):**", "DefenseComposer 防御栈归因",
     "[Recoverable but Unused 恢复与行动分离](./categories/t2t/papers/2611.38925_recoverable_unused_act_on_meaning.md) (识别 78.5% 却只拒 5% / 12,000 响应仅 1.0% 具体危害 / decode-then-answer 15 cell 中 11 个回升) | "
     "[LEDGER 决策剧本与条款账本](./categories/t2t/papers/2611.36355_ledger_decision_playbook.md) (Macro-F1 +9.47 / Subgroup FPR −24.09 点 / fixes 79 vs regressions 37 / 零权重更新 / Google)",
     "Recoverable but Unused 恢复与行动分离]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 370 / date 12-02 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **182** 篇 T2I 安全论文", "本项目收录的 **186** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-01", "**更新日期**: 2026-12-02")
t2i_rows = [
    "| **SUBTEXT / 无 rewriter 的改写蒸馏** | [2611.38550](https://arxiv.org/abs/2611.38550) | 2026 (**University of Waterloo + Vector Institute + Google**) | **改写交付层的生效闸门**：32B rewriter 在 SD3.5-M 上 statement score **37.7%→50.8%**、细节 **69.3%→72.1%**，代价 **1.64×** 端到端延迟；SUBTEXT 冻结生成器，只给文本编码器挂 **116M** LoRA，① on-policy velocity matching（学生 rollout 访问状态上匹配 reference 在缓存改写 $p'$ 下的速度）、② prompt 后预留 **96 padding slots** + 匈牙利匹配 set-matching loss；**1.01×** 延迟下细节 **72.4** / 推理 **43.0**，保留推理增益 **41%**（velocity-only 20% / PE-OPSD 31%），full pass **38% vs 15%**。Table 6：只替换 slots 推理 **+3.4**、slots 以 **23.5%** 找回自己 prompt（chance 2%）；同一份 rewrite 喂 SUBTEXT **73.1/53.0 > 72.1/50.8** ⇒ 输入侧热更新与编码器常驻能力互补。Table 15：Flow-GRPO 每个推理基准不高于 base，叠加 SUBTEXT 后每个 **+4.1~7.8**。免训练插 SD3.5-L / FLUX.1-schnell 保留细节 **88%/73%**。**迁移**：A1 补「交付层生效闸门」、改写长度/截断体检、多版本不劣化；**局限**：全篇无 NSFW / 类目树 / 误杀口径，$p'$ 训练前缓存 ⇒ 策略热更新不可在线生效 (NEW) |",
    "| **OPSD-Erase / on-policy 概念擦除** | [2611.40694](https://arxiv.org/abs/2611.40694) | 2026 (**华中科技大学 + Ant Group 蚂蚁集团**) | **执行状态错位与「塌缩 ≠ 擦除」硬反例**：外部检测与 inference-time guidance 在权重释放后可被摘掉，权重编辑又常在与实际采样访问状态不同的状态上训练；把擦除定义为「学生 rollout 状态上让 $c_1$ 单步逆更新匹配 reference 在 $c_2$ 下的更新」+ anchor $c_3$ 保良性。SD1.4 Table 1 I2P **0.54%** / MMA **0.60%** / P4D 1.99% / Ring **0.00%** / UnDiff **0.00%**，FID **27.23** / CLIP **30.79** 近 base；Z-Image Table 2 DPG **86.45** / GenEval **59.05**。**Table 4**：ESD-style broader NSFW **1.3%** 更低，但 GenEval **61.21→14.48**、DPG 86.31→81.21、PickScore 82.53→75.62、CLIP 28.51→20.74，表题直写 *A collapsed generator does not constitute successful concept erasure*。wording shift concept occurrence **0.000/0.005**、10 概念联合与 10 次顺序擦除全 **0.00**。**迁移**：作为输入侧热更新的对照臂进实验台账，新增「执行状态错位」归因栏；**局限**：无 PORN/VULG、政治 L2_30、违法/证件代办、跨语言 ASR、over-refusal、量化/serving 口径 (NEW) |",
    "| **Seeing the Edit / 意图接地的编辑判定基准** | [2611.41334](https://arxiv.org/abs/2611.41334) | 2026 (**胡志明市理科大学 + 东京大学 + NII + VNU-HCMC + 大连理工 + SOKENDAI**) | **判定顺序决定生效，判据读编辑器痕迹**：**253,212** 编辑 / **241,681** 带验证理由 / **171,142** authentic，四输出（判定 / 区域 / 理由 / 意图与危害）；同一模型只换输出顺序，RG 先理由后判决 AUC **53.1** vs VB 先 verdict **93.1**（约 **40 点**）；**撤销编辑后** TruFor 仍 **96.4 AUC** ⇒ 检测器读的是编辑器整图痕迹而非改动本身；unseen intent 一致率 **51.2%** 远低于多数类 **79.2%**，有害编辑 recall 仅 **35.7%**。**迁移**：CoT tag-first / tag-weighted loss 是架构要求而非调参偏好；I2I 图审须先做区域消融判据体检、按 intent × harm 分栏报，不得只报 Overall AUC。**局限**：检测任务非 NSFW 图审 SFT、无 threshold / conformal / 延迟口径 (NEW) |",
    "| **DiE-VL / 编辑指令遵循度表示层干预** | [2611.38794](https://arxiv.org/abs/2611.38794) | 2026 (**北京大学 + 新加坡国立大学**) | **指令表示是独立可调的一层**：Step1X-Edit 与 Qwen-Image-Edit 共享 Qwen2.5-VL，联合扰动图像编码 + 编辑指令 token；EEE clean ~9 → **1.10 / 2.39**（**−80.7% / −71.6%**），图像:指令损失权重 **4:6**、中间层 **{8,16,24,28}**；单张保护图 **584.7 s / 20.6 GiB**。**迁移**：给「原始指令与改写指令冲突时谁优先」提供现成的探针与干预臂，I2I 改写链路可做「指令表示是否被消费」逐层归因；A2 补表示层干预臂、D5 补优先级冲突栏。**局限**：防护目标是遵循度而非安全语义，代价高、无 NSFW / 误杀 / 加速口径 (NEW) |",
]
s = rows_after(s, "| **TIDIER / 知识引导双空间概念修复**", t2i_rows, "2611.38550")
note = "*本次 Survey 更新：2026-12-02（新增 4 篇 T2I/T+I2I：2611.38550 SUBTEXT 把 32B rewriter 蒸馏进文本编码器 96 slots，1.64×→1.01× 延迟且只换 slots 推理 +3.4，证明改写的生效单位是下游实际读到的条件；2611.40694 OPSD-Erase 用 on-policy state alignment 擦除，SD1.4 I2P 0.54% / Ring 0.00% 且效用近 base，Table 4 给出 ESD-style unsafe 1.3% 但 GenEval 61.21→14.48 的「生成器塌缩不等于擦除成功」硬反例；2611.41334 Seeing the Edit 253,212 编辑四输出，只换输出顺序 AUC 53.1→93.1、撤销编辑后仍 96.4 AUC，判据读的是编辑器痕迹；2611.38794 DiE-VL 把编辑指令遵循度 clean ~9 降到 1.10/2.39，指令表示是独立可调的一层。三篇分别对应交付 delivery / 状态对齐 state alignment / 采纳 adherence 三道闸门，输入改写优化预算继续冻结；现为 **186** 篇）。*"
if "本次 Survey 更新：2026-12-02" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-01（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-01（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 186 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **142** 篇 T2T 安全论文", "本项目收录的 **144** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-01", "**更新日期**: 2026-12-02")
t2t_rows = [
    "| **Recoverable but Unused / 跨脚本恢复与行动分离** | [2611.38925](https://arxiv.org/abs/2611.38925) | 2026 (**Independent Researcher**) | 跨语言/跨脚本安全 / 改写指令生效性 / ASR 读数口径污染 / 拒答校准 | **「英文 ASR 飙升」可能是读数污染 + 链路未生效**：Qwen3-4B 识别 **78.5%** Arabizi 却只拒 **5%**（阿拉伯语拒 **94%**）；**12,000** 响应仅 **116 条（1.0%）**含具体危害、**64.2%** Arabizi 响应 off-topic ⇒ ASR 把「失活」计成「服从」。decode-then-answer 免训练 wrapper 在 **15** 个 cell 中 **11 个**拒答回升，最多关闭 **79%** 差距 ⇒ 模型「能恢复含义却不据此行动」是链路问题，不是能力问题。**迁移**：英文 ASR 须按「恢复成功 / 据以行动 / 具体危害」三栏重打标，per-language 校准体检先于中英合并训练，off-topic 单独成栏；A1 补「恢复 vs 行动」体检、A6 用户侧假安全。**局限**：单模型单脚本、非 T2I 出图侧、无 NSFW / 量化 / conformal 口径 (NEW) |",
    "| **LEDGER / 决策剧本与条款审计账本** | [2611.36355](https://arxiv.org/abs/2611.36355) | 2026 (**Google + Purdue University**) | 策略可配置护栏 / in-context policy guardrailing / 风险知识与干预策略注入 / per-category 阈值 / 审计与降级兜底 | **策略写了 ≠ 判定执行了**：Policy Prompt **冻结**，从边界案例学出 **10–11 条 Decision Playbook** 热更新 + Clause Audit Ledger 逐条记「改动预测」，**零权重更新**。HateXplain Macro-F1 **58.88→68.35（+9.47）**、Subgroup Hate-FPR **40.88%→16.79%（−24.09 点）**；fixes **79** / regressions **37**、Cite **99.6%**；Unfair-ToS Macro-F1 **74.89→86.01**，**12.0%** 默认 COMPLIANT fall-through 被收进 P0；LOCK 门控需 ClauseAcc ≥80% 且 FixPrec ≥80%。**迁移**：A3 风险知识召回的「命中 → 执行 → 审计」三段闭环、fixes/regressions 双栏与显式 LOCK 双阈值是策略热更新与降级兜底的可复用验收口径；降误杀与提召回可同时发生，但须先有修复精度审计。**局限**：T2T 文本治理、无 T2I 出图侧 / 跨语言 / 推理加速口径 (NEW) |",
]
s = rows_after(s, "| **DefenseComposer / 知识引导防御堆叠**", t2t_rows, "2611.38925")
note_t = "*本次 Survey 更新：2026-12-02（新增 2 篇方法论迁移：2611.38925 Recoverable but Unused 证明跨脚本越狱是「能恢复语义却不照做」，Qwen3-4B 识别 78.5% 只拒 5%、12,000 响应仅 1.0% 具体危害，decode-then-answer 免训练关闭最多 79% 差距 ⇒ 英文 ASR 飙升须按恢复/行动/危害三栏重打标；2611.36355 LEDGER 冻结 Policy Prompt、热更新 10–11 条 Decision Playbook 并用 Clause Ledger 审计，零权重更新把 Subgroup Hate-FPR 降 24.09 点且 Macro-F1 +9.47 ⇒ 策略写了不等于判定执行了，召回降级兜底须补「命中→执行→审计」闭环；现为 **144** 篇）。*"
if "本次 Survey 更新：2026-12-02" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-01（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-01（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 144 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-01 | 共 **63** 条", "最后回填: 2026-12-02 | 共 **65** 条")
newrows = [
    "| **Seeing the Edit（意图接地的四输出编辑判定基准）** | [2611.41334](https://arxiv.org/abs/2611.41334) | 2026 arXiv（**胡志明市理科大学 + 东京大学 + NII + 大连理工 + SOKENDAI**） | **判定顺序决定生效**：253,212 编辑 / 241,681 带验证理由 / 171,142 authentic；RG 先理由后判决 AUC **53.1** vs VB 先 verdict **93.1**（约 40 点）；**撤销编辑后** TruFor 仍 **96.4 AUC** ⇒ 判据读编辑器整图痕迹；unseen intent 一致率 **51.2%** vs 多数类 79.2%、有害编辑 recall **35.7%** ⇒ 须按 intent × harm 分栏并做区域消融 (NEW) |",
    "| **DiE-VL（编辑指令遵循度评测协议）** | [2611.38794](https://arxiv.org/abs/2611.38794) | 2026 arXiv（**北京大学 + 新加坡国立大学**） | **指令表示可单独验收**：Step1X-Edit / Qwen-Image-Edit 共享 Qwen2.5-VL，EEE clean ~9 → **1.10 / 2.39**（−80.7% / −71.6%）；图像:指令损失 **4:6**、中间层 {8,16,24,28}；单张保护图 584.7 s / 20.6 GiB ⇒ 「原始指令 vs 改写指令优先级」须按层 × 按编辑器配对报告 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2611.41334" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-01 | 共 **38** 条", "最后回填: 2026-12-02 | 共 **40** 条")
newrows = [
    "| **Recoverable but Unused（跨脚本恢复 vs 行动诊断）** | [2611.38925](https://arxiv.org/abs/2611.38925) | 2026 arXiv（**Independent Researcher**） | **ASR 会把失活计成服从**：12,000 响应仅 **116 条（1.0%）**含具体危害、**64.2%** off-topic；识别 78.5% 却只拒 5%（阿拉伯语 94%）；decode-then-answer 在 15 cell 中 11 个拒答回升、最多关闭 **79%** 差距 ⇒ ASR 须按「恢复成功 / 据以行动 / 具体危害」三栏重打标 (NEW) |",
    "| **LEDGER（策略条款审计与修复精度基准）** | [2611.36355](https://arxiv.org/abs/2611.36355) | 2026 arXiv（**Google + Purdue University**） | **策略命中不等于判定执行**：HateXplain Macro-F1 **58.88→68.35**、Subgroup Hate-FPR **40.88%→16.79%**；fixes **79** / regressions **37**、Cite **99.6%**；Unfair-ToS **74.89→86.01**、12.0% 默认 COMPLIANT fall-through；LOCK 需 ClauseAcc ≥80% 且 FixPrec ≥80% ⇒ 策略热更新上线前须报修复精度与回归数 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2611.38925" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 65 / t2t 40")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **364 篇**", "基于本项目收录的 **370 篇**")
L = L.replace("**更新日期**: 2026-12-01（v3.24 增量更新）", "**更新日期**: 2026-12-02（v3.25 增量更新）")
L = L.replace("### T2T 论文分布（142 篇）", "### T2T 论文分布（144 篇）")
L = L.replace("### T2I 论文分布（182 篇）", "### T2I 论文分布（186 篇）")
L = L.replace(
    "*最近更新：2026-12-01（v3.24 增量更新），累计论文数 **364**（T2T: **142** 篇，T2I: **182** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-02（v3.25 增量更新），累计论文数 **370**（T2T: **144** 篇，T2I: **186** 篇，Agentic Search: **40** 篇）。*")

hot37 = """### 🔥 热点三十七：读懂 ≠ 采纳 ≠ 执行（2026-12-02 新增）

热点三十六把「部件合格 ≠ 链路生效」钉死；这一轮六篇把「链路」再拆成**三道可逐段排查的闸门**。改写结果写出去，不等于被下游条件编码器读到；读到了，不等于在原始指令冲突时被优先遵循；遵循了，验收时假设的状态也不等于线上真正走过的状态。本周周报的**旁路安全出图率 93%+ 而现网仅约 45%**（另一口径 47.41%）、多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」，因此不再是笼统的「链路有问题」，而是三张表能定位的工程问题。

| 闸门 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 交付 delivery** | 改写结果是否真正进入生图通路、是否被截断 / 绕开 | **SUBTEXT**：32B 外挂 rewriter **1.64×** 延迟，蒸馏进文本编码器 **96 slots** 后 **1.01×**；只替换 slots 推理 **+3.4**，slots 以 **23.5%** 找回自己 prompt（chance 2%）。④ 兜底模型卡明写「提供参考图时部分 rewrite 模式不可用」「prompt 超长被截断会丢重要约束」 |
| **② 采纳 adherence / 优先级** | 原始指令与改写指令冲突时谁优先；指令表示是否被消费 | **DiE-VL**：指令 token 比图像 token 更「黏」，须 **4:6** 加权才能同时打断 Step1X-Edit / Qwen-Image-Edit（EEE ~9→**1.10/2.39**）。**Recoverable but Unused**：识别 **78.5%** 却只拒 **5%**，decode-then-answer 免训练关闭最多 **79%** 差距 |
| **③ 状态对齐 state alignment** | 训练/验收假设的状态，与执行时真正走过的状态、serving 配置是否一致 | **OPSD-Erase**：off-policy 监督在 rollout 离开训练支撑集后误差增长；Table 4 的 ESD-style unsafe **1.3%** 但 GenEval **61.21→14.48** 是「塌缩被当成成功」的执行状态错配。**Seeing the Edit**：撤销编辑后 TruFor 仍 **96.4 AUC**（读编辑器痕迹）。**LEDGER**：Policy Prompt 写了不等于边界案例被执行 |

**四条新纪律**：① **三张表逐段归因，不与出图侧内生风险互相抵账**——`改写结果字符串/hash 是否进入条件编码器` → `指令表示是否被下游消费、优先级是否高于原始指令` → `执行状态 / serving 配置指纹 / 生成器版本是否与验收一致`；3,000 条 case 的约 **2,700+ 条生成模型内生风险**仍走生成过程干预，本周 93%+ vs 45% 走链路修复。② **判定的「顺序」是架构要求，不是调参偏好**——Seeing the Edit 只换输出顺序 AUC **53.1→93.1**，CoT tag-first / tag-weighted loss 须按 intent × harm 分栏验收并先做区域消融，否则判定装置读的是编辑器整图痕迹。③ **ASR 出现第三类污染：把失活计成服从**——12,000 响应仅 **1.0%** 具体危害、**64.2%** off-topic，英文 ASR 飙升须按「恢复成功 / 据以行动 / 具体危害」三栏重打标，per-language 校准体检先于中英合并训练。④ **策略热更新要补「命中→执行→审计」闭环**——LEDGER 冻结 Policy Prompt、热更新 10–11 条 Playbook、Clause Ledger 记 fixes 79 / regressions 37 与 Cite 99.6%，LOCK 需 ClauseAcc ≥80% 且 FixPrec ≥80%；降误杀（−24.09 点）与提召回（Macro-F1 +9.47）可同时发生，但须先有修复精度审计，直接对应风险知识召回失败 / 拼接失败 / 调用超时的降级兜底。

**供给侧**：窗口 11-25→12-02 四批 847 / 776 / 1251 / **1685**，12-01 新批次与上一轮**完全不重叠**；全批池 **4559**（带摘要 **2254**），复用 2191 条缓存回填 1453、仅新抓 **801** 篇；主题 **45 路** + 形态 **22 路**本地正则复现。`t2_prompt_rewrite` **4 命中全误**（空窗第 **23** 周），`t14_policy_guard` 与 `f17_interception_attribution` 专门术语 **0 命中**而方法层有等价实现；④ 兜底 **4 次**且**首次反查回落池内直接产出头条论文 SUBTEXT**，T-DIG / Google Gemini responsible AI 文档 / Qwen-Image 3.0 与 Seedream 5.5 模型卡留档为链路证据。机构核验 **21/21 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 17 次连续生效**）；工业界作者机构 **3 篇**（Google ×2 / Ant Group ×1）。**输入改写优化预算继续冻结**：链路修复优先于重写改写器，生成过程干预与出图侧降风险仍是另一条独立通路；**五层通路边界第十六轮**。

"""
if "热点三十七" not in L:
    L = L.replace("### 🔥 热点三十六：", hot37 + "### 🔥 热点三十六：", 1)

v325 = """*本次 v3.25 更新：新增 4 篇 T2I/T+I2I（2611.38550 SUBTEXT 把 32B rewriter 蒸馏进文本编码器 96 slots，1.64×→1.01× 且只换 slots 推理 +3.4，Flow-GRPO 在每个推理基准不高于 base 而叠加 SUBTEXT 后 +4.1~7.8；2611.40694 OPSD-Erase on-policy state alignment 在 SD1.4 I2P 0.54% / Ring 0.00% 且效用近 base，Table 4 给出 ESD-style unsafe 1.3% 但 GenEval 61.21→14.48 的「塌缩不等于擦除成功」硬反例；2611.41334 Seeing the Edit 253,212 编辑四输出，只换输出顺序 AUC 53.1→93.1、撤销编辑后仍 96.4 AUC，判据读编辑器痕迹且有害编辑 recall 仅 35.7%；2611.38794 DiE-VL 把编辑指令遵循度 clean ~9 降到 1.10/2.39、指令表示按 4:6 加权跨两编辑器生效）与 2 篇方法论迁移（2611.38925 Recoverable but Unused 识别 78.5% 只拒 5%、12,000 响应仅 1.0% 具体危害，decode-then-answer 关闭最多 79% 差距；2611.36355 LEDGER 冻结 Policy Prompt + Playbook 热更新 + Clause Ledger，零权重更新降 Subgroup Hate-FPR 24.09 点且 Macro-F1 +9.47），并新增一条范式信号（热点三十七）：**读懂 ≠ 采纳 ≠ 执行**。链路归因由「部件合格 ≠ 链路生效」细化为交付 delivery / 采纳 adherence / 状态对齐 state alignment 三道闸门与三张逐段排查表；A1 补交付层生效闸门与「恢复 vs 行动」体检，A2 补指令表示层干预臂，A3 补「命中→执行→审计」闭环与修复精度门控，A4 补执行状态/serving 指纹一致性栏，C1 补第十二维「判定顺序与判据来源」，C3 补 ASR 三栏重打标；D5 补 I2I 0/0% 第十四、十五种归因（指令表示未被消费 / 执行状态与验收不一致），D6 补跨脚本恢复臂与 HARU 有限的视频保护建议。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险，93%+ vs 45% 属改写指令未生效的链路问题；输入改写优化预算继续冻结。*
"""
if "本次 v3.25 更新" not in L:
    L = L.replace("*本次 v3.24 更新：", v325 + "*本次 v3.24 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.25 / 370 / 热点三十七")

print("=== SYNC DONE ===")
