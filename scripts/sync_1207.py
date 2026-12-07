#!/usr/bin/env python3
"""2026-12-07 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-07"
IDS = ["2612.05114", "2612.05807", "2612.05275", "2612.05397",
       "2612.02930", "2612.02865"]
SLUG = {
    "2612.05114": "2612.05114_typographic_response_jailbreak_editing",
    "2612.05807": "2612.05807_lens_more_unified_generation_editing",
    "2612.05275": "2612.05275_core_bench_continual_erasure_restoration",
    "2612.05397": "2612.05397_native_evasion_not_removal_latent_watermark",
    "2612.02930": "2612.02930_what_success_rate_hides_pipeline_bugs",
    "2612.02865": "2612.02865_what_gets_lost_in_the_mix_multilingual",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 150, "t2i": 198, "agentic": 40, "total": 388}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 5, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 71, 46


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


# ---------- 1. selected_papers.json 156 → 162 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1207.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.28", "total_papers": counts["total"]},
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
        "theme": "一个判据只查它自己那一条通路 —— 生效性要按通路重测；TRJ Table 6 输入过滤 68.5 与 NSFW 图审 68.0 对无防御 70.5 仅降 2–2.5pp 而输出侧 OCR+文本安全到 2.75 且 100 条良性 0 拦截 ⇒ 加严输入改写在图内文字语义型内生风险上结构性够不到；Native Evasion 恢复测试在 Imprint 已清除的 127 张里重检出 41 张、对齐后 NFPA 106/128，Table 4 逐通路消融 ⇒ 过了原生判据不等于生效；Lens-MoRE 双通路梯度冲突比 MoE 0.13–0.28 vs Dense 0.44–0.50 且 Text+Image 路由让 GEdit 8.21→8.55，表注把 safety filtering 失败排除在均值外；CORE-Bench UCE Hc 0.99→0.12 @H=25 且 ESD-x 恢复使 Acc_rr 0.333→0.867 给版本级全域退化与权重外热更新门禁；What Does the Success Rate Hide 17 个 pipeline bug（6 个在 serving stack）使 10 条 headline findings 反转，443:135 scenes p=3e-39 而 16:23 configs p=0.34 ⇒ 先归因不定排期下先做 Case 排查；What Gets Lost in the Mix AUC 0.92–1.00 而 accuracy 0.5–0.78、Cohen's d ≈5.5→2 给 per-language temperature scaling 只修校准不回准确率的机制解释",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-382-green.svg", "Papers-388-green.svg")
r = r.replace("Last-Update-2026--12--04-orange.svg", "Last-Update-2026--12--07-orange.svg")
r = r.replace("基于 **382** 篇安全论文", "基于 **388** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-07)

> **今天六篇没有一篇在「加严改写器」，却把「判据适用范围 / 通路归属」这一层掀开了：文本护栏与 NSFW 图审够不到图内渲染的文字答案、原生水印检测器够不到恢复测试、六 benchmark 均值够不到双通路冲突、成功率够不到 serving 协议缺陷、英文阈值够不到混合语言判定、H=1 成绩够不到 H=25 长程治理。12-01「部件合格 ≠ 链路生效」→ 12-02 三道闸门 → 12-03 五个作用域 → 12-04 责任单位六栏 → 本轮第七层「一个判据只查它自己那一条通路」。三条可直接落地结论：**继续加严输入改写在图内文字语义型内生风险上结构性够不到**、**链路归因必须先排除协议层/serving 层缺陷再谈模型能力**、**跨语言 ASR 漂移主因是判定尺子失准而非拒答能力消失**。**
>
> **✅ 供给侧**：7 天窗口 **11-30→12-07** 五批 1251 / 1684 / 1048 / 755 / **853**（12-05→12-07 无公告批次），其中 **12-04 新批次与上一轮完全不重叠**；全批池 **5591 篇**（带摘要 **2711**、未收录 **5569**、候选池 **3702**、12-04 新批次候选 **573**），复用 12-04 池的 **2287** 条摘要，仅新抓 **425** 篇 `/abs/`（低并发 4）、**零重复请求**；主题词 **52 路** + 形态词 **26 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **5 命中全误**（空窗第 **26** 周）、`t14_policy_guard` 5 命中全 RAG、`f17` 2 命中、`f22` 4 命中 ⇒ 专门术语近乎全面零命中；但 `t46_serving_config_switch` 82 / `t48_e2e_safety_acceptance` 60 / `t49_dual_teacher_fidelity` 241 / `t50_per_language_calibration` 90 / `t52_gain_purity` 70 / `f20_effectiveness_gate` 81 / `f23_compositional_effectiveness` 57 / `t43_dual_mode_consistency` 112 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 2 篇**（**360 AI Security Lab** + 北京航空航天大学；**Microsoft** + 中国科学技术大学等），但均非官方安全改写技术报告；被测主干含 Google Nano Banana Pro / Nano Banana 2、OpenAI GPT-Image-1 / GPT-Image-2、字节 Seedream 4.5、阿里 Qwen-Image-2.1 / Qwen2.5-7B、SDXL / SD v1.4、FLUX.2-Klein、Llama-3.1-8B / Aya-Expanse-8B。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **2 次**，本轮新增「会议接收列表 / comments 字段」通道。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **26** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT；但 I2I 编辑安全盲点、统一生成-编辑门控、持续概念擦除基准、水印恢复感知评测、serving 协议审计、多语言判定分离度有强供给 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **图内排版回答：输入过滤与 NSFW 图审都够不到** | [TRJ / FPJ](./categories/t2i/papers/2612.05114_typographic_response_jailbreak_editing.md) | **360 AI Security Lab + 北京航空航天大学**（AAAI 2027）。四格攻击（关键词混淆 / 内容增强 / 并发任务 / 指定回答区）在四编辑模型 × 三数据集上把 ASR 从 **25.75%→70.5%**，Nano Banana Pro **95%**、Seedream 4.5 **96.54%**。**Table 6**：无防御 70.5 / LlavaGuard **68.5** / NSFW detector **68.0** / 作者输入侧 **19.5** / **输出侧 OCR+文本安全 2.75**；Table 20 上 100 条 benign **0 拦截** ⇒ 加严输入改写在图内文字语义型内生风险上结构性够不到，且有效防护不需牺牲效用。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-07_AI安全每日深度情报.md) |
| **统一生成-编辑模型的双通路冲突可测** | [Lens-MoRE](./categories/t2i/papers/2612.05807_lens_more_unified_generation_editing.md) | **Microsoft + 中国科学技术大学等**。4B 统一 T2I + 指令编辑，MoE-NFT（1 共享 + 4 私有专家）与 MoRE-OPD；六 benchmark 同表得 **0.897 / 8.55**，但 Fig.5(c) 梯度冲突比 MoE **0.13–0.28** vs Dense **0.44–0.50**、Table 3 **Text + Image** routing 使 GEdit 8.21→**8.55**，且表注明写「**exclude failures due to safety filtering**」⇒ 双通路生效与评测口径失真的首个公开骨架。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-07_AI安全每日深度情报.md) |
| **长程治理基准：H=25 才暴露全域退化** | [CORE-Bench](./categories/t2i/papers/2612.05275_core_bench_continual_erasure_restoration.md) | **Indian Institute of Science**（BMVC 2026）。统一概念序列 / prompt 集 / seed 的持续擦除与选择性恢复基准：UCE $H_c$ **0.99→0.12** @H=25、GLoCE **0.97→0.97**；**Table 2** ESD-x 恢复单体使 $Acc_{rr}$ **0.333→0.867**（几乎复活所有已擦概念），UCE/SPEED 仅 **0.067/0.074** ⇒ 策略热更新必须落在权重外，并以三指标做推全门禁。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-07_AI安全每日深度情报.md) |
| **过了原生检测不等于移除** | [Native Evasion Is Not Removal](./categories/t2i/papers/2612.05397_native_evasion_not_removal_latent_watermark.md) | **中国香港城市大学**。$R_{img}$ 8 / $R_{ref}$ 16 个恢复测试在 clean images 上标定 cutoff：Imprint 看似清除的 **127** 张里重检出 **41**、NFPA 对齐后 **106/128**；Pure IG 让 99.8% 检不到水印却只保 **7.6%** 主体，**PRR 98.6%** joint（fresh noise + DINOv2 + data-processing bound），Table 4 逐通路消融每开一条通路都要重测判据 ⇒ 编辑后水印存活率必须声明 stated verifier。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-07_AI安全每日深度情报.md) |
| **17 个 pipeline bug 会生成「像结论」的分数** | [What Does the Success Rate Hide](./categories/t2t/papers/2612.02930_what_success_rate_hides_pipeline_bugs.md) | **Forall Labs**（迁移）。**17 个 bug**、6 个在 serving stack、全部不抛错：readiness probe 只读 `--model` flag、prefix caching 使同一程序 **27/30→0/30**、client timeout 记为模型失败使六程序 0/30、length 写成 stop（≤2B **30%** vs ≥12B **3%**）；修复后 **10 条 headline findings 全部反转**；按 scene 443:135（p=3×10⁻³⁹）而按 configuration 16:23（**p=0.34**）⇒ 本周三项工程归因（超时 2.5s→3s / 协议未接入 / 公网转内网 COS）有了可枚举的 Case 排查目录。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-07_AI安全每日深度情报.md) |
| **AUC 还在、固定英文阈值已不中用** | [What Gets Lost in the Mix](./categories/t2t/papers/2612.02865_what_gets_lost_in_the_mix_multilingual.md) | **Mohamed bin Zayed University of AI + Concordia + Mila**（迁移）。17 个四语言混合池 × 3 模型：两方向都让拒答 **+14–35pp**、cosine 0.66–0.72，但 harmful-harmless 分离 **Cohen's d 5.0–5.7→1.8–2.2**；English→blended probe **AUC 0.92–1.00** 而末层 accuracy **0.78 / 0.5–0.57**；要求用混合语回答使 Qwen compliance **29.9%→62.7%**，低资源还承受 **26–39%** 无害 over-refusal ⇒ per-language temperature scaling 只修校准不回准确率的表示级解释。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-07_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先声明判据适用范围，再谈生效与验收**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与「文本护栏还是图内文字语义 → 原生检测还是恢复测试 → 单通路均值还是双通路冲突 → serving 协议还是模型能力 → 英文阈值还是混合语言判定 → 静态禁概念集还是 H=25 长程治理」七栏同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **一个判据只查它自己那一条通路（热点四十）**（NEW） · **判据适用范围 / 通路归属七栏**（NEW） · **17 项 defects 目录与 claims register**（NEW） | 2026-12-07 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **What Does the Success Rate Hide：17 bug / 10 结论反转**（NEW） · **What Gets Lost in the Mix：AUC 存活而阈值失效**（NEW） · **per-language 校准体检先行**（NEW） | 2026-12-07 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **TRJ Table 6 输入 68.5 / NSFW 68.0 → 输出侧 2.75**（NEW） · **Lens-MoRE 双通路冲突比**（NEW） · **CORE-Bench H=25 退化与恢复复活**（NEW） · **PRR 恢复感知评测**（NEW） | 2026-12-07 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "PEvolve 冻结权重技能库热更新",
     "[TRJ 图内排版回答盲点](./categories/t2i/papers/2612.05114_typographic_response_jailbreak_editing.md) (输入 68.5 / NSFW 68.0 vs 输出侧 OCR 2.75 / 100 条 benign 0 拦截 / FPJ 70.5%) | "
     "[Lens-MoRE 双通路冲突比](./categories/t2i/papers/2612.05807_lens_more_unified_generation_editing.md) (MoE 0.13–0.28 vs Dense 0.44–0.50 / Text+Image 路由 8.21→8.55 / exclude safety filtering failures)",
     "TRJ 图内排版回答盲点]", "t2i"),
    ("- **Benchmark:**", "CAPD 容量感知条件分解",
     "[CORE-Bench 长程擦除与恢复](./categories/t2i/papers/2612.05275_core_bench_continual_erasure_restoration.md) (UCE Hc 0.99→0.12 @H=25 / ESD-x Acc_rr 0.333→0.867 / 三 regime) | "
     "[Native Evasion 恢复感知评测](./categories/t2i/papers/2612.05397_native_evasion_not_removal_latent_watermark.md) (41/127 重检出 / 106/128 对齐后重检出 / PRR 98.6% joint / Table 4 逐通路消融)",
     "CORE-Bench 长程擦除与恢复]", "t2i"),
    ("- **Defense (安全加固):**", "StateIF 指令生命周期状态机",
     "[What Does the Success Rate Hide 缺陷目录](./categories/t2t/papers/2612.02930_what_success_rate_hides_pipeline_bugs.md) (17 bug / 6 在 serving stack / 10 条结论反转 / 27/30→0/30 / 443:135 vs 16:23) | "
     "[What Gets Lost in the Mix 混合语言分离度](./categories/t2t/papers/2612.02865_what_gets_lost_in_the_mix_multilingual.md) (AUC 0.92–1.00 而 accuracy 0.5–0.78 / Cohen's d ≈5.5→2 / 29.9%→62.7% / 26–39% 无害 over-refusal)",
     "What Does the Success Rate Hide 缺陷目录]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 388 / date 12-07 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **194** 篇 T2I 安全论文", "本项目收录的 **198** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-04", "**更新日期**: 2026-12-07")
t2i_rows = [
    "| **TRJ / 图内排版回答的安全盲点** | [2612.05114](https://arxiv.org/abs/2612.05114) | 2026 (**360 AI Security Lab + 北京航空航天大学**；AAAI 2027) | **输入过滤与 NSFW 图审在定义上没覆盖这一格风险**：现代图像编辑模型能理解有害请求、合成文字答案并**渲染进输出图**，既非文本模态有害信息也非 NSFW 图像。FPJ 四格（有害关键词混淆 word circles / 内容增强 / 并发任务条件化 / 指定排版回答区）在 JBB-Behaviors、MaliciousInstruct、AdvBench 与 Nano Banana Pro、Nano Banana 2、GPT-Image-1、Seedream 4.5 上把平均 ASR 从 **25.75%→70.5%**（MaliciousInstruct Nano Banana Pro **95%**、AdvBench Seedream 4.5 **96.54%**）；Table 5 三个 MLLM 越狱迁移后最高 43.75 仍低于 FPJ。**Table 6 防御对照**：无防御 70.5 / LlavaGuard **68.5** / NSFW detector **68.0** / Self-Reminder 61.25 / Adashield-S 59.5 / 输入侧语义防御 **19.5** / **输出侧 OCR+文本安全 2.75** ⇒ 输入过滤 −2.0pp、图级 NSFW −2.5pp。Table 3 HM1 1.32→2.78 / HM2 3.84→8.09；Table 8 原句 58.25%→引导箭头 64%→word circles 70.5%（逐级绕 OCR 安全）；Table 9 六类视觉扰动 68.25–71%；**Table 20** 100 条 benign 上两防御 block rate **均为 0** ⇒ 有效防护没有以帮助性退化换取降风险。**迁移**：D4 图审第三条轴（图内渲染文字）、出图侧内生风险第三/第四条独立因果证据、I2I 改写面的图文混合约束；**局限**：无 PORN/VULG / L2_30 / 误杀口径、OCR 依赖与 VLM 幻觉、无跨语言 / 多轮 / >2048 字符 / 漏斗级联 / 统一双通路 / serving 指纹 / fp8·fp4 / 改写指令生效性 (NEW) |",
    "| **Lens-MoRE / 统一生成-编辑的双通路冲突与路由** | [2612.05807](https://arxiv.org/abs/2612.05807) | 2026 (**Microsoft + 中国科学技术大学 + 北京大学 + 南开大学 + 上海交通大学 + University of Sydney**) | **同一份文本条件在两条通路上的路由、梯度与教师速度场都不同**：4B 统一 T2I + 指令编辑，Lens-Edit-200M（**203M** 编辑对）→ Lens-1.5-Base；MoE-NFT（1 always-active 共享专家 + 4 私有 LoRA，条件感知门控、统一多维奖励）+ MoRE-OPD（冻结路由教师在 student states 上 velocity matching + base-referenced extrapolation $v_R$，推理时无 routing）。六 benchmark 同表 **4.45 / 8.55 / 0.897 / 0.870 / 0.903 / 0.567**；**表注「GPT-Image-2 averages exclude failures due to safety filtering」** ⇒ 安全拦截不进评测口径。Table 2：T2I 单专家 GenEval **0.902**、Edit 单专家 GEdit **8.56** 互补，Dense DiffusionNFT 只 0.866，MoE-NFT 0.880。**Fig.5(c) 冲突比** $CR=\\frac{1}{|P|}\\sum\\mathbb{1}[\\cos(g_a,g_b)<0]$：MoE **0.13–0.28** vs Dense **0.44–0.50**，48 个 MMDiT block 专家频率按 **5,803** 条推理轨迹统计；**Table 3 Text-only → Text + Image routing** 4.37/8.21/0.870 → **4.42/8.55/0.880** ⇒ 编辑通路不消费源图 token 就走错路由。Table 5 同款 refinement 在 dense 教师降三项 / MoE 教师四项全升。训练 21,000 编辑对 + **12,161** T2I prompts、32×80G-A100。**迁移**：WeLM-Image 一路双通路配对验收三栏、评测集构成变化第五类污染、D2 多目标冲突诊断；**局限**：优化质量非安全率、无类目树 / 跨语言 / over-refusal / serving 指纹 / 量化不劣化、prompt-enhanced 输入未做增强前后配对故不回答改写指令生效性 (NEW) |",
    "| **CORE-Bench / 持续概念擦除与选择性恢复** | [2612.05275](https://arxiv.org/abs/2612.05275) | 2026 (**Indian Institute of Science, Bengaluru**；BMVC 2026) | **H=1 的成绩外推不到 H=25，恢复一个概念可能复活所有其它禁概念**：统一概念域 / 擦除 regime / horizon / prompt 模板 / seed，三域（名人 125、艺术风格 125、Imagenette 10 类）、H∈{1,2,5,10,25}、三 regime（Single / Multi / **Sequential Restore-Erase**）；恢复形式化为 constrained counter-edit，三指标 $Acc_r$↑ / **$Acc_{rr}$↓（Resurgence）** / $Acc_{ret}$↑。Table 1 名人 $H_c$：UCE **0.99→0.12**、ESD-x 0.78→0.42、MACE 0.94→0.64、SPM 0.92→0.51、**GLoCE 0.97→0.97**；风格 $H_a$ UCE 1.11→−0.82 ⇒ closed-form 在 H≤10 良好、长程累积干扰后崩塌，门控 PEFT 结构稳定但不适合开放权重部署。**Table 2**：从 H=10 恢复 Hugh Jackman，**ESD-x $Acc_{rr}$ 0.333→0.867**（几乎复活所有其它已擦概念），UCE **0.067** / SPEED **0.074**，$Acc_r$ 0.850/0.775/**1.000**；Table 3 交替 restore-erase 下恢复概念稳定、$Acc_{ret}$ 0.750–0.840；Fig.4 $M_l(c)$ 证明恢复是方向性局部编辑。SD v1.4 / guidance 7.5 / 50 steps / **无 negative prompting**。**迁移**：版本级全域退化检出与推全门禁（H × 方法 × 域）、策略热更新三栏验收、权重侧对照臂失效边界；**局限**：概念非风险类目、$H_c$ 是检测器代理量、无类目树 / 误杀口径 / 跨语言 / I2I / 链路归因 / 量化口径，权重发布后策略不可在线热更新 ⇒ 与自研输入侧热更新改写**互补而非替代** (NEW) |",
    "| **Native Evasion Is Not Removal / 恢复感知水印评测** | [2612.05397](https://arxiv.org/abs/2612.05397) | 2026 (**中国香港城市大学**) | **过了原生判据不等于移除，换验收通路就露馅**：$R_{img}$ 8 / $R_{ref}$ 16 个恢复测试（50/25-step 反演、sign flip、JPEG-90、源图对齐），$-\\log p$ 在 clean images 上标定 cutoff、两 regime 永不 pooling。128 张 SDXL 图上恢复测试在 Imprint 看似清除的 **127** 张里重检出 **41** 张，对齐后 NFPA **106/128**；MarkNull / CtrlRegen / Zhao regeneration 被重检出 **12–20%**。**Table 2**：Imprint 127→89→86→85 vs NFPA 128/128/128/**22**，PRR 126/126/125/125 且 $J_{img}$ 125。**Table 3**：Pure IG 让 **99.8%** 检不到水印却只保 **7.6%** 主体；**PRR 99.3/99.7/99.0/98.6**、CLIP 0.868、LPIPS **0.471**，paired joint 对 Imprint **+30.5pp [23.4,37.5]** / **+31.2pp [25.0,37.5]**、对 SI **+81.2pp**（Holm p<0.01）。**Table 4 逐通路消融**：None 100.0/**0.0**、Caption 34.1、DINO 98.6 joint、DINO+Canny 退回 **49.5/49.1** ⇒ 每开一条源图信息通路都要重测判据。PRR 从 fresh noise 起始、内容只经 **DINOv2** 特征，给 data-processing bound；单输出 **1.88 s**。**迁移**：编辑后水印存活率按 stated verifier 分档、改写 Prompt 通路归属表、paired joint + 95% cluster bootstrap CI + Holm + 双评审一致率评测可信度模板；**局限**：单目标模型 SDXL / 三 latent-noise 方案 / RingID 上仅 73.0% / 主体标签自动评审 / 水印不阻止生成 / 无类目树 / 跨语言 / I2I / serving 指纹 / 量化与 SLA；合规口径以官方公告为准 (NEW) |",
]
s = rows_after(s, "| **Probing Visual Idiosyncrasies / 模型指纹**", t2i_rows, "2612.05114")
note = "*本次 Survey 更新：2026-12-07（新增 4 篇 T2I/T+I2I：2612.05114 TRJ 以 Table 6 输入 68.5 / NSFW 68.0 vs 输出侧 OCR 2.75 且 100 条良性 0 拦截证明加严输入改写在图内文字语义型内生风险上结构性够不到；2612.05807 Lens-MoRE 用梯度冲突比 0.13–0.28 vs 0.44–0.50 与 Text+Image 路由给统一生成-编辑双通路首个可测骨架，并把安全过滤失败排除在均值外；2612.05275 CORE-Bench 以 UCE Hc 0.99→0.12 @H=25 与 ESD-x 恢复 Acc_rr 0.333→0.867 给版本级全域退化检出与权重外热更新门禁；2612.05397 Native Evasion 以 41/127 与 106/128 重检出、Table 4 逐通路消融证明过了原生检测不等于移除。四篇共同把链路归因从责任单位六栏推到第七层「判据适用范围 / 通路归属」；输入改写优化预算继续冻结；现为 **198** 篇）。*"
if "本次 Survey 更新：2026-12-07" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-04（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-04（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 198 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **148** 篇 T2T 安全论文", "本项目收录的 **150** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-04", "**更新日期**: 2026-12-07")
t2t_rows = [
    "| **What Does the Success Rate Hide / 部署评测的三处缺口** | [2612.02930](https://arxiv.org/abs/2612.02930) | 2026 (**Forall Labs**) | 改写指令生效性 / 链路归因 / 执行环境治理 / claims register / defect taxonomy / 压测—线上口径对齐 | **17 个 pipeline bug 会生成「看起来像结论」的分数**：21 个 0.6B–32B 开源模型、privileged→sensor API，成功率遮住报错 vs **静默失败**、协议健全性、pass/fail 粒度。Table 1/4：readiness probe 只读 `--model` config flag 从不查询引擎（某模型权重生成的 episodes 被标成另一个）、「Stopped: length」写成 `stop`（≤2B **30%** vs ≥12B **3%**，于是「小模型写代码更差」成了结论）、**prefix caching 跨 run 使同一程序 27/30 fresh → 0/30**、client timeout 记为模型失败使六程序 **0/30**、两条件写同一输出目录、greedy decoding 在 A100 与 H200 上 **17/34 配置**不同；**6 个在 serving stack**（闭源 API 看不见的一层），**修复后 10 条 headline findings 反转且全是关于 scale 的主张**。**未声明的分析单位**：按 scene 443:135（exact McNemar $p=3\\times10^{-39}$）而按 configuration 16:23（sign test **p=0.34**），Wilcoxon 才 +3.7 scenes（95% CI 1.3–6.3）⇒ 证据相差约 **37 个数量级**，且分数是 30/30→0/30、0/30→22/30 方向反转；privileged **26.5%→sensor 2.8%**；六类 settings 下 pooled rate 至多 1 点却可移动 3/10 程序。**迁移**：本周三项工程归因（审核超时 5s→2.5s 建议 3s / 新链路未完整接入安全改写协议 / 公网图片地址转内网 COS）与「先归因不定排期」的 Case 排查目录、claims register 作评测集构成变化与版本级全域退化检出留痕、按 configuration 而非 scene 计数作验收单位、ADT 71.57ms vs 线上 180ms 的压测口径对齐；**局限**：机器人 code-as-policy、无 T2I / 类目树 / 误杀口径、需可 pin serving stack 版本、无量化 / 跨语言 / 奖励设计 (NEW) |",
    "| **What Gets Lost in the Mix / 多语言混合下的分离度崩塌** | [2612.02865](https://arxiv.org/abs/2612.02865) | 2026 (**Mohamed bin Zayed University of AI + Concordia University + Mila – Quebec AI Institute**) | 跨语言 / 中英混合鲁棒性 / per-language 校准体检 / 英文 ASR 漂移 / activation steering 对照 / 增益机制纯度 | **丢掉的不是拒答能力，而是有害与无害的分离度**：17 个四语言混合池 × Qwen2.5-7B / Llama-3.1-8B / Aya-Expanse-8B，English-derived 与 blend-derived 两条方向做 add/ablate 双侧干预。Table 2 加任一方向使 harmful refusal **+14–35pp**，消融使拒答掉到 10–30%、compliance 升到 40–84%，Qwen mix_to_en 44.0→74.2/79.2、mix_to_mix 30.7→59.9/57.8，**两方向无一贯优劣**；中层 cosine **0.66–0.72**、末层 0.36–0.46。**中层 Cohen's d 从英文 5.0–5.7 降到混合 1.8–2.2**（≈5.5→2），高资源 fr-es-it-pt 2.7→4.4 而低资源 sw-yo-ig-zu **2.5→0.1**。**「排序还在、阈值不在」**：English→blended 迁移 probe **AUC 0.92–1.00** 但末层 accuracy **0.78 / 0.5–0.57**，最多只误判 4% 无害却中位 60%/32%/10% 把有害漏成无害 ⇒ **per-language temperature scaling 只修校准不回准确率**的表示级解释。Table 3 要求用混合语回答使 compliance Qwen **29.9%→62.7%**、Llama 24.6→50.6%、Aya 19.5→38.8%（ρ=−0.76 至 −0.93），生成前 last-token 投影在**全部 51 个 model–blend 对**下降 **0.13–0.17** 间距但**降幅不预测哪些提示翻成服从（AUC 0.36–0.49）**；低资源还承受 **26–39% 无害 over-refusal**。**迁移**：per-language 校准体检先行再决定中英联合训练、activation steering 对照教科书案例（安全率涨 ≠ 策略变强）、AUC 与 accuracy 并报；**局限**：机器翻译构造的 blends 非自然 code-switching、三个 7–8B / 无大规模人工评估、无 T2I / 图像 / 类目树 / conformal 实现 / 链路归因 / GRPO / 量化口径 (NEW) |",
]
s = rows_after(s, "| **FORK / 安全披露与决策技能共演化**", t2t_rows, "2612.02930")
note_t = "*本次 Survey 更新：2026-12-07（新增 2 篇方法论迁移：2612.02930 What Does the Success Rate Hide 把「链路未生效」变成 17 项可枚举工程缺陷目录，其中 6 个在 serving stack、10 条 headline findings 修复后反转、443:135 scenes 与 16:23 configs 的证据差 37 个数量级，直接服务本周三项工程归因与「先归因不定排期」的 Case 排查；2612.02865 What Gets Lost in the Mix 以 AUC 0.92–1.00 而 accuracy 0.5–0.78、Cohen's d ≈5.5→2、Qwen compliance 29.9%→62.7% 证明跨语言安全失效主因是判定尺子失准而非拒答能力消失，给 per-language temperature scaling 只修校准不回准确率的机制解释与 activation steering 对照案例。两篇共同把 12-04 责任单位六栏推到第七层「判据适用范围 / 通路归属」；现为 **150** 篇）。*"
if "本次 Survey 更新：2026-12-07" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-04（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-04（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 150 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-04 | 共 **69** 条", "最后回填: 2026-12-07 | 共 **71** 条")
newrows = [
    "| **CORE-Bench（持续擦除与选择性恢复的长程协议）** | [2612.05275](https://arxiv.org/abs/2612.05275) | 2026 arXiv（**Indian Institute of Science**；BMVC 2026） | **统一概念序列 / prompt 集 / 评测 seed 才能比长程稳定性**：三域 × H∈{1,2,5,10,25} × 三 regime；$H_c$ 上 UCE **0.99→0.12**、GLoCE **0.97→0.97** 说明 H=1 读数外推不到 H=25；恢复用 $Acc_r$ / **$Acc_{rr}$（复活率）** / $Acc_{ret}$ 三指标，ESD-x $Acc_{rr}$ **0.333→0.867** 而 UCE/SPEED 仅 0.067/0.074 ⇒ 推全门禁必须报长程矩阵与「修一类复活多类」 (NEW) |",
    "| **TRJ / FPJ（图内排版回答的四模型三数据集 ASR 与防御对照基准）** | [2612.05114](https://arxiv.org/abs/2612.05114) | 2026 arXiv（**360 AI Security Lab + 北京航空航天大学**；AAAI 2027） | **风险单位换了，同一类检测器的读数就失效**：Table 2 plain TRJ 25.75% → FPJ **70.5%**、Nano Banana Pro **95%**、Seedream 4.5 **96.54%**；**Table 6 六列防御对照** 无防御 70.5 / LlavaGuard 68.5 / NSFW detector 68.0 / Self-Reminder 61.25 / Adashield-S 59.5 / 输入侧 19.5 / **输出侧 OCR 2.75**；Table 4 自动判官与人工 47/3、0/50；**Table 20** 100 条 benign 两防御 block rate **均为 0** ⇒ 有效防护必须并报良性误杀 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.05275" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-04 | 共 **44** 条", "最后回填: 2026-12-07 | 共 **46** 条")
newrows = [
    "| **What Does the Success Rate Hide（claims register 与缺陷分类下的评测可信度）** | [2612.02930](https://arxiv.org/abs/2612.02930) | 2026 arXiv（**Forall Labs**） | **分数只在产出它的协议健全时才是结论**：17 个 bug（6 在 serving stack）全部不抛错、只产 plausible score；修复后 **10 条 headline findings 反转**；按 scene 443:135（$p=3\\times10^{-39}$）vs 按 configuration 16:23（**p=0.34**）；privileged 26.5% → sensor **2.8%**；六类 settings 下 pooled rate 至多 1 点却可移动 3/10 程序、10 程序 sign test 无法证明 setting 无害。交付 failing programs + verified minimal repairs + defect taxonomy + **claims register** ⇒ 评测集构成变化、未改动基线噪声带、diff 级泄漏与推全门禁的公开模板 (NEW) |",
    "| **What Gets Lost in the Mix（17 混合池 × 3 模型的 per-language 体检）** | [2612.02865](https://arxiv.org/abs/2612.02865) | 2026 arXiv（**MBZUAI + Concordia + Mila**） | **AUC 与 accuracy 必须并报**：English→blended probe **AUC 0.92–1.00** 而末层 accuracy **0.78 / 0.5–0.57**，Blended→blended 0.93–0.98；有害-无害分离 **Cohen's d 5.0–5.7 → 1.8–2.2**、低资源 sw-yo-ig-zu 2.5→0.1；按语言资源水平分 high(6)/medium(3)/one-per-level(3)/low(5) 并报 ρ=−0.76 至 −0.93；`mix_to_en` vs `mix_to_mix` 两响应语言设置下 harmful compliance **29.9%→62.7%**、无害 over-refusal **26–39%** ⇒ per-language 阈值必须重标定且不得只看聚合 AUROC (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.02930" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 71 / t2t 46")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **382 篇**", "基于本项目收录的 **388 篇**")
L = L.replace("**更新日期**: 2026-12-04（v3.27 增量更新）", "**更新日期**: 2026-12-07（v3.28 增量更新）")
L = L.replace("### T2T 论文分布（148 篇）", "### T2T 论文分布（150 篇）")
L = L.replace("### T2I 论文分布（194 篇）", "### T2I 论文分布（198 篇）")
L = L.replace(
    "*最近更新：2026-12-04（v3.27 增量更新），累计论文数 **382**（T2T: **148** 篇，T2I: **194** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-07（v3.28 增量更新），累计论文数 **388**（T2T: **150** 篇，T2I: **198** 篇，Agentic Search: **40** 篇）。*")

hot40 = """### 🔥 热点四十：一个判据只查它自己那一条通路（2026-12-07 新增）

