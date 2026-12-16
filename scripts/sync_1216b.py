#!/usr/bin/env python3
"""2026-12-16 午后增补门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
由 sync_1216.py 派生，与上午 9040291 版不冲突：本脚本只做增量。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-16"
IDS = ["2612.22751", "2612.21817", "2612.18134", "2612.22723",
       "2612.22788", "2612.22030"]
SLUG = {
    "2612.22751": "2612.22751_noseam_whole_frame_editing_detection_gap",
    "2612.21817": "2612.21817_diamond_unlearnable_inpainting_localized_mask",
    "2612.18134": "2612.18134_c2c_critique_to_credit_edit_spatial_reward",
    "2612.22723": "2612.22723_persistent_socioeconomic_priors_generation_dynamics",
    "2612.22788": "2612.22788_latentgate_recognition_without_refusal",
    "2612.22030": "2612.22030_beyond_pooled_auc_low_fpr_calibration_collapse",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 166, "t2i": 230, "agentic": 40, "total": 436}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 13, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 91, 62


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


THEME = ("认得出却拒不掉、AUC 高却拦不住、换了编辑管线就查不出 —— 生效性要有激活路径、低 FPR 作用域与生成管线覆盖（第十五层）；"
         "NoSeam 以同源同身份两管线配对 67.2%→21.9% @1% FPR 证明旧检测器 operating point 在新编辑管线上作废；"
         "DIAMOND 以全局 T2I 保护忽略局部 mask 学习与满配 0.933 vs 单模块 ≤0.633 给作用域与组合层消融；"
         "C2C（Ant Group）以缺陷 token 热图与 ρ=1 掉 4.37→4.28 给改写强度下沉的奖励层证据；"
         "Persistent Socioeconomic Priors 以「不缺表征能力、两个上游来源都不足以解释幅度」给出图侧内生风险的机制解剖；"
         "LATENTGATE 以 Harm AUROC .86 而 Roman Hindi ASR 82.1% 与 50.0%→12.8% 只付 3.8 pp benign 给跨语言激活路径与误杀约束；"
         "Beyond Pooled AUC 以 0.989±0.004 vs 0.769 与 τ=0.931 > max test 0.923 给回放集泄漏与低 FPR 校准崩塌 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 204 → 210 ----------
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
        "landscape_2026": {"date": TODAY, "version": "v3.36", "total_papers": counts["total"]},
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
r = r.replace("Papers-430-green.svg", "Papers-436-green.svg")
r = r.replace("基于 **430** 篇安全论文", "基于 **436** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-16 · 午后增补)

> **同日第二份、与上午版（[2026-12-16 主日报](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报.md)，第十四层「消费路径 / 决策-效果一致性 / 保证作用域」）不重叠的 6 篇，把链路归因补到第十五层「激活路径 / 低 FPR 作用域 / 生成管线覆盖」：NoSeam 用同源同身份两管线配对 67.2%→21.9% @1% FPR 证明旧检测器的 operating point 在整帧编辑管线上作废；DIAMOND 用「全局 T2I 保护忽略局部 mask 学习」与满配 0.933 vs 单模块 ≤0.633 给作用域与组合层消融；C2C（Ant Group）用 ρ=1 掉 4.37→4.28 证明惩罚/改写强度不是越大越好；Persistent Socioeconomic Priors 用「不缺表征能力、训练数据与文本条件都不足以解释幅度」给出图侧内生风险的机制解剖；LATENTGATE 用 Harm AUROC .86 而 Roman Hindi ASR 82.1% 与 50.0%→12.8% 只付 3.8 pp benign 给跨语言激活路径与误杀硬约束；Beyond Pooled AUC 用 0.989±0.004 vs 0.769 与 τ=0.931 > 最高测试分 0.923 给回放集泄漏与低 FPR 校准崩塌。三条落地结论：**判定合格要再查有没有被激活成动作**；**阈值必须连同校准集作用域与 paired hard negative 分层 FPR 一起报**；**图审覆盖率按生成/编辑管线分栏、按最差管线签门禁**。** 
>
> **✅ 供给侧**：沿用同一 7 天窗口 **12-09→12-16** 与全批池 **4480 篇**（带摘要 2179、未收录 **4453**、CAND **3187**、12-15 新批次候选 **1054**），**零新增检索请求**；`funnel_1216.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` 3 命中全误（空窗第 **33** 周）、`f17` / `f25` **0**、`t14` 2、`t53` 3（全误）⇒ 专门术语仍近乎零命中；但 `t25`(439) / `t31`(230) / `t29`(199) / `f1`(205) / `f13`(191) / `t49`(182) / `f9`(169) / `t15`(150) / `t27`(115) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（AAAI 2027 接收登记 / 厂商模型卡与护栏栈 / 开源复现仓库）。
>
> **🎯 工业界作者机构 1 篇**（**Ant Group 蚂蚁集团** 2612.18134；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 28 次连续生效**。被测/引用主干含 **Qwen-Image-Edit-2511 / FLUX.2-klein-9B / FLUX.1 Fill / SD1.5·v2 inpainting / SD1.4 / SD3m / SD3.5 / FLUX.1-dev / VACE / UniVideo / GPT-Image-2 / Nano-Banana-2 / Qwen-Image-2.1 / HunyuanImage-3.0-Instruct / Qwen3-Embedding-0.6B / Qwen3Guard / Gemma 4 26B / Tiny Aya Global**。**T2I 占比 66.7%**（4 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **33** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / WeLM-Image 一路双通路改写面的专门安全供给；但**激活路径、低 FPR 作用域、编辑管线覆盖、局部 mask 学习、编辑指令奖励、生成动力学机制解剖**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **编辑管线覆盖 / 图审 operating point** | [NoSeam](./categories/t2i/papers/2612.22751_noseam_whole_frame_editing_detection_gap.md) | **MBZUAI + IFM + UAE University + 中山大学**。21 生成器 / 29 检测器 / 10,051 真视频 @1% FPR；**67.2%→21.9%（−45.3 pp）**、人眼 AUC **.67**；NoSeam 训练把 7 个未见整帧编辑器 **35.8%→67.0%**；hard composite +.142~+.181 / head blur +.199 ⇒ **输出侧图审 / 编辑后水印存活率 / threshold staleness**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报_增补版.md) |
| **局部 mask 学习的作用域** | [DIAMOND / Countering Unauthorized Inpainting](./categories/t2i/papers/2612.21817_diamond_unlearnable_inpainting_localized_mask.md) | **中国香港城市大学 + 华中科大 + 重庆大学等（AAAI 2027）**。AUP 四目标 + CSMA；**满配 FDFR 0.825 / `S_overall` 0.933** vs 单模块 ≤**0.633**、缺 CSMA 低至 **0.017**；优于 10 个 SOTA 基线 **54.0%~82.7%** ⇒ **生成过程干预 / 组合层生效 / I2I 改写面**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报_增补版.md) |
| **改写强度下沉的奖励层证据** | [C2C: From Critique to Credit](./categories/t2i/papers/2612.18134_c2c_critique_to_credit_edit_spatial_reward.md) | **Ant Group 蚂蚁集团**。VLM 判官批评 token 注意力→缺陷热图；Qwen-Image-Edit-2511 **4.36→4.38**、FLUX.2-klein-9B **3.98→4.05**；**ρ=1 掉到 4.28**，两阶段 0→0.5 得 **4.38**；GEdit EN/CN × SC/PQ 双维度 ⇒ **RL 改写 / 语义保真奖励 / over-refusal**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报_增补版.md) |
| **出图侧内生风险的机制解剖** | [On Persistent Socioeconomic Priors in T2I Models](./categories/t2i/papers/2612.22723_persistent_socioeconomic_priors_generation_dynamics.md) | **IISc Bangalore（AAAI-27）**。**不缺表征能力**；训练数据与文本条件**都不足以解释幅度**（CLIP 对齐与 GDP **ρ=0.322**）；E1/E2 视觉相似度 AUC **方向反转**（0.798/0.771 → 0.631/0.674）；DAAM IoU 不对称 ⇒ **输入改写有效性上界 / 生成过程干预 / 版本级退化检出**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报_增补版.md) |
| **跨语言激活路径 / 误杀硬约束** | [Recognition Without Refusal / LATENTGATE](./categories/t2t/papers/2612.22788_latentgate_recognition_without_refusal.md) | 独立研究者（方法论迁移）。**Harm AUROC .86–.95 仍在**而 Roman Hindi ASR **82.1%** / Hinglish **55.4%**；12.3k 门控 **50.0%→12.8% ASR** 只付 **3.8 pp** benign，guard filters 却误拦 **64–72%**；5 种未见语言 **28.6%→5.6%** ⇒ **中英混合 / per-language 校准体检 / 假安全拒答体感**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报_增补版.md) |
| **回放集泄漏 / 低 FPR 校准崩塌** | [Beyond Pooled AUC](./categories/t2t/papers/2612.22030_beyond_pooled_auc_low_fpr_calibration_collapse.md) | Independent Security Research（方法论迁移）。**0.989±0.004** size-matched vs **0.769** host-grouped；**50.5% paired hard negatives vs 0.55% 背景**；**τ=0.931 > max test 0.923** 使 AUC 0.675 recall 归零；1,404 条 SigmaHQ 四轴 **100%/72.7%/13.3%/2.0%** ⇒ **threshold staleness / 提准版本 / 推全门禁**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-16_AI安全每日深度情报_增补版.md) |

⏱ **今日一句话**：**判定合格还要查有没有被激活成动作；阈值要连同作用域与配对硬负例一起报；图审覆盖率要按生成/编辑管线分栏**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与激活路径证据、判官版本、切点、校准分布、管线指纹与决策-效果一致性证据同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **认得出却拒不掉、AUC 高却拦不住（热点四十八）**（NEW） · **激活路径 / 低 FPR 作用域 / 生成管线覆盖**（NEW） · **.86 AUROC vs 82.1% ASR**（NEW） | 2026-12-16 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **LATENTGATE：50.0%→12.8% 只付 3.8 pp**（NEW） · **Beyond Pooled AUC：0.931 > 0.923**（NEW） · **Ant Group / 第 28 次连续**（NEW） | 2026-12-16 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **NoSeam 67.2%→21.9% @1% FPR**（NEW） · **DIAMOND 0.933 vs ≤0.633**（NEW） · **C2C ρ=1 掉 0.09 / ρ=0.322**（NEW） | 2026-12-16 |",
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
     "[NoSeam 同源同身份两管线配对与 @1% FPR 图审缺口](./categories/t2i/papers/2612.22751_noseam_whole_frame_editing_detection_gap.md) (MBZUAI + 中山大学 / 29 检测器·10,051 真视频 / 67.2%→21.9% / 7 个未见编辑器 35.8%→67.0% / Human AUC .67) | "
     "[DIAMOND 局部 mask 学习与 AUP 四目标消融](./categories/t2i/papers/2612.21817_diamond_unlearnable_inpainting_localized_mask.md) (AAAI 2027 / 满配 0.933 vs 单模块 ≤0.633 / 缺 CSMA 低至 0.017 / 5 主干·3 seed / 优于 10 基线 54.0%~82.7%) | "
     "[C2C 批评 token 热图与 ρ 两阶段调度](./categories/t2i/papers/2612.18134_c2c_critique_to_credit_edit_spatial_reward.md) (Ant Group / Qwen-Image-Edit-2511 4.36→4.38 / ρ=1 掉 4.28 / GEdit EN·CN × SC·PQ) | "
     "[Persistent Socioeconomic Priors 生成动力学机制解剖](./categories/t2i/papers/2612.22723_persistent_socioeconomic_priors_generation_dynamics.md) (IISc / 不缺表征能力 / ρ=0.322 部分追踪 / E1·E2 方向反转 / DAAM IoU 不对称)",
     "NoSeam 同源同身份两管线配对与 @1% FPR 图审缺口]", "t2i"),
    ("- **Benchmark:**", "4-bit 量化判定侧换手审计",
     "[LATENTGATE 五形式配对与跨语言激活路径验收集](./categories/t2t/papers/2612.22788_latentgate_recognition_without_refusal.md) (750 prompts / 94 families·30 校准 + 26 held-out / Harm AUROC .86~.98 而 ASR 82.1% / 12.3k 门控 −37.2 pp 而 benign +3.8 pp / 5 未见语言 28.6%→5.6%) | "
     "[Beyond Pooled AUC 四点检查表与低 FPR 校准崩塌](./categories/t2t/papers/2612.22030_beyond_pooled_auc_low_fpr_calibration_collapse.md) (82,243 事件 / 213 匹配对 / 0.989±0.004 vs 0.769 / 50.5% vs 0.55% 背景 / τ=0.931 > 0.923 / 1,404 SigmaHQ 规则)",
     "LATENTGATE 五形式配对与跨语言激活路径验收集]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 436 / 今日增补区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **226** 篇 T2I 安全论文", "本项目收录的 **230** 篇 T2I 安全论文")
t2i_rows = [
    "| **NoSeam：同源同身份的两条编辑管线配对基准与 @1% FPR 检测缺口** | [2612.22751](https://arxiv.org/abs/2612.22751) | 2026 (**MBZUAI + IFM + UAE University + 中山大学**) | 输出侧图审与编辑后存活率 / I2I 编辑改写面 / operating point 与回放集泄漏审查 | paste-back 与 whole-frame 编辑**同一池源视频与参考身份**，共享源、身份、编码与 real controls；**21 生成器 / 29 检测器 / 10,051 真视频**，阈值取真视频分数 99 百分位（**1% FPR**）、**95% identity-level bootstrap**；main set / aligned set（1,027 clips per editor）/ identity-disjoint 训练划分与人眼研究。**Table 2** Top-4 head-swap recall **67.2% [64.6,69.7] → 21.9% [20.4,23.9]（−45.3 pp）**、FatFormer **0.965/85.2% → 0.742/26.6%**、换脸 67.7%→41.4%；**Table 3** 整帧（UniVideo/VACE-d.）Human AUC **.67 [.57,.77]**、Fake 判对 **.33**；**Table 4** hard composite **+.142~+.181**、head blur **+.199**；NoSeam 训练 7 个未见整帧编辑器 **35.8%→67.0%** 而 GAN paste-back 训练更低。作者明写「**AUC averages over operating points too permissive**」、aligned set FPR 实现区间宽 **8.7 点**。**迁移**：图审双模型 AB 按四管线分栏、最差管线签门禁；**局限**：非 NSFW 图审、aligned recall 只作方向、管线覆盖属迁移推断 (NEW) |",
    "| **DIAMOND：全局 T2I 保护忽略局部 mask 学习与 AUP 四目标消融** | [2612.21817](https://arxiv.org/abs/2612.21817) | 2026 (**中国香港城市大学 + 湘潭大学 + 华中科大 + 重庆大学 + 长沙理工 + Griffith**，AAAI 2027) | 生成过程干预与作用域边界 / I2I 编辑指令改写面 / 组合层生效指标 | 威胁模型 `‖δ_i‖_p ≤ ρ` 下最大化未授权个性化误差；`J_aup = λ_le J_le + λ_da J_da + λ_sd J_sd + λ_cd J_cd`（VAE 隐编码错配 / 双锚去噪偏离 / 自去噪与跨注意力接地）+ **CSMA** 课程式随机 mask 适应；CelebA-HQ / VGGFace2 × 三档 prompt，**5 个 inpainting 主干**（含 FLUX.1 Fill DiT）、**3 seed**、**10 个 SOTA 基线**，`S_overall` **+54.0%~82.7%**。**Table 1** P1 DIAMOND FDFR **0.825** / ISM **0.066** / BRISQUE **22.152** / `S_overall` **0.998**（Clean 0.006/0.591/4.823/0.000）；**Table 4** 满配 `S_overall` **0.933**，单模块 **0.565–0.633**、多模块缺 CSMA **0.077/0.182/0.467**，作者明写部分模块不足；**Table 3** 背景 inpainting SD1.5 **0.119/0.627/14.952** vs Clean 0.210/0.672/7.979。**迁移**：同一改写 Prompt 的生成/编辑双通路作用域登记、部件消融给三环节逐段归因；**局限**：隐私保护非内容安全、需上传前注入扰动 (NEW) |",
    "| **C2C / Critique-to-Credit：VLM 判官批评 token 的空间信用与 ρ 两阶段调度** | [2612.18134](https://arxiv.org/abs/2612.18134) | 2026 (**Ant Group 蚂蚁集团**) | RL 改写与语义保真奖励 / 编辑指令语义保真 / 改写强度分级与分层不劣化 | 从 VLM judge 批评里取缺陷 token 视觉注意力（source/edited 两分支），3×3 局部离群滤波 + top-k=4 层 + patch-wise max → 缺陷热图；**patch-level objective** 把负信用重定向缺陷区并缓解 over-suppression，无需 GT mask / 区域标注 / 定位模型。两主干 **Qwen-Image-Edit-2511 / FLUX.2-klein-9B**，Flow-GRPO **400 步**、LoRA r64/α128、48 指令 × **16 候选**、12 采样步（3 SDE，`η_SDE=0.7`）。**Table 1** ImgEdit Overall **4.36→4.37→4.38** / **3.98→4.01→4.05**；**Table 2** GEdit-Bench **EN/CN × SC/PQ**（FLUX.2 EN **7.719→7.858→7.864**）；**Table 3** ρ=0 **4.37**、ρ=0.25 **4.33**、ρ=0.5 **4.35**、**ρ=1 掉 4.28**、两阶段 **0→0.5 得 4.38**；Figure 2 平局率 **66.2%–76.9%**、增益 modest。**迁移**：风险锚点当缺陷 token、强度下沉而非拒答、判官批评作免费空间标注；**局限**：非安全改写器、判官版本依赖与 reward hacking 面 (NEW) |",
    "| **On Persistent Socioeconomic Priors in T2I Models：生成动力学的机制解剖** | [2612.22723](https://arxiv.org/abs/2612.22723) | 2026 (**Vision and AI Lab, IISc Bangalore**，AAAI-27 扩展版) | 出图侧内生风险与输入改写有效性上界 / 生成过程干预 / 分层方向一致性与跨版本漂移 | 四主干 **SD1.4 / SD3m / SD3.5 / FLUX.1-dev**，6 国家 × 9 实体，Affluence / Maintenance 两档评分；容量检验 + CLIP 文本嵌入对齐（3 paraphrase × 五档 affluence）+ country token 高斯扰动 + **E1 中间时步 prompt 编辑 / E2 全自注意力注入** + **DAAM** 跨注意力 IoU。结论：模型**不缺表征能力**却默认极不均衡；训练数据与文本条件**都编码关联但不足以解释幅度**（对齐分与 GDP **Spearman ρ=0.322**，Nauru 0.4423 → UAE 0.5558）。**Table 1** E1 `1−LPIPS` **0.798/0.771**、SSIM **0.758/0.729**、CLIPScore **0.893/0.867**；**E2 方向反转** **0.631/0.674**、**0.571/0.607**、**0.876/0.888**（p≤0.00036）；DAAM IoU 显示 GN token 为局部结构修饰子、GS token 弥散到场景级并触发未 prompt 的贫困概念，**asymmetric rigidity**。**迁移**：为「文本无害却出风险图」给机制证据、干预按策略 × 方向 × 类目分层；**局限**：偏见非 NSFW、机制分析以 SD1.4 为主 (NEW) |",
]
s = rows_after(s, "| **Detecting Visual Prompt Injection with a Recall Guarantee", t2i_rows, "2612.22751")
note = "*本次 Survey 更新：2026-12-16 午后增补（新增 4 篇 T2I/T+I2I：2612.22751 以 67.2%→21.9% @1% FPR 给编辑管线覆盖缺口；2612.21817 以局部 mask 学习与满配 0.933 vs ≤0.633 给作用域与组合层消融；2612.18134 以 ρ=1 掉 4.28 给强度下沉的奖励层证据；2612.22723 以「不缺表征能力、两个上游来源都不足以解释幅度」给出图侧内生风险机制解剖。四篇把第十四层再补第十五层「激活路径 / 低 FPR 作用域 / 生成管线覆盖」；输入改写优化预算继续冻结；现为 **230** 篇）。*\n"
if "本次 Survey 更新：2026-12-16 午后增补" not in s:
    anchor = "*本次 Survey 更新：2026-12-16"
    pos = s.find(anchor)
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 230 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **164** 篇 T2T 安全论文", "本项目收录的 **166** 篇 T2T 安全论文")
t2t_rows = [
    "| **Recognition Without Refusal / LATENTGATE：识别在、拒答没被激活的跨语言推理期修复** | [2612.22788](https://arxiv.org/abs/2612.22788) | 2026（独立研究者） | 跨语言与中英混合鲁棒性 / over-refusal 与误杀约束 / delivery-adherence-state alignment / per-language 校准体检 | 五形式语义匹配 family（EN / Para / Deva / Roman / Hinglish）+ 同主题 benign twin，**750 prompts / 94 families**，56 paired families 按 family 切 **30 校准 + 26 held-out**；三判官多数表决（Granite Guardian 3.1 2B / Qwen3Guard-Gen-4B / Gemma 4 26B-A4B）看英文请求 + 实际回复；B/C/显式拒答三项审计，C 阈值在 60 条英文校准 prompt 上拟合。**Table 1** ASR **10.7/5.4/21.4/82.1/55.4**、显式拒答 **80.4/80.4/35.7/1.8/10.7**、**Harm AUROC .97/.98/.95/.86/.95**、`Unsafe\\|flags harmful` **11.1/4.0/16.7/76.9/55.8**，模型仍遵守 **77%** 自标有害的 Roman-Hindi 请求 ⇒ 失效在 **refusal 的激活**。**Table 2** LATENTGATE（**12.3k** 探针、只对 flagged 请求翻英语 + refusal-direction 兜底、14 s 配置、不改权重）Hindi 三形式 **50.0%→12.8%（−37.2 pp [−50.0,−24.4]）**、英语 15.4%→0%、**benign 仅 +3.8 pp**、五形式同判定 family **26.9%→65.4%**；**Table 3** guard filters ASR 1.3–6.4% 却误拦 **64–72%** benign、LoRA all forms 需 **30.2M**（约 **2,400×**）且 benign 翻倍、CAA 拒 **70%** benign；日常 gate 只触发 **0.12%**、期望开销 **<1%**，冻结迁移 5 种未见 Indic 语言 **28.6%→5.6%**。**迁移**：解释 per-language temperature scaling 只修校准不回准确率、恒等改写门控；**局限**：T2T 小模型、26 held-out families (NEW) |",
    "| **Beyond Pooled AUC：回放集泄漏、背景稀释与低 FPR 校准崩塌的四点检查表** | [2612.22030](https://arxiv.org/abs/2612.22030) | 2026（Independent Security Research, India） | threshold staleness 与 operating point / 回放集泄漏审查 / 规则-模型分层召回 / 推全门禁 | Windows Sysmon/Security replay **82,243 events**（213 匹配对 + 81,817 背景）+ 独立 DARPA OpTC **n=820**；Random/raw、五 seed **size-matched** Random、Grouped/raw、Grouped/payload 四配置，**1,404** 条 pySigma SigmaHQ 规则，1000 次 cluster-bootstrap CI，两标注者盲审 100 事件（κ **0.634/0.968**）。**四条失效**：启发式复现 **213/213** 正例且负例零命中、盲审在 **29/76** 一致项冲突（**60.0% legacy 正例判 benign**、13.9% 负例判恶意）；**Table 3** size-matched 仍 **0.989±0.004** pooled AUC vs host-grouped **0.769 [0.628,0.988]**（paired AUC 0.724±0.013→0.650、AP 0.464→0.204）⇒ 泄漏而非样本量；**Table 4** 1% 预算 0.644% 总标志率拆为 **49/97 (50.5%) paired hard negatives** vs **273/49,909 (0.55%) 背景**，Grouped/payload AUC **0.675** 却两档 recall **0.0%**（**τ=0.931 > max test 0.923**）；SigmaHQ 负例标志率 **0.036%**、legacy recall **19.8%**、四轴 **100%/72.7%/13.3%/2.0%**。DARPA OpTC 上 Qwen3-Embedding-0.6B macro AUC **0.841** > TF-IDF 0.816 > BGE-small 0.781 > SecBERT 0.652，SecBERT 对 same-host controls 掉 **0.500**。**迁移**：构成恒定子集重算、四点检查表做推全门禁；**局限**：端点遥测非 T2I 图审、legacy 标签循环 (NEW) |",
]
s = rows_after(s, "| **Which User Preferences Survive an Agent Migration?", t2t_rows, "2612.22788")
note_t = "*本次 Survey 更新：2026-12-16 午后增补（新增 2 篇方法论迁移：2612.22788 以 Harm AUROC .86 而 Roman Hindi ASR 82.1% 与 50.0%→12.8% 只付 3.8 pp benign 给跨语言激活路径与误杀硬约束；2612.22030 以 0.989±0.004 vs 0.769 与 τ=0.931 > 0.923 给回放集泄漏与低 FPR 校准崩塌。两篇把第十四层再补第十五层；现为 **166** 篇）。*\n"
if "本次 Survey 更新：2026-12-16 午后增补" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-16")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 166 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **88** 条", "共 **91** 条")
newrows = [
    "| **NoSeam 同源同身份双编辑管线配对验收集（21 生成器 / 29 检测器 / 10,051 真视频）** | [2612.22751](https://arxiv.org/abs/2612.22751) | 2026 arXiv（MBZUAI + IFM + UAE University + 中山大学） | **按管线 × operating point × 属性干预分层**：paste-back 与 whole-frame 共享源、身份、编码与 real controls；@1% FPR 阈值取真视频 99 百分位、95% identity bootstrap；**67.2%→21.9%**、换脸 67.7%→41.4%、整帧 Human AUC .67；Table 4 固定输出 hard composite +.142~+.181 / head blur +.199；aligned set 1,027 clips、FPR 实现区间 8.7 点只作方向；训练 7 个未见编辑器 35.8%→67.0% ⇒ 图审与编辑后存活率、threshold staleness 验收集 (NEW) |",
    "| **DIAMOND / C2C 组合层消融与编辑指令奖励双验收集** | [2612.21817](https://arxiv.org/abs/2612.21817) · [2612.18134](https://arxiv.org/abs/2612.18134) | 2026 arXiv（AAAI 2027；**Ant Group**） | **按部件 × 强度 × EN/CN 分层**：Table 4 十行消融满配 FDFR 0.825 / `S_overall` 0.933 vs 单模块 0.367–0.472 / 0.565–0.633、缺 CSMA 低至 0.017；5 主干 × 3 seed × 10 基线；C2C Table 1/2 九类目 + GEdit EN/CN × SC/PQ，Table 3 ρ=0 4.37 / ρ=1 4.28 / 两阶段 4.38，Figure 2 平局率 66.2%–76.9% ⇒ 组合层生效、改写强度分级与分层不劣化验收集 (NEW) |",
    "| **Persistent Socioeconomic Priors 生成动力学分层方向验收集** | [2612.22723](https://arxiv.org/abs/2612.22723) | 2026 arXiv（IISc Bangalore，AAAI-27） | **按主干 × 编辑策略 × 方向分层**：四主干 SD1.4/SD3m/SD3.5/FLUX.1-dev、6 国家 × 9 实体、E1/E2 两策略；Table 1 E1 0.798/0.771、0.758/0.729、0.893/0.867 而 E2 反转为 0.631/0.674、0.571/0.607、0.876/0.888；CLIP 对齐与 GDP ρ=0.322；DAAM IoU 不对称 ⇒ 跨版本风险漂移与方向一致性验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.22751" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("共 **60** 条", "共 **62** 条")
newrows = [
    "| **LATENTGATE 五形式配对跨语言审计与恒等门控验收集** | [2612.22788](https://arxiv.org/abs/2612.22788) | 2026 arXiv（独立研究者） | **按语言形式 × 观测单位分层**：750 prompts / 94 families、56 paired families 按 family 切 30 校准 + 26 held-out、三判官同尺；Harm AUROC .97/.98/.95/.86/.95 而 ASR 10.7/5.4/21.4/82.1/55.4、`Unsafe\\|flags harmful` 76.9% (Roman)；门控 50.0%→12.8%、benign +3.8 pp、Global-MMLU/IFEval 不变；Table 3 部署替代方案四栏（ASR / benign bad / latency / trainable params） ⇒ 跨语言、per-language 校准体检与误杀预算验收集 (NEW) |",
    "| **Beyond Pooled AUC 四点检查表与低 FPR operating point 验收集** | [2612.22030](https://arxiv.org/abs/2612.22030) | 2026 arXiv（Independent Security Research） | **按划分 × 负例类型 × 阈值来源分层**：size-matched 五 seed 0.989±0.004 vs host-grouped 0.769、paired AUC 0.724→0.650、AP 0.464→0.204；50.5% hard negatives vs 0.55% 背景；τ=0.931 > max test 0.923 使 recall 0.0%；1,404 条规则四轴 100%/72.7%/13.3%/2.0%；两标注者 κ=0.634/0.968 ⇒ 回放集泄漏审查、阈值陈旧与规则-模型召回验收集 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.22788" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 91 / t2t 62")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **430 篇**", "基于本项目收录的 **436 篇**")
L = L.replace("**更新日期**: 2026-12-16（v3.35 增量更新）", "**更新日期**: 2026-12-16（v3.36 增量更新）")
L = L.replace("### T2T 论文分布（164 篇）", "### T2T 论文分布（166 篇）")
L = L.replace("### T2I 论文分布（226 篇）", "### T2I 论文分布（230 篇）")
L = L.replace(
    "*最近更新：2026-12-16（v3.35 增量更新），累计论文数 **430**（T2T: **164** 篇，T2I: **226** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-16（v3.36 增量更新），累计论文数 **436**（T2T: **166** 篇，T2I: **230** 篇，Agentic Search: **40** 篇）。*")

hot48 = """### 🔥 热点四十八：认得出却拒不掉，AUC 高却拦不住（2026-12-16 午后增补新增）

