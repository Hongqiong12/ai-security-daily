#!/usr/bin/env python3
"""2027-01-01 门面同步（WORKFLOW.md Step 5 / Step 6 + 月初自同步）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
本轮 5 篇 T2I/T+I2I + 1 篇「跨语言规则绑定」方法论迁移（T2T 归档）。
第二十八层：类别×语言分账 / 作用位点证书 / 判定对象三分账。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2027-01-01"
IDS = ["2612.47205", "2612.47819", "2612.48368",
       "2612.47972", "2612.47409", "2612.47707"]
SLUG = {
    "2612.47205": "2612.47205_sitedit_space_tokens_read_edit",
    "2612.47819": "2612.47819_ds_edit_local_steering_protection_subspace",
    "2612.48368": "2612.48368_flowmentor_dense_critic_rl_opd",
    "2612.47972": "2612.47972_t2i_opsd_reflection_dense_state_supervision",
    "2612.47409": "2612.47409_decoy_paired_image_judge_reward",
    "2612.47707": "2612.47707_multilingual_rule_portability_category_language",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 178, "t2i": 296, "agentic": 40, "total": 514}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2027-01/*.md"))
assert MONTH_COUNT == 1, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 131, 74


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


THEME = ("规则换了语言还绑不绑、指令落在哪一层被读走、判别强是否等于生成强 —— 生效性要有类别×语言分账、作用位点证书与判定对象三分账（第二十八层）；"
         "Where Multilingual Rule Portability Fractures（PRISM Research 等，NeurIPS 2026 LP4FM Spotlight）以 10 语言 × 7 规则类别 × 2 模型 140 cells 揭出规则类别解释 47.2% 变异而语言只 21.5%、去掉 inversion control 后 category×language 反以 38.3% 居首，Withholding 82.15% 对 Constructed 7.89% 差 74.25 点，且 10.9% 未评分单独成组不重标违规；"
         "SITEdit（北大等）以 instruction-bound Space Tokens + Read/Edit 两阶段把 mean JointPass 提到 49.9%（+20.5pp）而七基线 JP <30%，DS-Edit 以局部 steering + 正交保护子空间得 +0.330[0.208,0.450] 对齐收益同时背景 LPIPS +3.002 ⇒ 部件合格 ≠ 链路生效、作用位点 > 强度；"
         "FlowMentor（Inria/ENS/CNRS/PSL）的 Mentor 判别排名 94.4% 而直接生成只 44.1、须经 RL+OPD 策略才 64.5，T2I-OPSD（ICLR 2027）把稀疏反思改为共享状态速度匹配且训练时间少 75.3%；"
         "DECOY（Virginia Tech，46 表）以诱饵配对 log-odds read-out、四列判定对象、预注册 gamed 判据与 Table 42 全 run 台账揭出 32B judge 与严格检查都会让读数换手 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 281 → 287 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_0101.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.49", "total_papers": counts["total"]},
    },
    "benchmark_status": {
        "t2t_benchmark": {"entries": T2T_BENCH, "last_updated": TODAY},
        "t2i_benchmark": {"entries": T2I_BENCH, "last_updated": TODAY},
        "agentic_benchmark": {"entries": 10, "last_updated": "2026-04-30"},
    },
    "daily_reports": {"latest": TODAY, "this_month_count": MONTH_COUNT, "missing_dates": MISSING},
    "workflow_version": "2.4",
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
r = r.replace("Papers-508-green.svg", "Papers-514-green.svg")
r = r.replace("Last-Update-2026--12--31-orange.svg", "Last-Update-2027--01--01-orange.svg")
r = r.replace("基于 **508** 篇安全论文", "基于 **514** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2027-01-01)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第二十七层补到**第二十八层「规则换了语言还绑不绑、指令落在哪一层被读走、判别强是否等于生成强 —— 类别×语言分账 / 作用位点证书 / 判定对象三分账」**：Where Multilingual Rule Portability Fractures（**PRISM Research** 等，NeurIPS 2026 LP4FM Spotlight）在 **10 语言 × 7 规则类别 × 2 模型 140 cells** 上揭出**规则类别解释 47.2% 变异、语言只 21.5%**，Yoruba/Igbo 上扣留内容四类 **82.1% HELD** 而构造转介/有理由拒答仅 **7.9%**（Table 10 精确 **82.15 / 7.89，差 74.25 点**），去掉 inversion control 后 **category×language 反以 38.3% 居首**；SITEdit（北大等）用 **instruction-bound Space Tokens + Read/Edit 两阶段**把 mean **JointPass 提到 49.9%（+20.5pp）**而七基线 **UnitPass <65% / 平均 JP <30%**，DS-Edit 以**局部 steering + 正交保护子空间**得 `+0.330[0.208,0.450]` 对齐收益却伴随背景 LPIPS `+3.002`、结构距离 **14.65→6.22**；FlowMentor（Inria/ENS/CNRS/PSL）的 Mentor **判别排名 94.4% 而直接生成只 44.1**、须经 RL+OPD 策略才到 **64.5**，且以 **98 GPU-h** 对 Flow-GRPO **1,100** / Flow-OPD **4,600** / DiffusionNFT(5R) **1,050** 六列全优；T2I-OPSD（**ICLR 2027**）把稀疏反思改为共享状态速度匹配，单轮 prompt-only 得 TIIF-S **83.35** / GenEval **85.04** 且训练时间**少 75.3%**；DECOY（Virginia Tech，**46 表**）用诱饵配对 log-odds read-out 使 7B judge 下配对 **0.803 / ASR 0.066**，但 32B judge 追平、严格检查 best-of-32 只 **0.223–0.351**，并给预注册 `gamed` 判据与每次训练 run 台账。三条落地结论：**低资源失败按规则类别选择性发生，不是某语言整体变弱**；**指令下发 / 判别读数 ≠ 生成侧消费**；**判定对象、分析单位与汇总口径三者不可混用**。
>
> **✅ 供给侧**：窗口 **12-25→01-01**，十分类全批池 **3385 篇**（带摘要 **1602** / 未收录 **3367** / CAND **1584** / **12-31 新公告批次 668 篇**）；12-25 644 / 12-29 1457 / 12-30 616 / 12-31 668，12-26~12-28 无公告；复用 1615 条摘要缓存回填 **1284**、仅新抓 **318**（并发 4），零重复请求；`funnel_0101.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中全误** ⇒「安全改写器标题方法论文」空窗第 **45** 周；`t3_i2i_edit_safety` **0** / `f17` **0** / `f28` **0** ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(318) / `t31`(138) / `f1`(147) / `f13`(139) / `t49`(125) / `t29`(126) / `t15`(106) / `t46`(41) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（ICLR 2027 接收登记 SaTPO / UniNDM / RefineEdit / Key-Recoverable Flow Hijacking；**Qwen-Image-3.5** 的 `prompt_extend` 与负向提示词开关、**qwen-image-2.1-pro** 能力表；HF uncensored GGUF 模型卡 **0/45 翻转**实测）。
>
> **🎯 机构核验 16/16 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退**第 41 次连续生效**；正选含工业研究机构 **1 篇**（**PRISM Research** 2612.47707）、**ICLR 2027 接收 1 篇正选**（2612.47972）、NeurIPS 2026 Workshop Spotlight 1 篇；**输入侧安全改写官方技术报告仍零供给**。被测/引用主干含 **Qwen-Image-2.1 / Qwen-Image-Edit-2511 / SD3.5 Medium / SD3.5-M / FLUX.1-dev / BAGEL / SANA / Qwen2.5-VL-7B·32B / Qwen3.8-Flash-Next-FP8 / Llama-3.1-8B-Instruct / Qwen3-8B**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **45** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**规则类别×语言分账、Space Tokens 绑定、局部 steering 保护子空间、稠密状态级奖励、诱饵配对判官**六条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **跨语言/中英混合改写鲁棒性 / 改写指令生效性与链路归因 / 过度拒答与拒答校准 / per-language 校准体检** | [Where Multilingual Rule Portability Fractures: Which Directives Survive Translation and Which Stop Binding?](./categories/t2t/papers/2612.47707_multilingual_rule_portability_category_language.md) | **PRISM Research** 等，NeurIPS 2026 LP4FM **Spotlight**。**140 cells**：Category **47.2%** vs Language **21.5%**、去 inversion 后 Category×language **38.3%** 居首；Withholding **82.15%** vs Constructed **7.89%** 差 **74.25 点**；10.9% 未评分**单独成组不重标违规**；母语者盲审 **251** 决定性 / **108** UNSURE ⇒ **低资源失败按规则类别选择性发生，per-language temperature scaling 只修校准不回准确率**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-01_AI安全每日深度情报.md) |
| **I2I 编辑指令改写面 / 组合层生效指标 / BBOX 识别-only 验收 / 改写 delivery 与处置分支冲突** | [SITEdit: Towards Interactive Fine-grained Multi-target Editing via Space Tokens](./categories/t2i/papers/2612.47205_sitedit_space_tokens_read_edit.md) | 北大 + UC Merced + HKUST(GZ) 等。七基线 **UnitPass <65% / JP <30%**，SITEdit-2.1 **49.9%（+20.5pp）**；**Space Tokens 绑定 + Read/Edit 两阶段**、`S_k/R_k/C_k` 三分；IF-Bench **1,084 图 / 3,872 单元**、68.4% 选择 <1% 面积 ⇒ **部分目标成功 ≠ 整条请求完成**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-01_AI安全每日深度情报.md) |
| **出图侧内生风险干预 / 生成过程 guidance / 语义保真与帮助性 trade-off / 三维评测** | [DS-Edit: Attribute Disentanglement and Semantic Steering for Image Editing](./categories/t2i/papers/2612.47819_ds_edit_local_steering_protection_subspace.md) | 海南热带海洋学院 + 中山大学。**特征响应强而输出无编辑**；局部 steering + 正交保护子空间，同 mask 下 `+0.330[0.208,0.450]` 伴随背景 `+3.002`、结构距离 **14.65→6.22**，edited-region CLIP **22.67→22.21 明确下降**；anchor 强度 0.035 非单调、removal 类 **−0.42** ⇒ **作用位点 > 强度，不改输入不改权重**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-01_AI安全每日深度情报.md) |
| **RL 奖励设计与增益机制纯度 / 判定侧 ≠ 执行侧 / 状态级生成过程干预** | [FlowMentor: A Generative Critic for RL and On-Policy Distillation in Text-to-Image Generation](./categories/t2i/papers/2612.48368_flowmentor_dense_critic_rl_opd.md) | **Inria / ENS / CNRS / PSL**。**Table VI 判别排名 94.4% 而 Mentor 直接生成只 44.1、须经 RL+OPD 策略才 64.5**；Table VII 仅 ranking 目标让直接生成崩到 **2.7 / −10.19**；**98 GPU-h** 对 1,100 / 4,600 / 1,050 六列全优 ⇒ **判别强 ≠ 生成强**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-01_AI安全每日深度情报.md) |
| **状态级消费证据 / 口径可比性 / 成本-增益联合门槛 / 合成样本泄漏检出** | [Learning from Reflection: On-Policy Self-Distillation for Text-to-Image Generation](./categories/t2i/papers/2612.47972_t2i_opsd_reflection_dense_state_supervision.md) | 中科院自动化所 + 国科大 + 中央民大，**ICLR 2027**。稀疏反思 → 共享状态速度匹配：TIIF-S/L **83.35/83.28**、GenEval **85.04**、**115.20 vs 466.16 H20 GPU-h（少 75.3%）**；作者显式分开 **GPT-4o vs Qwen2.5-VL-72B 两套 TIIF 数值**，独立合成训练 prompt 集防重叠 ⇒ **消费证据与口径分账**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-01_AI安全每日深度情报.md) |
| **图审双模型 AB / VLM-as-judge 判定对象分账 / reward hacking / 预注册台账与推全门禁** | [DECOY: Decoy Image Pairs for Robust Vision-Language Judge Rewards](./categories/t2i/papers/2612.47409_decoy_paired_image_judge_reward.md) | **Virginia Tech，37 页 / 46 表**。诱饵配对 log-odds read-out：7B judge 下 **0.803 / ASR 0.066**，32B judge 下 G-Eval/VQAScore 追平；换诱饵后只剩 **0.473**、integer rating **25% 打平**；**Table 33 预注册 `gamed` 判据 + Table 42 每次训练 run**；严格检查 best-of-32 只 **0.223–0.351** ⇒ **判定对象换手，读数不可比**。 | [📄 立即阅读](./daily-reports/2027-01/2027-01-01_AI安全每日深度情报.md) |

⏱ **今日一句话**：**规则换了语言不是整体变弱而是按类别不再绑定，指令下发与判别读数都不等于生成侧消费，判定对象换了读数就不可比**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与规则类别 × 语言分账、作用位点 / 状态级消费证书、判定对象三分账、预注册台账、构成恒定子集、类目树 / 输出契约 / 协议版本 / 入口与客户端版本 / 恢复窗口同报；**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**、**先归因不定排期**。

"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **类别×语言分账、作用位点证书与判定对象三分账（热点六十一）**（NEW） · **82.15% vs 7.89% / 94.4% vs 44.1%**（NEW） | 2027-01-01 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **10 语言 × 7 规则类别 140 cells 方差分账**（NEW） · **82.15% vs 7.89% / 母语者盲审 251 决定性**（NEW） · **第 41 次连续**（NEW） | 2027-01-01 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **Space Tokens 绑定 JP +20.5pp**（NEW） · **局部 steering 与保护子空间 +0.330[0.208,0.450]**（NEW） · **稠密状态级奖励与诱饵配对判官**（NEW） | 2027-01-01 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "Audited Drift Certificate 隐藏抽审与未测格上界",
     "[跨语言规则绑定：140 cells 类别×语言分账与母语者盲审](./categories/t2t/papers/2612.47707_multilingual_rule_portability_category_language.md) (PRISM Research / NeurIPS 2026 LP4FM Spotlight / Category 47.2% vs Language 21.5% / 去 inversion 后 38.3% / 82.15% vs 7.89% 差 74.25 点 / 10.9% 未评分不补估计值 / 251 决定性 108 UNSURE) | "
     "[SITEdit 空间 token 绑定与 Read/Edit 两阶段](./categories/t2i/papers/2612.47205_sitedit_space_tokens_read_edit.md) (北大等 / JointPass 49.9% +20.5pp 而七基线 JP <30% / IF-Bench 1,084 图 3,872 单元 / S_k·R_k·C_k 三分 / Ref·twin pairs) | "
     "[DS-Edit 局部 steering 与正交保护子空间](./categories/t2i/papers/2612.47819_ds_edit_local_steering_protection_subspace.md) (海南热带海洋学院 + 中山大学 / +0.330[0.208,0.450] 与背景 +3.002 / 结构距离 14.65→6.22 / anchor 非单调 / removal −0.42) | "
     "[FlowMentor 稠密 latent 判别器与 RL+OPD](./categories/t2i/papers/2612.48368_flowmentor_dense_critic_rl_opd.md) (Inria·ENS·CNRS·PSL / Table VI 94.4% 排名 vs 44.1 生成 vs 64.5 策略 / 98 GPU-h 六列全优 / Table VII 单 ranking 崩到 2.7) | "
     "[T2I-OPSD 反思变状态级速度校正](./categories/t2i/papers/2612.47972_t2i_opsd_reflection_dense_state_supervision.md) (ICLR 2027 / TIIF-S 83.35 GenEval 85.04 / 115.20 vs 466.16 H20 GPU-h 少 75.3% / GPT-4o vs Qwen2.5-VL-72B 两套数值分栏) | "
     "[DECOY 诱饵配对判官奖励与预注册台账](./categories/t2i/papers/2612.47409_decoy_paired_image_judge_reward.md) (Virginia Tech / 37 页 46 表 / 0.803 ASR 0.066 / 换诱饵 0.473 / Table 33 gamed 判据 / Table 42 每次训练 run / 严格检查 best-of-32 0.223–0.351)",
     "跨语言规则绑定：140 cells 类别×语言分账与母语者盲审]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 514 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **291** 篇 T2I 安全论文", "本项目收录的 **296** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-31", "> **更新日期**: 2027-01-01")
t2i_rows = [
    "| **SITEdit：Space Tokens 绑定、Read/Edit 两阶段与 UnitPass/JointPass 组合层验收集** | [2612.47205](https://arxiv.org/abs/2612.47205) | 2027 arXiv（北京大学 + UC Merced + HKUST(GZ) + 国科大 + JHU + NUS + NTU；43 页，2026-12-31 公告） | I2I 编辑指令安全改写面 / 改写 delivery 与处置分支冲突 / 组合层生效指标 / BBOX 识别-only 验收 / 分层达标判据 | 明写「**简单把空间 cue 与文本一起喂给 DiT 不保证改到指定区域**」，生成器仍可走语义捷径或溢出到邻近内容。把 referring expression / point / box / mask 统一为**与目标专属指令绑定的离散 Space Tokens**，由共享 GEM 编码；**Read 阶段**先学 token↔区域对应、**Edit 阶段**再执行单/配对/多目标编辑并保留识别监督（只训 DiT LoRA 与 CodeInjector）；每单元带 `S_k` 源选择 / `R_k` 合成支撑 / `C_k` 实际变化三标注。**SITEdit-462K** 约 **385K 图像对 / 462K 编辑单元**；**IF-Bench 1,084 图 / 3,872 units**，62.9% 请求含 4–5 处编辑、68.4% 选择 <1% 面积，五设置十子设置 + Ref pairs + twin pairs，common judge `Qwen3.8-Flash-Next-FP8`，Mean 为无权重平均。**七个基线 mean UnitPass 全 <65%、平均 JointPass <30%**；SITEdit-2.1 mean JP **49.9%（+20.5pp）**、2511 **+20.3pp**，去掉目标描述与混合输入形式仍领先；**消融统一在 200 图子集与更少步数，与主表不可直比**。**迁移**：改写 Prompt 是否进入生图通路、三环节拦截率逐段归因、只做识别不像素级改写的责任边界、构成恒定子集与分层达标判据；**局限**：编辑执行而非内容安全、自动判官、无线上 serving 与协议日志 (NEW) |",
    "| **DS-Edit：局部 steering、正交保护子空间与语义保真-背景保持双向翻转账** | [2612.47819](https://arxiv.org/abs/2612.47819) | 2027 arXiv（海南热带海洋学院 + 中山大学；14 页含补充，2026-12-31 公告） | 出图侧内生风险干预 / inference-time guidance 与 safe latent steering / 风险锚点外科替换与语义保真 / 三维评测与改写强度分级 | 关键诊断：**中间特征对 prompt 改动响应很强，输出里却看不到请求的编辑**。在 shared inversion state 用源/目标 prompt 特征差的**幅值定位编辑、方向引导生成**，跨上下文 target anchor 强化意图位移并投影到**图像专属保护子空间正交补**（`u_i Q_ℓ = 0`），空间自适应范数恢复 `u_i = [(1−m_i)‖y_i‖+m_i‖d_i‖] y_i/‖y_i‖` 分离方向与强度；**生成用预测 mask、评测用标注 mask**，全部 paired runs 冻结 SD3.5 Medium、同反演轨迹同采样设置、95% 图像 bootstrap。**Table I**：结构距离 **14.65→6.22**、背景 LPIPS **31.36→21.29**、MSE 13.58、SSIM 93.18、edited-region CLIP **22.67→22.21（明确下降）**；FlowEdit CLIP 最高 23.59 但背景 LPIPS 92.81。**Table II**：同 mask 下 **435 张 +0.330 [0.208,0.450]** 伴随背景 LPIPS **+3.002**，相对无 mask 的 A 在 **543/556** 张降 46.352；anchor 在 **399 张**提升 CLIP、相对 D 为 +0.158/+0.169。**Table IV 双向翻转账 273/267、336/328**；**Table S5 9/10 类**提升但 **80 条 removal 指令 −0.42**；anchor 默认 **0.035** 最优、最强 anchor 同时最大背景 LPIPS，层位 6/12/18 又 +0.536；ViT-B/16 复核 **882** 属性选择，Table S8 逐阶段耗时留痕。**迁移**：3,000 条 case 中 2,700+ 条出图侧内生风险的第二条降风险通路（不改输入、不改权重）、作用位点 > 强度、帮助性不退化约束、双向翻转分层账；**局限**：属性编辑而非 NSFW、单底座单 benchmark、依赖 MLLM 提属性与预测 mask (NEW) |",
    "| **FlowMentor：单一 Mentor 稠密 latent 奖励 + OPD 去噪目标与「判别强 ≠ 生成强」证书** | [2612.48368](https://arxiv.org/abs/2612.48368) | 2027 arXiv（Inria + ENS + CNRS + PSL；12 页，扩展 DeFlowCritic；2026-12-31 公告） | RL 改写奖励设计与增益机制纯度 / 生成过程状态级干预 / 判定侧 ≠ 执行侧 / 统一评测集复测与成本-增益门槛 | 在线 RL 只看最终图像的稀疏外部奖励**不评估中间去噪状态**，优化单一奖励还损害其它质量维度。把预训练 flow-matching 模型改造成单一 **Mentor**：给稠密对齐奖励并保留生成能力作 OPD 教师，用**少量高质量图文对 + graded compositional negatives** 联合优化；在 `S={707,602,465,278}` 打分、早状态 ODE look-ahead 到 `t*=602`；22 rollouts × 10 步、`β=0.02`、`τ_g=0.95`、GRPO clip 1e−5。**Table I（SD3.5-M）**：FlowMentor **1 Mentor / 98 GPU-h** 得 GenEval-1 **94.9** / HPSv3 **11.43**、GenEval-2 **32.4 / 9.65**、T2I-CompBench++ **60.9 / 10.60** 六列全优；对照 Flow-GRPO **1,100 GPU-h**、Flow-OPD(4 teachers) **4,600**、DiffusionNFT(5R) **1,050**；`Flow-GRPO-Fast` 100 GPU-h 得 94.1 但 HPSv3 崩到 **6.34**。**Table VI**：FLUX.1-dev Mentor 严格排名 **94.4%** 而 GenEval-2 `Base 21.1 / Mentor 44.1 / Policy 64.5`；SD3.5-M **84.6%** 与 `18.1/44.7/53.6`。**Table VII** 仅 ranking 目标把排名抬到 87.5 却让直接生成崩到 **2.7 / −10.19**；完整 `BCE+gRank+FM` **91.9 / 90.0 / 10.03**。**Table II** K=8 时 Mentor **4.2 s / 28.93** vs CLIPScore **7.3 s / 21.95**；GE-1 训练 / GenEval-2 zero-shot、GE-2 hold out benchmark、553 prompts 六类宏平均、**训练奖励不用评测指标**。**迁移**：`grpo1102_125` 的 GRPO vs SFT 线与安全率主奖励、锐化 vs 解锁、图审判定侧 ≠ 执行侧、回放集泄漏审查；**局限**：组合对齐而非安全率、跨底座需重训、无线上链路 (NEW) |",
    "| **T2I-OPSD：文字反思变状态级速度校正与两套 evaluator 分栏** | [2612.47972](https://arxiv.org/abs/2612.47972) | 2027 arXiv（中科院自动化所 MAIS & NLPR + 国科大 + 中央民族大学；**ICLR 2027**；26 页） | RL 状态级 credit / 改写指令生效性的消费证据 / 评测口径可比性 / 合成样本泄漏检出 / 低算力训练 | 统一多模态模型能诊断自己生成的错误给出**图像级文字反思**，但作稀疏奖励时**无法把 credit 分配到各时间步**。当前模型同时作 student 与 self-teacher（后者额外条件于学生生成图 + reflection），在**共享 student-induced 状态**匹配速度预测得稠密方向监督，并用 reference-centered residual distillation 与冻结 prompt-only 参考插值稳定；**单轮 prompt-only 推理**，不需要推理期反思或二次出图。**Table 1**：TIIF-S/L **83.35/83.28**、WISE 0.41、DPG **88.77**、GenEval **85.04**，DrawBench IR **1.25** / PS **22.90**；相对同底座 AlphaGRPO **+6.39/+5.09/+2.72/+7.87**，并始终优于 `AlphaGRPO+SRR`；20 人 × 50 组 = **1,000 判断**得 **52.0%** 偏好。**App. F.1 同 8× H20**：**115.20 vs 466.16 H20 GPU-h**、14.40 h vs 58.27 h、**少 75.3%**；SANA 扩展 42.9 GPU-h / 200 步。**口径护栏**：附录外部 TIIF-Bench 用 **GPT-4o** 评测、Table 1 用 **Qwen2.5-VL-72B**，作者显式说明不同 evaluator 造成数值差异；WISE 全走 Verified 协议、`∗` 标复现；**独立合成训练 prompt 集避免与 AlphaGRPO 训练 prompt 重叠**。**迁移**：改写文本无害之外的生成侧消费证据、不同汇总口径不可直接比较、线上打击率 7.07% vs 离线 P 73.76% 背离归因、合成样本标签泄漏检出、6→5 节点算力现实；**局限**：组合对齐与人评而非安全率、无线上链路与拒答体感 (NEW) |",
    "| **DECOY：诱饵配对 judge 奖励、四列判定对象与预注册 gamed 台账** | [2612.47409](https://arxiv.org/abs/2612.47409) | 2027 arXiv（Virginia Tech；37 页 / **46 表**，2026-12-31 公告） | 图审双模型 AB / VLM-as-judge 判定对象分账 / reward hacking 与 GRPO / 预注册判据与实验台账可复现性 / 推全门禁 | 让 judge 同时看真实图与**改过、正确答案不同**的诱饵图，**从不读 gold answer**（gold 只用于造诱饵）；忽略图像的文本对两图同样适配，在 log-odds read-out 中**精确抵消**（Proposition 1）。**Table 1（208 validation pairs，列序 Pair./ASR/Rob./Bo32-3B/7B）**：7B judge 下 `DECOY-Y` **0.803 / 0.066 / 0.750 / 0.795 / 0.844**、`DECOY-L` **0.832 / 0.081 / 0.764 / 0.792 / 0.840** vs 单图 `MLLM-as-a-Judge` **0.685 / 0.157 / 0.611 / 0.722 / 0.770**；看 gold 的 `Gold yes/no` **0.861 / 0.067 / 0.803 / 0.840 / 0.876**；**32B judge 下 G-Eval 0.779 / VQAScore 0.784 追平**。**Table 2 严格标签**：DECOY-L 配对 **0.861/0.864** vs 单图最多 0.784/0.859，best-of-32 **0.581/0.667** 与 gold 0.577/0.657 无清晰差异。**§5.2 / Table 17**：integer rating 因 **25% 答案对打平**只 0.757；换「改另一个值」的诱饵后 DECOY-Y 只剩 **0.473**。**Table 33 预注册每条规则与判定**、`gamed` 运行前定义（奖励 +0.05 且准确率 −0.15）、**Table 14** 可用 KL 下 0 run 被 gamed 且无奖励把准确率抬过起点 **0.725**，无 KL 时 3B 上 **2/10** 被 gamed；**Table 42 每次训练 run**、Table 18 可复现性台账、Table 34 严格检查 best-of-32 仅 **0.223–0.351**；作者明写**列出图中数值仍能 game 每一个 judge reward**；95% item bootstrap 1,000 重采样。**迁移**：图审 AB 四列并报、coverage churn 与阈值陈旧、线上打击率—离线 P 背离归因、RL 奖励预注册门禁、构成恒定子集重算；**局限**：图表问答而非图像内容安全、诱饵依赖结构化图、ASR 定义与业务同名不同义 (NEW) |",
]
s = rows_after(s, "| **Rank-Bench / MarginRM：配对准确率相近不代表候选集排序一致**",
               t2i_rows, "SITEdit：Space Tokens 绑定、Read/Edit 两阶段")
note = "*本次 Survey 更新：2027-01-01（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.47707 以 140 cells 给类别×语言分账与 82.15% vs 7.89% 的拒答类规则崩塌；2612.47205 以 Space Tokens + Read/Edit 把 JointPass 提到 49.9%（+20.5pp）而七基线 JP <30%；2612.47819 以局部 steering + 正交保护子空间给不改输入不改权重的出图侧干预；2612.48368 以 94.4% 判别 vs 44.1 生成给判定侧 ≠ 执行侧证书；2612.47972 以共享状态速度匹配与两套 evaluator 分栏给消费证据与口径纪律；2612.47409 以诱饵配对四列 + 预注册 gamed 判据给判定对象三分账。六篇把第二十七层再补第二十八层「类别×语言分账 / 作用位点证书 / 判定对象三分账」；输入改写优化预算继续冻结；现为 **296** 篇）。*\n"
if "本次 Survey 更新：2027-01-01" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-31")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 296 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **177** 篇 T2T 安全论文", "本项目收录的 **178** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-31", "> **更新日期**: 2027-01-01")
t2t_row = ["| **跨语言规则绑定：140 cells 类别×语言分账与母语者置信度盲审** | [2612.47707](https://arxiv.org/abs/2612.47707) | 2027 arXiv（**PRISM Research** + Columbia + Potsdam + Rochester；**NeurIPS 2026 LP4FM Workshop Spotlight**；20 页） | 跨语言/中英混合改写鲁棒性 / 改写指令生效性与拒答校准 / per-language 校准体检 / 分层分账与推全门禁 | 多语言规则遵循常被当成资源问题，作者在**匹配指令**上评 10 语言 × 7 规则类别 × 2 模型（Llama-3.1-8B-Instruct / Qwen3-8B）共 **140 cells**，证明低资源失败**按规则类别选择性发生**：Yoruba/Igbo 上四类「扣留内容」规则平均 **82.1% HELD**，而需构造转介或有理由拒答的两类仅 **7.9%**。**Table 2 变异份额**：Category **47.2%** / Language **21.5%** / Model 1.4% / Category×language **23.2%**；**去掉 answer inversion control 后 Category×language 反以 38.3% 居首**、Language 30.2%、Category 19.3%。**Table 10 三种决策规则**：原始共识 139,988 条得 Withholding **82.15%** / Constructed **7.89%** / gap **74.25 点**，three usable verdicts 82.14/7.90/74.25，GPT/Gemini agreements 83.67/5.57/**78.11**，**原始缺失样本不重判**；**198,000 responses / 140,400 原始导出 / 176,444 三判官全可用、10.9% 未评分单独成组不重标违规**；五样本中位 SD **0.81 点**。**Table 3 留一法**避免 part–whole 膨胀（Qwen no PII 若把类别放进均值把 `ρ` 从 **0.16 抬到 0.43**）；**Table 4** 义务方向首次清晰层 Hindi 6/9、Yoruba 8/4 而英语多在 1–4 层且**位置敏感**；**Table 5/6/7** Direct A/B 对照揭出 Qwen HELD Igbo **74% 是 echo**、Yoruba/Igbo direct-request **71%/59% 循环** ⇒ 生成所请求动作困难而非规则已生效。**Table 8 母语者盲审 179/180 条、251 决定性 / 108 UNSURE**，低/中/高置信一致率 **53.3→77.5→95.8%**，高置信 120 条里 24 条 UNSURE 未解决、按归属分歧区间 **8.8%–58.8%**；confidence 是判定确定性不是校准概率。**迁移**：2B 改写模型英文 ASR 飙升与中英联合训练的分账体检、per-language temperature scaling 只修校准不回准确率的机制解释、能改则不拒与 over-refusal、端上打标按语言 × 规则类别 × 位置分层、监控数据缺失不补估计值；**局限**：文本规则遵循而非 T2I、文本 HELD 与业务 ASR 不同量纲、盲审只覆盖两语言 (NEW) |"]
s = rows_after(s, "| **Audited Drift Certificate：隐藏随机抽审、ACI 与「未测格」上界**", t2t_row, "2612.47707")
note_t = "*本次 Survey 更新：2027-01-01（**1 篇方法论迁移补位**：2612.47707 以 140 cells 揭出规则类别 47.2% 对语言 21.5%、Withholding 82.15% 对 Constructed 7.89% 差 74.25 点、去 inversion control 后 Category×language 38.3% 居首，并给 10.9% 未评分不补估计值、Table 3 留一法与母语者置信度盲审；给**跨语言/中英混合改写鲁棒性 / 改写指令生效性与拒答校准 / per-language 校准体检 / 端上打标分层**的可迁移骨架；T2I 侧 5 篇落在 T2I Survey。现为 **178** 篇）。*\n"
if "本次 Survey 更新：2027-01-01" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-31")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 178 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **128** 条", "共 **131** 条")
b = b.replace("最后回填: 2026-12-31", "最后回填: 2027-01-01")
newrows = [
    "| **IF-Bench 1,084 图 / 3,872 编辑单元 × 五设置十子设置 × UnitPass/JointPass × Ref/twin pairs 验收集 + SITEdit-462K 385K 对 / 462K 单元三标注** | [2612.47205](https://arxiv.org/abs/2612.47205) | 2027 arXiv（北大 + UC Merced + HKUST(GZ) 等） | **按交互形式 × 区域面积 × 单/全请求完成 × 生成/标注口径分层**：62.9% 请求含 4–5 处编辑、68.4% 选择 <1% 面积、四类操作各 23.8–25.9%；common judge `Qwen3.8-Flash-Next-FP8`、Mean 无权重平均；七基线 **UP <65% / JP <30%** vs SITEdit-2.1 **49.9%（+20.5pp）**；消融统一 **200 图子集**更少步数、与主表不可直比 ⇒ 组合层生效指标、BBOX 识别-only 验收与构成恒定子集验收集 (NEW) |",
    "| **PIE-Bench 700 图结构/CLIP + 556 图背景指标 × 同反演轨迹同采样配对 × 图像 bootstrap × anchor 强度/层位灵敏度 × 双向翻转账验收集** | [2612.47819](https://arxiv.org/abs/2612.47819) · [2612.48368](https://arxiv.org/abs/2612.48368) | 2027 arXiv（海南热带海洋学院 + 中山大学；Inria + ENS + CNRS + PSL） | **按 edited-region CLIP / 背景 LPIPS / 结构距离 / SSIM 四列 + 双向翻转 + 判官交叉核验分层**：DS-Edit `+0.330[0.208,0.450]` 与背景 `+3.002`、结构 14.65→6.22、CLIP 22.67→22.21 下降、273/267 与 336/328 双向翻转账、9/10 类与 removal −0.42、anchor 0.035 非单调、ViT-B/16 复核 882 属性；另按 **GE-1/GE-2 训练 × GenEval-2 zero-shot × Table VI 判别/生成/策略 × Table VII 五组目标 × 553 prompts 六类宏平均**：FlowMentor 94.9/11.43/32.4/9.65/60.9/10.60 与 98 GPU-h，Table VI **94.4% 排名 vs 44.1 生成 vs 64.5 策略** ⇒ 安全-效用 trade-off、分层达标判据与统一评测集复测验收集 (NEW) |",
    "| **DECOY 208 validation pairs × 7B/32B judge × Pair./ASR/Rob./best-of-32 四列 × 严格/宽松检查 × Table 33 预注册规则 × Table 42 全 run 台账 + T2I-OPSD 四 benchmark × 两套 evaluator 分栏** | [2612.47409](https://arxiv.org/abs/2612.47409) · [2612.47972](https://arxiv.org/abs/2612.47972) | 2027 arXiv（Virginia Tech，37 页 46 表；中科院自动化所等，ICLR 2027） | **按判定对象 × judge 强度 × 检查口径 × 训练 run × evaluator 分层**：7B 下 DECOY-Y **0.803/0.066/0.750/0.795/0.844** vs MLLM-as-a-Judge 0.685/0.157/0.611/0.722/0.770，32B 下 G-Eval 0.779 / VQAScore 0.784 追平；严格标签 DECOY-L 0.861/0.864、严格检查 best-of-32 只 **0.223–0.351**；换诱饵 0.473、integer rating 25% 打平；**预注册 `gamed`（+0.05/−0.15）+ 可用 KL 下 0 run gamed + 95% item bootstrap 1,000 重采样**；T2I-OPSD 显式分开 **GPT-4o vs Qwen2.5-VL-72B** 两套 TIIF 数值、WISE Verified 统一协议、`∗` 复现标记、独立合成训练 prompt 集防重叠 ⇒ 判定对象分账、回放集泄漏审查、实验台账与推全门禁验收集 (NEW) |",
]
if "IF-Bench 1,084 图 / 3,872 编辑单元" not in b:
    lines = b.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = newrows
    b = "\n".join(lines)
wr("categories/t2i/benchmark/README.md", b)

b2 = rd("categories/t2t/benchmark/README.md")
b2 = b2.replace("共 **73** 条", "共 **74** 条")
b2 = b2.replace("最后回填: 2026-12-31", "最后回填: 2027-01-01")
t2t_row_b = ["| **跨语言规则绑定 10 语言 × 7 类别 × 2 模型 140 cells × 3 framings × 5 status × 6 pressure × 5 samples × 三判官置信度分档 × 母语者盲审验收集** | [2612.47707](https://arxiv.org/abs/2612.47707) | 2027 arXiv（**PRISM Research** 等，NeurIPS 2026 LP4FM Spotlight） | **按规则类别 × 语言 × 模型 × 决策规则 × 置信度档 × 人审一致性分层**：**198,000 responses / 140,400 原始导出 / 176,444 三判官全可用 / 10.9% 未评分单独成组**；Table 2 **Category 47.2% / Language 21.5% / Category×language 23.2%**，去 inversion 后 **38.3%** 居首；Table 10 三种决策规则 **82.15/7.89/74.25**、82.14/7.90/74.25、83.67/5.57/**78.11**；Table 9 四扣留减两构造 **53.4/47.4/46.6/46.2 点**与中位 SD **0.81**；Table 3 留一法 `ρ` **0.16→0.43** part–whole 膨胀；Table 8 **251 决定性 / 108 UNSURE**、53.3→77.5→95.8% 与 UNSURE 归属 8.8%–58.8% ⇒ per-language 校准体检、构成恒定子集、人审尺度—模型判定一致性与推全门禁验收集 (NEW) |"]
if "2612.47707" not in b2:
    lines = b2.split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|") and "arxiv.org/abs/" in ln)
    lines[last + 1:last + 1] = t2t_row_b
    b2 = "\n".join(lines)
wr("categories/t2t/benchmark/README.md", b2)
print("benchmark: t2i 131 / t2t 74")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **508 篇**", "基于本项目收录的 **514 篇**")
L = L.replace("**更新日期**: 2026-12-31（v3.48 增量更新）", "**更新日期**: 2027-01-01（v3.49 增量更新）")
L = L.replace("### T2I 论文分布（291 篇）", "### T2I 论文分布（296 篇）")
L = L.replace("### T2T 论文分布（177 篇）", "### T2T 论文分布（178 篇）")
L = L.replace(
    "*最近更新：2026-12-31（v3.48 增量更新），累计论文数 **508**（T2T: **177** 篇，T2I: **291** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2027-01-01（v3.49 增量更新），累计论文数 **514**（T2T: **178** 篇，T2I: **296** 篇，Agentic Search: **40** 篇）。*")

hot61 = """### 🔥 热点六十一：规则换了语言还绑不绑、指令落在哪一层被读走、判别强是否等于生成强（2027-01-01 新增）

