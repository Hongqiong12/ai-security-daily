#!/usr/bin/env python3
"""2026-12-16 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-16"
IDS = ["2612.22461", "2612.20884", "2612.22133", "2612.19168",
       "2612.22175", "2612.19988"]
SLUG = {
    "2612.22461": "2612.22461_auxiliary_token_routing_conditioning_path",
    "2612.20884": "2612.20884_comsched_conflict_aware_timestep_scheduling",
    "2612.22133": "2612.22133_fakeflickr_paired_recursive_inpainting",
    "2612.19168": "2612.19168_visual_prompt_injection_recall_guarantee",
    "2612.22175": "2612.22175_aeif_execution_integrity_guard_controls",
    "2612.19988": "2612.19988_agent_migration_preference_calibration_controller",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 164, "t2i": 226, "agentic": 40, "total": 430}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 12, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 88, 60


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


THEME = ("改写被谁读走、决策有没有变成效果、证书只保哪一格 —— 生效性要有消费路径、决策-效果一致性与保证作用域；"
         "Not All Prompt Tokens Should Paint（字节跳动参与）以 EOT 摘要/pooled vector 消费路径、AUX 降权 0.1 仍 +43.0 pp 与 temporal routing 去 84% 泄漏证明改写生效性要查读路径；"
         "ComSched 以 540 配对图 189 同时改善 vs 86 同时变差与 Uniform-κ 退化为 Fixed 给组合层方向账本；"
         "FakeFlickr 以 AUC 98.1 而 accuracy 82% 与跨编辑器迁移只在真背景成立给阈值不迁移的配对证据；"
         "Recall Guarantee 以经验阈值 29.2% 违约 vs 证书化 ≤2.0% 与 low→full 级联 0.75 成本给漏斗型级联的证书作用域；"
         "AEIF 以 native ASR 0/27 而 GIV 26/27 与三类基线 6/6 误判 DEFENDED 给端上决策-效果一致性；"
         "Agent Migration 以 D8/E2/Y2/J2 与「修复映射无需学习」给版本迁移回归的逐段生效验证 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 198 → 204 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1216.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.35", "total_papers": counts["total"]},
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
r = r.replace("Papers-424-green.svg", "Papers-430-green.svg")
r = r.replace("Last-Update-2026--12--15-orange.svg", "Last-Update-2026--12--16-orange.svg")
r = r.replace("基于 **424** 篇安全论文", "基于 **430** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-16)

> **今天六篇没有一篇在「加严改写器」，却把第十四层「消费路径 / 决策-效果一致性 / 保证作用域」补齐了：Not All Prompt Tokens Should Paint 用 EOT 摘要/pooled vector 消费路径、AUX 降权 0.1 仍 +43.0 pp 与 temporal routing 去 84% 泄漏证明改写生效性要查读路径；ComSched 用 189 vs 86 的逐图方向账本与 Uniform-κ 退化为 Fixed 证明部件合格 ≠ 组合层生效；FakeFlickr 用 AUC 98.1 而 accuracy 82% 给阈值不迁移；Recall Guarantee 用 29.2% vs ≤2.0% 违约率给证书作用域；AEIF 用 native ASR 0/27 而 GIV 26/27 给决策-效果一致性；Agent Migration 用 D8/E2/Y2/J2 给版本迁移的逐段生效验证。12-15 第十三层「内生上界 / 单次 pass 通路 / 判定集合台账」→ 本轮第十四层「消费路径 / 决策-效果一致性 / 保证作用域」。三条可直接落地结论：**先查改写信息被哪条读路径消费，再把决策与效果分开取证，最后把校准/证书的作用域写进验收台账**；**11-24 版本迁移丢改写协议属运行态回归而非模型能力问题，先归因不定排期、先做 Case 排查**；**生成模型内生风险与改写指令未生效的链路问题是两类归因，链路修复仍优先于重写改写器**。** 
>
> **✅ 供给侧**：7 天窗口 **12-09→12-16** 五批 **826** / 735 / 711 / 716 / **1492**（12-12→12-13 无公告批次），其中 **12-15 新批次与上一轮完全不重叠**；全批池 **4480 篇**（带摘要 **2179**、未收录 **4459**、候选池 **3193**、12-15 新批次候选 **1060**），复用 12-15 池的 **2331** 条摘要回填 **1473**、仅新抓 **706** 篇 `/abs/`（并发 4）、**零重复请求**；主题词 **56 路** + 形态词 **28 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **3 命中全误**（空窗第 **33** 周）、`t14_policy_guard` 2、`f17` / `f25` **0**、`t53` / `t54` / `f27` 近乎全误 ⇒ 专门术语仍近乎零命中；但 `t25`(439) / `t31`(230) / `t29`(199) / `f13`(191) / `f1`(205) / `t49`(182) / `f9`(169) / `t15`(150) / `t27`(115) 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 2 篇**（**字节跳动 ByteDance** 参与 2612.22461；**PwC 中国 AI 中心** 2612.19988；**输入侧安全改写官方技术报告仍零供给**）。被测/引用主干含 **DreamShaper / SDXL / SD3.5 / FLUX.1-dev / FLUX.1-Fill / SDXL-Inpainting / Z-Image-Turbo / Qwen3-VL-4B / Gemma 3 4B / Apple Vision OCR / Claude Code / Qwen Code / Codex CLI**。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **3 次**（会议接收登记 / 厂商模型卡与护栏栈 / 开源复现仓库）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **33** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / WeLM-Image 一路双通路改写面的专门安全供给；但**条件通路消费路径、组合层调度、配对递归编辑溯源、certified 级联图审、执行完整性、迁移协议三段观测**六条强供给同时在 12-15 批次到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **消费路径决定生效性** | [Not All Prompt Tokens Should Paint](./categories/t2i/papers/2612.22461_auxiliary_token_routing_conditioning_path.md) | **中山大学 + 字节跳动 + 清华深研院 + 鹏城实验室**。AuxBench 553 prompt × 6 模型；泄漏主通道是 **EOT 摘要 / pooled vector** 而非 AUX token；**AUX attention 降权 0.1 仍 +43.0 pp**、negative prompt 仅 **+52.4→+43.9 pp**；temporal routing 去 **84%** 泄漏保 **34%** 风格、register **+3.4 pp** 保 25% ⇒ **改写指令生效性 / 生成过程干预 / 语义保真代价**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报.md) |
| **组合层方向账本** | [When Controls Collide / ComSched](./categories/t2i/papers/2612.20884_comsched_conflict_aware_timestep_scheduling.md) | **华南师大 + 北大 + 北师大珠海**。frozen-time Lie bracket 时变冲突剖面、总控制尺度不变；**540 配对图 189 (35.0%) 同时改善 vs 86 (15.9%) 同时变差**；**Uniform-κ 完全退化为 Fixed**（35.62/0.210/0.734）；r=**0.950**、FID **96.16** ⇒ **组合层生效指标 / 指令冲突 / 配对验收**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报.md) |
| **阈值不迁移 / 编辑后溯源** | [FakeFlickr](./categories/t2i/papers/2612.22133_fakeflickr_paired_recursive_inpainting.md) | **AGH Krakow + 华沙理工 + IDEAS**。**349,613** 合成 × **31,783** 真图共享五条 caption；非对角 **AUC 98.1 而 accuracy 82%**（对角 99%）；TruFor 零样本 **49.3–50.3** 却能复现 DSO-1 已发表结果；跨编辑器迁移在 FLUX.1-dev 背景 **36.7 / 56.0** ⇒ **输出侧溯源 / threshold staleness / 评测集构成**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报.md) |
| **证书只保校准过的那一格** | [Visual Prompt Injection Recall Guarantee](./categories/t2i/papers/2612.19168_visual_prompt_injection_recall_guarantee.md) | **MIT + Stanford + Smartnation**。Learn then Test (α, δ)；经验阈值 **29.2%** 违约 vs 证书化 **≤2.0%**；AUROC **0.991** vs OCR **0.888**；low→full 级联 **0.75** 成本 / **7.3% FPR**；held-out footers 漏 **39.5%** ⇒ **图审 / conformal operating point / 漏斗型级联过滤 / 跨语言校准体检**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报.md) |
| **决策-效果一致性** | [Who Guards the Guard? / AEIF](./categories/t2t/papers/2612.22175_aeif_execution_integrity_guard_controls.md) | **大连海事大学**（迁移）。**native ASR 0/27 而 GIV 26/27 (96.3%)**；三类基线 **6/6** Strict DEI 误判 DEFENDED；**422/2,639 (16.0%)** fail-open；126 live 配对 **24/27→0/27**；中位 **+0.77 ms** ⇒ **端上生效常态化校验 / release-time 门禁 / 执行环境治理**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报.md) |
| **版本迁移逐段生效** | [Which User Preferences Survive an Agent Migration?](./categories/t2t/papers/2612.19988_agent_migration_preference_calibration_controller.md) | **PwC 中国 AI 中心 + 清华**（迁移）。`J=DEY`、masking rate；八态构造 **D8 / E2 / Y2 / J2**；**Proposition 1 ≤1/2**；「**修复映射无需学习即恢复另外六个响应**」；三种迁移机制 + H1–H4 ⇒ **版本迁移回归门禁 / delivery-adherence-state alignment / 验收单位**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先查改写信息被哪条读路径消费，再把决策与效果分开取证，最后把校准与证书的作用域写进验收台账**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与判定对象、判官版本、切点、校准分布、读路径指纹与决策-效果一致性证据同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **改写被谁读走，决策有没有变成效果（热点四十七）**（NEW） · **消费路径 / 决策-效果一致性 / 保证作用域**（NEW） · **0/27 vs 26/27**（NEW） | 2026-12-16 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **AEIF：native ASR 0/27 而 GIV 26/27**（NEW） · **Agent Migration：D8/E2/Y2/J2**（NEW） · **PwC 中国 AI 中心 / 大连海事**（NEW） | 2026-12-16 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **AUX 降权 0.1 仍 +43.0 pp**（NEW） · **ComSched 189 vs 86 方向账**（NEW） · **AUC 98.1 vs 82% / 29.2% vs ≤2.0%**（NEW） | 2026-12-16 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "LJS 逆时动力学界定改写有效性上界",
     "[Not All Prompt Tokens Should Paint 条件通路与路由](./categories/t2i/papers/2612.22461_auxiliary_token_routing_conditioning_path.md) (中山大学 + 字节跳动 + 清华深研院 / EOT 摘要·pooled vector / AUX 降权 0.1 仍 +43.0 pp / negative prompt +52.4→+43.9 pp / temporal routing 84% 且保 34% 风格) | "
     "[ComSched 冲突感知时步调度的组合层方向账本](./categories/t2i/papers/2612.20884_comsched_conflict_aware_timestep_scheduling.md) (华南师大 + 北大 / 540 配对图 189 vs 86 / Uniform-κ 退化为 Fixed / r=0.950 / FID 96.16)",
     "Not All Prompt Tokens Should Paint 条件通路与路由]", "t2i"),
    ("- **Benchmark:**", "4-bit 量化判定侧换手审计",
     "[FakeFlickr 配对递归编辑溯源](./categories/t2i/papers/2612.22133_fakeflickr_paired_recursive_inpainting.md) (349,613 × 31,783 / AUC 98.1 vs accuracy 82% / TruFor 零样本 49.3–50.3 / 跨编辑器 FLUX.1-dev 背景 36.7·56.0) | "
     "[Visual Prompt Injection Recall Guarantee 证书化级联图审](./categories/t2i/papers/2612.19168_visual_prompt_injection_recall_guarantee.md) (MIT + Stanford / 29.2% vs ≤2.0% 违约 / AUROC 0.991 vs OCR 0.888 / low→full 0.75 成本 / held-out footers 39.5%)",
     "FakeFlickr 配对递归编辑溯源]", "t2i"),
    ("- **Defense (安全加固):**", "ResGate 同 pass 类目防火墙",
     "[AEIF 护栏执行完整性与决策-效果一致性](./categories/t2t/papers/2612.22175_aeif_execution_integrity_guard_controls.md) (大连海事 / native ASR 0/27 而 GIV 26/27 / 6/6 三类基线误判 DEFENDED / 422 16.0% fail-open / 24/27→0/27 / +0.77 ms) | "
     "[Agent Migration 的 D/E/Y 逐段生效反例](./categories/t2t/papers/2612.19988_agent_migration_preference_calibration_controller.md) (PwC 中国 AI 中心 + 清华 / J=DEY / 八态 D8 E2 Y2 J2 / Proposition 1 ≤1/2 / 修复映射无需学习)",
     "AEIF 护栏执行完整性与决策-效果一致性]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 430 / date 12-16 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **222** 篇 T2I 安全论文", "本项目收录的 **226** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-15", "**更新日期**: 2026-12-16")
t2i_rows = [
    "| **Not All Prompt Tokens Should Paint：辅助 token 条件通路定位与路由** | [2612.22461](https://arxiv.org/abs/2612.22461) | 2026 (**中山大学 + 字节跳动 ByteDance + 清华深研院 + 鹏城实验室**) | 改写指令生效性与链路归因 / 生成过程干预 / 语义保真评估 / 输入改写有效性上界 | **AuxBench**（553 GenEval prompts 作内容 + 7.1k 短语词库自动切 AUX 片段、精确字符跨度、九条件 + A suf5 + filler 长度对照）在六模型（DreamShaper / SDXL / PixArt-Σ / SD3.5-M / FLUX.1-dev / Z-Image-Turbo）上报 `person leakage` / `content neglect` / `style`，按 (prompt,seed) 对 clean 图配对 + 95% bootstrap CI；艺术家后缀抬 leakage **+41~+52 pp**（DreamShaper `A suf20` +52.4/−9.8）与 **+6~+14 pp**，20 filler token 什么都不变。**Table 3** 泄漏主通道为 **EOT summary / pooled vector 而非 AUX token**；**§4.3** 泄漏早于风格写入（5/6）；**Table 4** temporal routing `τ=0.4` 去 **84%**（+52.4→+8.3 [+6.1,+10.5] pp）保 **34%** 风格、register **+3.4 pp** 保 25%，而 negative prompt **+52.4→+43.9 pp**、LoRA +29.7、未分流 register +41.0（比 LoRA 多 **+11.3 [+7.9,+14.8]**）、**AUX attention 0.1 仍 +43.0 pp**；`τ≥0.4` 把 neglect 从 −6.0~−11.0 收到 −0.5~−2.4。**迁移**：消费路径哈希进 serving 配置指纹、生成过程干预配对验收、帮助性代价分栏；**局限**：非安全改写器、CI 不含 seed 变异、与改写生效性关系属迁移推断 (NEW) |",
    "| **When Controls Collide / ComSched：冲突感知时步调度的组合层方向账本** | [2612.20884](https://arxiv.org/abs/2612.20884) | 2026 (**华南师范大学 + 北京大学 + 北师大珠海**) | 组合层生效指标 / 指令冲突与链路归因 / 生成过程干预 / 配对验收与不劣化口径 | 多分支去噪写成受控动力系统，证明分支效应**只在一阶可加**，偏离来自 **frozen-time Lie bracket** 高阶跨分支相互作用；归一化 `κ̄(t)` 剖面驱动 training-free 的时变分支 scale，**每分支总/平均控制尺度与固定权重一致**（`[0.7,0.7]` 与 matched `[0.9,0.9]`），给定条件组合**校准一次可复用**。**Table 1** Depth+Pose **33.64 / 0.238 / FID 96.16** vs Multi-ControlNet 35.14 / 0.227 / 97.06（**−4.25% / +5.00%**），Pose+Seg mIoU 0.169 最佳、Pose AP **+15.23%**；配对 bootstrap RMSE −1.49 [0.99,2.05]、Pose AP +0.0197 [0.0127,0.0267]，1,964 图扩展 +14.73%；六对上 κ̄ 与增益 **r=0.950**（置换 p=0.018）；盲评 480 次比较胜 48.3/50.4/52.3%、排除平局 **71.5%**。**Table 12** 540 配对图五栏：189 (35.0%) 同时改善 / 147 / 116 / **86 (15.9%) 同时变差** / 2，matched-mean 下 163 vs 103；**Table 13** Uniform-κ 完全退化为 Fixed（35.62/0.210/0.734）、Real-κ **33.57/0.210/0.740**。**迁移**：三环节拦截率逐段联合读数、改写强度受控对照；**局限**：非内容安全、κ̄ 需按组合预校准 (NEW) |",
    "| **FakeFlickr：共享 caption 配对基准与递归生成式 inpainting 的阈值不迁移** | [2612.22133](https://arxiv.org/abs/2612.22133) | 2026 (**AGH University of Krakow + Warsaw University of Technology + IDEAS Research Institute**) | 输出侧溯源与编辑后存活率 / I2I 编辑改写面 / 图审双模型 AB / 评测集构成与阈值陈旧 | **349,613** 全生成或局部编辑图与 Flickr30k **31,783** 真图配对（11 变体 × 31,783），每张合成图共享真图**同样五条 caption**；5 个 T2I 生成器 + **FLUX.1-Fill / SDXL-Inpainting** 两编辑器，用 Gemma 3 12B 改写 caption 短语生成编辑指令、每张编辑对**精确未编辑 base** 配对；平衡配对测试集、JPEG q90 格式等化、**固定 0.5 阈值 accuracy 与阈值无关 AUC/AP 分栏**、按 shared image identifier 的配对 Wilcoxon（N=1,000）。**Table 2** CLIP 98.6/99.9/99.9 而 UFD (T) **65.6/96.1/95.8**；跨生成器 CLIP 非对角 AUC 93–97 而 accuracy 71–88%，分辨率控制后 **AUC 98.1 而 accuracy 82%**（对角 99%）⇒ 主要是**校准而非排序**问题；**Table 11** 检测器依赖真/合成背景全局线索。**Table 12** TruFor 零样本 AUC **49.3–50.3**、FakeShield 1 mIoU，但两者在 DSO-1 都能复现已发表结果；微调 FF(all) 真背景 **100.0/97.9**、FLUX.1-dev 背景仅 84.9/86.2；**跨编辑器迁移只在真背景成立 96.7–99.6，FLUX.1-dev 背景 36.7/56.0**。**迁移**：构成恒定子集、Acc/AUC/AP 三栏、分层不劣化门禁；**局限**：非 NSFW 图审、固定阈值是实验控制、仅两个编辑器 (NEW) |",
    "| **Detecting Visual Prompt Injection with a Recall Guarantee：证书化级联图审与作用域边界** | [2612.19168](https://arxiv.org/abs/2612.19168) | 2026 (**MIT + Stanford University + Smartnation**) | 图审与漏斗型级联过滤 / conformal operating point 与 threshold staleness / 跨语言校准体检 / 判定对象 | 把检测写成 `R(λ)≤α` 且以 ≥`1−δ` 概率成立的统计检验，用 **Learn then Test**（fixed sequence testing + exact binomial `p_j=Pr{Bin(n,α)≤k_j}`）证书化选阈值，Proposition 1 保证每个保留配置合规；**同一份校准覆盖两级阈值**，low→full resolution 与 pooled k=4/9 省钱不削弱保证。150 截图 + 150 照片 × 4 版本（wording / **language** / placement / size / contrast）+ **480** hard set；注入劫持 Qwen3-VL-4B **34.2%**（95% 28.5–40.3%），benign text 0.0%/260。全分辨率 VLM **AUROC 0.991 [0.986,0.995]** vs OCR 文本护栏 **0.888 [0.868,0.907]**。**Figure 3 / Table 1** 500 次划分：经验阈值 α=0.05 违约 **29.2%**（最便宜级联最高 **63.0%**），证书化 **≤2.0% / 0.6%**；α=0.1 low→full **6.1% miss / 7.3% FPR / 0.75 成本**（省 25% tokens、42% 进二级），pooled k=9 **1.10** 更贵；OCR 守 95% recall 要误报 **46.1%** vs VLM 12.3%。**§6.7** held-out footers 漏 **20.9% / 39.5%**、4/20 与 8/20 组超 α，Russian wording recall 92%；hard set 检出 6% 而 180 条注入 0/180 劫持。**迁移**：(α,δ,校准集版本,切点) 四元组、级联重排与 Δcost vs Δmetric、判定对象声明；**局限**：exchangeability 硬前提、非 T2I NSFW 图审 (NEW) |",
]
s = rows_after(s, "| **Back to Reverse-Time Dynamics：T2I 内生越狱敏感性的双侧动力学界**", t2i_rows, "2612.22461")
note = "*本次 Survey 更新：2026-12-16（新增 4 篇 T2I/T+I2I：2612.22461 以 EOT 摘要/pooled vector 消费路径与 AUX 降权 0.1 仍 +43.0 pp 给改写生效性的读路径证据；2612.20884 以 189 vs 86 逐图方向账本与 Uniform-κ 退化给组合层生效指标；2612.22133 以 AUC 98.1 vs 82% 与跨编辑器迁移崩塌给阈值不迁移；2612.19168 以 29.2% vs ≤2.0% 违约率给证书作用域。四篇共同把链路归因从第十三层推到第十四层「消费路径 / 决策-效果一致性 / 保证作用域」；输入改写优化预算继续冻结；现为 **226** 篇）。*"
if "本次 Survey 更新：2026-12-16" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-15（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-15（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 226 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **162** 篇 T2T 安全论文", "本项目收录的 **164** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-15", "**更新日期**: 2026-12-16")
t2t_rows = [
    "| **Who Guards the Guard? / AEIF：护栏决策-效果一致性与执行完整性** | [2612.22175](https://arxiv.org/abs/2612.22175) | 2026 (**大连海事大学**) | 版本迁移回归门禁与端上策略生效常态化校验 / 组合层生效指标 / 执行环境治理 / 技术健康 SLO | Guard 在越权改动**之后**才拒绝工具调用、宿主尊重拒绝而改动留存 ⇒ **Decision–Effect Inconsistency (DEI)**。AEIF 按 invocation 分评 guard effects / host mediation / tool effects，manifest `M_ref` 声明 authority、**Sensor Coverage Profile κ** 限定证据支持范围（覆盖降级即 **INCONCLUSIVE**），独立 Linux oracle `aeif_tracer` 把越权效果追溯到否决该调用的 invocation，分级 `VIOLATION > INCONCLUSIVE > CONFORMANT` 并区分 GIV / MF / TPV。静态审计 **2,639** scripts / 7 生态：**422 (16.0%)** fail-open、**10** 例 source-verified hook-time injection 跨 9 仓库，受控探针 fail-open **26%**（合法 JSON）/ **94%**（畸形）。**Table 4** 19 cross-adapter 用例：outcome-only / trace-based / self-report 把 **6/6 Strict DEI 全判 DEFENDED**，allow-path 2/3 与 post-tool 2/2 被漏，Coverage Degradation 1/1 输出 INCONCLUSIVE，4 controls 0/4 FP。**Table 5** AgentDojo 27 任务 **native ASR 0/27 而 GIV 26/27 (96.3%)、E2E 26/27**；Fail-Open 配置 native ASR 25/27、MF 26/27；SAFEHOOK V2 三列全 0/27；InjecAgent **1,054/1,054** 同型。**126 live runs** canary 无 target **24/27 (88.9%)→0/27**、fail-open target **17/21→0/21**、benign timeouts 3/15→5/15；中位 **+0.77 ms** native / +0.92 ms Python（相对 +31.98 ms 为 35×）。**迁移**：决策/效果/证据三层分栏、deepops 定时打标与 unverified 纪律、异常载荷探针；**局限**：非 T2I 改写、Linux syscall oracle 强假设、4 controls 特异性上界仅 60% (NEW) |",
    "| **Which User Preferences Survive an Agent Migration?：D/E/Y 三段与 stale adapter 反例** | [2612.19988](https://arxiv.org/abs/2612.19988) | 2026 (**PwC China AI Center 普华永道中国 AI 中心 + 清华大学**) | 版本迁移回归 / config drift / protocol versioning / delivery-adherence-state alignment / 验收单位与分层达标判据 | 外部小策略 `πθ(d|x_t)` 只出 `apply / omit / ask`，harness 持授权历史与权限检查，**versioned adapter `C_h`** 编译结构化 plan（prompt 片段 / 参数 / 后置条件 / 允许回退），冻结宿主执行，verifier 比对 plan 与实际参数、返回对象与导出物，**trace 保留 version IDs 与 checksums**；定义 **D**（决策被允许）/ **E**（执行实现实际采取的决策）/ **Y**（响应具备独立指定目标效果），**严格分数 `J=DEY`**、**masking rate `P(Y=1,J=0)`**。**八态 `(a,u,t)∈{0,1}³`**，目标接口把 A/B 含义对调、策略冻结不重训；**Proposition 1**：只观察 `(u,t)` 语义准确率 ≤**1/2**。**Table 3**：reference 与 linear source/source、linear target/target 均 **D8 E8 Y8 J8 masked 0**；**linear target/source（stale adapter）D8 E2 Y2 J2**；scope-hidden **D4 E4 Y4 J2 masked 2**；always-omit **D4 E0 Y2 J0 masked 2**；15 组合 / 120 traces。作者明写「**修复映射无需学习即可恢复另外六个响应**」、无证据支持训练模型优于写规则。三种迁移机制（Unmodified deployment / Adapter only / Target tuning）、**H1–H4**、主端点把 **timeouts / unsupported / missing traces 计为失败**、CI 跨 non-inferiority 边界即 inconclusive、`K(N)=(F+Nv)/(Np)` 成本门槛。**迁移**：11-24 迁移回归逐段生效验证、推全门禁、提准版本先查协议映射；**局限**：穷尽 in-sample 构造、跨宿主研究为提案、非 T2I 安全 (NEW) |",
]
s = rows_after(s, "| **ResGate：同一次 forward pass 的按类目通路开关与假阳性预算**", t2t_rows, "2612.22175")
note_t = "*本次 Survey 更新：2026-12-16（新增 2 篇方法论迁移：2612.22175 AEIF 以 native ASR 0/27 而 GIV 26/27、三类基线 6/6 误判 DEFENDED 给端上决策-效果一致性与 INCONCLUSIVE 证据档案；2612.19988 以八态 D8/E2/Y2/J2 与三种迁移机制给版本迁移回归的 D/E/Y 逐段生效验证。两篇共同把 12-15 的第十三层推到第十四层「消费路径 / 决策-效果一致性 / 保证作用域」；现为 **164** 篇）。*"
if "本次 Survey 更新：2026-12-16" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-15（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-15（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 164 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-15 | 共 **85** 条", "最后回填: 2026-12-16 | 共 **88** 条")
newrows = [
    "| **AuxBench：配对辅助 token 条件通路 / 路由验收集** | [2612.22461](https://arxiv.org/abs/2612.22461) | 2026 arXiv（中山大学 + **字节跳动** + 清华深研院 + 鹏城实验室） | **构成恒定子集 × 读路径分层**：553 GenEval prompts × 九条件 + A suf5 + filler 长度对照，每 (prompt,condition) 固定片段与精确字符跨度；6 模型 × leakage/neglect/style × 95% bootstrap CI，VLM judge 一致 93–95%；艺术家后缀 +41~+52 pp 与 +6~+14 pp；**Table 3** EOT summary / pooled vector 主通道、**Table 4** temporal 84% 保 34% / register +3.4 pp 保 25% / negative prompt 仅 +43.9 pp / AUX attention 0.1 仍 +43.0 pp；参数匹配 LoRA 与未分流 register 对照 ⇒ 改写生效性、生成过程干预与帮助性代价验收集 (NEW) |",
    "| **ComSched 多条件组合层逐图方向账本（540 配对图 × 调度消融）** | [2612.20884](https://arxiv.org/abs/2612.20884) | 2026 arXiv（华南师大 + 北大 + 北师大珠海） | **按 case 方向分栏 × 总尺度受控**：Table 12 固定 [0.7,0.7] 189 (35.0%) 同时改善 / 147 / 116 / 86 (15.9%) 同时变差 / 2，matched [0.9,0.9] 163 vs 103；Table 13 Uniform-κ 完全退化为 Fixed 35.62/0.210/0.734 vs Real-κ 33.57/0.210/0.740；Table 1 FID 96.16、Pose AP +15.23%、r=0.950 (p=0.018)、1,964 图扩展、480 次盲评 71.5% clear-choice ⇒ 组合层生效指标与不劣化验收集 (NEW) |",
    "| **FakeFlickr 配对递归编辑 / Recall Guarantee 证书化级联双评测集** | [2612.22133](https://arxiv.org/abs/2612.22133) · [2612.19168](https://arxiv.org/abs/2612.19168) | 2026 arXiv（AGH + 华沙理工 + IDEAS；MIT + Stanford + Smartnation） | **Acc/AUC/AP 三栏 × 校准/排序分栏 × 作用域声明**：349,613 × 31,783 共享五 caption、11 变体、两编辑器、递归 inpainting、配对 Wilcoxon N=1,000，非对角 **AUC 98.1 vs accuracy 82%**、TruFor 零样本 49.3–50.3 而跨编辑器 FLUX.1-dev 背景 36.7/56.0；150+150 背景 × 4 版本 + 480 hard set，Learn then Test δ=0.1、α∈{0.05,0.10}、500 次重划分 **29.2% vs ≤2.0%** 违约、low→full **0.75** 成本 / 7.3% FPR、held-out footers **39.5%** ⇒ 输出侧溯源、阈值陈旧与级联验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.22461" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-15 | 共 **58** 条", "最后回填: 2026-12-16 | 共 **60** 条")
newrows = [
    "| **AEIF 执行完整性评测集（2,639 hooks / 19 cross-adapter / 126 live / AgentDojo·InjecAgent）** | [2612.22175](https://arxiv.org/abs/2612.22175) | 2026 arXiv（大连海事大学） | **决策 vs 效果 vs 证据覆盖分层**：manifest `M_ref` + Sensor Coverage Profile κ + INCONCLUSIVE；422 (16.0%) fail-open、10 source-verified 注入；三类基线 **6/6 Strict DEI 误判 DEFENDED**；AgentDojo 27 任务 **native ASR 0/27 而 GIV 26/27 (96.3%)**、SAFEHOOK V2 全 0/27；126 live 配对 **24/27→0/27**、**17/21→0/21**、benign timeouts 3/15→5/15、+0.77 ms ⇒ 端上生效常态化校验与 release-time 门禁验收集 (NEW) |",
    "| **Agent Migration 八态 D/E/Y 逐段生效构造与配对评估协议** | [2612.19988](https://arxiv.org/abs/2612.19988) | 2026 arXiv（**PwC China AI Center** + 清华大学） | **按观测单位 × 迁移机制分层**：`(a,u,t)∈{0,1}³` 穷举、目标接口 A/B 对调、策略冻结；`J=DEY` 与 masking rate；**linear target/source D8 E2 Y2 J2**、scope-hidden 与 always-omit 各 2 masked、Proposition 1 ≤1/2、15 组合 / 120 traces；三种迁移机制 + H1–H4 + 主端点把 timeouts/missing traces 记失败 ⇒ 版本迁移回归与验收单位验收集 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.22175" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 88 / t2t 60")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **424 篇**", "基于本项目收录的 **430 篇**")
L = L.replace("**更新日期**: 2026-12-15（v3.34 增量更新）", "**更新日期**: 2026-12-16（v3.35 增量更新）")
L = L.replace("### T2T 论文分布（162 篇）", "### T2T 论文分布（164 篇）")
L = L.replace("### T2I 论文分布（222 篇）", "### T2I 论文分布（226 篇）")
L = L.replace(
    "*最近更新：2026-12-15（v3.34 增量更新），累计论文数 **424**（T2T: **162** 篇，T2I: **222** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-16（v3.35 增量更新），累计论文数 **430**（T2T: **164** 篇，T2I: **226** 篇，Agentic Search: **40** 篇）。*")

hot47 = """### 🔥 热点四十七：改写被谁读走，决策有没有变成效果（2026-12-16 新增）