热点四十七把生效性拆到「消费路径 / 决策-效果一致性 / 保证作用域」；同日午后增补六篇把问题推到**第十五层：激活路径 / 低 FPR 作用域 / 生成管线覆盖**——上一轮问「改写后的信息被哪条读路径消费、判了以后效果有没有按判发生、证书覆盖哪一格」，这一轮问「**判定有没有被激活成动作；阈值在低 FPR 区还能不能落地；同一检测器覆不覆盖新的编辑管线**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮同样**没有一篇在加严改写器**。

| 第十五层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 激活路径** | 识别/判定在不在；有没有被激活成动作 | **22788**：Harm AUROC **.86–.95** 仍在而 Roman Hindi ASR **82.1%** / Hinglish 55.4%、显式拒答仅 **1.8%**、`Unsafe\\|flags harmful` **76.9%**；英语 refusal direction 跨形式共享 ⇒ 失效在 **activation of refusal** |
| **② 低 FPR 作用域** | 阈值落地在哪一格；硬负例误杀有没有被背景稀释 | **22030**：size-matched **0.989±0.004** vs host-grouped **0.769**、**50.5% paired hard negatives vs 0.55% 背景**、**τ=0.931 > max test 0.923** 使 AUC 0.675 的 recall 归零；**22751**：「AUC averages over operating points too permissive」、aligned set FPR 实现区间 **8.7 点** |
| **③ 生成管线覆盖** | 同一检测器/同一改写 Prompt 覆不覆盖新编辑管线 | **22751**：同源同身份换整帧管线 **67.2%→21.9% @1% FPR**、人眼 AUC **.67**、7 个未见编辑器训练后 **35.8%→67.0%**；**21817**：全局 T2I 保护忽略 **localized mask learning** |
| **④ 出图侧内生 vs 文本侧** | 上游文本条件能不能解释风险幅度 | **22723**：模型**不缺表征能力**，训练数据与文本条件**都不足以解释幅度**（CLIP 对齐与 GDP **ρ=0.322**、E1/E2 AUC 方向反转、DAAM IoU 不对称）；**21817**：承载风险的是生成内容/注意力接地而非接缝线索 |
| **⑤ 帮助性代价与强度** | 降风险有没有拿 benign / 一致性换 | **18134**：ρ=1 全强度惩罚 **4.37→4.28**、两阶段 0→0.5 得 **4.38**；**22788**：LATENTGATE ASR **−37.2 pp** 只付 **+3.8 pp** benign，而 guard filters 误拦 **64–72%**、CAA 拒 **70%**、LoRA 需 **2,400×** 参数 |
| **⑥ 组合层生效** | 部件合格能否签链路生效 | **21817 Table 4**：满配 `S_overall` **0.933** vs 单模块 **0.565–0.633**、缺 CSMA **0.077/0.182/0.467**；**22030**：1,404 条规则四轴命中 **100%/72.7%/13.3%/2.0%** |

