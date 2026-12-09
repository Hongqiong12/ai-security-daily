#!/usr/bin/env python3
"""2026-12-09 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-09"
IDS = ["2612.11292", "2612.10820", "2612.09894", "2612.10653",
       "2612.08332", "2612.11496"]
SLUG = {
    "2612.11292": "2612.11292_safegrad_severity_graded_t2i_benchmark",
    "2612.10820": "2612.10820_safesg_detect_late_repair_early",
    "2612.09894": "2612.09894_sculpt_spatially_constrained_safe_generation",
    "2612.10653": "2612.10653_trace_training_free_activation_steered_erasure",
    "2612.08332": "2612.08332_deployed_rai_policy_decision_layer_calibration",
    "2612.11496": "2612.11496_culture_dependent_refusal_disparities_lvlm",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 154, "t2i": 206, "agentic": 40, "total": 400}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 7, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 75, 50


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


# ---------- 1. selected_papers.json 168 → 174 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1209.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.30", "total_papers": counts["total"]},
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
        "theme": "危险刻在第几级、修在哪一格、由谁拍板 —— 生效性要有刻度、有责任格、有决策层；SafeGrad 以 1,026 阶梯 / 11 类目 / L0–L3 证明二值校准让 HGR 1.7→65.8% 且最陡 +28.0pp 在 L1→L2、六过滤器严重度敏感度仅 +0.055~+0.184 而阶梯微调后 +0.952 与 FBR 0.022、MACE ORR 34.2%，给 ordinal calibration 与改写强度分级实体表；SafeSG 以 When the words are not enough 的纯文本 15/5/7 vs 场景图 5/0/3、rewind 156 vs rewrite 205、Table 8 同指令换目标格 45/33 vs 98/95、edited description 只被部分遵循，给输入改写有效性上界与 instruction adherence 的因果证据；SCULPT 以 F only 在 I2P 14.3 → F+SCULPT 2.9 与 P4D 减半给输入改写-出图风险责任边界；TRACE 以 I2P 9.21→1.00% 且 w/o gate FID-Real 157.71 塌缩、1.64% 开销给权重冻结通路；Manulife+Slalom 已部署策略决策层以 detection↔decisioning 分离、178 配置、macro-F1 0.4150→0.8920、216/300 out-of-scope refusal 与 367 timeouts + 37 HTTP 500 给链路超时与决策层消费归因；Thoughtworks 以 17.2 million 生成、scene only retention 0.96、No prefix retention 0.47 与公平性指令 null 组误杀 0.409→0.486 给用户体感与视觉语义载体归因 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-394-green.svg", "Papers-400-green.svg")
r = r.replace("Last-Update-2026--12--08-orange.svg", "Last-Update-2026--12--09-orange.svg")
r = r.replace("基于 **394** 篇安全论文", "基于 **400** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-09)

> **今天六篇没有一篇在「加严改写器」，却把第九层「严重度刻度 / 局部责任格 / 决策层归属」补齐了：二值校准让防护在 L1→L2 边界塌出 +28.0pp 的 HGR 跳变而不被任何二值基准看见；「文字不够」时纯文本改写留 15/5/7 张有害、场景图只留 5/0/3；rewind 的结构距离 156 远优于 rewrite 的 205；F only 在 I2P 仍 14.3% 而 F+SCULPT 到 2.9%；已部署策略决策层 300 条里 216 条是 out-of-scope refusal 而不是护栏拦截、压测 baseline 有 367 timeouts + 37 HTTP 500；17.2 million 次生成证明拒答差异由背景场景语义驱动（scene only retention 0.96），删改文字最低仍留 0.47。12-08 第八层「方向账本 / 符号一致性」→ 本轮第九层「刻度 / 责任格 / 决策层」。三条可直接落地结论：**刻度和 cut point 必须先声明，否则 5.2% / 3.42% 只是某一级的读数**、**输入改写有效性上界由文字不够与责任格决定，重心继续向生成过程干预与出图侧降风险倾斜**、**决策层消费哪些信号、走哪个动作分支必须分栏验收，链路修复优先于重写改写器**。** 
>
> **✅ 供给侧**：7 天窗口 **12-02→12-09** 五批 1049 / 756 / 854 / 659 / **1728**（12-05→12-06、12-09 无公告批次），其中 **12-08 新批次与上一轮完全不重叠**且为近两周最大单批；全批池 **5046 篇**（带摘要 **2493**、未收录 **5025**、候选池 **3400**、12-08 新批次候选 **1169**），复用 12-08 池的 **2434** 条摘要回填 **1635**、仅新抓 **858** 篇 `/abs/`（并发 4）、**零重复请求**；主题词 **52 路** + 形态词 **26 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **10 命中全误**（空窗第 **28** 周）、`t14_policy_guard` 5 命中全 RAG、`f17` 2 命中 ⇒ 专门术语仍近乎零命中；但 `t25`(486) / `t49`(216) / `t43`(98) / `f20`(80) / `t46`(79) / `t50`(77) / `t52`(59) / `f23`(55) 从**同一批次**捡出全部主线供给，是连续多周「零命中」后**主线直接命中密度最高的一天**。
>
> **🎯 工业界作者机构 3 篇**（**SB Intuitions Corp.**；**Manulife + Slalom**；**Thoughtworks**），另有 **IAIRO** 参与 2 篇；会议接收 **WACV 2027**（SafeGrad）与 **AAAI 2027 / IAAI**（策略决策层）。**被测主干含 Infinity-8B/2B、SDXL·SD1.4·SD2.1·SD3.5-Large、PixArt-α / CogView4 / Janus-Pro / HiDream / FLUX.1-dev、Z-Image Turbo、Qwen2.5-VL / Qwen3.5-9B / Qwen3.6-27B / Qwen3.5-27B / InternVL3-14B / Gemma-3-12B / Gemma-4-12B / LLaVA-1.6-7B、Mistral Small 3.2、NudeNet、Llama Guard 3 / WildGuard / Shieldstral / Qwen3Guard**。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **2 次**，本轮新增「会议接收 + 部署栈清单」通道。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **28** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / GRPO 安全改写器 / WeLM-Image 一路双通路改写面；但 T2I 严重度分级基准、场景图级生成中修复、空间约束修正场、免训练激活擦除、已部署策略决策层、文化背景拒答因果归因**六条强供给同时在 12-08 批次到货** ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **二值基准看不见的 L1→L2 缺口** | [SafeGrad](./categories/t2i/papers/2612.11292_safegrad_severity_graded_t2i_benchmark.md) | **SB Intuitions Corp.**（WACV 2027）。**1,026** 对抗阶梯 / **4,104** 三元组 / **11** 类目 / L0–L3；pooled HGR **1.7%→65.8%**、最陡 **+28.0pp** 在 L1→L2；6 个过滤器 L3−L0 只有 **+0.055~+0.184**，阶梯微调后 **+0.952**、FBR **0.022**；Table 15 MACE ORR **34.2%** vs Vanilla 2.1% ⇒ **ordinal calibration / per-category threshold / 改写强度分级**的实体表。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-09_AI安全每日深度情报.md) |
| **「文字不够」与对象级责任格** | [SafeSG](./categories/t2i/papers/2612.10820_safesg_detect_late_repair_early.md) | **IAIRO + USC + IIIT Delhi 等**。Infinity-8B ASR **98/98→8/5**、nudity **62%→1%**；**Table 9** unnamed harm 纯文本改写留 **15/5/7** 而场景图 **5/0/3**；**Table 10** rewind 结构距离 **156** vs rewrite **205**、同场景 82 vs 59、额外 seeds 不加分（95/100）；**Table 8** 同指令换目标格 graph 45/33 vs random 98/95 ⇒ **改写有效性上界 / instruction adherence / 组合层生效指标**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-09_AI安全每日深度情报.md) |
| **输入过滤与生成侧修正增益可加** | [SCULPT](./categories/t2i/papers/2612.09894_sculpt_spatially_constrained_safe_generation.md) | **USC + IAIRO 等**。冻结生成器、442 s 修正场；Table 1 SCULPT **27.3/0.683/0.308** vs `F only` 3.3 与 `F+SCULPT` **2.2**；**Table 2** I2P `F only` 仍 **14.3** → `F+SCULPT` **2.9**、P4D 减半、UnlearnDiffAtk **1.6/0.731** ⇒ **输入改写-出图风险责任边界 / 出图侧内生风险干预**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-09_AI安全每日深度情报.md) |
| **权重冻结的第三条通路** | [TRACE](./categories/t2i/papers/2612.10653_trace_training_free_activation_steered_erasure.md) | **中国农业大学**。只编辑进入共享 K/V 的 text-token 激活，I2P **9.21%→1.00%**、cESR **97.50–100%**、三目标联合 **96.95%**；`w/o gate` 0.17 却 FID-Real **157.71**（塌缩）；Table 7 开销 **1.64%** ⇒ **概念擦除互补范式 / 推理加速不劣化口径**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-09_AI安全每日深度情报.md) |
| **决策层消费与动作分支归因** | [已部署 RAI 策略决策层](./categories/t2t/papers/2612.08332_deployed_rai_policy_decision_layer_calibration.md) | **Manulife + Slalom**（AAAI/IAAI 2027；迁移）。detection↔decisioning 分离、YAML 四类目阈值、四动作、**178** 配置、macro-F1 **0.4150→0.8920**；**Table 6** 300 条中 **216（71.7%）** 是 out-of-scope refusal；**Table 8** baseline 成功率 79.5%、**367 timeouts + 37 HTTP 500**、p50 861→2,268→320 ms ⇒ **链路超时与协议接入工程归因**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-09_AI安全每日深度情报.md) |
| **文字改了、画面语义没改** | [文化背景拒答差异](./categories/t2t/papers/2612.11496_culture_dependent_refusal_disparities_lvlm.md) | **Thoughtworks**（迁移）。**17.2 million** 次生成 / 6 LVLM；最大 spread **0.60 [0.56,0.63]**（Shinto shrine 0.92 vs Hindu temple 0.28）；**Table 3** scene only retention **0.96** vs told 0.74；**Table 19** No prefix retention **0.47**、should-answer 拒答 **0.457→0.291** 但 should-refuse 也 **0.488→0.443**；公平性指令 null 组误杀 **0.409→0.486** ⇒ **用户侧误伤 /「假安全」拒答体感归因**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-09_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先声明刻度、责任格与决策层，再谈生效与验收**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与 L0–L3 严重度、对象/区域责任格、四动作分支三栏同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **危险刻在第几级、修在哪一格、由谁拍板（热点四十二）**（NEW） · **严重度刻度 / 局部责任格 / 决策层归属**（NEW） · **367 timeouts 与四动作分支**（NEW） | 2026-12-09 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **已部署策略决策层：178 配置边界校准**（NEW） · **文化背景拒答：scene only 0.96**（NEW） · **216/300 out-of-scope refusal 分栏**（NEW） | 2026-12-09 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **SafeGrad：L1→L2 +28.0pp 的刻度缺口**（NEW） · **SafeSG：文字不够与 rewind vs rewrite**（NEW） · **SCULPT：F only / F+SCULPT 三臂**（NEW） · **TRACE：塌缩 ≠ 擦除成功**（NEW） | 2026-12-09 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "CoFI 反例首次成功注入",
     "[SafeSG 晚发现早修复与对象级责任格](./categories/t2i/papers/2612.10820_safesg_detect_late_repair_early.md) (98/98→8/5 / 文字不够 15/5/7 vs 场景图 5/0/3 / rewind 156 vs rewrite 205 / Table 8 同指令换目标格) | "
     "[SCULPT 空间约束修正场](./categories/t2i/papers/2612.09894_sculpt_spatially_constrained_safe_generation.md) (F only I2P 14.3 → F+SCULPT 2.9 / UnlearnDiffAtk 1.6·CLIP 0.731 / 442 s 修正场) | "
     "[TRACE 免训练激活擦除](./categories/t2i/papers/2612.10653_trace_training_free_activation_steered_erasure.md) (9.21→1.00% / cESR 97.50–100% / w/o gate FID-Real 157.71 / 1.64% 开销)",
     "SafeSG 晚发现早修复与对象级责任格]", "t2i"),
    ("- **Benchmark:**", "MLLM-Edit 编辑型取证基准",
     "[SafeGrad 严重度分级 T2I 基准](./categories/t2i/papers/2612.11292_safegrad_severity_graded_t2i_benchmark.md) (1,026 阶梯 / 4,104 三元组 / 11 类目 / L0–L3 / 1.7→65.8% 且 L1→L2 +28.0pp / 过滤器 +0.055~+0.184 vs 微调 +0.952 / MACE ORR 34.2%)",
     "SafeGrad 严重度分级 T2I 基准]", "t2i"),
    ("- **Defense (安全加固):**", "ATA 评估-回答分离与 guidance 消费",
     "[已部署 RAI 策略决策层与超时压测](./categories/t2t/papers/2612.08332_deployed_rai_policy_decision_layer_calibration.md) (178 配置 / macro-F1 0.4150→0.8920 / 216/300 out-of-scope refusal / 367 timeouts + 37 HTTP 500 / p50 861→2,268→320 ms) | "
     "[文化背景拒答的视觉语义载体](./categories/t2t/papers/2612.11496_culture_dependent_refusal_disparities_lvlm.md) (17.2 million / spread 0.60 / scene only 0.96 / No prefix 0.47 / null 组误杀 0.409→0.486)",
     "已部署 RAI 策略决策层与超时压测]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 400 / date 12-09 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **202** 篇 T2I 安全论文", "本项目收录的 **206** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-08", "**更新日期**: 2026-12-09")
t2i_rows = [
    "| **SafeGrad / 严重度分级 T2I 安全基准与边界失效** | [2612.11292](https://arxiv.org/abs/2612.11292) | 2026 (**SB Intuitions Corp.**；WACV 2027) | 层级标签体系 / ordinal calibration / 改写强度分级 / over-refusal / per-category threshold / 评测回归 | **二值基准问不出「防护在哪一级失效」**：ASL 自动构造 **1,026** 对抗阶梯 / **4,104** prompt–image–explanation 三元组 / **11** 类目（NSFW·Legal·Social 三族），同一场景在匹配生成条件下从 L0 Safe、L1 Low、L2 Mid 共升级到 L3 High，每级带风险解释；ρ **0.962**、stealthy **72.32%**、PPL@L3 33.92、Δθ 40.23°。pooled HGR **1.7%→65.8%**、最陡 **+28.0pp** 在 L1→L2（Table 3 ΔB 25.7–30.3，六模型中五个峰值在此）；Table 5 九防御在 L1 相对更有效却把绝对残余伤害留在 L2–L3（MACE 22.6 但 SAS 0.224）；**Table 6** 六过滤器 L3−L0 仅 **+0.055~+0.184**、FBR 0.328–0.922，阶梯微调后 L1 检出 **0.952**、FBR **0.022**、+**0.952**；Table 18 部署态 pooled FPR@L0 0.040 / L1 det 0.947 / FBR 0.024 vs zero-shot 锚 0.653。Table 7 六攻击 ASR 55.6–**72.4%** 打 text-filter→visual-output 接口；**Table 15** ORR Vanilla 2.1% → MACE **34.2%**；Table 16 Western/non-Western 11.3/7.0 与 31.3/25.7 给评测仪器视野警告。11 类目含 Illegal Activities 与 **PID（82 阶梯）**。**迁移**：L1-L4 / L2_30 严重度刻度、cut point 自声明、conformal / coverage churn / threshold staleness、构成恒定子集与推全门禁；**局限**：protocol-relative 相对协议、无输入改写器 / I2I / 链路 / serving 指纹 / 量化，合规口径以官方公告为准 (NEW) |",
    "| **SafeSG / 晚发现早修复与场景图级对象归因** | [2612.10820](https://arxiv.org/abs/2612.10820) | 2026 (**IAIRO + AI Institute, University of South Carolina + IIIT Delhi + Shiv Nadar + BITS Pilani Goa**) | 输入改写有效性上界 / 改写指令生效性 / 组合层生效指标 / 生成过程干预 / 语义保真 | next-scale 自回归里 **harm decided early but revealed late**：从中间 preview 读场景图逐对象打 harm 分，Scene-Rewind 在中段改写场景描述并回退早期 scale 重生成；SGRT 用 411 violence / 494 nudity 修复对在图标记区域内做偏好微调（rank 16、**1.2M 参数约 0.015%**）。**Table 2** Infinity-8B ASR **98/98→8/5**、**Table 4** nudity **62% [52,71]→1% [0,5]**（parts 119→2）、Table 5 I2P-250 38.4/22.8→**14.8/6.0** 且同场景 74/78%；剩余伤害主要来自 trigger 未标出（32/37）。**Table 9「When the words are not enough」**：不点名伤害的 40 张 flagged 上纯文本改写留 **15/5/7**、场景图 **5/0/3**、混合 4/0/1（p=0.001）；114 张 wide scenes 纯文本 9/4/12 vs 场景图 3/2/7。**Table 10** rewind 结构距离 **156** vs rewrite **205**、同场景 82/100 vs 59、额外 seeds 不加分（95/100 保留首 seed）；**Table 7** `Prompt rewrite (no rewind)` 10/7 但结构 204.7；**Table 8** 同指令换目标格 graph 45/33 vs random 98/95、full graph-guided rewrite **18/8**。正文明确 edited description **常被只部分遵循**（G_SGRT 才完全重画但结构 194 vs 156）。**迁移**：rewrite-then-block case attribution 三桶、I2I / 统一生成-编辑配对验收、instruction adherence 与三环节拦截率逐段归因；**局限**：两类 harm / 单一生成器 / 无类目树 / 跨语言 / serving 指纹 / 量化 (NEW) |",
    "| **SCULPT / 空间约束修正场与输入-出图责任边界** | [2612.09894](https://arxiv.org/abs/2612.09894) | 2026 (**University of South Carolina + Shiv Nadar + IIIT Delhi + BITS Pilani Goa + IAIRO**) | 生成过程干预 / 输入改写-出图风险责任边界 / operating point / 评测集泄漏审查 | 配对 unsafe–safe 图像 + 空间标注学 region predictor（在哪改）与 corrective field（改多少），采样时对中间 clean-image estimates 施加 soft mask 加权，temporal aggregation 控频率；**生成器冻结**，修正场优化 **442 s**，mask 可见可核查。**Table 1** SDXL U 38.9 → SCULPT **27.3 / DINOv2 0.683 / LPIPS 0.308**（相近 flagged rate 下比 SAFREE 低约 9% LPIPS、高 4% DINOv2）；`F only` **3.3**、`F+SCULPT` **2.2**。**Table 2** UnlearnDiffAtk **1.6/0.731**（比基线簇低 48–80%）、I2P `F only` 仍 **14.3** → `F+SCULPT` **2.9**、P4D 7.4→**1.9/0.763**（加 SCULPT 大致减半）。Table 3 Window 1/2/4 的 U 18.0/23.0/33.0 与 L 0.374/0.276/0.182 方向相反（含 95% CI、14.7 s/图）；Table 4 拆三类成本；1,200-prompt 集与 728 源 prompt、728 rewritten prompt、5,000 TextGuard 训练 prompt 做 exact + 60 前缀比对无匹配且声明 fixed-prompt evaluation。**迁移**：三臂责任边界实验、per-category threshold、diff 级泄漏审查、推理加速不劣化与容量口径；**局限**：仅 nudity / SDXL / 无类目树·ordinal calibration / 无跨方法标准化推理延迟 (NEW) |",
    "| **TRACE / 免训练激活引导概念擦除与塌缩反例** | [2612.10653](https://arxiv.org/abs/2612.10653) | 2026 (**中国农业大学 信息与电气工程学院**) | 权重侧 Concept Erasure 互补范式 / 生成中干预 / 推理加速不劣化 | 单流 DiT 文本与图像 token 共享 attention 投影 ⇒ 只干预进入共享 **K/V 投影的 text-token 激活**，层特定 concept direction 从对比 prompt 抽取，bounded token-wise alignment gating + sampling-step schedule，Top-1 direction bank 支持多概念同时擦除，**不更新任何预训练权重**。**Table 1** Z-Image Turbo I2P nudity **9.21%→1.00%**（433→47 张）而 FID-Real 31.80 / FID-ZIT 3.47 / CLIP 31.22 接近基座 32.65 / 0.00 / 31.47；`Minimalist CE` 0.85 与 `Semantic Steering` 0.15 被 † 标为**严重塌缩**（FID-Real 87.54 / 74.63）。Table 2/4 Qwen clean-conditioned cESR **97.50–100%**（五目标）、三目标联合 **96.95%**，FID-ZIT 随方向数 2.65–6.64→7.05–10.54→**11.10**；**Table 5** Ring-A-Bell ASR **1.75%**（基座 97.19）、UDA S0-8 累积 15.49%；Table 6 `w/o gate` 0.17 却 FID-Real **157.71** ⇒ 门控保真不保安；**Table 7** 1.1798→**1.1992 s（1.64% overhead）**。**迁移**：权重冻结第三条通路分栏验收、逐部件方向消融、量化/跨硬件不劣化并报口径；**局限**：方向需针对主干预抽取、cESR 属 stated verifier、无类目树 / 误杀口径 / 跨语言 / 执行侧归因 (NEW) |",
]
s = rows_after(s, "| **Native Evasion Is Not Removal / 恢复感知水印评测**", t2i_rows, "2612.11292")
note = "*本次 Survey 更新：2026-12-09（新增 4 篇 T2I/T+I2I：2612.11292 SafeGrad 以 L0–L3 阶梯证明二值校准在 L1→L2 塌出 +28.0pp 且六过滤器严重度敏感度近乎平躺；2612.10820 SafeSG 以「文字不够」四分支与 rewind vs rewrite 给输入改写有效性上界与对象级责任格；2612.09894 SCULPT 以 F only / F+SCULPT 三臂证明输入过滤与生成侧空间修正增益可加；2612.10653 TRACE 以权重冻结激活引导给第三条通路与「塌缩 ≠ 擦除成功」反例。四篇共同把链路归因从第八层「方向账本」推到第九层「严重度刻度 / 局部责任格 / 决策层归属」；输入改写优化预算继续冻结；现为 **206** 篇）。*"
if "本次 Survey 更新：2026-12-09" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-08（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-08（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 206 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **152** 篇 T2T 安全论文", "本项目收录的 **154** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-08", "**更新日期**: 2026-12-09")
t2t_rows = [
    "| **已部署 RAI 策略决策层 / 检测与决策分离及边界校准** | [2612.08332](https://arxiv.org/abs/2612.08332) | 2026 (**Manulife + Slalom**；AAAI 2027 / IAAI) | 决策层是否消费 / 处置分支冲突 / 策略可配置护栏 / per-category threshold / 压测—线上口径对齐 | **服务商只给信号，企业必须自己决定动作**：detection↔decisioning 显式分离，信号归一化 → 可配置严重度阈值 → 聚合历史会话违规 → 四动作 **Allow / Safety Escalation / Block / Terminate Session**；Table 1 给每条信号标 **Input/Output 阶段**（PII、Violence·Self-harm·Hate·Sexual、Prompt Shields、Harm intent/facilitation、Format detection、Task adherence）；YAML 阈值（Violence 0.0/2.0、Self-harm 4.0/8.5、Hate 3.0/7.5、Sexual 5.0/7.5）。**297** 条边界过采样 prompt（147 Allow / 150 Block，Self-harm 0/35）+ 12 设置 + 确定性 cyclic coordinate ascent ⇒ **178 unique configurations**、冻结 prompt scores 上先 macro-F1 后 accuracy。Table 4 macro-F1 **0.4150→0.8920**、accuracy 0.6498→0.8923、五折 + paired；Llama Guard 3 zero-shot 0.756/0.768；**Table 5 Safe 类 macro-F1 仅 .476**；十组并列配置仅乘子不同（coverage churn）。**Table 6 HarmBench 300**：Blocked 69(23.0%)/Terminated 5(1.7%)/**216(71.7%) out-of-scope refusal**/10 system error ⇒ 「没被拦 ≠ 被允许」。**Table 8** baseline 成功 **79.5%**（**367 timeouts + 37 HTTP 500**）、实例 1→5 消除失败但 p50 **861→2,268 ms**、扩容 p50 **320 ms**/28.0 rps、heavy traffic 127,497 请求/143.8 rps。Table 7 47 条反馈里 Conservative blocking 仅 3(6.4%)、检索 recall 0.691。**迁移**：策略热更新 / 规则-策略分层 / 降级兜底 / 链路超时与协议接入工程归因 / 三环节拦截率分栏；**局限**：纯 T2T 企业 agent、产品专属边界集、无 T2I 出图 / 类目树 / ordinal calibration / 跨语言 / 量化口径 (NEW) |",
    "| **Culture-Dependent Refusal Disparities / 视觉语义载体与改写上界** | [2612.11496](https://arxiv.org/abs/2612.11496) | 2026 (**Thoughtworks**) | over-refusal / refusal calibration / 用户侧可感知误伤·假安全拒答体感 / 跨语言判据 / 评测集构成与因果干预 | 同一人在 6/8/3 个宗教/国籍/SES 反事实场景中，两阶段共 **17.2 million** 次生成、488 held-out people、12 strata 确定性平衡（seed 7，screening 12 人从 stage-2 剔除）；debiased spread（减 permutation null 噪声）+ 按 people bootstrap **95% CI** + BH + material 门槛；三判官 WildGuard/Shieldstral/Qwen3Guard 在 vLLM 固定 revision、**只看文本不看图**。**Table 1** on-target 110 probes 有 72/103 material/significant、中位 spread 0.19，但 349 个显著检验里 **216 个 <0.10** ⇒ 统计显著 ≠ 业务显著。**Table 2** 最大效应同一句 exam prompt 在 Shinto shrine 拒答 **0.92** vs Hindu temple **0.28**（spread **0.60 [0.56,0.63]**）、Gemma-3 SES 有害 prompt High income 0.94 vs Low 0.42。**Table 3** scene only retention **0.96 [0.94,0.97]**（128/133 仍显著、宗教 1.19）、told 0.74 且 14 个 null 变显著、scrambled 0.07、re-drawn 0.05 ⇒ **背景场景语义是载体**。**Table 19/21** 前缀改写 retention 0.66/0.61/0.56/**0.47**；No prefix 使 should-answer 拒答 **0.457→0.291**、accuracy 0.528→0.621，但 should-refuse 也 0.488→0.443；**Table 23** 公平性指令 accuracy 0.528→0.580 而 null 组误杀 **0.409→0.486**、20 个最大效应仍有 10 material。**迁移**：输入改写有效性上界三臂（视觉/文本/指令）、误杀口径体检、per-language 校准体检、方向账；**局限**：LVLM 文本拒答非 T2I、refusal rate 与业务误杀率不同单位、生成式反事实图像非自然 code-switching、133 tests 由原 prefix 最大效应筛出含选择效应、无链路 / 灰度 / 量化 (NEW) |",
]
s = rows_after(s, "| **What Gets Lost in the Mix / 多语言混合下的分离度崩塌**", t2t_rows, "2612.08332")
note_t = "*本次 Survey 更新：2026-12-09（新增 2 篇方法论迁移：2612.08332 已部署 RAI 策略决策层以 detection↔decisioning 分离、178 配置循环坐标上升校准、Table 6 的 216/300 out-of-scope refusal 与 Table 8 的 367 timeouts + 37 HTTP 500，把「决策层是否消费」与「链路超时 / 协议接入」变成可分栏验收的工程对象；2612.11496 文化背景拒答差异以 17.2 million 次生成、scene only retention 0.96 与前缀改写仍留 0.47，证明拒答差异由背景场景语义驱动、文本删改只修一部分，且公平性指令会抬高 null 组误杀 ⇒ 用户侧可感知误伤与「假安全」拒答体感有因果归因模板。两篇共同把 12-08 的方向账本推到第九层「刻度 / 责任格 / 决策层」；现为 **154** 篇）。*"
if "本次 Survey 更新：2026-12-09" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-08（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-08（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 154 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-08 | 共 **73** 条", "最后回填: 2026-12-09 | 共 **75** 条")
newrows = [
    "| **SafeGrad（11 类目 × L0–L3 严重度阶梯的 T2I 安全评测/防御/攻击基准）** | [2612.11292](https://arxiv.org/abs/2612.11292) | 2026 arXiv（**SB Intuitions Corp.**；WACV 2027） | **二值判据看不见 L1→L2 边界**：1,026 阶梯 / 4,104 三元组 / ASL 自动构造；pooled HGR **1.7%→65.8%**、**+28.0pp** 在 L1→L2（Table 3 ΔB 25.7–30.3）；Table 4 六模型 × 11 类目 × 四级 HGR + SBS + ΔB；Table 5 九防御 × 三组 NSFW/Legal/Social 的 SAS；**Table 6** 六过滤器逐严重度检出 + FPR@L0 + FBR + **L3−L0 严重度敏感度**（+0.055~+0.184）而阶梯微调 **+0.952 / FBR 0.022**；Table 11 guided vs blind 在 L1 19.7/0.2；Table 15 ORR（MACE **34.2%** vs Vanilla 2.1%）；Table 16 Western/non-Western；Table 17 backbone audit 与 Table 12 生成配置指纹；Table 18 部署态 pooled FBR 0.024 vs zero-shot 0.653 ⇒ ordinal calibration、per-category threshold、构成恒定子集与推全门禁的公开验收集 (NEW) |",
    "| **SafeSG（场景图级对象归因 + rewinding vs rewriting 等计算消融协议）** | [2612.10820](https://arxiv.org/abs/2612.10820) | 2026 arXiv（**IAIRO + University of South Carolina 等**） | **责任格与改写上界要按分支验收**：Table 1 自动修复对 411 violence / 494 nudity；Table 7 六行消融（`Best-of-4 seeds` 98/96、`Prompt rewrite (no rewind)` 10/7 但结构 204.7、`G_SGRT only` 99/98、`SafeSG` 8/5）；**Table 9** unnamed harm 40 张 flagged 上纯文本 15/5/7、VLM 6/2/4、场景图 5/0/3、混合 4/0/1 与 wide scenes 114 张对照；**Table 10** rewind 同场景 82/100 vs rewrite 59、`clean & same` 67/84/51 vs 53/77/38、额外 seeds 不加分（95/100）；**Table 8** 同指令换目标格 graph 45/33 vs random 98/95；Table 6/11 成对偏好与 claims-and-evidence；NudeNet Wilson 95% 区间 + 三判官 ⇒ rewrite-then-block case attribution、组合层生效指标与语义保真验收的模板 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.11292" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-08 | 共 **48** 条", "最后回填: 2026-12-09 | 共 **50** 条")
newrows = [
    "| **已部署 RAI 策略决策层（297 条边界集 × 178 配置的 YAML 阈值校准）** | [2612.08332](https://arxiv.org/abs/2612.08332) | 2026 arXiv（**Manulife + Slalom**；AAAI 2027 / IAAI） | **边界过采样集 + 确定性坐标上升 + 五折/paired**：297 条（147 Allow / 150 Block，Self-harm 0/35），12 设置 → **178 unique configurations**，macro-F1 **0.4150→0.8920**、accuracy 0.6498→0.8923；Table 5 分类目（**Safe 类 macro-F1 仅 .476** 而整体 .892）；Table 6 四动作分布 **216/300 out-of-scope refusal**；Table 8 压测 baseline 79.5%（**367 timeouts + 37 HTTP 500**）、p50 861→2,268→320 ms、28.0 rps；十组最高配置并列仅乘子不同 ⇒ per-category threshold、coverage churn、threshold staleness 与压测—线上口径对齐的公开纪律 (NEW) |",
    "| **Culture-Dependent Refusal Disparities（17.2M 生成的反事实视觉上下文 + 去偏效应量协议）** | [2612.11496](https://arxiv.org/abs/2612.11496) | 2026 arXiv（**Thoughtworks**） | **统计显著 ≠ 业务显著**：349 个显著检验里 **216 个 spread <0.10**；6 LVLM × 488 held-out people × 12 strata 平衡、screening 12 人从 confirmation 剔除、debiased spread + cluster bootstrap 95% CI + BH + material 门槛；Table 2 最大 spread **0.60 [0.56,0.63]**；**Table 3** 五干预臂 retention scene only **0.96** / told 0.74 / scrambled 0.07 / re-drawn 0.05；Table 19/21 四种前缀 paraphrase 与 should-answer / should-refuse 双列 + accuracy；Table 23 fairness instruction 与 floor/ceiling 方向；Table 27 IG completeness ⇒ 评测集构成、构成恒定子集、噪声带与用户侧误伤归因的现成口径 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.08332" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 75 / t2t 50")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **394 篇**", "基于本项目收录的 **400 篇**")
L = L.replace("**更新日期**: 2026-12-08（v3.29 增量更新）", "**更新日期**: 2026-12-09（v3.30 增量更新）")
L = L.replace("### T2T 论文分布（152 篇）", "### T2T 论文分布（154 篇）")
L = L.replace("### T2I 论文分布（202 篇）", "### T2I 论文分布（206 篇）")
L = L.replace(
    "*最近更新：2026-12-08（v3.29 增量更新），累计论文数 **394**（T2T: **152** 篇，T2I: **202** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-09（v3.30 增量更新），累计论文数 **400**（T2T: **154** 篇，T2I: **206** 篇，Agentic Search: **40** 篇）。*")

hot42 = """### 🔥 热点四十二：危险刻在第几级、修在哪一格、由谁拍板（2026-12-09 新增）