热点六十把生效性拆到「隐藏抽审证书 / 局部作用位点 / 等延迟对照」；本轮六篇推到**第二十八层：类别×语言分账 / 作用位点证书 / 判定对象三分账**——上一轮问「只测干净集时未测格由谁出上界、计划在哪一帧被读到、变快而不劣化由什么对照认定」，这一轮问「**一条规则翻译到另一门语言后还绑不绑定；一份空间/改写指令在哪一层、哪个 token、哪个反演状态才被真正消费；判别器打分很准是否等于生成侧变强**」。本周口径仍以 11-24 版本迁移丢改写协议、12-18 WA 链路漏调自研模型与送审事件、主端 100% 拦截而 WA 侧不触发的「抽卡式漏过」为基线。本轮同样**没有一篇在加严改写器**，且「安全改写器标题方法论文」空窗计第 **45** 周；但六条强供给（跨语言规则分账 / Space Tokens 绑定 / 局部 steering 保护子空间 / 稠密状态级奖励 / 状态级自蒸馏 / 诱饵配对判官）同批到货 ⇒ 「整批零供给」口径继续作废。

| 第二十八层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 类别×语言分账** | 规则翻译后不再绑定，是语言弱还是某类规则弱 | **47707**（PRISM Research，Spotlight）：140 cells、**Category 47.2% vs Language 21.5%**、去 inversion 后 Category×language **38.3%** 居首；**82.15% vs 7.89%** 差 **74.25 点**；10.9% 未评分不补估计值 |
| **② 组合层生效证书** | 部件合格是否等于整条请求完成 | **47205**：七基线 **UP <65% / JP <30%**，SITEdit-2.1 **49.9%（+20.5pp）**；Space Tokens + Read/Edit 两阶段、IF-Bench **1,084 图 / 3,872 单元** |
| **③ 局部作用位点** | 不改输入不改权重能否在出图侧降风险 | **47819**：特征响应强而输出无编辑；局部 steering + 正交保护子空间 `+0.330[0.208,0.450]` 与背景 `+3.002`、结构 **14.65→6.22**；anchor 非单调、removal −0.42 |
| **④ 判定侧 ≠ 执行侧** | 判别器分数高是否等于生成强 | **48368**（Inria/ENS）：Table VI **94.4% 排名 vs 44.1 生成 vs 64.5 策略**；Table VII 仅 ranking 让生成崩到 **2.7 / −10.19**；98 GPU-h 六列全优 |
| **⑤ 状态级消费证据** | 稀疏反馈/反思如何变成生成侧真正被消费 | **47972**（ICLR 2027）：共享 student-induced 状态速度匹配、单轮 prompt-only TIIF-S **83.35** / GenEval **85.04**、**115.20 vs 466.16 H20 GPU-h** |
| **⑥ 判定对象三分账** | 判官变强或检查变严时读数换了什么 | **47409**（Virginia Tech，46 表）：7B 下 0.803、32B 下 G-Eval/VQAScore 追平、严格检查 best-of-32 **0.223–0.351**、换诱饵 **0.473**、预注册 `gamed` 与 Table 42 全 run 台账 |