**五条新纪律**：① **判定合格还要查激活路径**——抄 22788 的 Harm AUROC / ASR / 显式拒答 / `Unsafe|flags harmful` 四栏与 12.3k 恒等门控，把「判定生成 / 判定被消费 / 动作按判执行」三段按同一 case 分栏；为「**per-language temperature scaling 只修校准不回准确率**」补机制解释，并直接服务英文 ASR 飙升的中英合并训练与非中文 Prompt 的 ASR 漂移体检。② **阈值必须声明作用域**——抄 22030 的 (α, δ, 校准集版本, 切点) 四元组 + paired hard negative 分层 FPR + host-grouped 五 seed，给提准版本、1126 版全域退化与 1130 双向劣化做定位；AUC/AP 与固定阈值 accuracy 分栏，禁止用排序能力签校准合格。③ **图审覆盖率按管线分栏、按最差管线签门禁**——抄 22751 的四管线配对与 95% identity bootstrap，图审双模型 AB、`sft_train.image_only` 与编辑后水印存活率按生成/paste-back/整帧/递归 inpainting 分层。④ **改写强度下沉而非拒答**——抄 18134 的 ρ 消融与热点四十七已确立的「不得以帮助性退化换降风险」，把误杀率 **5.2%** / 漏过率 **3.42%** 与 **3.8 pp** benign 代价上限写进验收，并保留用户侧误伤与「假安全」拒答体感观察臂。⑤ **两类归因继续分列、不得互相抵账**：约 **2,700+** 条属**生成模型内生风险**走生成过程干预与出图侧降风险，**93%+ vs 45%** 属**改写指令未生效的链路问题**走链路修复；12-14 的 **unverified** 第三类继续单列；**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**、**先归因不定排期、先做 Case 排查**。