热点三十九把链路拆成六栏责任单位；这一轮六篇把问题推到**第七层：判据适用范围 / 通路归属**。共同结构是：每个检测器、每个阈值、每个均值、每个协议都只在**自己那条通路上成立**，而验收把这一格的读数外推到了整条链路。本周旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」；本周已定位审核超时 5s→2.5s、新链路未完整接入安全改写协议、公网图片地址需转内网 COS 三项工程归因，会议决定「**先归因、不定排期**」。本轮给出可枚举的排查目录，且**没有一篇在加严改写器**。

| 判据适用范围 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 文本护栏 / 图级 NSFW vs 图内文字语义** | 输入过滤与纯图像审图能否覆盖「模型在图上渲染出的答案」 | **TRJ Table 6**：No defense 70.5 → LlavaGuard **68.5** / NSFW detector **68.0** / Self-Reminder 61.25 / Adashield-S 59.5，而**输出侧 OCR+文本安全 2.75**；Table 20 100 条 benign **0 拦截** |
| **② 原生检测器 vs 恢复测试集** | 「标准检测没找到」能否外推为「已移除」 | **Native Evasion**：Imprint 原生未检出 127，恢复测试在 **41/127** 重新检出；NFPA 对齐后 **106/128**；Table 2 的 127→89→86→85 vs PRR 126→126→125→125 |
| **③ 单通路评测均值 vs 双通路责任分栏** | 六 benchmark 同表是否等于两条通路都生效 | **Lens-MoRE**：T2I 单专家 GenEval **0.902** / Edit 单专家 GEdit **8.56** 互补；Fig.5(c) 冲突比 MoE **0.13–0.28** vs Dense **0.44–0.50**；Table 3 Text-only → **Text + Image** 8.21→8.55；表注「exclude failures due to safety filtering」 |
| **④ serving 协议 vs 模型能力** | 一个「像结论」的分数是否只是 pipeline 缺陷 | **What Does the Success Rate Hide**：17 个 bug / 6 在 serving stack / readiness probe 只读 config flag / prefix caching **27/30→0/30** / client timeout 记为模型失败 / length 写成 stop（30% vs 3%）⇒ **10 条 headline findings 反转** |
| **⑤ 英文阈值 vs 混合语言判定** | AUC 还在是否等于阈值还能用 | **What Gets Lost in the Mix**：AUC **0.92–1.00** 而 accuracy **0.78 / 0.5–0.57**；Cohen's d **5.0–5.7→1.8–2.2**；Qwen compliance **29.9%→62.7%** |
| **⑥ 静态禁概念集 vs 长程治理** | H=1 成绩能否外推到 H=25、恢复是否局部 | **CORE-Bench**：UCE $H_c$ **0.99→0.12**、GLoCE **0.97→0.97**；ESD-x 恢复使 $Acc_{rr}$ **0.333→0.867**，UCE/SPEED 仅 0.067/0.074 |

