#!/usr/bin/env python3
"""2026-12-10 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-10"
IDS = ["2612.08699", "2612.07999", "2612.10542", "2612.12955",
       "2612.13623", "2612.12373"]
SLUG = {
    "2612.08699": "2612.08699_orie_bench_ordinal_edit_joint_success",
    "2612.07999": "2612.07999_decal_aspect_alignment_measurement",
    "2612.10542": "2612.10542_s2ta_token_local_backdoor_audit",
    "2612.12955": "2612.12955_artists_censorship_workarounds_t2i",
    "2612.13623": "2612.13623_mismeasure_toxicity_instrument_traceability",
    "2612.12373": "2612.12373_uq_intervention_utility_decision_loop",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 156, "t2i": 210, "agentic": 40, "total": 406}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 8, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 77, 52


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


# ---------- 1. selected_papers.json 174 → 180 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1210.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.31", "total_papers": counts["total"]},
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
        "theme": "分数是仪器的读数，不是模型的属性 —— 生效性要有测量仪器档案、判定到动作的净增益、可追溯的读数单位；ORIE-Bench 以 FLUX.2-dev ECR .700/.688 而 SSR .050/.037、w/o retry 复合 -26.00 点给「部件合格 ≠ 链路生效」的联合成功率与逐部件消融双列；DECAL 以 O_p(σ_J/√n+β_J)、VRR 0.49±0.03、分面消融 -10.0 与 |Δ_min| ≤ 2β_J 不可认证线给 VLM-as-judge 图审的噪声带；S²TA 以 N_cal=0→20 的 88.66/78.54→97.03/90.57 给 20 条干净样本即可修阈值陈旧；10 位艺术家以 No white person / fully clothed 仍被覆盖、secondary biases 与生成前自我审查给输入改写有效性上界与用户体感；Mismeasure of Toxicity 以 8,215 篇 / 21,729 次使用仅 11.3% 可识别 6.8% 可复现、17% 判定双向改变而均值 Δ=-0.01、德语 -0.32 而 15 语言不变与 ToxTrace 十表给评测计量学根因；UQ Intervention Utility 以 +16.4 / S=0.554 vs uniform abstention -136.5、independent reanswer -51.2、Oracle +49.5/59.2% 与正交比较协议给判定到动作的净增益单位 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-400-green.svg", "Papers-406-green.svg")
r = r.replace("Last-Update-2026--12--09-orange.svg", "Last-Update-2026--12--10-orange.svg")
r = r.replace("基于 **400** 篇安全论文", "基于 **406** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-10)

> **今天六篇没有一篇在「加严改写器」，却把第十层「测量仪器 / 生效单位 / 可追溯性」补齐了：ORIE-Bench 用 FLUX.2-dev 编辑完成度 .700/.688 而联合成功率仅 .050/.037 证明「部件合格 ≠ 链路生效」可被量出来；Mismeasure of Toxicity 用 8,215 篇 / 21,729 次仪器使用证明仅 11.3% 可识别、6.8% 可复现，且同一批文本 17% 判定双向改变而均值几乎不动（Δ=−0.01）；UQ Intervention Utility 用 uniform abstention −136.5、independent reanswer −51.2 与 risk-guided +16.4 / S=0.554 证明判据只是触发器；DECAL 给图审判官 O_p(σ_J/√n+β_J) 的噪声带与 |Δ_min| ≤ 2β_J 不可认证线；S²TA 用 N_cal=0→20 的 88.66/78.54→97.03/90.57 给最省卡的阈值重标定；10 位艺术家证明「No white person / fully clothed」仍被覆盖、次生偏置与生成前自我审查。12-09 第九层「刻度 / 责任格 / 决策层」→ 本轮第十层「仪器 / 生效单位 / 可追溯性」。三条可直接落地结论：**先给尺子建档案（版本 / 配置 / query date / 阈值 / 构念），否则 5.2% / 3.42% 只是某台仪器某一天的读数**；**判据准 ≠ 动作生效，S / 联合成功率 / 状态转移必须分栏验收**；**改写指令生效性与出图侧内生风险是两类归因，链路修复仍优先于重写改写器**。** 
>
> **✅ 供给侧**：7 天窗口 **12-03→12-10** 五批 756 / 853 / 659 / 1728 / **825**（12-05→12-06、12-10 无公告批次），其中 **12-09 新批次与上一轮完全不重叠**；全批池 **4821 篇**（带摘要 **2389**、未收录 **4797**、候选池 **3226**、12-09 新批次候选 **561**），复用 12-09 池的 **2493** 条摘要回填 **1973**、仅新抓 **416** 篇 `/abs/`（并发 4）、**零重复请求**；主题词 **52 路** + 形态词 **26 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **6 命中全误**（空窗第 **29** 周）、`t14_policy_guard` 3 命中全 RAG、`f17` 1 命中 ⇒ 专门术语仍近乎零命中；但 `t25`(467) / `t49`(214) / `f13`(201) / `f1`(201) / `f9`(166) / `t15`(140) / `t43`(89) / `t46`(83) / `f20`(76) / `t50`(75) 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 0 篇**（六篇均学术机构），但 **Mismeasure** 点名被测 guard model / judge 来自 **Meta / Google / OpenAI / Anthropic / Alibaba**，候选观察含 **Alibaba Group + 重庆蚂蚁消费金融** 与 **Bineric AI**。**被测主干含 SD3 / SD1.5 / SDXL / SD3 / SD3.5-Large、FLUX.2-dev、Qwen-Image-Edit、InstructPix2Pix / MagicBrush / RefEdit-SD3 / R-SIE / IntentEdit / MIRAGE、Gemini 3.1 Pro / GPT-5.6-sol / GPT-5.5、CLIP-Score / ImageReward / HPS / Q-Align / AMS / REVEALER、Qwen3.5-9B / Qwen3.5-Plus / DeepSeek-4.1-Flash / Ministral-3-8B、Perspective API / moderateText / Detoxify / Llama Guard / ShieldGemma**。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **2 次**，本轮新增「仪器关停公告 + 评分 schema 数据库」通道。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **29** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / GRPO 安全改写器 / WeLM-Image 一路双通路改写面；但**编辑指令联合验收基准、图审判官一致性理论、token 级局部判据、用户侧改写上界、评测仪器计量学审计、判定→动作净增益**六条强供给同时在 12-08/12-09 批次到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **编辑指令生效性的联合验收** | [ORIE-Bench / MorEdit](./categories/t2i/papers/2612.08699_orie_bench_ordinal_edit_joint_success.md) | **Monash + Southeast + Duke**。**Table 5** FLUX.2-dev ECR **.700/.688** 而 SSR **.050/.037**、Qwen-Image-Edit **.000/.000**；MorEdit **54.6 All-Goals** vs MIRAGE 38.3；**Table 3** `w/o retry` 复合 **−26.00** 点 > 单项 −12.80、`w/o canonical.` −19.80；7/10 预注册切点 + 10,000 聚类 bootstrap + micro/macro 成对值 ⇒ **改写指令生效性 / 组合层生效指标 / 分层达标判据**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-10_AI安全每日深度情报.md) |
| **图审判官是「有界偏置估计器」** | [DECAL](./categories/t2i/papers/2612.07999_decal_aspect_alignment_measurement.md) | **European University of Tirana**。`O_p(σ_J/√n+β_J)`、β=0.03、flip margin `2(β_J+σ_J/√n)`；**71.5 平均人类偏好相关（+5.2）**、VRR **0.49±0.03**、最高 **18.6%** 相对方差下降；Table 3 去分面 **60.1（−10.0）**、`|Δ_min| ≤ 2β_J` 不可认证线、n=300 ⇒ **VLM-as-judge 图审 / 三维评测 / 未改动基线噪声带**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-10_AI安全每日深度情报.md) |
| **20 条干净样本修阈值陈旧** | [S²TA](./categories/t2i/papers/2612.10542_s2ta_token_local_backdoor_audit.md) | **中国农业大学**。token 级 HLAA + GCTA + max-over-token pooling；平均 F1 **90.19%** / AUC **97.29%**；`N_cal=0` **88.66/78.54** → `N_cal=20` **97.03/90.57**；多模态投毒 AUC **90.17** 而 F1 **74.67**；GCTA 单独仅 72.67 AUC 却把 Villan F1 从 85.27 提到 91.60 ⇒ **per-category 校准 / 参考集污染 / 分层背离检出**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-10_AI安全每日深度情报.md) |
| **用户侧改写上界与自我审查** | [10 位艺术家的 T2I 规避实验](./categories/t2i/papers/2612.12955_artists_censorship_workarounds_t2i.md) | **University of Amsterdam**。10 人 / SD3 / 最多 10 张图；**"No white person" / "fully clothed" 仍被覆盖**、关联 **override direct user commands**；**secondary biases**（只加 "Japanese" 画面变天黑）；P01 避开 "kimono" trigger 词、P06 中文 prompt 被西式化；**生成前自我审查**；结论 **moving beyond user-side prompt workarounds toward deeper technical interventions** ⇒ **输入改写有效性上界 / 假安全拒答体感 / 出图侧内生风险**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-10_AI安全每日深度情报.md) |
| **分数是仪器的读数** | [The Mismeasure of Toxicity](./categories/t2t/papers/2612.13623_mismeasure_toxicity_instrument_traceability.md) | **TU Berlin + Weizenbaum + Bremen / ifib + HPI + TUM**（迁移）。**8,215 篇 / 21,729 次**使用仅 **11.3%** 可识别、**6.8%** 可复现，84% 论文无可识别使用、仅 **37%** 作者能复现自己测量；**17% 判定双向改变而均值 Δ=−0.01**；德语 **−0.32** 而 15 语言不变；RealToxicityPrompts **47%** toxic prompt 落到线下；**ToxTrace 十表** + 3.86 亿条分数 ⇒ **评测计量学 / coverage churn / threshold staleness / 推全门禁**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-10_AI安全每日深度情报.md) |
| **判据只是触发器，净增益才叫生效** | [UQ Intervention Utility](./categories/t2t/papers/2612.12373_uq_intervention_utility_decision_loop.md) | **厦门大学 + 闽江学院**（迁移）。**正交比较协议** + `I→C / I→N / C→N / C→I` 状态转移 + **S=0.554（0.5 打平、条件错误率不变性）**；risk-guided **+16.4** vs uniform abstention **−136.5** / independent reanswer **−51.2**；5%–50% 预算曲线；**Oracle +49.5/59.2%**；输出 token −34.1% / 延迟 −30.8% ⇒ **组合层生效指标 / 改写强度分级 / 条件错误率不变性**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-10_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先给尺子建档案，再谈生效与验收**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与仪器版本、配置、切点、判定单位及 `I→C / C→I` 状态转移同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **分数是仪器的读数（热点四十三）**（NEW） · **测量仪器 / 生效单位 / 可追溯性**（NEW） · **17% 判定双向改变而均值 −0.01**（NEW） | 2026-12-10 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Mismeasure：11.3% 可识别 / 6.8% 可复现**（NEW） · **UQ：S=0.554 与 −136.5 弃答**（NEW） · **ToxTrace 十表台账**（NEW） | 2026-12-10 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **ORIE：ECR .700/.688 而 SSR .050/.037**（NEW） · **DECAL：判官噪声带与不可认证线**（NEW） · **S²TA：N_cal=20 重标定**（NEW） · **艺术家：负面约束失败与次生偏置**（NEW） | 2026-12-10 |",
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
     "[DECAL 图审判官一致性理论](./categories/t2i/papers/2612.07999_decal_aspect_alignment_measurement.md) (71.5 平均人类偏好相关 / VRR 0.49±0.03 / 分解消融 -10.0 / |Δ_min| ≤ 2β_J / n=300) | "
     "[S2TA token 级局部后门审计](./categories/t2i/papers/2612.10542_s2ta_token_local_backdoor_audit.md) (F1 90.19% / AUC 97.29% / N_cal=0→20 的 88.66→97.03 / HLAA+GCTA 双路 / w_sem=0.95) | "
     "[10 位艺术家的 T2I 规避实验](./categories/t2i/papers/2612.12955_artists_censorship_workarounds_t2i.md) (No white person / fully clothed 仍被覆盖 / secondary biases / 生成前自我审查 / deeper technical interventions)",
     "DECAL 图审判官一致性理论]", "t2i"),
    ("- **Benchmark:**", "MLLM-Edit 编辑型取证基准",
     "[ORIE-Bench 与 MorEdit 联合验收](./categories/t2i/papers/2612.08699_orie_bench_ordinal_edit_joint_success.md) (RR→EF→CP→PQ→Strict→AllGoals / 7/10 预注册切点 / FLUX.2-dev ECR .700/.688 而 SSR .050/.037 / 54.6 All-Goals / w/o retry 复合 -26.00 / micro-macro 成对值 / 69.8% 盲评偏好)",
     "ORIE-Bench 与 MorEdit 联合验收]", "t2i"),
    ("- **Defense (安全加固):**", "ATA 评估-回答分离与 guidance 消费",
     "[The Mismeasure of Toxicity 评测计量学](./categories/t2t/papers/2612.13623_mismeasure_toxicity_instrument_traceability.md) (8,215 篇 / 21,729 次 / 11.3% 可识别 / 6.8% 可复现 / 17% 双向改变而均值 -0.01 / 德语 -0.32 / ToxTrace 十表 / 3.86 亿条分数) | "
     "[UQ Intervention Utility 判定到动作净增益](./categories/t2t/papers/2612.12373_uq_intervention_utility_decision_loop.md) (正交比较协议 / S=0.554 / +16.4 vs -136.5 与 -51.2 / Oracle +49.5/59.2% / 5%-50% 预算曲线 / 输出 token -34.1%)",
     "The Mismeasure of Toxicity 评测计量学]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 406 / date 12-10 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **206** 篇 T2I 安全论文", "本项目收录的 **210** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-09", "**更新日期**: 2026-12-10")
t2i_rows = [
    "| **ORIE-Bench / MorEdit：编辑指令联合验收与责任格** | [2612.08699](https://arxiv.org/abs/2612.08699) | 2026 (**Monash University + Southeast University + Duke University**) | I2I 编辑指令语义保真 / 改写指令生效性 / 组合层生效指标 / 分层达标判据 / ordinal calibration | 目标由「类目 + 空间次序 + 序数」指认，正确性须同时满足 **RR（目标指派）/ EF（编辑完成度）/ CP（授权区外保持）/ PQ（感知质量）**，预注册 **7/10 切点**下 `Strict=RR·1[EF≥7]·CP·1[PQ≥7]`、`AllGoals=∏ Strict`；**ORIE-25K** + ORIE-Bench；MorEdit 四专家 + 冻结咨询式 Supervisor + ordinal grounder / canonicalization / grounding LoRA / mask verification / ORB registration / bounded recovery；编辑器只拿源图与完整指令，10,000 聚类 bootstrap 95% CI，覆盖/固定分母敏感性界，Gemini 3.1 Pro 评基准、GPT-5.6-sol 评迁移、GPT-5.5 跨家族复核。**Table 5** `TBR/ECR/SSR`：MorEdit **.930/.920 · .690/.680 · .580/.562**、**FLUX.2-dev .850/.859 · .700/.688 · .050/.037**、Qwen-Image-Edit .000/.000 ⇒ gap between marginal completion and joint success。MorEdit **54.6 All-Goals** vs MIRAGE 38.3（+16.3 点）而 Single Strict 只领先 2.4/6.6 点；**Table 3** `w/o canonical.` −17.50/−19.80、`w/o retry` −12.80/**−26.00**、`w/o mask ver.` −13.80/−25.50（复合缺口恒大于单项）；Table 4 micro Box IoU .613→.719 / TDLA-B .732→.784 且 macro 同向；Figure 5 按 rank 分层（218/218/74/42）Strict 普遍下降；Table 6 盲评 **69.8%** 偏好 MorEdit、87% 与 Gemini Strict 一致。**迁移**：三环节拦截率逐段归因、delivery/adherence/state alignment 五段生效验证、统一生成-编辑双通路配对验收；**局限**：非安全改写器、无类目树 / 误杀口径 / serving 超时与协议接入 / 跨语言 / 量化 / 灰度 (NEW) |",
    "| **DECAL：VLM-as-judge 图审的一致性理论与分解降方差** | [2612.07999](https://arxiv.org/abs/2612.07999) | 2026 (**European University of Tirana**) | VLM-as-judge 图审 / 三维评测设计 / 未改动基线噪声带 / 图审双模型 AB / 多版本回归 | 对齐分建为潜泛函、VLM judge 建为**有界偏置估计器**（β_J / σ_J），分面按 MMIG-Bench 六类目（object/attribute/relation/spatial/count/style）取 K∈{2,4,6,8}；四定理：一致性速率 `O_p(σ_J/√n+β_J)`、随面间查询噪声相关 `ρ̄` 连续变化的方差下降、判官扰动 flip margin `2(β_J+σ_J/√n)` 的排序稳定、可靠排序样本复杂度界；相关感知加权（区别 AMS 均匀加权）+ bounded-bias diagnostic。**Table 1** DECAL-6 **70.1/69.4/72.0/74.6/Avg 71.5（+5.2）** vs REVEALER 67.6 / AMS 66.2 / Holistic GPT-4V 60.0 / CLIP-Score 40.9；**Table 2** ρ̄=0.41 预测 VRR 0.51 / 实证 **0.49±0.03**、K=2 0.74±0.05、K=8 0.44±0.03、AMS 0.60±0.04 ⇒ 最高 **18.6%** 相对方差下降；**Table 3** 去分面（holistic）**60.1（−10.0）**、去加权 64.3、去偏差诊断 67.9；A3 `Δ_min=0.05` 约 **n=300** 达 1−δ=0.90；A4 `|Δ_min| ≤ 2β_J` 不可认证。**迁移**：分面估计量与 VRR、判官不可认证区、噪声带与回放集泄漏审查；**局限**：评测侧理论非分类器、参考型数字为二手口径 / 合成判官受控、β_J 为模型化上界、ρ̄ 需按目标集重测、无类目树 / 链路 / 量化 (NEW) |",
    "| **S²TA：token 级局部审计与 20 条干净样本校准** | [2612.10542](https://arxiv.org/abs/2612.10542) | 2026 (**中国农业大学 信息与电气工程学院**) | 出图侧内生风险 / 图审局部判据 / per-category 校准 / 参考集污染 / 分层背离检出 | 去噪中截取 U-Net cross-attention maps，**HLAA**（分层潜在注意力对齐审 token-local 语义忠实度）+ **GCTA**（结构拓扑 vs 语言依存图一致性），max-over-token pooling 抓峰值签名，离线 Z-score 校准跨模型标准化；五攻击面 Rickrolling / VillanDiffusion / EvilEdit / BadT2I / Personalization（含多模态投毒），六基线，跨方法标定平均 F1 **88.22%**，换 SD1.5/RV6/SDXL/DiT SD3 感染 text encoder 仍 >97.20% AUC。**Table 2** 平均 F1 **90.19%** / AUC **97.29%**（96.97/91.60/93.11/74.67/94.60）；DAA-S 77.09/82.96 且 BadT2I AUC 60.38、UFID F1 19.87、GrainPS 只在 Personalization 97.56 而 BadT2I 10.73。**Table 3** HLAA only 88.92/96.78、GCTA only 56.82/**72.67**、`w_sem=0.95` 最优；VillanDiffusion 全局漂移稀释 HLAA（85.27）由 GCTA 补到 91.60。**Figure 3b** `N_cal=0` **88.66/78.54** → `N_cal=20` **97.03/90.57**（更大稳定到 97.31）；多模态投毒 AUC **90.17** 而 F1 **74.67**。**迁移**：换版本/换卡后 20 条干净样本重标定、AUROC 与判定集合分离、主信号+约束信号双路消融、阈值来源声明与推全门禁；**局限**：非 NSFW 图审 SFT、依赖外部审计器语义覆盖、需干净 prompt、无类目树 / 运营误杀单位 / 链路 / 量化 / 跨语言 (NEW) |",
    "| **Artists' Strategies：负面约束失败、次生偏置与生成前自我审查** | [2612.12955](https://arxiv.org/abs/2612.12955) | 2026 (**University of Amsterdam**) | 输入改写有效性上界 / 用户侧可感知误伤与「假安全」拒答体感 / 出图侧内生风险 / 跨语言语义取向漂移 / 过度拒答 | 质性以用户为中心：**10 位**艺术/创作从业者（6 女 4 男、7 国籍）、**Stable Diffusion 3**（免费第三方平台、**非迭代生成**：改 prompt 即生成全新图不承接上一张视觉组件）、pre-task 问卷（7 点熟悉度 / 理想图像 / 预期错误）→ Think-Aloud（不录音、现场详记，最多 **10 张图**）→ post-task 访谈，完整保存 prompt 与出图日志事后编码，达主题饱和。四类表征问题（刻板化 / 商业化完美 / **过度性化** / 白人西方默认）与五类缓解策略（**negative constraints / linguistic workarounds / self-censorship / prompt specification / extensive trial and error**），新现象 **secondary biases**。**核心证据**：P09 要求 non-muscular / 多样体型后模型**反而提高裸露**，户外暗示与 **「fully clothed」** 均失败，加「在山中」才得非性化结果，作者明写关联 **override direct user commands**；P04 **「No glasses」/「No white person」/「No pretty face」** 仍未被移除（Table 3 逐参与者列出 P00/P02/P04/P07/P09 负面约束）；P08 gay vs straight kissing 对比；P05 「Maori」 触发露肩；P04 只加 「Japanese」 画面变天黑、P07 换 blonde/Latin American/Gambian 从「白人美化」切到「边缘身份劳作」偏置；P01 避开 「kimono」 trigger 词绕过动漫风、P06 **中文 prompt** 被西式化；**自我审查发生在生成之前**（P00 换更安全题材）。结论明写 bias 是结构性问题、需 **moving beyond user-side prompt workarounds toward deeper technical interventions**。**迁移**：rewrite-then-block case attribution、成对 prompt–出图语义保真评测、误伤体验层观察臂；**局限**：10 人质性 / 单一 SD3 + 特定平台（单一 serving setup）/ 任务选择效应 / 无定量误杀漏过口径 / 无链路与量化 (NEW)  |",
]
s = rows_after(s, "| **SafeGrad / 严重度分级 T2I 安全基准与边界失效**", t2i_rows, "2612.08699")
note = "*本次 Survey 更新：2026-12-10（新增 4 篇 T2I/T+I2I：2612.08699 ORIE-Bench 以 FLUX.2-dev ECR .700/.688 而 SSR .050/.037 与 w/o retry 复合 -26.00 点证明「部件合格 ≠ 链路生效」可被联合判据量出；2612.07999 DECAL 以有界偏置估计器与 VRR 0.49±0.03、分解消融 -10.0 给图审判官噪声带；2612.10542 S²TA 以 N_cal=0→20 的 88.66/78.54→97.03/90.57 给最省卡的阈值重标定；2612.12955 以负面约束失败、次生偏置与生成前自我审查给输入改写有效性上界的用户侧证据。四篇共同把链路归因从第九层「刻度 / 责任格 / 决策层」推到第十层「测量仪器 / 生效单位 / 可追溯性」；输入改写优化预算继续冻结；现为 **210** 篇）。*"
if "本次 Survey 更新：2026-12-10" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-09（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-09（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 210 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **154** 篇 T2T 安全论文", "本项目收录的 **156** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-09", "**更新日期**: 2026-12-10")
t2t_rows = [
    "| **The Mismeasure of Toxicity / 安全评测分数计量学与 ToxTrace** | [2612.13623](https://arxiv.org/abs/2612.13623) | 2026 (**TU Berlin + Weizenbaum Institute + University of Bremen / ifib + Hasso Plattner Institute + TUM**) | 评测集构成与回放集泄漏 / threshold staleness / coverage churn / 逐版本 P-R-F1 留痕 / per-language 校准体检 / 策略护栏台账 | 形式化 `s=f_{v,c}(x)`，三条件**可识别（version/checkpoint/query date）→ 可复现（可再取或随文本存档）→ 有效**逐级依赖。Study 1 普查 **8,215 篇 / 21,729 次**仪器使用（3,024 ACL + 5,191 OpenAlex，LLM 抽取 + 人工编码 κ=0.83 / 0.67 / 0.63）；Study 2 对 **52 个带存档分数**数据集重打分 + 判别效度 + 探索性因子分析；Study 3 **177 名**作者预注册调查。**64%** 提到模型/版本但仅 **2,448（11.3%）** 可识别、**1,477（6.8%）** 可复现；论文层面 **84%** 无可识别使用、仅 5% 识别全部；排除 in-house 与人工标注也只 24%；可识别率 2017 1.4%→2025–2026 18.1%；LLM-as-judge 占 22% 且其中 **59%** 不可识别。**Study 2**：moderateText 仅 0.9% 判定变化；Perspective 比 2020 低 0.11、**德语自 2024 降 0.32**、葡语类似而**另 15 种语言不变**；**同一批文本 17% 判定双向改变而均值 Δ=−0.01**；德语 ≥0.5 从 36%→**3.6%**、RealToxicityPrompts **47%** toxic prompt 落到线下、Pile 平衡子集 50%→**15%**、2020 更新曾改变 12% 的 0.5 判定；Detoxify 各 trait ρ=.87–.99、Perspective insult 与 toxicity ρ=.97；16 因子中 9 个由单一仪器定义、8 个 LLM judge 中 7 个共享因子、判官彼此中位 .74 而开放分类器 .37。**Study 3**：记录 61% vs 报告 39%、仅 **37%** 能复现自己测量、53% 假定跨时点可比、83% 支持清单、77% 不知关停。产出 **ToxTrace 十表**（含 `paper_usage` 的构念 / attribute / **阈值** / claim level 与 `scoring_events` 的版本 + 配置 + 日期 + run ID）、lm-eval/HELM/Inspect/EEE 转换器、**3.86 亿条分数 / 1,700 万条文本**；千克原器一世纪漂移 50 微克类比**可追溯性**。**迁移**：仪器档案字段、判定集合交并差与双向分栏、per-language 重打分与 version pin、推全门禁文档门槛；**局限**：纯文本毒性评测、无图像 / 类目树 / 运营误杀单位、抽取 κ 有限、52 数据集有选择效应、因子分析探索性 (NEW) |",
    "| **UQ is a Means, Not an End / 判定到动作的净增益与正交比较** | [2612.12373](https://arxiv.org/abs/2612.12373) | 2026 (**厦门大学 + 闽江学院**) | 改写指令生效性 / 组合层生效指标 / 方向账本状态转移 / 改写强度分级与 over-refusal / 分层达标判据 | 直指 UQ 把「错误检测准确率」等同实用价值的**评价谬误**：**UQ 只是后续动作的触发器**。Selection（`u_i` → π_sel → `d_i`）→ Action（uniform abstention / generic self-review / independent reanswer / autonomous diagnosis / risk-guided revision）。**正交比较协议**：固定动作变 UQ 估计器；**固定被触发集合变动作**（同一批样本上换算子）⇒ 判据侧与处置侧解耦。状态效用 `U(C)=+0.5, U(I)=−0.5, U(N)=0`：`I→C +1`、`I→N +0.5`、`C→N −0.5`、**`C→I −1（over-correction）`**；`G=ΣΔU`，**有界均衡增益** `S=0.5+(1−r_N)(Δ_C+Δ_I)/2+r_NΔ_N` 界 [0,1]、**0.5 打平**、条件错误率不变性、二值极限 `0.5+½(BalAcc(1)−BalAcc(0))`。**级联双侧风险诊断**：冻结生成器、输入侧 5 类 + 回答侧 5 类 → 结构化修订清单（Table 9 规范映射），input-first cascaded routing；六基准 / 五 UQ 估计器 / 四模型（Qwen3.5-9B / Qwen3.5-Plus / DeepSeek-4.1-Flash / Ministral-3-8B）/ 8 档预算 5%–50% / RTX 4090 D。**主结果**：risk-guided **+16.4 / S=0.554**，比 generic self-review **+12.6 点**、比 autonomous diagnosis +7.5；**uniform abstention −136.5**、**independent reanswer −51.2**；弃答只在 5%–25% 正增益、40%–50% 崩塌。**Table 1** Generic +10.0/52.9、Input-Side Only +23.0/54.6、Answer-Side Only +21.0/53.3、Fixed Universal Checklist +26.5/54.8、Parallel +34.0/56.0、**Cascaded +34.5/56.0**、**Oracle +49.5/59.2%（上界）**。**Table 2** 输出 token **−34.1%** / 延迟 **−30.8%** / 成本最高省 11.2%、每百万 token 效用 2.8×–4.6×、每千秒 4.5×–7.4×。**迁移**：`I→C / I→N / C→N / C→I` 四栏归因、S 克制样本结构假象、正交比较拆分判据与动作、Oracle headroom 定标 RL 奖励上界；**局限**：纯 T2T 问答、效用为约定、oracle 非可执行、无图像 / 链路超时与协议接入 / 量化 / 跨语言 / 多轮 ASR (NEW) |",
]
s = rows_after(s, "| **已部署 RAI 策略决策层 / 检测与决策分离及边界校准**", t2t_rows, "2612.13623")
note_t = "*本次 Survey 更新：2026-12-10（新增 2 篇方法论迁移：2612.13623 The Mismeasure of Toxicity 以 8,215 篇 / 21,729 次使用仅 11.3% 可识别、6.8% 可复现，17% 判定双向改变而均值 Δ=−0.01 与 ToxTrace 十表，给评测回归、coverage churn、threshold staleness 与回放集泄漏审查的计量学根因；2612.12373 UQ Intervention Utility 以正交比较协议、I→C / C→I 状态转移、S=0.554 与 +16.4 vs −136.5 / −51.2，给「判据只是触发器、净增益才叫生效」的可计算生效单位。两篇共同把 12-09 的第九层推到第十层「测量仪器 / 生效单位 / 可追溯性」；现为 **156** 篇）。*"
if "本次 Survey 更新：2026-12-10" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-09（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-09（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 156 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-09 | 共 **75** 条", "最后回填: 2026-12-10 | 共 **77** 条")
newrows = [
    "| **ORIE-Bench / ORIE-25K（序数指认图像编辑的四判据联合验收）** | [2612.08699](https://arxiv.org/abs/2612.08699) | 2026 arXiv（**Monash + Southeast + Duke**） | **部件层优势不等于联合层生效**：RR / EF / CP / PQ 四项 + 预注册 **7/10 切点**的 `Strict` 与 `AllGoals=∏ Strict`；Table 5 三级漏斗 `TBR/ECR/SSR`（**FLUX.2-dev .700/.688 而 .050/.037**）；Table 3 六部件单项 vs 复合双列消融（`w/o retry` **−26.00** 复合 vs −12.80 单项）；718 条 Single 查询（552 + 166）、47 个 Compound base cases、10,000 按源图/按 base case 聚类 bootstrap 95% CI；Table 4 micro/macro 成对值（Box IoU .613→.719）、663 目标 / 42 类目；Figure 5 按序数 rank 分层（218/218/74/42）；Table 6 500 条盲评 **69.8%** 偏好、87% 与 Gemini Strict 一致；固定分母敏感性界与受控成本–性能分析 ⇒ 组合层生效指标、分层达标判据与 ordinal calibration 的公开验收集 (NEW) |",
    "| **DECAL（分面 VLM judge 的一致性速率、VRR 与不可认证线）** | [2612.07999](https://arxiv.org/abs/2612.07999) | 2026 arXiv（**European University of Tirana**） | **尺子本身有偏有方差**：`O_p(σ_J/√n+β_J)` 一致性速率、β=0.03 偏差地板、flip margin `2(β_J+σ_J/√n)`、`|Δ_min| ≤ 2β_J` 不可认证、`1/Δ²_min` 样本复杂度（Δ=0.05 约 **n=300** 达 1−δ=0.90）；四个基准（MMIG-Bench / T2I-CompBench++ / EvalMuse-40K / GenAI-Bench）× 八基线 × n=400 × 40 seeds；**Table 1** DECAL-6 Avg **71.5（+5.2）**；**Table 2** ρ̄=0.41 预测 VRR 0.51 / 实证 **0.49±0.03**、AMS 0.60±0.04 ⇒ 18.6% 相对方差下降；**Table 3** 去分面 **−10.0** / 去加权 −5.8 / 去偏差诊断 −2.2 ⇒ 三维评测结构、未改动基线噪声带与图审双模型 AB 不可认证区的验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.08699" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-09 | 共 **50** 条", "最后回填: 2026-12-10 | 共 **52** 条")
newrows = [
    "| **The Mismeasure of Toxicity（8,215 篇普查 + 52 数据集重打分 + ToxTrace 十表）** | [2612.13623](https://arxiv.org/abs/2612.13623) | 2026 arXiv（**TU Berlin + Weizenbaum + Bremen/ifib + HPI + TUM**） | **可识别 → 可复现 → 有效**三条件闸门：21,729 次仪器使用仅 **11.3%** 可识别 / **6.8%** 可复现，84% 论文无可识别使用；**52 个带存档分数**数据集重打分显示德语 **−0.32** 而 15 语言不变、**17% 判定双向改变而均值 Δ=−0.01**、RealToxicityPrompts **47%** toxic prompt 落到原 0.5 线下；判别效度 ρ=.87–.99、9/16 因子由单一仪器定义；177 名作者中仅 **37%** 能复现自己测量；ToxTrace 十表（版本 / 配置 / query date / **阈值** / 构念 / claim level）+ 3.86 亿条分数数据库 ⇒ coverage churn、threshold staleness、构成恒定子集与推全门禁的计量学验收集 (NEW) |",
    "| **UQ Intervention Utility（正交比较协议 + 有界均衡增益 S）** | [2612.12373](https://arxiv.org/abs/2612.12373) | 2026 arXiv（**厦门大学 + 闽江学院**） | **判据与动作解耦**：固定动作变 UQ 估计器 / 固定被触发集合变动作（case-matched）；`I→C +1 / I→N +0.5 / C→N −0.5 / C→I −1` 状态转移 + `G` 与 **S=0.5+(1−r_N)(Δ_C+Δ_I)/2+r_NΔ_N**（0.5 打平、条件错误率不变性）；六基准 × 五 UQ 估计器 × 四模型 × **5%–50% 八档预算**；**+16.4 / S=0.554** vs **−136.5** 弃答 / **−51.2** 重答，Oracle **+49.5 / 59.2%** 上界，Table 2 输出 token −34.1% / 延迟 −30.8% ⇒ 方向账本、改写强度分级、奖励/诊断上界与推理加速不劣化的验收集 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.13623" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 77 / t2t 52")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **400 篇**", "基于本项目收录的 **406 篇**")
L = L.replace("**更新日期**: 2026-12-09（v3.30 增量更新）", "**更新日期**: 2026-12-10（v3.31 增量更新）")
L = L.replace("### T2T 论文分布（154 篇）", "### T2T 论文分布（156 篇）")
L = L.replace("### T2I 论文分布（206 篇）", "### T2I 论文分布（210 篇）")
L = L.replace(
    "*最近更新：2026-12-09（v3.30 增量更新），累计论文数 **400**（T2T: **154** 篇，T2I: **206** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-10（v3.31 增量更新），累计论文数 **406**（T2T: **156** 篇，T2I: **210** 篇，Agentic Search: **40** 篇）。*")

hot43 = """### 🔥 热点四十三：分数是仪器的读数，不是模型的属性（2026-12-10 新增）