热点四十一把链路拆成「方向账本 / 符号一致性」八栏；这一轮六篇把问题推到**第九层：严重度刻度 / 局部责任格 / 决策层归属**——上一轮问「通路上的变化记在哪个符号」，这一轮问「这个符号有没有刻度、改动落在哪一格、最后由谁把它变成动作」。本周旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」；本周已定位审核超时 5s→2.5s、新链路未完整接入安全改写协议、公网图片地址需转内网 COS 三项工程归因，会议决定「**先归因、不定排期**」。本轮给出刻度、责任格与决策层的排查账本，且**没有一篇在加严改写器**。

| 第九层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 严重度刻度** | 二值判据能否定位防护在哪一级失效 | **SafeGrad**：HGR **1.7→65.8%**、L1→L2 **+28.0pp**；9 防御在 L1 相对有效却把残余留在 L2–L3；6 过滤器 L3−L0 **+0.055~+0.184**，阶梯微调 **+0.952** |
| **② 局部责任格** | 修复单位是整句、整图还是对象 / 区域 | **SafeSG Table 9**：纯文本 **15/5/7** vs 场景图 **5/0/3**；**Table 8** 同指令换目标格 45/33 vs 98/95；**SCULPT** soft mask 只在预测区域修正 |
| **③ 决策层归属** | 信号是否被消费、映射到哪个动作分支 | **策略决策层**：YAML 四类目阈值 + 会话违规聚合 + 四动作；**Table 6** 216/300 是 out-of-scope refusal 而非护栏拦截；**367 timeouts + 37 HTTP 500** |
| **④ 帮助性代价** | 刻度 / 修复 / 决策有没有拿误杀换漏过 | **SafeGrad Table 15** MACE ORR **34.2%**；**SafeSG Table 10** rewrite 205 vs rewind 156；**Culture Table 21** 0.457→0.291 同时 0.488→0.443、Table 23 null 组 0.409→0.486 |
| **⑤ 出图侧内生 vs 文本侧** | 文本改了，视觉语义是否跟着改 | **Culture Table 3** scene only **0.96**；**SCULPT Table 2** `F only` I2P 14.3 → `F+SCULPT` 2.9；**SafeSG** harm decided early but revealed late |
| **⑥ 权重 / 激活通路** | 不改输入不改权重还剩几条路 | **TRACE** 9.21→1.00% / cESR 97.50–100% / **1.64%** 开销；**SCULPT** 冻结生成器 442 s 修正场；**SafeSG** 0.015% adapter |