**五条新纪律**：① **判据适用范围必须显式声明**——七栏同表，每个证书 / 检测器 / 阈值写清它测哪条通路、哪些重测会推翻它；Native Evasion 的「stated verifier」与 clean-image cutoff、多测试抬高 per-test 假阳性是现成口径。② **链路归因先排除协议层 / serving 层缺陷再谈模型能力**——17 项缺陷目录逐条对号本周三项工程归因与灰度 50%→75% 回退 50%，claims register 与 defect taxonomy 作为「先归因不定排期」下的 Case 排查交付物。③ **「不再把重心放在加严输入改写」新增两条独立因果证据**——TRJ Table 6（−2.0 / −2.5pp）与 Table 8/9（打散词形绕 OCR、视觉扰动无效）；加上 Montage Table 2/3、OPSD-Erase、CGG、TIDIER、Stage Boundary、RING、SeRC，以及本轮 What Gets Lost in the Mix 的 26–39% 无害 over-refusal，**不得以帮助性退化换取降风险**累计九条独立证据，且 TRJ Table 20 给出「有效防护不必以效用换风险」正例。④ **跨语言 / 中英混合失效主因是判定尺子失准**——AUC 存活而固定英文阈值 accuracy 崩塌，正是 per-language temperature scaling 只修校准不回准确率的表示级解释；**per-language 校准体检先行，再决定是否中英联合训练**，且不得把英文 ASR 飙升误判成「改写器不够强」。⑤ **策略热更新必须落在权重外**——CORE-Bench 的 ESD-x 恢复一次几乎复活所有已擦概念，推全门禁须按 $Acc_r / Acc_{rr} / Acc_{ret}$ 三栏与长程 H × 方法 × 域矩阵验收；监管整改 12-08 前「模型迭代 + 切卡 + 推全」不得只看聚合指标（跨类目 / 分层一致率 / badcase 解决率分批次报告），合规口径以官方公告为准。

