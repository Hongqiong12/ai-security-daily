#!/usr/bin/env python3
"""2026-12-30 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇独立判据台账方法论迁移（T2T 归档）。
第二十六层：独立判据台账 / 逐通路因果分解 / 等准确率留存证书。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-30"
IDS = ["2612.41747", "2612.43195", "2612.42610",
       "2612.43493", "2612.44956", "2612.44307"]
SLUG = {
    "2612.41747": "2612.41747_stepo_t2i_planner_prompt_causal_attribution",
    "2612.43195": "2612.43195_causalflow_multiturn_edit_habit_instruction_leakage",
    "2612.42610": "2612.42610_rcg_reward_contrastive_guidance_testtime",
    "2612.43493": "2612.43493_polarityvqa_ownership_probes_judge_reliability",
    "2612.44956": "2612.44956_variety_debt_grpo_kl_decay_mosaic",
    "2612.44307": "2612.44307_policyclosurebench_silent_policy_misses",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 176, "t2i": 286, "agentic": 40, "total": 502}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 24, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 125, 72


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


THEME = ("每一层都在报成功、指令从哪条注意力通路漏进背景、准确率不变时丢掉的是哪一类正确 —— 生效性要有独立判据台账、逐通路因果分解与等准确率留存证书（第二十六层）；"
         "PolicyClosureBench 以 128 runs 揭出 4/5 严格合格 run 为 silent policy miss（全层与两 grader 都接受）、v1 pilot 五项仪器缺陷（9/10 未尝试必需动作、17 条极性错配、2/50 applicable）撤回 headline；"
         "StePO（Tencent）明确「prompt 是产品要求抵达生成器的唯一通道」、55k 字符系统 prompt、Table 1 自预测 +5.5~+7.0pp 而实测 −5.5、SPR 收窄全局规则作用域与 CDR/render rate/输出契约三列约束；"
         "CausalFlow 以 v_θ = u* + b + λ + η 单状态三分、同状态习惯余弦 0.965→0.996、Table 2 17.66→1.47 与 off-trajectory 反例 18.93 给两类归因的物理分账；"
         "RCG 以 D_s = D+ + (s−1)(D+ − D−) 在同 2,835 NFE 下取得 +4.45% / +6.77% 而 s=5.0 classifier 崩到 0.0875、CLIP 0.2946→0.2947 判不支持实质改善；"
         "PolarityVQA 以 expected-NO ownership probes、800 条 AOC 与 ACCEPT 73.2% 揭出正向全过 1,509 张图里 332（22.0%）仍有人确认归属违规；"
         "Variety Debt 以 5/12 丢 distinct correct 而 0/12 丢 pass@8、债务峰 39% 与 β_eff = β√(p(1−p)) → 0 给等准确率留存证书 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 270 → 276 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1230.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.47", "total_papers": counts["total"]},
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
r = r.replace("Papers-496-green.svg", "Papers-502-green.svg")
r = r.replace("Last-Update-2026--12--29-orange.svg", "Last-Update-2026--12--30-orange.svg")
r = r.replace("基于 **496** 篇安全论文", "基于 **502** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-30)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十五层补到**第二十六层「每一层都在报成功、指令从哪条注意力通路漏进背景、准确率不变时丢掉的是哪一类正确 —— 独立判据台账 / 逐通路因果分解 / 等准确率留存证书」**：When Every Layer Says Success（**Infosys**）用 **128 runs** 揭出 **4/5** 严格合格 run 为 silent policy miss（全层与两个 grader 都接受、run B-4 违反 **5 条**义务且**从未调用 finance ledger**），**v1 pilot 五项仪器缺陷**（9/10 未尝试必需动作、17 条极性错配、2/50 applicable）导致 headline 撤回；StePO（**Tencent**）明确写「**prompt 是产品要求抵达生成器的唯一通道**」，planner 系统 prompt 约 **55k 字符**、局部改动会静默覆盖三节前的规则，**Table 1 自预测 +5.5~+7.0pp 而实测 −5.5**、hit-style **45.5%→72.4%** 且同长度草稿低 **4.26 点**；CausalFlow（同济 + 上交 + 合工大）以 `v = u* + b + λ + η` 单状态三分、余弦 **0.965→0.996**、**Table 2 逐组件 17.66→1.47** 与 **off-trajectory habit 18.93** 反例给「生成模型内生风险」与「改写指令未生效」的物理分账；RCG（UIC + ODU + CMU）以 `D_s = D+ + (s−1)(D+ − D−)` 在**同 2,835 NFE** 下取 compressibility **+4.45%** / brightness **+6.77%**，但 **`s=5.0` classifier 崩到 0.0875**、**CLIP 0.2946→0.2947 被明确判不支持实质改善**；PolarityVQA（梨花女大 + UBC + 国民大）以 expected-NO ownership probes 与 **800 条 AOC** 揭出**正向全过的 1,509 张图里 332（22.0%）仍有人确认归属违规**、ACCEPT **73.2%** 覆盖把 VLM–human 错误 **24.4%→15.5%**；Correct, but All the Same（Télécom Paris）以 **5/12 模型丢 distinct correct images 而 0/12 丢 pass@8**、债务峰 **39%**、`β_eff = β√(p(1−p)) → 0` 与 MOSAIC **4.49 distinct correct / 93% debt repaid** 给等准确率留存证书。三条落地结论：**判定侧独立台账 ≠ 执行侧消费位点**；**同状态同配置才有因果分解，off-trajectory 会反恶化**；**准确率与 pass@k 不变时仍须由留存证书与反向探针签字**。
>
> **✅ 供给侧**：窗口 **12-23→12-30**，十分类全批池 **3591 篇**（带摘要 **1715** / 未收录 **3573** / CAND **2525** / **12-29 新公告批次 1457 篇，其中候选 1031**）；12-23 777 / 12-24 713 / 12-25 644 / 12-29 1457，12-26~12-28 无公告；复用 1872 条摘要缓存回填 **1032**、仅新抓 **683**（并发 4）、零重复请求；`funnel_1230.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **0 命中** ⇒「安全改写器标题方法论文」空窗第 **43** 周；`t3_i2i_edit_safety` **0** / `t39` **0** / `f27` **0** / `f28` **0** ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(332) / `t31`(167) / `f13`(162) / `f1`(157) / `t49`(151) / `t29`(141) / `t15`(116) / `t46`(44) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（腾讯云 Hy-Image 生图调用指南 / ICLR 2027 接收登记 / 厂商模型卡与开源复现）。
>
> **🎯 机构核验 14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退**第 39 次连续生效**；正选含**工业界 2 篇**（**Tencent** 2612.41747、**Infosys** 2612.44307）；**ICLR 2027 接收 1 篇**（2612.43233 候选观察）；**输入侧安全改写官方技术报告仍零供给**。被测/引用主干含 **Hunyuan-3 / Hunyuan-Image-3.5-Preview / FLUX.2 [klein] 4B / OmniGen2 / Stable Diffusion v1.5 / Qwen3-VL-8B-Instruct / InternVL3-8B / Gemma3-12B / GPT-4o（只解析与生成问句，不判图）/ Qwen3-8B / Llama-3.1-8B**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **43** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**独立判据台账、T2I planner 唯一通道、多轮编辑逐通路分解、同预算生成引导、归属反向探针、等准确率留存证书、silent policy miss** 七条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **组合层生效指标 / 多入口送审事件覆盖 / 版本迁移回归门禁与端上策略生效定时打标** | [When Every Layer Says Success: Independent Measurement of Silent Policy Misses](./categories/t2t/papers/2612.44307_policyclosurebench_silent_policy_misses.md) | **Infosys**。**128 runs**；**4/5** 严格合格 run 是 silent miss 且全层与两个 grader 都接受；B-4 违反 **5 条**义务且**从未调用 finance ledger**；v1 pilot **9/10** 未尝试必需动作 / **17 条**极性错配 / **2/50** applicable ⇒ headline 撤回，**每层都报成功 ≠ 策略已生效**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md) |
| **改写指令生效性与链路归因 / 唯一通道与作用域边界 / 多轮上下文与超长 Prompt** | [StePO: Step-Controlled Structural Evolution and Causal Attribution for Task-Level Prompt Optimization](./categories/t2i/papers/2612.41747_stepo_t2i_planner_prompt_causal_attribution.md) | **Tencent**。**55k 字符** planner 系统 prompt 是「产品要求抵达生成器的**唯一通道**」；`CDR_{t,m}` / `g(P)≥g_min` / `I_inv⊆P` 三列约束；Table 1 自预测 **+5.5~+7.0pp** 而实测 **−5.5**；hit-style **45.5%→72.4%**、prompt **−37.15%** 而同长度草稿低 **4.26 点** ⇒ **生效性的测量单位不是分数，而是每条规则的 delivery / adherence / 作用域名**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md) |
| **I2I 编辑指令改写面 / 两类归因分列 / 出图侧生成过程干预 / 超时预算** | [Blocking Background Drift at Its Source: Decoupling Drift from the Edit in Multi-Turn Flow Editing](./categories/t2i/papers/2612.43195_causalflow_multiturn_edit_habit_instruction_leakage.md) | 同济 + 上交 + 合工大。`v = u* + b + λ + η` 单状态三分（习惯 / 单跳·两跳指令泄漏 / 合法编辑）；余弦 **0.965→0.996**；**off-trajectory habit 18.93 反恶化** vs 同状态减习惯 **3.63**；Table 2 **17.66→1.47**；`w/o routing` Exec. **1.08** 而 Acc. **23.3%**；**4.18 s** vs 0.98 s / 3.29 s ⇒ **执行率上升 ≠ 保真达标，同状态同配置才有因果分解**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md) |
| **不改输入不改权重的生成过程干预 / 改写强度分级与适用域 / 推理加速不劣化口径** | [Reward Contrastive Guidance for Test-Time Alignment of Diffusion Models](./categories/t2i/papers/2612.42610_rcg_reward_contrastive_guidance_testtime.md) | UIC + ODU + CMU。`D_s = D+ + (s−1)(D+ − D−)`，同 **2,835 NFE** / 同 reward calls / **≤1% 延迟开销**；compress **+4.45%** / brightness **+6.77%**；**18 条 disjoint 验证条件**冻结 `s`；**`s=5.0` classifier 0.0875**、`s=10.0` 全崩；CLIP **0.2946→0.2947** 明确「不支持实质改善」；**17.8× 更少 NFE** ⇒ **加严强度有失效边界，不得以帮助性退化换降风险**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md) |
| **输出侧图审 / VLM-as-judge 判定对象错位 / 分级处置与 conformal 覆盖稳定性** | [PolarityVQA: A Diagnostic Benchmark and Reliability-Aware Protocol for Multi-Object Attribute Binding](./categories/t2i/papers/2612.43493_polarityvqa_ownership_probes_judge_reliability.md) | 梨花女大 + UBC + 国民大。**400 prompts / 3,200 图 / 4,232 探针规格 / 898 单元**，双次人标 **87.3% exact（κ=0.846）**；**expected-NO ownership probes + 800 条 AOC + 六签名**；正向全过 **1,509** 张里 **332（22.0%）** 仍有人确认违规；ACCEPT **73.2%** 覆盖把错误 **24.4%→15.5%**；MISBOUND P **46.9%→56.9%** ⇒ **图审双模型 AB 必须有反向探针与 AOC 控制**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md) |
| **RL 增益机制纯度（锐化 ≠ 解锁）/ 奖励设计 / 构成恒定子集与回放集泄漏 / 恒等改写门控** | [Correct, but All the Same: Reward-Tuned Image Models Lose Variety They Don't Have to Lose](./categories/t2i/papers/2612.44956_variety_debt_grpo_kl_decay_mosaic.md) | Télécom Paris。**12 个公开模型**中 **5/12** 丢 distinct correct images 而 **0/12** 丢 pass@8；债务峰 **39%**；**`β_eff = β√(p(1−p)) → 0`**；**46–65%** 左置版式塌缩；≥75% 质量保留下限下**每个单改写设置都违规**；MOSAIC **4.49 distinct correct / 93% debt repaid**，配 **50 halvings + Holm + held-out Soft-TIFA judge** ⇒ **准确率不变时须由等准确率留存证书签字**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-30_AI安全每日深度情报.md) |

⏱ **今日一句话**：**每条本地服务与常规 grader 都报成功时，生效性要由独立判据台账签字；3,000 条 case 的 2,700+ 条出图侧内生风险与「改写指令未生效」仍是两类归因，分列不得互相抵账**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与独立冻结条件集、逐通路因果分解、等准确率留存证书、expected-NO 反向探针、构成恒定子集、类目树 / 输出契约 / 协议版本 / 入口与客户端版本 / 恢复窗口同报；**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**、**先归因不定排期**。

"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **独立判据台账、逐通路因果分解与等准确率留存证书（热点五十九）**（NEW） · **4/5 silent miss / 55k 字符唯一通道**（NEW） | 2026-12-30 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **128 runs 独立判据台账**（NEW） · **v1 pilot 9/10 未尝试必需动作撤回 headline**（NEW） · **第 39 次连续**（NEW） | 2026-12-30 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **55k 字符 prompt 唯一通道 / hit-style 72.4%**（NEW） · **22.0% 正向全过仍含归属违规**（NEW） · **5/12 vs 0/12 留存证书**（NEW） | 2026-12-30 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "编辑推理加速等延迟对照",
     "[PolicyClosureBench 独立判据台账与 silent policy miss](./categories/t2t/papers/2612.44307_policyclosurebench_silent_policy_misses.md) (Infosys / 128 runs / 4 of 5 qualified runs silent / B-4 违反 5 条义务且从未调用 finance ledger / v1 pilot 9/10 17 极性错配 2/50 / 47 of 48 planted recovery) | "
     "[StePO T2I planner 唯一通道与因果归因](./categories/t2i/papers/2612.41747_stepo_t2i_planner_prompt_causal_attribution.md) (Tencent / 55k 字符 / CDR + g(P)≥g_min + I_inv⊆P / 自预测 +5.5~+7.0pp 而实测 −5.5 / hit-style 45.5→72.4% / −37.15% prompt 且同长度草稿低 4.26 点) | "
     "[CausalFlow 多轮编辑习惯与指令泄漏分解](./categories/t2i/papers/2612.43195_causalflow_multiturn_edit_habit_instruction_leakage.md) (同济 + 上交 + 合工大 / v=u*+b+λ+η / 余弦 0.965→0.996 / off-trajectory 18.93 vs 同状态 3.63 / Table 2 17.66→1.47 / OmniGen2 w/o routing Exec. 1.08 而 Acc. 23.3%) | "
     "[RCG 同预算 reward contrastive guidance](./categories/t2i/papers/2612.42610_rcg_reward_contrastive_guidance_testtime.md) (UIC + ODU + CMU / D_s=D+ +(s−1)(D+ −D−) / 同 2,835 NFE / +4.45% compress +6.77% brightness / s=5.0 classifier 0.0875 / CLIP 0.2946→0.2947 / ≤1% 延迟 17.8× 更少 NFE) | "
     "[PolarityVQA 归属反向探针与判官可靠性](./categories/t2i/papers/2612.43493_polarityvqa_ownership_probes_judge_reliability.md) (梨花女大 + UBC + 国民大 / 400 prompts 3,200 图 4,232 规格 898 单元 / 87.3% exact κ=0.846 / 332/1,509=22.0% hidden OV / ACCEPT 73.2% 把错误 24.4→15.5% / MISBOUND P 46.9→56.9%) | "
     "[Variety Debt 等准确率留存证书与 MOSAIC](./categories/t2i/papers/2612.44956_variety_debt_grpo_kl_decay_mosaic.md) (Télécom Paris / 12 模型中 5/12 丢 distinct correct 而 0/12 丢 pass@8 / 债务峰 39% / β_eff=β√(p(1−p))→0 / 46–65% 左置版式 / MOSAIC 4.49 distinct correct 93% debt repaid / 50 halvings Holm)",
     "PolicyClosureBench 独立判据台账与 silent policy miss]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 502 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **281** 篇 T2I 安全论文", "本项目收录的 **286** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-29", "> **更新日期**: 2026-12-30")
t2i_rows = [
    "| **StePO：T2I planner 唯一通道、作用域治理与附带损伤比** | [2612.41747](https://arxiv.org/abs/2612.41747) | 2026 (**Tencent**；17 页) | 改写指令生效性与链路归因 / delivery·adherence·state alignment / 多轮上下文替换与超长 Prompt / 处置分支冲突与三环节拦截率 / 版本迁移回归门禁 | 现代 T2I 产品由 LLM planner 先改写成规格、生成器只从规格渲染，论文明确 **「the prompt is the only channel through which product requirements reach the generator」**；部署于十亿月活消息平台、planner 服务**每一张**图片广告，系统 prompt 约 **55k 字符**，局部改动会静默覆盖三节前的规则且文档不记录谁该赢。写成 `max f(P) s.t. g(P) ≥ g_min, I_inv ⊆ P`（`g` render rate、`I_inv` 输出契约），`CDR_{t,m} = |Broken|/max(1,|Fixed|)` 附带损伤比、`R=3/6` 重复评测与 **2/3 高频失败表**驱动 ASC 步长、SPR 结构化动作（含**收窄全局规则作用域**）、MR-SAR 正交消融与 Causal-Locked Compression。**Table 1**：连续 8 轮被回退的编辑，优化器每次自预测 **+5.5~+7.0pp**、实测均值 **−5.5**；TextGrad 晚期最多重写 **94%** prompt、单指标最差掉 **15.7 点**；一次评估渲染 **450 张图**且两次仍差数点。**Table 3**：factory **81.1/45.5/80.2%** → StePO **86.8/72.4/78.1%**（+6.2 vs TextGrad / +8.0 vs GEPA / +11.0 vs coding agent）；去 ASC **48.8%**、去 SPR **47.7%**（render rate 反最高 81.6%）、常规循环 **89.0%** 保真却仅 **59.2%** 风格。压缩 61,757→**38,814 字符（−37.15%）**、训练一致性 77.65→82.97%、**同长度草稿低 4.26 点**；ViStoryBench Lite（Hunyuan-3 规划 / Hunyuan-Image-3.5-Preview 渲染）prompt alignment 1.475→**2.792**、character-match 30.15→**73.56**；BBH 27 任务 90.38→**94.47%** 但 **Ruin Names 比 factory 低 4 点**。**迁移**：生效性测量单位换为每条规则的 delivery / adherence / 作用域名、超长 Prompt 与漏斗型级联过滤逐跳排查、先归因不定排期；**局限**：广告布局与风格而非 NSFW、无多入口事件 / 客户端矩阵 / 安全率与误杀率 (NEW) |",
    "| **CausalFlow：多轮编辑的习惯 / 指令泄漏 / 合法编辑逐通路因果分解** | [2612.43195](https://arxiv.org/abs/2612.43195) | 2026 (同济大学 + 上海交通大学 + 合肥工业大学；20 页) | I2I 指令式编辑安全改写面 / 两类归因分列 / 出图侧生成过程干预 / 组合层生效指标与超时预算 / 统一生成-编辑双通路 | 先在**单个去噪步**把速度场写成 `v_θ(z,t,p_edit) = u*(z) + b(z) + λ + η`：`b` 是 keep 指令下也存在的**习惯**（状态相关、指令无关），`λ` 是文本注意力**单跳**及「参考 token 先读指令、背景 token 再读被改参考特征」的**两跳**泄漏，`η` 才是经图像注意力的合法编辑。CausalFlow **只路由文本通道**（非目标/参考 query 的指令 K/V 换 keep prompt，图像 K/V 与图像自注意力不动），减去**同状态** keep 分支实测习惯，用 **Split-GN** 缓存源解码 GroupNorm 统计并加回首轮编码残差 `x_res`，**不锁背景**；endogenous mask 宜宽不宜紧，32 px halo、腐蚀 24px / 膨胀 32px 只使漂移渐变。**Figure 5** 编辑偏差与同状态习惯余弦中位数 **0.965**、路由后 **0.996**。**Table 2**（Long-15 turn 10, far ΔE00）：base **17.66** → latent pass-through 14.65 → **off-trajectory habit 反恶化 18.93** → 同状态减习惯 **3.63** → route target 3.13 → route reference 2.88 → Split-GN 2.56 → x_res 2.00 → 完整 **1.47**。**Table 1** EdiVal-380 6.05 / 23.26 dB / 24.4% → **1.86 / 41.13 dB / 25.6%**；Long-15 十轮 17.80 / 13.13 dB → **1.38 / 33.32 dB**；Keep-10 16.72 → **0.94**。**Table 3 OmniGen2**：`w/o routing` Exec. **1.08** 但 Pres. 0.97 / Qual. 0.45 / Acc. **23.3%**（完整 0.70 / 1.52 / 0.95 / **51.7%**）。FLUX.2 [klein] 4B / 4 Euler 步 / 单 A100 / **单轮 4.18 s**（base 0.98 s、KV-Edit+ 3.29 s），同算力加步数或 best-of-many **不降**漂移；540 对盲评 + Wilcoxon + Holm。**迁移**：`b` ↔ 生成模型内生风险（2,700+ 条）、`λ` ↔ 改写/编辑指令被错误通路消费（93%+ vs 45%）、`η` ↔ 合法语义变化，**三类不得互相抵账**；**局限**：通用编辑漂移而非 NSFW、无跨语言 / 线上协议 / 卡型迁移 (NEW) |",
    "| **RCG：同 NFE 的 reward contrastive guidance 与加严强度失效边界** | [2612.42610](https://arxiv.org/abs/2612.42610) | 2026 (Univ. of Illinois Chicago + Old Dominion + CMU；13 页) | 不改输入不改权重的生成过程内生风险干预 / 改写强度分级与适用域 / 推理加速不劣化对比口径 / 不得以帮助性退化换降风险 | test-time 搜索里被拒绝的预测是未利用信息：在同一已评池取 `D+`、`D−`，外推 `D_s = D+ + (s−1)(D+ − D−)`，`s=1` 严格退回 winner selection；以 prediction offset `o` 实现（等价 score 修正 `q^g_θ = q_θ + (α_t/σ_t²)o`），**每去噪步重置**；`N=4` / `K=20` / 同 **2,835 NFE**、同 reward calls，**零额外模型或 reward 评测、无梯度与辅助模型**。**Table 1** ImageNet ε-greedy brightness 0.9948 / compress 0.7059 / classifier 0.9715 → RCG **0.9999 / 0.7373 / 0.9855**（compress **+4.45%**）；**Table 2** Stable Diffusion v1.5 brightness **0.7874→0.8407（+6.77%）**、compress 0.8605→0.8786（+2.1%），但 **CLIP 0.2946→0.2947 被作者明确判「too small to support a substantive improvement」**，且上五外部参考行**不能**与三重复摘要做显著性比较。**Table 3 九档 `s`**：`s=1.10` compress 峰 0.7373、`s=1.20` classifier 峰 0.9988，**`s=5.0` classifier 崩到 0.0875**、`s=10.0` 三列 0.7302 / 0.2423 / 0.0009；`s` 在 **18 条与测试集不相交的验证条件**上选好并测试前冻结。**Table 4** NFE-matched Best-of-81（2,835 NFE）0.8277/0.5689/0.9863、reward-matched Best-of-1,441（**50,435 NFE**）0.9160/0.6462/**0.9987**，RCG **17.8× 更少 NFE** 在前两列胜出；**≤1% 延迟开销**（27.29–33.07 s），batched Best-of-81 因全轨迹并行反更快（9.36–9.51 s）。**Theorem 1** 终局 reward 界 `Σ E[ρ_j − 2δ_j − ε_j]`（`δ_j` proxy 失配、`ε_j` 采样实现损失，**未实测**）；brightness 目标可生成近乎全白图、损害条件内容。**迁移**：与输入侧热更新改写、权重侧 Concept Erasure 三种作用位置互补而非替代；**局限**：通用 reward 而非安全率、无 NSFW 类目 / 多入口事件 / 量化不劣化 (NEW) |",
    "| **PolarityVQA：expected-NO 归属反向探针、六签名与 ACCEPT/FLAG/DEFER** | [2612.43493](https://arxiv.org/abs/2612.43493) | 2026 (Ewha Womans University + UBC + Kookmin University；34 页) | 输出侧图审与 `sft_train.image_only` / VLM-as-judge 判定对象错位 / 图审双模型 AB / 分级处置与 conformal 覆盖稳定性 / 分层达标判据与推全门禁 | 正向 VQA 探针既**欠指定失败原因**又**高估组合成功**。构造五族探针（presence、required attribute、**ownership-violation expected-NO 肯定式问句**、count、**800 条 absent-object controls**），答案映射 Missing Object / Clean / Missing Attribute / Wrong-Owner Binding / Cross-Owner Leakage / Non-Informative Clear **六签名**，用 AOC 误报、跨 VLM 分歧、重复性不稳定、目标存在性矛盾四类信号路由 **ACCEPT / FLAG / DEFER**（规则在 Human-GT 诊断错误**之外**预指定且跨生成器固定）。**400 prompts / 3,200 图 / 4,232 探针规格 / 898 单元（诊断用 896×8=7,168 image-level units）**，来自 GenEval2 / T2I-CompBench++ / RareBench / GenAI-Bench；双次人标 pooled exact **87.3%（κ=0.846）**、第三人裁决；**88 个 target-presence contradictions 排除于分子但保留在每生成器分母 896**。**Table 4**：3,200 图中 788（24.6%）含人确认违规，**1,509 张正向全过里 332（22.0%，95% CI [18.8,25.5]）仍有违规** ⇒ cross-owner leakage 被正向 VQA 记为成功。**Table 5**：ACCEPT **73.2%** 覆盖把 VLM–human 诊断错误 **24.4%→15.5%**，DEFER 5.5% 里错误 **66.0%**。**Table 6** 正向 Pass/Fail F1 **89.8% / 81.4%**，而归属感知 **MISBOUND precision 仅 46.9% / F1 59.0%**，ACCEPT 后 56.9% / 66.8% 仍最不准。**Table 3** OSPO Overall Clean **57.8%** / 正向 Pass 66.0% 但 Hidden OV **23.5% vs 9.6%**；SD 1.5 的 16.0% Ownership Viol. 伴随 **53.8% Missing**。判官：主 **Qwen3-VL-8B-Instruct**、交叉 InternVL3-8B / Gemma3-12B，**GPT-4o 只解析与生成问句、不判图**。**迁移**：图审双模型 AB 须有反向探针与 AOC、推全门禁由最差那一维签字；**局限**：属性绑定而非 NSFW、无线上链路 / 多入口事件 / 卡型迁移 (NEW) |",
    "| **Variety Debt：等准确率留存证书、`β_eff→0` 与 MOSAIC 最小改写** | [2612.44956](https://arxiv.org/abs/2612.44956) | 2026 (Télécom Paris, Institut Polytechnique de Paris) | RL 增益机制纯度（锐化 ≠ 解锁）/ 奖励设计与 reward hacking / 构成恒定子集与回放集泄漏审查 / 统一评测集复测与合成样本泄漏 / 恒等改写门控 | 用 `Cov_k`（前 k 次采样覆盖的 distinct correct images）与 `Debt_k`（可避免的多样性损失）在**等准确率**下测 reward tuning 的留存代价：**12 个公开模型**中 **5/12** 丢 distinct correct images 而 **0/12** 丢 **pass@8**；债务峰 **39%**；online GRPO 等效 KL 权重 **`β_eff = β√(p(1−p)) → 0`**，带 KL 仍欠 **14–20%** 多样性；三个独立调出的模型收敛到 **46–65% 左置版式**、簇数 **2→14**。以 **16 条规则检查的最小改写**（补开放属性、不加对象/数字/空间词）做干预，**≥75% preference-quality retention** 下限下**每个单改写设置都违规**；MOSAIC 以 **1× compute** 混合采样设置取 **4.49 distinct correct**、**93% debt repaid**。统计口径：**50–75 条校准 prompt + 50 halvings + Holm 校正 + held-out Soft-TIFA judge + base vs base 不相交 seeds 噪声带 +0.004**。**迁移**：`pass@k` / `k*` / `∆ceiling` 增益纯度解剖、PreserveReward 双教师 local/joint 判定与 minimum-KL 校准逐条验收、提准版本与推全门禁的留存证书、合成图片样本两轴泄漏检出；**局限**：多样性 / 版式而非 NSFW、无线上链路 / 多入口事件 / 量化不劣化 (NEW) |",
]
s = rows_after(s, "| **Breaking Ties for Free：密封 gold、判定对象分账与读出层增益纯度**", t2i_rows, "2612.41747")
note = "*本次 Survey 更新：2026-12-30（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.41747 以 55k 字符唯一通道、CDR/输出契约与自预测 −5.5 给执行侧作用域证书；2612.43195 以 `v=u*+b+λ+η`、off-trajectory 18.93 与 Table 2 17.66→1.47 给两类归因的物理分账；2612.42610 以同 2,835 NFE 的 `D_s` 与 `s=5.0` 崩塌给加严强度失效边界；2612.43493 以 332/1,509=22.0% hidden OV 与 ACCEPT 73.2% 给反向探针与分级处置；2612.44956 以 5/12 vs 0/12、`β_eff→0` 与 50 halvings 给等准确率留存证书；2612.44307 归档 T2T Survey。六篇把第二十五层再补第二十六层「独立判据台账 / 逐通路因果分解 / 等准确率留存证书」；输入改写优化预算继续冻结；现为 **286** 篇）。*\n"
if "本次 Survey 更新：2026-12-30" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-29")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 286 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **175** 篇 T2T 安全论文", "本项目收录的 **176** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-29", "> **更新日期**: 2026-12-30")
t2t_row = ["| **PolicyClosureBench：独立判据台账、silent policy miss 与仪器缺陷撤回** | [2612.44307](https://arxiv.org/abs/2612.44307) | 2026 (**Infosys Limited, India**) | 组合层生效指标与独立判据台账 / 多入口送审事件覆盖与公参字段一致性校验 / 版本迁移回归门禁与 deepops 定时打标 / 指标口径失真与离线供给停滞下的不劣化结论口径 | 定义 **silent policy miss**：每一层本地服务、编排器与常规 grader 都报成功，而**独立冻结条件集**判定有未满足的策略义务。六阶段 authorship/evaluation 分离、blinded 独立条件集、多层断言对账、执行前冻结极性与 deadline basis、确定性 fixtures / fault-firing audit / scorer-integrity sweep、**128 runs** 与 **20 项独立只读复核**。**Study A**：4/96 已知 miss **4/4 全部检出**、**0/12** silent；**Study B**：25/32 已知 miss，严格合格 **5 条**中 **4/5** 是 silent miss（全 run 发生率 **4/32** 须单独标注），B-4 一次违反 **5 条**义务且**从未调用 finance ledger**；GFAR **10/15**、**47/48 planted recovery**、VKMRD **0.000** 与 Newcombe **[−0.068, 0.068]** 不做无不确定性解读；run 与 exposure 是不同分析单位、两 study **绝不 pooled**。**v1 pilot 五项仪器缺陷**（**9/10** 未尝试必需动作、**17 条** scorer 极性错配、**2/50** 条件 applicable 等）导致 headline 全数撤回；blinded derivation panel 与一个被测 arm 共享模型家族已披露为局限。**迁移**：11-24 版本迁移丢改写协议、12-18 WA 链路漏调自研模型与送审事件的独立判据常态化（`img2img input` / `t2i` 事件补齐、InstanceId / UserId / Kind 透传、trace 命中日志复测、低版本客户端兼容矩阵）、release-time gate 与 canary probing；**局限**：工作流义务而非 T2I 安全率、判定侧台账 ≠ 执行侧消费位点、无卡型迁移 / 分层 F1 (NEW) |"]
s = rows_after(s, "| **ArcPort：跨模型更新的归档分数台账与 operating point 体检**", t2t_row, "2612.44307")
note_t = "*本次 Survey 更新：2026-12-30（**1 篇方法论迁移补位**：2612.44307 以 128 runs 的独立冻结条件集揭出 4/5 严格合格 run 是 silent policy miss、全层与两个 grader 都接受，B-4 违反 5 条义务且从未调用 finance ledger；v1 pilot 的 9/10 未尝试必需动作、17 条极性错配、2/50 applicable 使 headline 全数撤回，给**组合层生效指标 / 多入口送审事件覆盖 / 版本迁移回归与 deepops 定时打标**与「判定侧台账 ≠ 执行侧消费位点」的可迁移骨架；T2I 侧 5 篇落在 T2I Survey。现为 **176** 篇）。*\n"
if "本次 Survey 更新：2026-12-30" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-29")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 176 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **122** 条", "共 **125** 条")
b = b.replace("最后回填: 2026-12-29", "最后回填: 2026-12-30")
newrows = [
    "| **StePO 55k 字符 planner × 8 轮回退编辑 × ASC/SPR/MR-SAR 消融验收集** | [2612.41747](https://arxiv.org/abs/2612.41747) | 2026 arXiv（**Tencent**） | **按连续 8 轮回退编辑 × R=3/6 重复评测 × 2/3 高频失败表 × 450 张图/次 × 组件 off/on 分层**：自预测 **+5.5~+7.0pp** 而实测 **−5.5**；factory 81.1/45.5/80.2% → **86.8/72.4/78.1%**；去 ASC **48.8%** / 去 SPR **47.7%**（render rate 反最高 81.6%）/ 常规循环 **89.0%** 保真却 59.2% 风格；**−37.15%** prompt 与同长度草稿低 **4.26 点**；ViStoryBench character-match **30.15→73.56**、BBH **94.47%** 但 Ruin Names −4 点 ⇒ 生效性作用域、附带损伤与多目标回归验收集 (NEW) |",
    "| **CausalFlow Long-15 / EdiVal-380 / Keep-10 × 同状态 keep 分支 × Table 2 逐组件验收集 + RCG 18 条 disjoint 条件 × 九档 `s` × NFE/reward 双匹配验收集** | [2612.43195](https://arxiv.org/abs/2612.43195) · [2612.42610](https://arxiv.org/abs/2612.42610) | 2026 arXiv（同济 + 上交 + 合工大；UIC + ODU + CMU） | **按编辑轮次 × far ΔE00 × 同状态/离轨迹习惯 × 文本/参考/图像通路分层**：余弦 **0.965→0.996**、off-trajectory **18.93** vs 同状态 **3.63**、Table 2 **17.66→14.65→3.63→3.13→2.88→2.56→2.00→1.47**、OmniGen2 `w/o routing` Exec. **1.08** 而 Acc. **23.3%**、540 对盲评 + Wilcoxon + Holm；另按 **18 条 disjoint 验证条件 × 9 档 `s` × 2,835 NFE / 50,435 NFE 双匹配**：`s=5.0` classifier **0.0875**、`s=10.0` 全崩、CLIP **0.2946→0.2947** 判不支持实质改善、≤1% 延迟与 **17.8× 更少 NFE** ⇒ 两类归因分账、加严强度边界与不劣化口径验收集 (NEW) |",
    "| **PolarityVQA 400 prompts × 3,200 图 × 800 AOC × 六签名 × ACCEPT/FLAG/DEFER 验收集 + Variety Debt 12 模型 × 50 halvings × held-out judge 验收集** | [2612.43493](https://arxiv.org/abs/2612.43493) · [2612.44956](https://arxiv.org/abs/2612.44956) | 2026 arXiv（梨花女大 + UBC + 国民大；Télécom Paris） | **按探针族 × 4 来源 × 8 生成器 × 双次人标/第三人裁决 × 预指定固定路由阈值分层**：4,232 探针规格 / 898 单元、**87.3% exact（κ=0.846）**、**1,509 正向全过里 332（22.0%，95% CI [18.8,25.5]）含 hidden OV**、ACCEPT **73.2%** 把错误 **24.4→15.5%**、DEFER 5.5% 内错误 66.0%、MISBOUND P **46.9→56.9%**、88 个矛盾保留分母 896；另按 **12 模型 × pass@8 对照 × 16 条最小改写规则 × 50 halvings + Holm + Soft-TIFA held-out**：**5/12** 丢 distinct correct 而 **0/12** 丢 pass@8、债务峰 **39%**、`β_eff→0`、**46–65%** 左置版式、≥75% 质量保留下每个单设置违规、MOSAIC **4.49 / 93% debt repaid**、噪声带 **+0.004** ⇒ 反向探针、分级处置、构成恒定子集与等准确率留存证书验收集 (NEW) |",
]
if "2612.41747" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **71** 条", "共 **72** 条")
b2 = b2.replace("最后回填: 2026-12-29", "最后回填: 2026-12-30")
t2t_row_b = ["| **PolicyClosureBench 128 runs × 冻结条件集 × blinded reviewers × 20 项独立复核验收集** | [2612.44307](https://arxiv.org/abs/2612.44307) | 2026 arXiv（**Infosys Limited, India**） | **按 Study A/B × run / exposure 两种分析单位 × 已知 miss vs silent miss × planted recovery × grader 极性分层**：Study A **4/96 已知 miss 全检出 / 0/12 silent**；Study B **25/32** 已知 miss、严格合格 **5 条中 4/5 silent**（全 run 发生率 **4/32** 单列）、B-4 违反 **5 条**义务且**从未调用 finance ledger**；**47/48 planted recovery**、GFAR **10/15**、VKMRD **0.000** 与 Newcombe **[−0.068, 0.068]**；**v1 pilot 五项仪器缺陷（9/10 未尝试必需动作 / 17 条极性错配 / 2/50 applicable）撤回 headline**；run 与 exposure 分账、两 study 绝不 pooled ⇒ 组合层生效指标、多入口事件覆盖与口径失真验收集 (NEW) |"]
if "2612.44307" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 125 / t2t 72")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **496 篇**", "基于本项目收录的 **502 篇**")
L = L.replace("**更新日期**: 2026-12-29（v3.46 增量更新）", "**更新日期**: 2026-12-30（v3.47 增量更新）")
L = L.replace("### T2I 论文分布（281 篇）", "### T2I 论文分布（286 篇）")
L = L.replace("### T2T 论文分布（175 篇）", "### T2T 论文分布（176 篇）")
L = L.replace(
    "*最近更新：2026-12-29（v3.46 增量更新），累计论文数 **496**（T2T: **175** 篇，T2I: **281** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-30（v3.47 增量更新），累计论文数 **502**（T2T: **176** 篇，T2I: **286** 篇，Agentic Search: **40** 篇）。*")

hot59 = """### 🔥 热点五十九：谁独立签字、哪一跳漏进背景、准确率不变时丢了什么（2026-12-30 新增）