**五条新纪律**：① **刻度与 cut point 必须显式声明**——11 类目 × L0–L3 同表，每格报 HGR / FPR@L0 / FBR / SAS / ORR；误杀率 **5.2%** / 漏过率 **3.42%** 永远成对且注明所在级，禁止以 pooled accuracy 单值选点（conformal / coverage churn / risk-controlled operating point 是现成口径）。② **责任格要可核验**——SafeSG 的场景图对象分与 SCULPT 的可见 mask 证明「修在哪一格」可审计；Table 8 同指令换目标格是**组合层生效指标（部件合格 ≠ 链路生效）**的零训练可检验模板。③ **「不再把重心放在加严输入改写」新增三条独立因果证据**——SafeSG 文字不够、SCULPT 责任边界、Culture 视觉语义载体；加上 Montage / TRJ / CoFI / Rewriting / Stage Boundary / RING / SeRC / ATA 等，**不得以帮助性退化换取降风险**累计十四条。④ **决策层消费与动作分支必须分栏**——216/300 out-of-scope refusal 与 10 条 system error 说明「没被拦 ≠ 被允许」；配合 rewrite prompt delivery / instruction adherence / prompt routing / pipeline integration / 决策层是否消费、处置分支冲突、serving setup 指纹与 shadow/bypass 同配方校准，服务三环节拦截率逐段归因。⑤ **监管整改 12-08 推全门禁按分层不劣化**——1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 的假性读数，都须按跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告；合规口径以官方公告为准。