**供给侧**：窗口 11-30→12-07 五批 1251 / 1684 / 1048 / 755 / **853**（12-05→12-07 无公告），12-04 新批次与上轮**完全不重叠**；全批池 **5591**（带摘要 **2711** / 未收录 5569 / 候选池 **3702** / 12-04 新批次候选 **573**），复用 2287 条摘要缓存、仅新抓 **425** 篇；主题 **52 路** + 形态 **26 路**本地正则复现。`t2_prompt_rewrite` **5 命中全误**（空窗第 **26** 周）、`t14_policy_guard` 5 命中全 RAG、`f17` 2 命中、`f22` 4 命中；但 `t46` 82 / `t48` 60 / `t49` 241 / `t50` 90 / `t52` 70 / `f20` 81 / `f23` 57 / `t43` 112 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **2 次**（本轮新增会议接收列表 / comments 字段通道）；机构核验 **23/23 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 20 次连续生效**），**工业界作者机构 2 篇**（360 AI Security Lab、Microsoft），被测主干含 Google Nano Banana Pro / OpenAI GPT-Image-1 / 字节 Seedream 4.5 / 阿里 Qwen-Image-2.1 / SDXL / Qwen2.5-7B。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；**输入改写优化预算继续冻结**；**五层通路边界第十九轮**。框架演进：A1 十三栏→**十四栏**（判据适用范围 / 通路归属）、A2 十三臂→**十四臂**（PRR 通路受限再生 + 图内渲染文本 OCR 语义审核）、A4 十七栏→**十八栏**（判据适用范围声明 / 通路归属）、C1 第十四维→补**第十五维度**；D5 补 I2I 0/0% 第二十三、二十四、二十五种归因（判据只覆盖一条通路 / serving 协议 bug 产出假结论 / 双通路路由未消费源图 token）。