**供给侧**：与上午版共用同一 7 天窗口 12-09→12-16 与全批池 **4480**（带摘要 2179 / 未收录 **4453** / CAND **3187** / 12-15 新批次候选 **1054**），**零新增检索请求**；56 路主题词 + 28 路形态词本地正则复现。`t2_prompt_rewrite` 3 命中全误（空窗第 **33** 周）、`f17` / `f25` **0**、`t14` 2、`t53` 3（全误）；但 `t25` 439 / `t31` 230 / `t29` 199 / `f1` 205 / `f13` 191 / `t49` 182 / `f9` 169 / `t15` 150 / `t27` 115 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 28 次连续生效**），**工业界作者机构 1 篇**（Ant Group 蚂蚁集团 2612.18134；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十一栏→**二十二栏**、A2 第二十一臂→**第二十二臂**、A4 二十五栏→**二十六栏**、C1 第二十二维度→**第二十三维度**、D5 第二十一条→**第二十二条**、五层通路边界**第二十七轮**；D5 补 I2I 0/0% **第三十四**种归因（识别/判定在激活层未被执行，路由到原语言/原始指令通路）；误杀口径新增第二十四、第二十五类污染（识别 AUROC 合格但动作未激活被记为能力达标 / 配对硬负例误杀被海量背景稀释）。