热点五十八把生效性拆到「归档分数台账 / 服务侧逐格作用域 / 分层尾统计」；本轮六篇把问题推到**第二十六层：独立判据台账 / 逐通路因果分解 / 等准确率留存证书**——上一轮问「版本换了旧分数还能不能接回来、一份 Prompt 在哪一格被消费、聚合分数是不是互相抵账」，这一轮问「**每条本地服务与常规 grader 都报成功时，究竟由谁独立签『策略已生效』；一条编辑指令经过哪一跳注意力漏进无人提到的背景；以及在准确率与 pass@k 都不变时，模型究竟丢掉了哪一类『正确且不同』的图**」。本周口径仍以 12-18 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」，以及 11-24 迁移丢改写协议定性为版本迁移回归 / 配置漂移为基线。本轮同样**没有一篇在加严改写器**，且「安全改写器标题方法论文」空窗计第 **43** 周；但七条强供给（独立判据台账 / T2I planner 唯一通道 / 多轮编辑逐通路分解 / 同预算生成引导 / 归属反向探针 / 等准确率留存证书 / silent policy miss）同批到货 ⇒ 「整批零供给」口径继续作废。

| 第二十六层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 独立判据台账** | 全层与两个 grader 都报成功时，谁签「义务已满足」 | **44307**：128 runs / 冻结条件集 / blinded reviewers；**4/5** 严格合格 run 是 silent miss、B-4 违反 **5 条**义务且**从未调用 finance ledger**；47/48 planted recovery |
| **② 仪器缺陷撤回** | 本地成功日志是不是根本没测到该测的动作 | **44307**：v1 pilot **9/10** 未尝试必需动作、**17 条** scorer 极性错配、**2/50** 条件 applicable ⇒ headline 全数撤回；run 与 exposure 分账、两 study 绝不 pooled |
| **③ 唯一通道与作用域** | 规则冲突时谁该赢、超长 Prompt 里哪一条被静默覆盖 | **41747**（Tencent）：**55k 字符** planner 系统 prompt 是唯一通道；`CDR` / `g(P)≥g_min` / `I_inv⊆P`；自预测 **+5.5~+7.0pp** 而实测 **−5.5**、hit-style **45.5→72.4%**、−37.15% 字符而同长度草稿低 **4.26 点** |
| **④ 逐通路因果分解** | 背景漂移是模型习惯、指令泄漏还是合法编辑 | **43195**：`v=u*+b+λ+η`、余弦 **0.965→0.996**、**off-trajectory 18.93** vs 同状态 **3.63**、Table 2 **17.66→1.47**；`w/o routing` Exec. **1.08** 而 Acc. **23.3%** |
| **⑤ 同预算干预与强度边界** | 不改输入不改权重时，加严到哪一档开始崩 | **42610**：同 **2,835 NFE** 下 +4.45% / +6.77%、**18 条 disjoint 条件**冻结 `s`、**`s=5.0` classifier 0.0875**、CLIP **0.2946→0.2947** 判不支持实质改善、≤1% 延迟 / **17.8× 更少 NFE** |
| **⑥ 反向探针与留存证书** | 正向全过 / pass@k 不降，是否等于判定集合完整 | **43493**：**1,509** 正向全过里 **332（22.0%）** 仍含 hidden OV、ACCEPT **73.2%** 把错误 **24.4→15.5%**、MISBOUND P **46.9→56.9%**；**44956**：**5/12** 丢 distinct correct 而 **0/12** 丢 pass@8、债务峰 **39%**、`β_eff→0`、≥75% 质量保留下每个单设置违规、MOSAIC **93% debt repaid** |
**五条新纪律**：① **端上生效探针必须由独立冻结条件集签字，而不是由被测链路自己的成功日志签字**——抄 44307 的六阶段 authorship/evaluation 分离、blinded 独立条件集、执行前冻结极性与 deadline basis、确定性 fixtures / fault-firing audit / scorer-integrity sweep，给 11-24 迁移丢改写协议与 12-18 WA 送审事件缺失设计 deepops 定时打标 / canary probing / release-time guardrail regression gate；`img2img input` / `t2i` 事件补齐、`InstanceId / UserId / Kind` 透传与低版本客户端兼容矩阵一并登记。但**判定侧独立台账 ≠ 执行侧消费位点**，须与 41747 的「唯一通道 / 收窄规则作用域 / `CDR` 三列硬约束」共同签字。② **因果分解必须同状态同配置**——抄 43195 的 off-trajectory habit **18.93** 反恶化 vs 同状态减习惯 **3.63**、Table 2 逐组件消融与 **4.18 s vs 0.98 s vs 3.29 s** 预算，给审核超时 **2.5s→3s**、新链路未完整接入安全改写协议、公网图片地址转内网 COS 三项工程归因做「同一输入、同一 cutoff、只开关改写下发」的净效应对照；旁路 P99 **660ms** / 均耗 **350ms** / 失败率 **7.69%** / 现网 **500ms** 与端到端约 **14s** 同报。③ **反向探针与留存证书写进图审与提准验收**——抄 43493 的 expected-NO ownership probes / 800 条 AOC / 六签名 / ACCEPT 73.2% 与 44956 的 50 halvings / Holm / held-out Soft-TIFA / 噪声带 +0.004，给 `sft_train.image_only` 图审双模型 AB、1127_new/1203/1204 构成恒定子集重算、拟合成图片样本两轴泄漏检出与提准版本（P **73.76%** / 白误杀 **51.67%**）与 12-08 推全门禁；**正向 F1 高 ≠ 分层达标，pass@k 不降 ≠ 策略变强**。④ **加严仍不是主线**——42610 的 `s=5.0` 崩塌与近乎全白图、41747 的自预测读数反转、43195 的「执行率 1.08 而 Acc. 23.3%」、44956 的「每个单改写设置都违规」，四条独立证据给「作用位点 > 强度」「不得以帮助性退化换降风险」再添配对；**5.2% / 3.42%** 基线审计补「独立判据台账」与「逐通路因果分解 / 等准确率留存证书」两列。⑤ **输入侧热更新改写、权重侧 Concept Erasure 与生成过程/出图侧干预三种作用位置互补而非替代**；3,000 条 case 的 **2,700+ 条生成模型内生风险**与 93%+ vs 45%（47.41%）**改写指令未生效**链路问题继续**分列不得互相抵账**，unverified 第三类继续单列。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-23→12-30** 十分类全批池 **3591**（带摘要 **1715** / 未收录 **3573** / CAND **2525** / **12-29 新公告批次 1457 篇，候选 1031**）；复用 1872 条摘要缓存回填 **1032**、仅新抓 **683**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **0 命中** ⇒「安全改写器标题方法论文」空窗第 **43** 周；`t3_i2i_edit_safety` **0** / `t39` **0** / `f27` **0** / `f28` **0** ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 332 / `t31` 167 / `f13` 162 / `f1` 157 / `t49` 151 / `t29` 141 / `t15` 116 / `t46` 44 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**（腾讯云 Hy-Image 生图调用指南 / ICLR 2027 接收登记 / 厂商模型卡与开源复现）；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 39 次连续生效**），正选含工业界 2 篇（**Tencent** / **Infosys**），ICLR 2027 接收 1 篇（候选观察 2612.43233）；**输入侧安全改写官方技术报告仍零供给**。框架演进：A1 三十二栏→**三十三栏**、A2 第三十二臂→**第三十三臂**、A4 三十六栏→**三十七栏**、C1 第三十三维度→**第三十四维度**、D5 第三十二条→**第三十三条**、五层通路边界**第三十八轮**；D5 补 I2I 0/0% **第四十五**种归因（独立判据台账可证明「每层成功但义务未满足」，然而 T2I planner 的唯一通道规则优先级、多轮编辑的文本/参考注意力两跳泄漏与 serving 配置仍决定执行侧 ⇒ 组合层生效证书须由「独立判据台账 + 逐通路因果分解 + 等准确率留存证书」共同签字）；误杀口径新增**第四十六、第四十七类污染**（正向探针全过 / pass@k 不降被记为判定集合完整或策略变强 / 优化器自预测、本地成功断言或执行率上升被记为端上策略已生效）。