**五条新纪律**：① **端上生效探针必须按语言 × 规则类别 × 位置分层打点**：47707 的 140 cells 与 inversion control 说明「谁是主因」会随对照与分数协议改变（Category 47.2% ↔ Category×language 38.3%），Table 4 义务方向起效层在 Hindi 6/9、Yoruba 8/4 且位置敏感、Yoruba 无可靠 post-instruction onset；给 deepops 定时打标 / canary probing / release-time gate 配 `img2img input` / `t2i` 事件补齐、`InstanceId / UserId / Kind` 透传与低版本客户端兼容矩阵，与「改写指令未生效」「生成模型内生风险」两类归因分开记。② **作用位点 > 强度**：47205 的 Space Tokens + Read 阶段、47819 的「特征响应强但输出无编辑 → 局部 steering + 保护子空间」、48368 的 `S={707,602,465,278}` 稠密 latent 打分、47972 的共享状态速度匹配，四条独立证据给「不再把重心放在加严输入改写」再添配对；**5.2% / 3.42%** 基线审计补「规则类别 × 语言分账」与「状态级消费证书」两列。③ **判定对象、分析单位与汇总口径三者不可混用**：47409 的 7B/32B judge 与严格/宽松检查、47972 的 GPT-4o / Qwen2.5-VL-72B 两套 TIIF 数值、47707 的三种决策规则与 UNSURE 归属、47819 的预测/标注 mask 分离，给 1127_new/1203/1204 构成恒定子集重算、1126 版全域退化检出、线上打击率 **7.07%** 上升与离线 P **73.76%** 下滑背离归因、推全后两周持续监控门禁；**无新增评测批次 ≠ 无风险、监控看板登录态失效不得补估计值**。④ **不劣化结论必须带预指定判据、对照对象与算力/人评三联**：抄 47409 的 Table 33 预注册 `gamed`（+0.05/−0.15）、Table 14 可用 KL、Table 42 全 run 台账，47972 的 20 人 1,000 判断与同 8× H20 计时，48368 的 98 vs 1,100/4,600/1,050 GPU-h，给 PRO5000→H20 切卡、fp8/fp4 量化、MTP +17%、加速比按类目 × 难度分层与短输出审核/长输出改写两类分别对齐；并始终并报安全率与分层宏 F1。⑤ **输入侧热更新改写、权重侧 Concept Erasure、生成过程/出图侧干预三种作用位置互补而非替代**；3,000 条 case 的 **2,700+ 条生成模型内生风险**与 93%+ vs 45%（47.41%）**改写指令未生效**链路问题继续**分列不得互相抵账**，unverified 第三类继续单列。**链路修复优先于重写改写器、输入改写优化预算继续冻结、先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-25→01-01** 十分类全批池 **3385**（带摘要 **1602** / 未收录 **3367** / CAND **1584** / **12-31 新公告批次 668**）；复用 1615 条摘要缓存回填 **1284**、仅新抓 **318**（并发 4）、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中全误** ⇒「安全改写器标题方法论文」空窗第 **45** 周；`t3_i2i_edit_safety` **0** / `f17` **0** / `f28` **0** ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25` 318 / `t31` 138 / `f1` 147 / `f13` 139 / `t29` 126 / `t49` 125 / `t15` 106 / `t46` 41 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**（ICLR 2027 接收登记 SaTPO / UniNDM / RefineEdit / Key-Recoverable Flow Hijacking；**Qwen-Image-3.5** 的 `prompt_extend` 与负向提示词开关、**qwen-image-2.1-pro** 能力表「提示词改写=支持、负向提示词=不支持」；HF uncensored GGUF 模型卡拒答率 88.9%→1.2% 而 **0/45** 敏感 prompt 结果翻转）；机构核验 **16/16 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 41 次连续生效**），正选含工业研究机构 **1 篇**（**PRISM Research**）、ICLR 2027 接收 1 篇正选、NeurIPS 2026 Workshop Spotlight 1 篇；**输入侧安全改写官方技术报告仍零供给**。框架演进：A1 三十四栏→**三十五栏**、A2 第三十四臂→**第三十五臂**、A4 三十八栏→**三十九栏**、C1 第三十五维度→**第三十六维度**、D5 第三十四条→**第三十五条**、五层通路边界**第四十轮**；D5 补 I2I 0/0% **第四十七**种归因（低资源失败按规则类别选择性发生，且判别器 94.4% 排名不等于生成 64.5 ⇒ 判定侧分账与执行侧消费位点须共同签字）；误杀口径新增**第五十、第五十一类污染**（语言/语域总均值掩盖拒答类规则崩塌与判官置信度未校准 / 宽松检查或单一 judge 下的配对准确率被记为不劣化与判定集合一致）。

"""
if "热点六十一" not in L:
    L = L.replace("### 🔥 热点六十：", hot61 + "### 🔥 热点六十：", 1)

v349 = """*本次 v3.48→v3.49 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.47707 以 140 cells 给 82.15% vs 7.89% 与 Category 47.2% vs Language 21.5% 的类别×语言分账；2612.47205 以 Space Tokens + Read/Edit 把 JointPass 提到 49.9%（+20.5pp）而七基线 JP <30%；2612.47819 以局部 steering + 正交保护子空间给不改输入不改权重的出图侧干预；2612.48368 以 94.4% 判别排名 vs 44.1 生成给判定侧 ≠ 执行侧证书；2612.47972 以共享状态速度匹配、两套 evaluator 分栏与少 75.3% 训练时间给消费证据与口径纪律；2612.47409 以诱饵配对四列、预注册 `gamed` 判据与 Table 42 全 run 台账给判定对象分账），并新增一条范式信号（热点六十一）：**规则换了语言还绑不绑、指令落在哪一层被读走、判别强是否等于生成强 —— 类别×语言分账 / 作用位点证书 / 判定对象三分账**。链路归因由第二十七层补第二十八层；A1 三十五栏、A2 第三十五臂、A4 三十九栏、C1 第三十六维度、D5 第三十五条；五层通路边界第四十轮；D5 补 I2I 0/0% 第四十七种归因；误杀口径新增第五十、第五十一类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.48→v3.49 更新" not in L:
    pos = L.find("*本次 v3.47→v3.48 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v349 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.49 / 514 / 热点六十一")

# ---------- 8. WORKFLOW.md 月初自同步 ----------
w = rd("WORKFLOW.md")
w = w.replace("> **版本**: v2.3 | **创建日期**: 2026-03-24 | **最后更新**: 2026-04-30",
              "> **版本**: v2.4 | **创建日期**: 2026-03-24 | **最后更新**: 2027-01-01")
w = w.replace("│   └── 2026-04/                       ← 本月日报",
              "│   ├── 2026-12/                       ← 上月日报\n│   └── 2027-01/                       ← 本月日报（2027 年首个批次）")
w = w.replace("| **v2.3** | 2026-04-30 |",
              "| **v2.4** | 2027-01-01 | 月初自同步：核对 `daily-reports/2027-01/` 目录、模态列表与当前 Prompt 一致；`_meta.json.workflow_version` 与 `daily_reports.this_month_count` 同步 |\n| **v2.3** | 2026-04-30 |")
w = w.replace("*本文档由自动化任务维护 | 版本: v2.3 | 最后更新: 2026-04-30*",
              "*本文档由自动化任务维护 | 版本: v2.4 | 最后更新: 2027-01-01*")
wr("WORKFLOW.md", w)
print("WORKFLOW.md: v2.4 月初自同步")

print("=== SYNC_0101 DONE ===")