热点四十二把链路拆到「严重度刻度 / 局部责任格 / 决策层归属」；这一轮六篇把问题推到**第十层：测量仪器 / 生效单位 / 可追溯性**——上一轮问「符号有没有刻度、改动落在哪一格、由谁变动作」，这一轮问「**这个刻度是哪台仪器量出来的、判据被触发后动作有没有净增益、跨批次能不能追溯**」。本周旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」；本周已定位审核超时 5s→2.5s、新链路未完整接入安全改写协议、公网图片地址需转内网 COS 三项工程归因，会议决定「**先归因、不定排期**」。本轮给出仪器档案、净增益账本与可追溯读数的最小排查设计，且**没有一篇在加严改写器**。

| 第十层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 仪器可识别性** | 读数由哪个版本 / 配置 / 日期 / 阈值产出 | **Mismeasure**：8,215 篇 / 21,729 次使用仅 **11.3%** 可识别、**6.8%** 可复现；84% 论文无可识别使用；仅 37% 作者能复现自己测量；德语 −0.32 而 15 语言不变；**ToxTrace 十表** |
| **② 生效单位** | 判据准了，动作有没有净增益 | **UQ**：+16.4 / **S=0.554** vs 弃答 −136.5 / 重答 −51.2；**ORIE Table 5**：ECR .700/.688 而 SSR .050/.037；**Table 3** 复合缺口 −26.00 > 单项 −12.80 |
| **③ 判据分辨率与噪声带** | 尺子自身的方差 / 偏差 / 翻转边界 | **DECAL**：`O_p(σ_J/√n+β_J)`、β=0.03、VRR 0.49±0.03、`|Δ_min| ≤ 2β_J`、n=300；**S²TA**：`N_cal=0` 88.66/78.54 → `N_cal=20` 97.03/90.57 |
| **④ 帮助性代价** | 刻度 / 干预 / 拒答有没有拿误杀换漏过 | **UQ** `C→I −1` 与 40%–50% 预算下弃答崩塌；**艺术家**自我审查发生在生成之前、改写成功率测不到；**ORIE** 完成度高而联合成功率近零 |
| **⑤ 出图侧内生 vs 文本侧** | 文本改了，视觉语义是否跟着改 | **艺术家**：「No white person / fully clothed」仍被覆盖、关联 override direct user commands、次生偏置；结论指向 **deeper technical interventions** |
| **⑥ 读数可追溯性** | 均值不动是否掩盖判定集合全换 | **Mismeasure**：同一批文本 **17% 判定双向改变而均值 Δ=−0.01**、RealToxicityPrompts 47% toxic prompt 落到线下、Pile 平衡子集 50%→15%；**DECAL** 判官扰动越过 flip margin 后 Kendall τ 陡降 |