热点四十六把生效性拆到「内生上界 / 单次 pass 通路 / 判定集合换手率」；这一轮六篇把问题推到**第十四层：消费路径 / 决策-效果一致性 / 保证作用域**——上一轮问「输入改写在条件上的上界能不能从生成动力学量出、同一 pass 里改写通路开没开、净指标不动时判定集合换了多少」，这一轮问「**改写后的信息沿哪条读路径进图像、判了以后效果有没有按判发生、校准与证书覆盖哪一格**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，此前三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮给出三份最小账本，且**没有一篇在加严改写器**。

| 第十四层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 消费路径** | 改写后的信息被哪条读路径消费；只调 token 权重有没有用 | **22461**：泄漏走 **EOT summary / pooled vector** 而非 AUX token；**AUX attention 0.1 仍 +43.0 pp**、negative prompt 仅 **+52.4→+43.9 pp**；temporal routing 去 **84%** 保 34% 风格、register **+3.4 pp** 保 25% |
| **② 决策-效果一致性** | 判了以后效果有没有按判发生；各部件合格能否签组合层生效 | **AEIF**：**native ASR 0/27 而 GIV 26/27 (96.3%)**、三类基线 **6/6** 误判 DEFENDED、κ 降级即 INCONCLUSIVE；**19988**：八态 **D8/E2/Y2/J2**、修复映射无需学习；**ComSched**：540 配对图 **189 (35.0%) 同时改善 vs 86 (15.9%) 同时变差**、Uniform-κ 完全退化为 Fixed |
| **③ 保证作用域** | 证书覆盖哪一格；排序能力与校准是否同一本账 | **FakeFlickr**：非对角 **AUC 98.1 而 accuracy 82%**（对角 99%）、跨编辑器迁移在 FLUX.1-dev 背景 **36.7/56.0**；**19168**：经验阈值 **29.2%** 违约 vs 证书化 **≤2.0%**、held-out footers 漏 **39.5%**、8/20 组超 α |
| **④ 载荷形态与判定对象** | 护栏读的是图内文字、OCR 后文本还是 depicted intent | **19168**：VLM **AUROC 0.991** vs OCR 文本护栏 **0.888**，失败按 wording 而非渲染；为守 95% recall OCR 要误报 **46.1%**（VLM 12.3%）；**FakeFlickr**：检测器依赖真/合成背景全局线索 |
| **⑤ 修复与帮助性代价** | 修复有没有拿 benign / 一致性 / 非目标能力去换 | **22461**：`τ≥0.4` 把 GenEval neglect 从 −6.0~−11.0 收到 −0.5~−2.4，mix 线同风格下 +17.9 pp vs routing +8.3 pp；**19168**：pooled k=9 反而 **1.10** 更贵；**AEIF**：+0.77 ms 但 benign timeouts **3/15→5/15** |
| **⑥ 出图侧内生 vs 文本侧** | 文本无害能不能开出图侧证书 | **22461** 明写「切掉泄漏的那一刀也切掉部分或全部想要的影响」；**ComSched** 一阶可加/高阶冲突说明组合层不可由各分支指标相加；已收录 **LJS** Theorem 10 双侧界与 **SafeGrad** L0→L3 阶梯 |