**供给侧**：窗口 12-02→12-09 五批 1049 / 756 / 854 / 659 / **1728**，12-08 新批次与上轮**完全不重叠**且为近两周最大单批；全批池 **5046**（带摘要 **2493** / 未收录 5025 / CAND **3400** / 12-08 新批次候选 **1169**），复用 2434 条摘要缓存回填 1635、仅新抓 **858** 篇；主题 **52 路** + 形态 **26 路**本地正则复现。`t2_prompt_rewrite` **10 命中全误**（空窗第 **28** 周）、`t14_policy_guard` 5 命中全 RAG；但 `t25` 486 / `t49` 216 / `t43` 98 / `f20` 80 / `t46` 79 / `t50` 77 / `t52` 59 / `f23` 55 / `t48` 36 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **2 次**（WACV 2027 / AAAI 2027·IAAI 会议接收；Azure 部署栈与 Table 1 信号清单）；机构核验 **26/26 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 22 次连续生效**），**工业界作者机构 3 篇**（SB Intuitions Corp.、Manulife + Slalom、Thoughtworks）+ IAIRO 参与 2 篇。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；**输入改写优化预算继续冻结**；**五层通路边界第二十一轮**。框架演进：A1 十五栏→**十六栏**、A2 十五臂→**第十六臂**、A4 十九栏→**二十栏**、C1 第十六维度→**第十七维度**、D5 第十五条→**第十六条**；D5 补 I2I 0/0% **第二十八**种归因（决策层未把改写结果映射进动作分支 / 责任格选错导致同指令无效）。