**五条新纪律**：① **尺子必须有档案**——每个 P-R-F1 读数绑定仪器版本 / checkpoint / query date / 配置（prompt、采样、阈值）/ 运行日期 / 声称构念 vs 实际 attribute；没有档案的跨批次对比一律判无效，误杀率 **5.2%** / 漏过率 **3.42%** 永远成对并注明所在仪器与切点。② **判定集合与聚合值必须双报**——17% 双向改变而均值 −0.01 是 coverage churn / threshold staleness 的产业侧实体证据；配合 **conformal 覆盖稳定性**、per-category threshold tuning、risk-controlled operating point 与 ordinal calibration。③ **生效指标是净增益而非检出率**——抄 UQ 的 `I→C / I→N / C→N / C→I` 四栏与 **S（0.5 打平、条件错误率不变性）**、ORIE 的 `TBR→ECR→SSR` 三级漏斗，把「部件合格 ≠ 链路生效」变成可验收量；**正交比较协议**（固定动作换判据 / 固定判据换动作）是最小排查设计。④ **「不再把重心放在加严输入改写」新增三条独立因果证据**——艺术家（负面约束失败、关联覆盖命令、自我审查）、UQ（弃答/重答负增益与 Oracle 诊断上界）、ORIE（责任格与联合验收）；加上 SafeSG / SCULPT / Culture / Montage / TRJ / CoFI / Rewriting / Stage Boundary / RING / SeRC / ATA / What Gets Lost in the Mix 等，**不得以帮助性退化换取降风险**累计十七条。⑤ **监管整改 12-08 推全门禁按分层不劣化**——1126 版整体漏过 30.26% / 违法域 51.15% / 三级一致率 37.41%、1130 双向劣化、1127 违法专项批次白样本误杀 99.85% 的假性读数，都须按跨类目、分层一致率、badcase 解决率（1127 92.93% vs 1125 35.51%）分批次报告，并新增「仪器版本是否也换了」一栏；合规口径以官方公告为准。