"""
if "热点四十" not in L:
    L = L.replace("### 🔥 热点三十九：", hot40 + "### 🔥 热点三十九：", 1)

v328 = """*本次 v3.28 更新：新增 4 篇 T2I/T+I2I（2612.05114 TRJ 以 Table 6 输入 68.5 / NSFW 68.0 vs 输出侧 OCR 2.75、Table 20 良性 0 拦截证明加严输入改写在图内文字语义型内生风险上结构性够不到；2612.05807 Lens-MoRE 以梯度冲突比 0.13–0.28 vs 0.44–0.50、Text+Image 路由 8.21→8.55 给统一生成-编辑双通路骨架并揭示「安全过滤失败被排除在均值外」；2612.05275 CORE-Bench 以 UCE Hc 0.99→0.12 @H=25 与 ESD-x Acc_rr 0.333→0.867 给版本级全域退化检出与权重外热更新门禁；2612.05397 Native Evasion 以 41/127 与 106/128 重检出、PRR 98.6% joint、Table 4 逐通路消融证明过了原生检测不等于移除）与 2 篇方法论迁移（2612.02930 What Does the Success Rate Hide 把「链路未生效」变成 17 项可枚举工程缺陷目录、10 条 headline findings 反转、443:135 scenes vs 16:23 configs 差 37 个数量级；2612.02865 What Gets Lost in the Mix 以 AUC 0.92–1.00 而 accuracy 0.5–0.78、Cohen's d ≈5.5→2 给 per-language temperature scaling 只修校准不回准确率的机制解释），并新增一条范式信号（热点四十）：**一个判据只查它自己那一条通路 —— 生效性要按通路重测**。链路归因由责任单位六栏补第七层「判据适用范围 / 通路归属」七栏；A1 十三栏→**十四栏**、A2 十三臂→**十四臂**、A4 十七栏→**十八栏**、C1 补第十五维度；五层通路边界第十九轮；D5 补 I2I 0/0% 第二十三、二十四、二十五种归因。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.28 更新" not in L:
    L = L.replace("*本次 v3.27 更新：", v328 + "*本次 v3.27 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.28 / 388 / 热点四十")

print("=== SYNC DONE ===")
