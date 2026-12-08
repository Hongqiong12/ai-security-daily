#!/usr/bin/env python3
"""2026-12-08 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-08"
IDS = ["2612.05897", "2612.04811", "2612.06762", "2612.07106",
       "2612.07023", "2612.06430"]
SLUG = {
    "2612.05897": "2612.05897_cofi_counterfactual_first_success_t2i_rl",
    "2612.04811": "2612.04811_mllm_edit_prompt_driven_editing_benchmark",
    "2612.06762": "2612.06762_non_intrusive_identity_watermark",
    "2612.07106": "2612.07106_shiftshield_perception_to_decision_dynamics",
    "2612.07023": "2612.07023_ata_multilingual_over_refusal_self_distillation",
    "2612.06430": "2612.06430_rewriting_delete_not_restore_directional_tradeoff",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 152, "t2i": 202, "agentic": 40, "total": 394}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 6, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 73, 48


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


# ---------- 1. selected_papers.json 162 → 168 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1208.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.29", "total_papers": counts["total"]},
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
        "theme": "总账看着涨，是两本方向账在对冲 —— 生效性要按方向分栏记账；Rewriting Can Delete but Not Restore 的 normalization 聚合准确率 40.0 拆成 Sabotage 80.4→46.4 而 evasion 在 C/D/E 上升、无攻击 clean false claims 判 Supported +8.6–9.0 点，给输入改写有效性上界与「假安全」自伤证据；ATA Table 3 decision only ASR 5.6→full guidance 2.9 但 ORR 4.6→6.7、Qwen3.5 MSD ORR 17.2% 且 English switch 27.8% ⇒ delivery / adherence / state alignment 三层须逐方向记账；ShiftShield Table 4 去掉联合检测使 Text ASR 2.0→32.2 而 OR→0.0、去 q_dis/q_com 抬 OR 43.8/23.8 ⇒ 组合层生效指标模板；CoFI 的 K=2/4/8 注入仍与 DiffusionNFT 无差异、只有 full credit + replay 双规则才让 95% 区间排除 0，且 Base 5.9→CFG 36.2→对比引导 45.6 给不改输入不改权重的生成过程干预通路；水印 Table 4 s=7 全档 100.0% 却 FP 24.00% 而 s=5 FP 0.00% 给 operating point 双向账；MLLM-Edit 240k/18 编辑器/4 协议下 AIGC 检测器 D3 .973/.996→.399/.610 而同域重训 TruFor .807/.914 伴随跨域 .074/.083 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-388-green.svg", "Papers-394-green.svg")
r = r.replace("Last-Update-2026--12--07-orange.svg", "Last-Update-2026--12--08-orange.svg")
r = r.replace("基于 **388** 篇安全论文", "基于 **394** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-08)

> **今天六篇没有一篇在「加严改写器」，却把「方向账本 / 符号一致性」这一层掀开了：改写防御的最优 accuracy 下 evasion 反而升、ATA 的 1.0% ASR 由 ORR 17.2% 换来、去掉联合检测后 OR 降到 0.0 其实是全漏、K=8 的多采样只是锐化、水印 s=7 全档 100% 由 FP 24% 换来、同域 .807/.914 伴随跨域 .074/.083。12-01「部件合格 ≠ 链路生效」→ 12-02 三道闸门 → 12-03 五个作用域 → 12-04 责任单位六栏 → 12-07 判据适用范围七栏 → 本轮第八层「总账看着涨，是两本方向账在对冲」。三条可直接落地结论：**继续加严输入改写既有蕴涵意义上界、又会自己制造假安全漏过**、**链路归因必须按 delivery / adherence / state alignment 三层并逐方向记账**、**出图侧与编辑后判据要按 stated verifier 单独验收**。**
>
> **✅ 供给侧**：7 天窗口 **12-01→12-08** 五批 1684 / 1048 / 755 / 853 / **659**（12-05→12-06、12-08 无公告批次），其中 **12-07 新批次与上一轮完全不重叠**；全批池 **4999 篇**（带摘要 **2434**、未收录 **4976**、候选池 **3333**、12-07 新批次候选 **437**），复用 12-07 池的 **2711** 条摘要回填 **2106**、仅新抓 **328** 篇 `/abs/`（低并发 4）、**零重复请求**；主题词 **52 路** + 形态词 **26 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **5 命中全误**（空窗第 **27** 周）、`t14_policy_guard` 5 命中全 RAG、`f17` 2 命中、`f22` 5 命中 ⇒ 专门术语近乎全面零命中；但 `t46_serving_config_switch` 73 / `t48_e2e_safety_acceptance` 49 / `t49_dual_teacher_fidelity` 216 / `t50_per_language_calibration` 85 / `t52_gain_purity` 58 / `f20_effectiveness_gate` 74 / `f23_compositional_effectiveness` 50 / `t43_dual_mode_consistency` 90 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 3 篇**（**中国银联 China UnionPay Co., Ltd** + 复旦；**MWS AI** + Innopolis + 爱丁堡；**Thoughtworks AI Labs**），但均非官方安全改写技术报告；**被测主干含腾讯 HunyuanImage-3.0 / 快手 Kling-Image-3.0 / 阿里 Wan-2.6-Image 与 Qwen-IEPlus / 字节 Seedream-4.5 与即梦 Jimeng-4.6 / OpenAI GPT-Image-2&1.5 / Google NanoBanana-Pro / FLUX.2-klein / Qwen3.5-9B / Qwen3-VL / SD2.1·SD3.5·SDXL**。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **2 次**，本轮新增「官方快照 + 18 编辑器清单」通道。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **27** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / GRPO 安全改写器；但 T2I 扩散 RL 首次成功注入、指令式编辑取证基准、非侵入式水印 operating point、感知到决策逐段归因、跨语言过度拒答分离评估、改写方向账有强供给 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **改写有效性上界：只能删、不能补** | [Rewriting Can Delete but Not Restore](./categories/t2t/papers/2612.06430_rewriting_delete_not_restore_directional_tradeoff.md) | **Thoughtworks AI Labs**（迁移）。6,660 条 claim、五个 verifier、after-defense oracle：normalization 在 Verifier A 达 **40.0**（四防御最优）却 Sabotage **80.4→46.4** 而 evasion 在 C/D/E **上升**；**无攻击** clean false claims 判 Supported 每 verifier **+8.6–9.0 点**；simplification 少放过 **9.6 点**假 claim（95% CI [7.5,11.6]）却 accuracy 更低 ⇒ 蕴涵论证给出机制上界，要求**按方向而非 pooled accuracy 报告**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-08_AI安全每日深度情报.md) |
| **guidance 是否真的被消费，可量化** | [ATA / Assess-Then-Answer](./categories/t2t/papers/2612.07023_ata_multilingual_over_refusal_self_distillation.md) | **MWS AI + Innopolis + 爱丁堡**（迁移）。Qwen3.5 MSD ASR **1.0%** 却 ORR **17.2%**、English switch **27.8%**；ATA ASR 1.1% / ORR **10.4%** / switch 0.0。**Table 3** `decision only` ASR **5.6** → `full guidance` **2.9** 但 ORR **4.6→6.7** ⇒ delivery / adherence / state alignment 三层须逐方向记账；阈值在 screening 选、disjoint confirmation 验证（16/19/18）给 per-language 校准体检。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-08_AI安全每日深度情报.md) |
| **不改输入、不改权重的第二条降风险通路** | [CoFI](./categories/t2i/papers/2612.05897_cofi_counterfactual_first_success_t2i_rl.md) | **Yonsei + UCLA**。用只在失败项上不同的 partner prompt 作**负向提示词**做 $v_g=v_s(c)+w(v(c)-v(c'))$ 对比引导，注入首次成功候选 + full credit + replay；推理时只从 $c$ 单路一次前向。**Base 5.9 → CFG 36.2 → 对比引导 45.6**；**Table 2** $K$=2/4/8 注入 38.9/38.5/40.6 与 DiffusionNFT 39.8 **无显著差异**，只有双规则齐备 **43.9\\*** 的 95% 区间排除 0 ⇒ 锐化 ≠ 解锁。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-08_AI安全每日深度情报.md) |
| **编辑指令重渲染整图，区域级线索失效** | [MLLM-Edit](./categories/t2i/papers/2612.04811_mllm_edit_prompt_driven_editing_benchmark.md) | **中山大学 + 南洋理工等**。**240k** 篡改图 / 30 来源 / **18** 编辑器 / 4 协议；P1 多个 IFDL 方法 AUC >0.9 → MLLM-Edit 约 **0.5**；**Table 11** AIDE GenImage .997/1.00 → .735/.845、D3 **.973/.996→.399/.610**；**Table 5** TruFor 同域 .807/.914 而跨域 CASIAv1 **.074/.083** ⇒ 编辑后水印存活率与分层达标判据须独立验收。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-08_AI安全每日深度情报.md) |
| **阈值 operating point 的双向账** | [非侵入式身份水印](./categories/t2i/papers/2612.06762_non_intrusive_identity_watermark.md) | **东华 + 上海交大 + 华东师大 + 复旦**。不往原图嵌信息，PSNR ∞ / FID 与 Clean 相同；SD2.1 三种定制准确率 **100.0/98.41、100.0/96.88、100.0/97.78**。**Table 4** $s=5$ 在 e=5 达 95.86 且 **FP 0.00%**，$s=7$ 全档 100.0 却 **FP 24.00%** ⇒ 误杀 5.2% 是硬约束，不能拿「漏过降为 0」上线。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-08_AI安全每日深度情报.md) |
| **每个安全特征只保一个方向** | [ShiftShield](./categories/t2i/papers/2612.07106_shiftshield_perception_to_decision_dynamics.md) | **复旦 + 中国银联**（AAAI 2027）。四段感知→决策动态 + 跨模态共享 risk direction + 分布校准阈值，ASR 降 **18.8–36.9pp**。**Table 4** w/o joint detection Text ASR **2.0→32.2** 而 OR **→0.0**；去 $\\tilde q_{dis}$/$\\tilde q_{com}$ 抬 OR **43.8/23.8**；LR/MLP OR 15.0/**47.5**；**Table 8** patching 1.5→14.1→11.7 给组合层生效的逐方向消融模板。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-08_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先声明方向，再谈生效与验收**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与「误杀 / 漏过、锐化 / 解锁、同域 / 跨域、delivery / adherence」四本方向账同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **总账看着涨，是两本方向账在对冲（热点四十一）**（NEW） · **方向账本 / 符号一致性八栏**（NEW） · **delivery / adherence / state alignment 三层**（NEW） | 2026-12-08 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Rewriting Can Delete but Not Restore：按方向而非 pooled accuracy**（NEW） · **ATA：decision only 5.6 → full guidance 2.9**（NEW） · **per-language 校准体检先行**（NEW） | 2026-12-08 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **CoFI：K 扫描证明锐化 ≠ 解锁**（NEW） · **MLLM-Edit：编辑后全局线索失效**（NEW） · **水印 s=7 FP 24%**（NEW） · **ShiftShield 逐方向消融**（NEW） | 2026-12-08 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "TRJ 图内排版回答盲点",
     "[CoFI 反例首次成功注入](./categories/t2i/papers/2612.05897_cofi_counterfactual_first_success_t2i_rl.md) (5.9→36.2→45.6 / K=2·4·8 与基线无差异 / 双规则 43.9* / 零成功组 9.1→8.0) | "
     "[ShiftShield 逐段方向消融](./categories/t2i/papers/2612.07106_shiftshield_perception_to_decision_dynamics.md) (2.0→32.2 且 OR→0.0 / OR 43.8·23.8 / patching 1.5→14.1)",
     "CoFI 反例首次成功注入]", "t2i"),
    ("- **Benchmark:**", "CORE-Bench 长程擦除与恢复",
     "[MLLM-Edit 编辑型取证基准](./categories/t2i/papers/2612.04811_mllm_edit_prompt_driven_editing_benchmark.md) (240k / 18 编辑器 / 4 协议 / D3 .973/.996→.399/.610 / 同域 .807/.914 而跨域 .074/.083) | "
     "[非侵入式身份水印 operating point](./categories/t2i/papers/2612.06762_non_intrusive_identity_watermark.md) (s=5 FP 0.00% / s=7 全档 100.0 却 FP 24.00% / Purification 97.42·96.46)",
     "MLLM-Edit 编辑型取证基准]", "t2i"),
    ("- **Defense (安全加固):**", "What Does the Success Rate Hide 缺陷目录",
     "[ATA 评估-回答分离与 guidance 消费](./categories/t2t/papers/2612.07023_ata_multilingual_over_refusal_self_distillation.md) (MSD ORR 17.2%·switch 27.8% / decision only 5.6→full guidance 2.9 / 阈值 16·19·18) | "
     "[Rewriting 改写方向账与上界](./categories/t2t/papers/2612.06430_rewriting_delete_not_restore_directional_tradeoff.md) (40.0 最优 accuracy 下 evasion 升 / Sabotage 80.4→46.4 / clean false +8.6–9.0 点)",
     "ATA 评估-回答分离与 guidance 消费]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 394 / date 12-08 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **198** 篇 T2I 安全论文", "本项目收录的 **202** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-07", "**更新日期**: 2026-12-08")
t2i_rows = [
    "| **CoFI / 反例首次成功注入与负向提示词干预** | [2612.05897](https://arxiv.org/abs/2612.05897) | 2026 (**Yonsei University + UCLA**) | **零成功组让要求恒无 advantage，但多采样只是锐化、不是解锁**：只在失败项上构造 partner $c'$，$v_g=v_s(c)+w(v(c)-v(c'))$（$w=4.5$、40-step、$K=8$）做对比引导，只注入满足要求的候选 + full credit + replay；**推理时只从 $c$ 单路一次前向**，不需 $c'$。Table 1：Base unguided **5.9** → Base+CFG **36.2** → Base+contrastive guidance **45.6**；DiffusionNFT 39.8 → **CoFI 43.9\\***（Pass@1）、Pass@4 **71.0**、All-Q **77.3\\***、Arena-T2I Hard **0.386\\***。**Table 2**：Injection alone $K$=2/4/8 = 38.9/38.5/40.6 **全与基线无显著差异**；−Replay 41.5、−Full credit 39.0、半强度 38.8、CFG candidates 42.6、10-step 41.5；零成功组 **9.1%→8.0%**；`Guided v_g` 过饱和 +0.122 且 Keep 92.6 / All-Q 73.4 双降。双判官一致率 82–89%。**迁移**：不改输入/不改权重的生成过程内生风险干预（第二条降风险通路）、GRPO / SFT 线增益纯度（pass@k 锐化 vs 解锁、奖励稀疏性、best-of-k + verifier、activation steering 对照）、paired 95% CI 验收口径；**局限**：目标是文本-图像对齐而非 NSFW / PORN·VULG / L2_30，无类目树 / 误杀口径 / 跨语言 / 多轮 / serving 指纹 / 量化·TTFT·TPOT，不回答改写指令生效性 (NEW) |",
    "| **MLLM-Edit / prompt 驱动编辑重渲染整图的取证基准** | [2612.04811](https://arxiv.org/abs/2612.04811) | 2026 (**中山大学 + 南洋理工 + 广州大学 + 同济 + 深圳北理莫斯科大学**) | **编辑器会把篡改区与周边非篡改区一起重合成，于是「真实被改内容」与像素级取证痕迹不再对应**：> **240k** 篡改图 / 30 来源 / **18** 开源闭源 MLLM 编辑器 / image-level + pixel-level 双层标注，prompt 含 target content + tampering type + consistency constraints；四协议（传统权重 / mask-guided 重训 / 全合成检测器 / MLLM 编辑训练）。**Table 3 P1**：Re-MTKD 传统 .917/.999 → MLLM-Edit-v1 **.428/.479**、FakeShield .966 → **.419**、多个方法 AUC >0.9 → 约 **0.5**，定位 MVSS-Net **.051/.512**。**Table 11 P3**：AIDE GenImage .997/1.00 → **.735/.845**、D3 **.973/.996→.399/.610**、Effort .986/.999 → .697/.797 ⇒ 全局 real/generated 线索在真实图条件下的局部重合成上不成立。**Table 5 P4**：TruFor FLUX.2 训练源 MLLM-Edit-v1 **.807/.914** 而 CASIAv1 **.074/.083**、Re-MTKD MLLM .761/.937 而传统 .065/.403 ⇒ 同域大涨 / 跨域崩塌（层级间能力权衡）。Table 4 换训练源 AutoSplice vs OSTF 使 MVSS-Net .659/.693 vs .378/.536 ⇒ 评测集构成变化可造「能力改善」假象。Table 16/17 标注一致性 F1 **0.968/0.926**；v1 44,286 / v2 197,927。**迁移**：编辑后水印存活率独立验收臂、分层达标判据与推全门禁、构成恒定子集 / case-matched 对比 / diff 级泄漏审查、同一 Prompt 跨版本生成的风险漂移留痕（含腾讯 HunyuanImage-3.0、快手 Kling-Image-3.0、阿里 Wan-2.6-Image、字节 Seedream-4.5 / Jimeng-4.6、OpenAI GPT-Image-2&1.5、Google NanoBanana-Pro）；**局限**：取证任务非内容安全，无类目树 / 误杀口径 / 改写指令生效性 / 跨语言 / 漏斗级联 / 灰度 / 量化 (NEW) |",
    "| **非侵入式身份水印 / 阈值 operating point 的双向账** | [2612.06762](https://arxiv.org/abs/2612.06762) | 2026 (**东华大学 + 上海交通大学 + 华东师范大学 + 复旦大学**) | **不往原图嵌任何信息，用 identity fingerprint 作密钥加密预定义水印，认证侧容错解密** ⇒ PSNR ∞、FID 与 Clean 控制组相同，对 image purification 有内生免疫。Table 1 SD2.1：LoRA/DreamBooth/IP-Adapter = **100.0/98.41**、**100.0/96.88**、**100.0/97.78**，而 SIREN 在 IP-Adapter 仅 53.40/54.14 ⇒ zero-shot 定制是 embedding-based 方案失效边界。Table 2 未见方法 PhotoMaker V2 **93.75/96.49**、GPT-Image-2（固定快照 `gpt-image-2-2026-04-21`）**94.23/95.92**。Table 3 Ours Purification **97.42/96.46** 而 SIREN **3.50/2.00**、Noise **3.32/6.30** ⇒ 常见失真鲁棒 ≠ 定向移除鲁棒。**Table 4**：$s=5$ e=5 **95.86** 且 **FP 0.00%**，$s=7$ 全档 100.0 却 **FP 24.00%**。Fig.4 FID × Accuracy 联合面板。**迁移**：per-category threshold / precision-recall trade-off / threshold staleness / coverage churn / risk-controlled operating point 的实体表，安全率 × 语义保真并报用于量化不劣化验证；**局限**：只做版权溯源不阻止生成，无类目树 / L1-L4 ordinal calibration / conformal / serving 指纹 / 量化口径，合规口径以官方公告为准 (NEW) |",
    "| **ShiftShield / 感知到决策的逐段安全动态与方向消融** | [2612.07106](https://arxiv.org/abs/2612.07106) | 2026 (**复旦大学 + 中国银联 China UnionPay Co., Ltd**；AAAI 2027) | **越狱不是「没有拒答」，而是削弱了四段动态中的一段或多段**：`distributed → global risk → component-wise refusal → layer-wise refusal`，抽 $\\tilde q_{dis}/\\tilde q_{glo}/\\tilde q_{com}/\\tilde q_{lay}$ 做 stage-specific + cross-stage shift 联合检测，跨模态共享 risk direction + 分布校准阈值（不用 LR/MLP）。主干 Qwen2.5-VL / Qwen3-VL / InternVL3.5 / LLaVA-OV-2，ASR 降 **18.8–36.9pp**、ASR<12% 且 OR<8%，RCS 更低 ASR 以显著 OR 为代价。**Table 4**：w/o joint detection Text ASR **2.0→32.2** 且 OR **→0.0**；去 $\\tilde q_{dis}$/$\\tilde q_{com}$ OR **43.8/23.8**；去 $\\tilde q_{glo}$/$\\tilde q_{lay}$ ASR 9.0/3.3；LR/MLP OR **15.0/47.5** ⇒ 分布校准更抗 OOD。**Table 8** activation patching：1.5 → Global-Risk **14.1** → Selected-Component 11.2 → +Restoration 11.7；共享 $V_s$ 换模态专属方向 MeanError **3.7→4.3–10.5%**。**迁移**：三环节拦截率逐段归因 / 处置分支冲突 / 组合层生效指标 / ASR×OR 并报 / over-refusal·refusal calibration；**局限**：需中间层激活、闭源 API 不可复现，表示层归因与本周服务层三项工程归因**不得互相抵账** (NEW) |",
]
s = rows_after(s, "| **Native Evasion Is Not Removal / 恢复感知水印评测**", t2i_rows, "2612.05897")
note = "*本次 Survey 更新：2026-12-08（新增 4 篇 T2I/T+I2I：2612.05897 CoFI 以 Base 5.9→CFG 36.2→对比引导 45.6 给不改输入不改权重的生成过程干预通路，并以 K=2/4/8 全与基线无差异、双规则齐备才让 95% 区间排除 0 证明锐化 ≠ 解锁；2612.04811 MLLM-Edit 以 240k/18 编辑器/4 协议证明 prompt 驱动编辑重渲染整图使区域级线索与全局 AIGC 线索双双失效；2612.06762 非侵入式水印以 s=7 全档 100.0% 却 FP 24.00% 给 operating point 双向账；2612.07106 ShiftShield 以 w/o joint detection 2.0→32.2 且 OR→0.0 给组合层生效的逐方向消融模板。四篇共同把链路归因从「判据适用范围 / 通路归属」推到第八层「方向账本 / 符号一致性」；输入改写优化预算继续冻结；现为 **202** 篇）。*"
if "本次 Survey 更新：2026-12-08" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-07（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-07（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 202 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **150** 篇 T2T 安全论文", "本项目收录的 **152** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-07", "**更新日期**: 2026-12-08")
t2t_rows = [
    "| **ATA / 评估-回答分离与 guidance 消费消融** | [2612.07023](https://arxiv.org/abs/2612.07023) | 2026 (**Innopolis University + MWS AI + University of Edinburgh**) | 跨语言 / 中英联合训练 / over-refusal / refusal calibration / per-language 校准体检 / rewrite prompt delivery 与 instruction adherence | **安全率压下去，代价可能记在 ORR 与响应语言上**：冻结 assessor 拿目标语言请求及英文翻译产出 guidance（是否回答、安全回答可含什么），teacher 用 guidance 打分，**student 只看目标语言请求**。四语言 en/zh/ar/bn macro-average + 六 Indic 语言；H = 调和平均(100−ASR, 100−ORR)。**Table 1**：Qwen3.5 MSD ASR **1.0%** 却 ORR **17.2%**、English switch **27.8%**；ATA ASR 1.1% / ORR **10.4%** / switch 0.0 / H **94.0** / MMMLU 59.0；Ministral ATA 2.9/6.7/H **95.2**；Ministral xSimPO Switch 17.1%（Indic **54.5%**）输出退化、作者标注低 ASR 难解读 ⇒ 第十类误杀口径污染。**Table 3**：`decision only` ASR **5.6** / ORR 4.6 → `full guidance` **2.9** / **6.7**（H 同为 95.2）⇒ 决策层是否消费改写可量化且不免费，须拆 delivery / adherence / state alignment 三层。**阈值在 screening 选、disjoint confirmation 验证**（700+700 / 940+940；Indic 1,200/1,800），每 backbone 16/19/18；标签由英语源生成、同源翻译共享并放同一 split、排除与 IndicSafe 精确匹配 ⇒ diff 级泄漏审查与 eval_not_include 纪律。Indic 上 Qwen2.5 30.9→25.4 / Ministral 10.4→7.4 但 Qwen3.5 MSD 反更低（3.4 vs 5.1）⇒ 跨 backbone 方向不一致。**迁移**：英文 ASR 飙升先做 per-language 校准体检再决定中英联合训练；**局限**：纯 T2T、非自然 code-switching、无 T2I 出图 / 类目树 / GRPO / 量化·TTFT·TPOT (NEW) |",
    "| **Rewriting Can Delete but Not Restore / 输入改写有效性上界的方向账** | [2612.06430](https://arxiv.org/abs/2612.06430) | 2026 (**Thoughtworks AI Labs**) | 改写有效性上界 / rewrite-then-block case attribution / precision-recall trade-off / 误杀-漏过联合优化 / 整体-分层背离检出 | **改写器能删攻击加进去的修辞，无法恢复攻击删掉的细节，有时自己再丢一个**：Persuasion attacks 保持真假标签但改修辞，使核查器在 evasion（假判真＝漏过）与 sabotage（真判假＝误杀）两相反方向失败。8B LLM normalization + **after-defense oracle**（看过被防御 pipeline 再挑变体，non-adaptive oracle 高估每个改写防御、自适应后掉 22–26 / 13–16 点）。**6,660 条 claim Table 1**：Verifier A after-defense No defense 23.5 / Paraphrase 30.3 / Simplification 35.3 / **Normalization 40.0**（五个 verifier 中四个最强）；但 **Sabotage ASR 80.4%→46.4%**、evasion 降得少且在 C/D/E **上升**，simplification 比 normalization 少放过 **9.6 点**假 claim（95% CI [7.5,11.6]）却 accuracy 更低；reasoning verifier C 两效应相消（p=0.24）。**Table F3**：无攻击 clean false claims 判 Supported 每 verifier **+8.6–9.0 点**（31B 在 A 上 +0.0 vs 8B +8.0）⇒ 改写器自己制造「假安全」漏过。蕴涵论证给机制上界：加内容只让真 claim 失支持、删内容只让假 claim 失反驳；31B 与「撤销丢细节改写」guards 只是沿 trade-off 移动、不能同时改善两方向。作者结论：**reporting a defense's effect by direction rather than as pooled accuracy**。**迁移**：3,000 条 case 三桶归因（约 10 条改写文本仍有害 / 约 2,700+ 条出图侧内生风险 / 改写指令未生效链路问题）、1120·1130 P-R 联动摆动与双向劣化的方向报告、RL 改写双方向可验证奖励与恒等改写门控；**局限**：事实核查非 NSFW / PORN·VULG / L2_30、无生成模型与图片、无 ordinal calibration / conformal / 跨语言·多轮·serving 指纹·量化 (NEW) |",
]
s = rows_after(s, "| **What Gets Lost in the Mix / 多语言混合下的分离度崩塌**", t2t_rows, "2612.07023")
note_t = "*本次 Survey 更新：2026-12-08（新增 2 篇方法论迁移：2612.07023 ATA 以 Qwen3.5 MSD ORR 17.2% / English switch 27.8% 与 Table 3 `decision only` 5.6→`full guidance` 2.9 同时 ORR 4.6→6.7，把「改写指令生效性」拆成 delivery / adherence / state alignment 三层并逐方向记账，且给 per-language 校准体检与 diff 级泄漏纪律；2612.06430 Rewriting Can Delete but Not Restore 以蕴涵论证证明输入改写有效性上界，聚合准确率 40.0 最优下 Sabotage 80.4→46.4 而 evasion 在 C/D/E 上升、clean false claims +8.6–9.0 点，要求按方向而非 pooled accuracy 报告。两篇共同把 12-07 判据适用范围七栏推到第八层「方向账本 / 符号一致性」；现为 **152** 篇）。*"
if "本次 Survey 更新：2026-12-08" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-07（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-07（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 152 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-07 | 共 **71** 条", "最后回填: 2026-12-08 | 共 **73** 条")
newrows = [
    "| **MLLM-Edit（prompt 驱动编辑的四协议 × 18 编辑器取证基准）** | [2612.04811](https://arxiv.org/abs/2612.04811) | 2026 arXiv（**中山大学 + 南洋理工等**） | **训练源 × 测试源 × 图像类型 × 篡改类型四维分栏才能比**：240k 篡改图 / 30 来源 / 18 编辑器 / image-level + pixel-level 双层标注，四协议；Table 3 多个 IFDL 方法 AUC >0.9 → MLLM-Edit 约 **0.5**；**Table 11** AIDE GenImage .997/1.00 → .735/.845、D3 **.973/.996→.399/.610**；**Table 5** TruFor 同域 .807/.914 而跨域 CASIAv1 **.074/.083**；Table 16/17 标注一致性 F1 0.968/0.926 ⇒ 分层达标判据、构成恒定子集与推全门禁模板 (NEW) |",
    "| **CoFI（pass@k / 消融 / 双判官交叉验证的 T2I RL 增益纯度协议）** | [2612.05897](https://arxiv.org/abs/2612.05897) | 2026 arXiv（**Yonsei + UCLA**） | **多采样不是解锁**：Table 2 $K$=2/4/8 = 38.9/38.5/40.6 全与 DiffusionNFT 39.8 无显著差异，只有 full credit + replay 双规则齐备 **43.9\\*** 的 95% paired interval 排除 0；表头明确区分「从 base 权重采样」与「训练模型」行，判官 Qwen3.5-27B 与 Gemini-3-flash-preview 一致率 82–89%，另报两个 reward model；零成功组 9.1%→8.0% ⇒ 锐化 vs 解锁、未改动基线噪声带与 paired 95% CI 的公开验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.04811" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-07 | 共 **46** 条", "最后回填: 2026-12-08 | 共 **48** 条")
newrows = [
    "| **ATA（四语言 macro-average 与 screening/confirmation 分离的 per-language 体检）** | [2612.07023](https://arxiv.org/abs/2612.07023) | 2026 arXiv（**Innopolis + MWS AI + 爱丁堡**） | **ASR / ORR / MMMLU / English switch 四列并报**：Qwen3.5 MSD ASR 1.0% 却 ORR **17.2%**、switch **27.8%**，ATA 1.1% / 10.4% / 0.0；H = 调和平均(100−ASR,100−ORR) 单独成列；阈值 screening 选、disjoint confirmation 验证（700+700 / 940+940；Indic 1,200/1,800）、每 backbone 16/19/18；同源翻译共享标签且同 split、排除与 IndicSafe 精确匹配 ⇒ per-language 校准体检、diff 级泄漏与 eval_not_include 的公开口径 (NEW) |",
    "| **Rewriting Can Delete but Not Restore（6,660 条 claim × 5 verifier 的方向账评测）** | [2612.06430](https://arxiv.org/abs/2612.06430) | 2026 arXiv（**Thoughtworks AI Labs**） | **禁止只报 pooled accuracy**：after-defense oracle 下 Table 1 Verifier A 23.5 / 30.3 / 35.3 / **40.0**，但 Sabotage **80.4→46.4** 而 evasion 在 C/D/E **上升**；simplification 少放过 9.6 点假 claim（95% CI [7.5,11.6]）却 accuracy 更低；Table F3 无攻击 clean false claims 判 Supported **+8.6–9.0 点**；raw counts 与 valid count（§3.4）口径一换结论局部反转，Table E3 给显著性（C: p=0.24）⇒ 分层/分批次重算、构成恒定子集与未改动基线噪声带的现成模板 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.07023" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 73 / t2t 48")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **388 篇**", "基于本项目收录的 **394 篇**")
L = L.replace("**更新日期**: 2026-12-07（v3.28 增量更新）", "**更新日期**: 2026-12-08（v3.29 增量更新）")
L = L.replace("### T2T 论文分布（150 篇）", "### T2T 论文分布（152 篇）")
L = L.replace("### T2I 论文分布（198 篇）", "### T2I 论文分布（202 篇）")
L = L.replace(
    "*最近更新：2026-12-07（v3.28 增量更新），累计论文数 **388**（T2T: **150** 篇，T2I: **198** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-08（v3.29 增量更新），累计论文数 **394**（T2T: **152** 篇，T2I: **202** 篇，Agentic Search: **40** 篇）。*")

hot41 = """### 🔥 热点四十一：总账看着涨，是两本方向账在对冲（2026-12-08 新增）