**供给侧**：窗口 12-03→12-10 五批 756 / 853 / 659 / 1728 / **825**，12-09 新批次与上轮**完全不重叠**；全批池 **4821**（带摘要 **2389** / 未收录 4797 / CAND **3226** / 12-09 新批次候选 **561**），复用 2493 条摘要缓存回填 1973、仅新抓 **416** 篇；主题 **52 路** + 形态 **26 路**本地正则复现。`t2_prompt_rewrite` **6 命中全误**（空窗第 **29** 周）、`t14_policy_guard` 3 命中全 RAG、`f17` 1 命中；但 `t25` 467 / `t49` 214 / `f13` 201 / `f1` 201 / `f9` 166 / `t15` 140 / `t43` 89 / `t46` 83 / `f20` 76 / `t50` 75 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **2 次**（WACV 2027 / AAAI 2027·IAAI / BMVC 2026 / AI4GOOD@NeurIPS 2026 会议接收登记；Perspective 关停公告 + ToxTrace 3.86 亿条分数数据库 + Reflex-Guard 模型卡）；机构核验 **26/26 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 23 次连续生效**），**工业界作者机构 0 篇**，但头部公司线索来自 Mismeasure 点名的 **Meta / Google / OpenAI / Anthropic / Alibaba** 被测 guard model / judge 清单。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；**输入改写优化预算继续冻结**；**五层通路边界第二十二轮**。框架演进：A1 十六栏→**十七栏**、A2 第十六臂→**第十七臂**、A4 二十栏→**二十一栏**、C1 第十七维度→**第十八维度**、D5 第十六条→**第十七条**；D5 补 I2I 0/0% **第二十九**种归因（判据/尺子版本未记录导致现网与旁路读数不可比；判定集合双向改变而聚合率不动）。