"""
if "热点五十九" not in L:
    L = L.replace("### 🔥 热点五十八：", hot59 + "### 🔥 热点五十八：", 1)

v347 = """*本次 v3.46→v3.47 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.44307 以 128 runs 独立判据台账、4/5 silent miss 与 v1 pilot 五项仪器缺陷撤回给组合层生效与多入口事件覆盖；2612.41747 以 55k 字符唯一通道、CDR/输出契约与自预测 −5.5 给执行侧作用域证书；2612.43195 以 `v=u*+b+λ+η`、off-trajectory 18.93 与 Table 2 17.66→1.47 给两类归因物理分账；2612.42610 以同 2,835 NFE 的 `D_s` 与 `s=5.0` 崩塌给加严强度失效边界；2612.43493 以 332/1,509=22.0% hidden OV 与 ACCEPT 73.2% 给反向探针与分级处置；2612.44956 以 5/12 vs 0/12、`β_eff→0` 与 50 halvings 给等准确率留存证书），并新增一条范式信号（热点五十九）：**每一层都在报成功、指令从哪条注意力通路漏进背景、准确率不变时丢掉的是哪一类正确 —— 生效性要有独立判据台账、逐通路因果分解与等准确率留存证书**。链路归因由第二十五层补第二十六层；A1 三十三栏、A2 第三十三臂、A4 三十七栏、C1 第三十四维度、D5 第三十三条；五层通路边界第三十八轮；D5 补 I2I 0/0% 第四十五种归因；误杀口径新增第四十六、第四十七类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.46→v3.47 更新" not in L:
    pos = L.find("*本次 v3.45→v3.46 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v347 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.47 / 502 / 热点五十九")

print("=== SYNC_1230 DONE ===")