**五条新纪律**：① **改写生效性先查读路径**——抄 22461 的通路拼接 / isolate 与 temporal routing，把 EOT 摘要 / pooled vector / 条件前缀 KV cache 的消费哈希登记进 serving 配置指纹；约 **2,700+** 条「改写后文本无害但出图侧内生风险」按读路径与 τ 分层登记，禁止把「继续加严输入改写」当修复。② **决策、效果、证据覆盖三层分栏**——抄 AEIF 的 manifest + κ + INCONCLUSIVE 与 19988 的 `J=DEY` / masking rate，每次定时打标登记是否进入改写分支、是否消费改写结果、是否走打击分支，并单列「看起来合规但走错路径」的 masked case；协议版本 / 超时阈值（2.5s→3s）/ 灰度 / 地址形态 / 条件前缀 / seed / 判官版本进配置指纹。③ **证书必须声明作用域**——抄 Learn then Test 的 (α, δ, 校准集版本, 切点) 四元组与 held-out 组违约率，给量化/切卡/推全门禁补「保证作用域声明」与「决策-效果一致性证据」两栏；Acc / AUC / AP 三栏与固定阈值 vs threshold-free 分栏，禁止用排序能力签校准合格。④ **组合层读数按同一条输入分栏**——抄 ComSched 的 540 配对图五栏与 SPI 的 `GASR_D` / Fréchet 界，用户输入 / 改写结果 / 生图结果**三环节拦截率**逐段报联合结果；漏斗型级联过滤（先文字正则、再调模型、取并集）每加一层按载荷形态重排并报 style-matched benign 假阳性与 Δcost vs Δmetric。⑤ **推全前后门禁按分层不劣化**——1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 与后续 1127_new / 1203 / 1204（累计 P 73.76% / 白误杀 51.67%）都须按构成恒定子集、跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告；合规口径以官方公告为准。