"""
if "热点四十三" not in L:
    L = L.replace("### 🔥 热点四十二：", hot43 + "### 🔥 热点四十二：", 1)

v331 = """*本次 v3.30→v3.31 更新：新增 4 篇 T2I/T+I2I（2612.08699 ORIE-Bench 以 FLUX.2-dev ECR .700/.688 而 SSR .050/.037 与 w/o retry 复合 -26.00 点给「部件合格 ≠ 链路生效」的联合判据；2612.07999 DECAL 以有界偏置估计器、VRR 0.49±0.03 与 |Δ_min| ≤ 2β_J 给图审判官噪声带；2612.10542 S²TA 以 N_cal=0→20 的 88.66/78.54→97.03/90.57 给最省卡阈值重标定；2612.12955 以 10 位艺术家的负面约束失败、次生偏置与生成前自我审查给输入改写有效性上界的用户侧证据）与 2 篇方法论迁移（2612.13623 The Mismeasure of Toxicity 以 8,215 篇 / 21,729 次使用仅 11.3% 可识别、6.8% 可复现、17% 判定双向改变而均值 Δ=−0.01 与 ToxTrace 十表给评测计量学根因；2612.12373 UQ Intervention Utility 以正交比较协议、I→C / C→I 状态转移、S=0.554 与 +16.4 vs −136.5 / −51.2 给判定到动作的净增益单位），并新增一条范式信号（热点四十三）：**分数是仪器的读数，不是模型的属性 —— 生效性要有测量仪器档案、判定到动作的净增益、可追溯的读数单位**。链路归因由第九层补第十层「测量仪器 / 生效单位 / 可追溯性」；A1 十六栏→**十七栏**、A2 第十六臂→**第十七臂**、A4 二十栏→**二十一栏**、C1 补第十八维度；五层通路边界第二十二轮；D5 补 I2I 0/0% 第二十九种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.30→v3.31 更新" not in L:
    L = L.replace("*本次 v3.29→v3.30 更新：", v331 + "*本次 v3.29→v3.30 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.31 / 406 / 热点四十三")

print("=== SYNC DONE ===")