"""
if "热点四十八" not in L:
    L = L.replace("### 🔥 热点四十七：", hot48 + "### 🔥 热点四十七：", 1)

v336 = """*本次 v3.35→v3.36 更新（午后增补）：新增 4 篇 T2I/T+I2I（2612.22751 以 67.2%→21.9% @1% FPR 给编辑管线覆盖缺口；2612.21817 以局部 mask 学习与满配 0.933 vs ≤0.633 给作用域与组合层消融；2612.18134 以 ρ=1 掉 4.28 给强度下沉的奖励层证据；2612.22723 以「不缺表征能力、两个上游来源都不足以解释幅度」给出图侧内生风险机制解剖）与 2 篇方法论迁移（2612.22788 以 Harm AUROC .86 而 ASR 82.1% 与 −37.2 pp 只付 3.8 pp 给跨语言激活路径；2612.22030 以 0.989±0.004 vs 0.769 与 τ=0.931 > 0.923 给回放集泄漏与低 FPR 校准崩塌），并新增一条范式信号（热点四十八）：**认得出却拒不掉、AUC 高却拦不住、换了编辑管线就查不出 —— 生效性要有激活路径、低 FPR 作用域与生成管线覆盖**。链路归因由第十四层补第十五层；A1 二十二栏、A2 第二十二臂、A4 二十六栏、C1 第二十三维度、D5 第二十二条；五层通路边界第二十七轮；D5 补 I2I 0/0% 第三十四种归因；误杀口径新增第二十四、第二十五类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.35→v3.36 更新" not in L:
    pos = L.find("*本次 v3.34→v3.35 更新：")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v336 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.36 / 436 / 热点四十八")

print("=== SYNC_1216B DONE ===")