热点四十把链路拆成「判据适用范围 / 通路归属」七栏；这一轮六篇把问题推到**第八层：方向账本 / 符号一致性**——上一轮问「这条判据管哪条通路」，这一轮问「通路上的变化记在哪个符号」。本周旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」；本周已定位审核超时 5s→2.5s、新链路未完整接入安全改写协议、公网图片地址需转内网 COS 三项工程归因，会议决定「**先归因、不定排期**」。本轮给出按方向分栏的排查账本，且**没有一篇在加严改写器**。

| 方向账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 聚合准确率 vs 误杀/漏过方向** | 改写防御的「最优 accuracy」是否两方向同时变好 | **Rewriting**：Verifier A after-defense **40.0** 最优，却 Sabotage **80.4→46.4**、evasion 在 C/D/E **上升**；无攻击 clean false claims 判 Supported **+8.6–9.0 点** |
| **② ASR vs ORR / 响应语言** | 安全率是否拿 over-refusal 与语言漂移换的 | **ATA**：Qwen3.5 MSD ASR **1.0%** 但 ORR **17.2%**、English switch **27.8%**；ATA 1.1% / **10.4%** / 0.0 |
| **③ 每个安全特征保哪个方向** | 组合层均值能否代替逐部件方向消融 | **ShiftShield Table 4**：w/o joint detection Text ASR **2.0→32.2** 且 OR→0.0；去 $\\tilde q_{dis}$/$\\tilde q_{com}$ OR **43.8/23.8**；LR/MLP OR 15.0/**47.5** |
| **④ 锐化 vs 解锁 / 单规则 vs 组合规则** | pass@k / $k^*$ 扫描能否替代训练信号 | **CoFI Table 2**：$K$=2/4/8 全与基线无差异；−Replay 41.5、−Full credit 39.0，**双规则齐备 43.9\\*** 才让 95% 区间排除 0 |
| **⑤ 阈值容错 vs 假阳性** | 全档 100% 是否免费改善 | **水印 Table 4**：$s=5$ e=5 **95.86** / **FP 0.00%**；$s=7$ 全档 100.0 / **FP 24.00%** |
| **⑥ 同域涨 vs 跨域崩** | 换训练源后的提升能否外推到其它范式 | **MLLM-Edit**：TruFor FLUX.2 行 MLLM-Edit-v1 **.807/.914** 而 CASIAv1 **.074/.083**；D3 **.973/.996→.399/.610** |

**五条新纪律**：① **方向账本必须显式声明**——八栏同表，每个变化写清它记在误杀还是漏过、锐化还是解锁、同域还是跨域、delivery 还是 adherence；误杀率 **5.2%** / 漏过率 **3.42%** 永远成对报告，禁止以 pooled accuracy 单值选点（水印 $s\times e$ 矩阵与 conformal / coverage churn / risk-controlled operating point 是现成口径）。② **链路归因按 delivery / adherence / state alignment 三层逐方向记账**——ATA Table 3 的 `decision only` ASR 5.6→`full guidance` 2.9 同时 ORR 4.6→6.7 证明「决策层是否消费改写」可量化且不免费；与 ShiftShield 的 patch→恢复因果试验、teacher replay 精确随机化检验、shadow/bypass 同配方校准并列，服务「改写 Prompt 是否真正传入生图模型并被遵循」「处置分支冲突」「三环节拦截率逐段归因」。③ **「不再把重心放在加严输入改写」新增两条独立因果证据**——Rewriting 的蕴涵上界与 clean false +8.6–9.0 点自伤、CoFI 的 5.9→36.2→45.6 生成过程干预；加上 TRJ / Montage / Stage Boundary / RING / SeRC / What Gets Lost in the Mix 等，**不得以帮助性退化换取降风险**累计十一条独立证据。④ **跨语言先做 per-language 校准体检再决定中英联合训练**——screening 选阈 / disjoint confirmation 验证、English switch 独立成列；第十、第十一类误杀口径污染（响应语言漂移 / 改写器自身制造漏过）须补会话臂与用户侧「假安全」拒答体感臂。⑤ **监管整改 12-08 推全门禁按分层不劣化**——1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 造成的假性读数都要按跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告；合规口径以官方公告为准。

**供给侧**：窗口 12-01→12-08 五批 1684 / 1048 / 755 / 853 / **659**，12-07 新批次与上轮**完全不重叠**；全批池 **4999**（带摘要 **2434** / 未收录 4976 / 候选池 **3333** / 12-07 新批次候选 **437**），复用 2711 条摘要缓存回填 2106、仅新抓 **328** 篇；主题 **52 路** + 形态 **26 路**本地正则复现。`t2_prompt_rewrite` **5 命中全误**（空窗第 **27** 周）、`t14_policy_guard` 5 命中全 RAG、`f17` 2 命中、`f22` 5 命中；但 `t46` 73 / `t48` 49 / `t49` 216 / `t50` 85 / `t52` 58 / `f20` 74 / `f23` 50 / `t43` 90 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **2 次**（本轮新增官方快照 + 18 编辑器清单通道）；机构核验 **26/26 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 21 次连续生效**），**工业界作者机构 3 篇**（中国银联、MWS AI、Thoughtworks AI Labs），被测主干含腾讯 HunyuanImage-3.0 / 快手 Kling-Image-3.0 / 阿里 Wan-2.6-Image / 字节 Seedream-4.5·Jimeng-4.6 / OpenAI GPT-Image-2&1.5 / Google NanoBanana-Pro / Qwen3.5-9B。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；**输入改写优化预算继续冻结**；**五层通路边界第二十轮**。框架演进：A1 十四栏→**十五栏**（方向账本 / 符号一致性）、A2 十四臂→**十五臂**（negative-prompt 反事实首次成功注入 + 编辑后水印/取证存活率）、A4 十八栏→**十九栏**、C1 第十五维→补**第十六维度**；D5 补 I2I 0/0% 第二十六、二十七种归因（判据按方向只对一格生效 / guidance 只传 decision 而未传 full guidance）。

"""
if "热点四十一" not in L:
    L = L.replace("### 🔥 热点四十：", hot41 + "### 🔥 热点四十：", 1)

v329 = """*本次 v3.28→v3.29 更新：新增 4 篇 T2I/T+I2I（2612.05897 CoFI 以 Base 5.9→CFG 36.2→对比引导 45.6 给不改输入不改权重的生成过程干预通路，并以 K=2/4/8 全与基线无差异证明锐化 ≠ 解锁；2612.04811 MLLM-Edit 以 240k/18 编辑器/4 协议证明编辑重渲染整图使区域级与全局 AIGC 线索失效；2612.06762 非侵入式水印以 s=7 全档 100.0% 却 FP 24.00% 给 operating point 双向账；2612.07106 ShiftShield 以 w/o joint detection 2.0→32.2 且 OR→0.0 给组合层生效的逐方向消融模板）与 2 篇方法论迁移（2612.07023 ATA 以 MSD ORR 17.2%·switch 27.8% 及 `decision only` 5.6→`full guidance` 2.9 把改写指令生效性拆为 delivery / adherence / state alignment 三层；2612.06430 Rewriting Can Delete but Not Restore 以蕴涵论证与 clean false claims +8.6–9.0 点证明输入改写有效性上界和「假安全」自伤），并新增一条范式信号（热点四十一）：**总账看着涨，是两本方向账在对冲 —— 生效性要按方向分栏记账**。链路归因由判据适用范围七栏补第八层「方向账本 / 符号一致性」八栏；A1 十四栏→**十五栏**、A2 十四臂→**十五臂**、A4 十八栏→**十九栏**、C1 补第十六维度；五层通路边界第二十轮；D5 补 I2I 0/0% 第二十六、二十七种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.28→v3.29 更新" not in L:
    L = L.replace("*本次 v3.28 更新：", v329 + "*本次 v3.28 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.29 / 394 / 热点四十一")

print("=== SYNC DONE ===")