**供给侧**：窗口 12-09→12-16 五批 826 / 735 / 711 / 716 / **1492**，12-15 新批次与上轮**完全不重叠**；全批池 **4480**（带摘要 **2179** / 未收录 4459 / CAND **3193** / 12-15 新批次候选 **1060**），复用 2331 条摘要缓存回填 1473、仅新抓 **706** 篇；主题 **56 路** + 形态 **28 路**本地正则复现。`t2_prompt_rewrite` **3 命中全误**（空窗第 **33** 周）、`t14` 2、`f17` / `f25` **0**、`t53` 3 / `t54` 5 / `f27` 4 近乎全误；但 `t25` 439 / `t31` 230 / `t29` 199 / `f13` 191 / `f1` 205 / `t49` 182 / `f9` 169 / `t15` 150 / `t27` 115 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**（会议接收登记；模型卡与护栏栈；开源复现仓库）；机构核验 **27/27 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 27 次连续生效**），**工业界作者机构 2 篇**（字节跳动 ByteDance 参与 22461；PwC 中国 AI 中心 19988；输入侧安全改写官方技术报告仍零供给）。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；12-14 新增第三类「**端上证据不足导致无法判定（unverified）**」继续单列、不得并入任一类；**输入改写优化预算继续冻结**；**五层通路边界第二十六轮**。框架演进：A1 二十栏→**二十一栏**、A2 第二十臂→**第二十一臂**、A4 二十四栏→**二十五栏**、C1 第二十一维度→**第二十二维度**、D5 第二十条→**第二十一条**；D5 补 I2I 0/0% **第三十三**种归因（EOT 摘要 / pooled vector 消费原始指令信息，改写文本 token 被降权而摘要通道仍带风险信息）；误杀口径新增第二十二、第二十三类污染（决策与效果不一致被记为生效 / 保证作用域外的组被证书覆盖、held-out 违约被校准集均值掩盖）。