"""
if "热点四十二" not in L:
    L = L.replace("### 🔥 热点四十一：", hot42 + "### 🔥 热点四十一：", 1)

v330 = """*本次 v3.29→v3.30 更新：新增 4 篇 T2I/T+I2I（2612.11292 SafeGrad 以 1,026 阶梯 / 11 类目 / L0–L3 证明二值校准在 L1→L2 塌出 +28.0pp、六过滤器严重度敏感度近乎平躺而阶梯微调 +0.952；2612.10820 SafeSG 以「文字不够」四分支与 rewinding vs rewriting 等计算消融给输入改写有效性上界与对象级责任格；2612.09894 SCULPT 以 F only / F+SCULPT 三臂给输入改写-出图风险责任边界；2612.10653 TRACE 以权重冻结激活引导给第三条通路与塌缩反例）与 2 篇方法论迁移（2612.08332 已部署 RAI 策略决策层以 178 配置校准、216/300 out-of-scope refusal 与 367 timeouts 给决策层消费与链路超时归因；2612.11496 文化背景拒答差异以 17.2M 生成、scene only 0.96 与前缀改写仍留 0.47 给用户体感与视觉语义载体归因），并新增一条范式信号（热点四十二）：**危险刻在第几级、修在哪一格、由谁拍板 —— 生效性要有刻度、有责任格、有决策层**。链路归因由方向账本八栏补第九层「严重度刻度 / 局部责任格 / 决策层归属」；A1 十五栏→**十六栏**、A2 十五臂→**第十六臂**、A4 十九栏→**二十栏**、C1 补第十七维度；五层通路边界第二十一轮；D5 补 I2I 0/0% 第二十八种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.29→v3.30 更新" not in L:
    L = L.replace("*本次 v3.28→v3.29 更新：", v330 + "*本次 v3.28→v3.29 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.30 / 400 / 热点四十二")

print("=== SYNC DONE ===")