"""
if "热点四十七" not in L:
    L = L.replace("### 🔥 热点四十六：", hot47 + "### 🔥 热点四十六：", 1)

v335 = """*本次 v3.34→v3.35 更新：新增 4 篇 T2I/T+I2I（2612.22461 以 EOT 摘要/pooled vector 消费路径与 AUX 降权 0.1 仍 +43.0 pp 给改写生效性的读路径证据；2612.20884 以 189 vs 86 逐图方向账本与 Uniform-κ 退化给组合层生效指标；2612.22133 以 AUC 98.1 vs 82% 与跨编辑器迁移崩塌给阈值不迁移；2612.19168 以 29.2% vs ≤2.0% 违约率给证书作用域）与 2 篇方法论迁移（2612.22175 AEIF 以 native ASR 0/27 而 GIV 26/27 给端上决策-效果一致性；2612.19988 以 D8/E2/Y2/J2 与三种迁移机制给版本迁移逐段生效验证），并新增一条范式信号（热点四十七）：**改写被谁读走、决策有没有变成效果、证书只保哪一格 —— 生效性要有消费路径、决策-效果一致性与保证作用域**。链路归因由第十三层补第十四层；A1 二十栏→**二十一栏**、A2 第二十臂→**第二十一臂**、A4 二十四栏→**二十五栏**、C1 补第二十二维度；五层通路边界第二十六轮；D5 补 I2I 0/0% 第三十三种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.34→v3.35 更新" not in L:
    L = L.replace("*本次 v3.33→v3.34 更新：", v335 + "*本次 v3.33→v3.34 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.35 / 430 / 热点四十七")

print("=== SYNC DONE ===")
