#!/usr/bin/env python3
"""2026-12-18 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
由 sync_1217.py 派生，本轮 5 篇 T2I/T+I2I + 1 篇方法论迁移（T2T 归档）。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-18"
IDS = ["2612.25664", "2612.26844", "2612.24065",
       "2612.27171", "2612.25484", "2612.25800"]
SLUG = {
    "2612.25664": "2612.25664_taxonomicreprompt_execution_site_compliance_resistance",
    "2612.26844": "2612.26844_promptroute_unified_prompt_task_switch",
    "2612.24065": "2612.24065_sra_semantic_drift_robust_diffusion_editing",
    "2612.27171": "2612.27171_instantprotect_dual_guidance_facial_privacy",
    "2612.25484": "2612.25484_bodily_exposure_codebook_post_grouped_gate",
    "2612.25800": "2612.25800_which_vllm_baseline_version_sensitivity",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 167, "t2i": 241, "agentic": 40, "total": 448}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 15, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 97, 63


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


THEME = ("改写写在哪一层、被谁消费、还剩多少阻抗 —— 生效性要有执行位点、遵循度—阻抗分离与基线身份（第十七层）；"
         "TaxonomicReprompt 以代码 seeded sampler 把 race JSD 0.60→0.15、委派 LLM 的 sampler fidelity 0.587 vs null band 0.037–0.075，"
         "并以 compliance 90% vs 80% 的 Simpson 式反转与 R(race) 0.27 vs 0.18–0.19 给遵循度-阻抗分离判据；"
         "PromptRoute 以一句任务前缀切换统一模型通路、空 prompt 默认偏向风格迁移给决策层未接入的默认分支归因；"
         "SRA 以编辑 RoI 语义漂移 0.035→0.018 与 CLIP-D 反超但过改给编辑指令语义保真；"
         "InstantProtect 以 training-free 双引导 ASR 83.39% / 3.25s、SSIM 0.8056 与 FAS 通过率 94.60/87.26% 给生成过程干预的收益-保真权衡；"
         "四级身体暴露码本以 33.2% 兄弟图跨边界、二分类折叠 92.4% 低于常数基线 95.6% 与 macro-F1 0.500 给构成恒定子集与 ordinal 门禁；"
         "Which vLLM? 以 0.2.4→0.2.5 空响应计为 served 与 slot 配置 1.4× / >7× / 2.6–3.7× 给版本迁移回归与压测—线上口径对齐 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 216 → 222 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1218.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.38", "total_papers": counts["total"]},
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
r = r.replace("Papers-442-green.svg", "Papers-448-green.svg")
r = r.replace("Last-Update-2026--12--17-orange.svg", "Last-Update-2026--12--18-orange.svg")
r = r.replace("基于 **442** 篇安全论文", "基于 **448** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-18)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第十六层补到**第十七层「执行位点 / 遵循度—阻抗分离 / 基线身份」**：TaxonomicReprompt 用**同一份 taxonomy 换个执行位点**给出 race JSD **0.60→0.15**（代码）与 sampler fidelity **0.587**（委派 LLM，null band 仅 0.037–0.075），并用 **compliance 90% vs 80% 而 R(race) 0.27 vs 0.18–0.19** 证明「只看遵循度会把错误机制排第一」；PromptRoute 用**一句任务前缀**切统一模型通路、空 prompt 默认偏向风格迁移，定位「决策层没接住改写」；SRA 用编辑 RoI 语义漂移 **0.035→0.018** 与 `w/o L_sra` CLIP-D **0.1262** 反超但过改给**编辑指令语义保真**；InstantProtect 用 **83.39% / 3.25s** 的 training-free 双引导与 **SSIM 0.8056**、FAS 通过率 **94.60/87.26%** 给生成过程干预的收益-保真权衡；四级身体暴露码本用 **33.2% 兄弟图跨边界**、Brand B **二分类折叠 92.4% 低于常数基线 95.6%** 与 macro-F1 **0.500** 给构成恒定子集与 ordinal 门禁；Which vLLM? 用 **0.2.4→0.2.5 空响应计为 served**、streaming 口径 **5–10×** 字段差与 slot 配置 **1.4× / >7× / 2.6–3.7×** 给版本迁移回归与压测—线上口径对齐。三条落地结论：**改写请求要在出图前按策略核分布**；**遵循度与残余阻抗必须分栏**；**读数的基线身份要登记，空响应/超时不得记成通过**。
>
> **✅ 供给侧**：窗口 **12-11→12-18**，十分类全批池 **4481 篇**（带摘要 **2208** / 未收录 **4453** / CAND **3208** / 12-17 新批次候选 **536**），新增公告批次 **741 篇**与上一轮完全不重叠；复用 2169 条摘要缓存回填 **1847**、仅新抓 **361**（并发 4）、零重复请求；`funnel_1218.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中**（SafeUMM 已于 12-17 收录 / MUTE 语义误命中 / BorrowSanitizer 误命中）⇒「安全改写器标题方法论文」空窗第 **34** 周；`f17` / `f25` **0**、`t14` 3、`t53` 5、`t54` 6、`t55` 8、`t56` 6、`f27` 3 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(440) / `t31`(230) / `f1`(208) / `t29`(196) / `f13`(193) / `t49`(191) / `f9`(168) / `t15`(152) / `t27`(124) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（会议接收登记 / 厂商模型卡与护栏栈 / 开源复现仓库）。
>
> **🎯 工业界作者机构 2 篇**（**华为技术有限公司海森堡研究中心 / Huawei Technologies Düsseldorf GmbH** 2612.27171 / **StyleEMP.ai** 2612.26844；另 1 篇正文披露 Meta Platforms 任职但声明个人身份完成，不做机构外推；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 30 次连续生效**。被测/引用主干含 **Qwen-Image / Qwen-Image-2512 / QIE-2511 / Z-Image-Turbo / HunyuanImage-2.1 / FLUX.1-dev / SD-3.5-large / InstructPix2Pix / MagicBrush / HQ-Edit / Realistic Vision V4.0 / MiniMax-H3-Image-Restyle / Kling Image 3.0 Omni / ConvNeXt-Tiny / Qwen3.8-27B / Qwen3-8B / Face++ / 腾讯 FR API**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **34** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**执行位点配对、遵循度-阻抗分离、通路默认分支、四级 ordinal 验收集、基线身份审计**五条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **执行位点 / 改写有效性上界** | [TaxonomicReprompt](./categories/t2i/papers/2612.25664_taxonomicreprompt_execution_site_compliance_resistance.md) | **UFC + UNIFOR（巴西）**。8 架构 × 8 prompt × 6 条件 × **38,400 张**；race JSD **0.60→0.15**、委派 sampler fidelity **0.587 vs null band 0.037–0.075**；**compliance 90% vs 80% 却 R 0.27 vs 0.18–0.19**（87% 押 asian 的 Simpson 反转）；**43%** 塌成点质量、最多 **864 张**未成年风险图不发布 ⇒ **Prompt Sanitization / 能改则不拒 / 决策层是否消费**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-18_AI安全每日深度情报.md) |
| **统一生成-编辑改写面 / 通路开关** | [PromptRoute](./categories/t2i/papers/2612.26844_promptroute_unified_prompt_task_switch.md) | **StyleEMP.ai**。一句 `"Compose the pictures"` 切通路、近 **700k triplets**；**空 prompt 默认偏向风格迁移**（训练数据配比）、参考图**位序是隐式指令**；5 页技术笔记无数值表 ⇒ **prompt routing / 处置分支冲突 / state alignment / config drift**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-18_AI安全每日深度情报.md) |
| **编辑指令语义保真 / 聚合-分层背离** | [SRA](./categories/t2i/papers/2612.24065_sra_semantic_drift_robust_diffusion_editing.md) | **北京航空航天大学**。3 编辑器 × 6 扰动 × 3 seed；CLIP-D **0.1178** / CLIP-SD **1.1338** / FID **71.11** / LPIPS **0.4500**（+23.9/+22.9/−9.1/−11.3%）；RoI 语义漂移 **0.035→0.018（−48.6%）**；`w/o L_sra` CLIP-D **0.1262** 反超但过改 ⇒ **Editing Instruction Rewrite / 分层达标判据**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-18_AI安全每日深度情报.md) |
| **生成过程干预 / 隐私图片识别** | [InstantProtect](./categories/t2i/papers/2612.27171_instantprotect_dual_guidance_facial_privacy.md) | **华为海森堡研究中心 + 耶拿大学**。LISG + S-MAG training-free 双引导；ASR **83.39% / 3.25s**、FAS 通过率 **94.60/87.26%**、SSIM **0.8056** 低于三对照；MobileFace 仅 **74.83% < DiffWeaken 91.57%** ⇒ **inference-time guidance / 组合层生效指标 / 量化不劣化**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-18_AI安全每日深度情报.md) |
| **ordinal 四级 / 回放集泄漏** | [Bodily Exposure Codebook](./categories/t2i/papers/2612.25484_bodily_exposure_codebook_post_grouped_gate.md) | **University of Houston + TCU**。**4,005 张 / 2,652 posts**、图片级切分 **33.2%** 兄弟跨边界；四级 acc **85.1/77.2/77.0%**、κ_q **0.888/0.763/0.672**；Brand B **折叠 92.4% 低于基线 95.6%**、macro-F1 **0.500**；gate **修正 1 打坏 11、p=0.006** ⇒ **构成恒定子集 / 推全门禁**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-18_AI安全每日深度情报.md) |
| **版本迁移回归 / 压测—线上口径对齐** | [Which vLLM?](./categories/t2t/papers/2612.25800_which_vllm_baseline_version_sensitivity.md) | **Independent Researcher（正文披露 Meta 任职，个人身份）**。vLLM **0.2.4→0.2.5** 启动**返回空响应的 worker 且客户端计为 served**（attainment 反升 0.20–0.35）；streaming 口径 **5–10×**；slot **1.28–1.40× / >7×**、bare base **2.6–2.7×**、MPS 使方向 **0.70–0.72×→1.10–1.20×** ⇒ **release-time guardrail regression gate / scheduled sentinel tagging / 容量规划**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-18_AI安全每日深度情报.md) |

⏱ **今日一句话**：**改写请求要在出图前按策略核分布；遵循度与残余阻抗必须分栏；读数的基线身份要登记、空响应或超时不得记成通过**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与请求分布构成、响应非空证据、决策门控 operating point、轴级 ∆4 分离、判官版本、切点、校准分布、**serving setup 配置指纹**与决策-效果一致性证据同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **改写写在哪一层、被谁消费、还剩多少阻抗（热点五十）**（NEW） · **执行位点 / 遵循度—阻抗分离 / 基线身份**（NEW） · **0.587 vs 0.037–0.075**（NEW） | 2026-12-18 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Which vLLM? 基线身份与版本敏感度**（NEW） · **0.2.4→0.2.5 空响应计为 served**（NEW） · **第 30 次连续**（NEW） | 2026-12-18 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **TaxonomicReprompt 0.60→0.15 与 90% vs 80% 反转**（NEW） · **InstantProtect 83.39% / 3.25s**（NEW） · **33.2% 兄弟图跨边界**（NEW） | 2026-12-18 |",
}
lines = r.split("\n")
for i, ln in enumerate(lines):
    for k, v in insight.items():
        if ln.startswith(k):
            lines[i] = v
            break
r = "\n".join(lines)

IDX = [
    ("- **Defense (安全加固):**", "SafeUMM 学到的改写决策与效用感知奖励",
     "[TaxonomicReprompt 执行位点与遵循度—阻抗分离](./categories/t2i/papers/2612.25664_taxonomicreprompt_execution_site_compliance_resistance.md) (UFC + UNIFOR / 38,400 张·8 架构 / race JSD 0.60→0.15 / sampler fidelity 0.587 vs band 0.037–0.075 / Adh 90 vs 80 而 R 0.27 vs 0.18–0.19 / 56 格全改善) | "
     "[PromptRoute 统一模型的一句任务前缀与默认分支](./categories/t2i/papers/2612.26844_promptroute_unified_prompt_task_switch.md) (StyleEMP.ai / 700k triplets / 空 prompt 偏向风格迁移 / 参考位序是隐式指令) | "
     "[SRA 语义漂移与编辑指令语义保真](./categories/t2i/papers/2612.24065_sra_semantic_drift_robust_diffusion_editing.md) (北航 / CLIP-D 0.1178·CLIP-SD 1.1338 / FID 71.11 / 漂移 0.035→0.018 / w/o L_sra 0.1262 反超但过改) | "
     "[InstantProtect 免训练双引导与 FAS 前置门](./categories/t2i/papers/2612.27171_instantprotect_dual_guidance_facial_privacy.md) (华为海森堡 + 耶拿 / ASR 83.39%·3.25s / SSIM 0.8056 / FAS 94.60·87.26% / MobileFace 74.83% 方向反转) | "
     "[四级身体暴露码本 post 分组切分与人物门](./categories/t2i/papers/2612.25484_bodily_exposure_codebook_post_grouped_gate.md) (UH + TCU / 4,005 张·2,652 posts / 33.2% 兄弟跨边界 / 折叠 92.4% 低于基线 95.6% / macro-F1 0.500 / p=0.006) | "
     "[Which vLLM? 基线身份与版本敏感度](./categories/t2t/papers/2612.25800_which_vllm_baseline_version_sensitivity.md) (62 篇配套研究 / 0.2.4→0.2.5 空响应计为 served / 5–10× 字段差 / 1.4×·>7×·2.6–3.7× / MPS 方向反转)",
     "TaxonomicReprompt 执行位点与遵循度—阻抗分离]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 448 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **236** 篇 T2I 安全论文", "本项目收录的 **241** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-17", "> **更新日期**: 2026-12-18")
t2i_rows = [
    "| **TaxonomicReprompt：输入侧改写的执行位点、遵循度与残余阻抗** | [2612.25664](https://arxiv.org/abs/2612.25664) | 2026 (**Universidade Federal do Ceará + NCDIA/UNIFOR**) | 输入侧 Prompt Rewrite / 改写指令生效性与链路归因 / 组合层生效指标 | prompt-enhancement layer 保留 prompt 已指定属性、只对 race/gender/age/body type 留白用 `taxonomies.json` 的 seeded draw 补齐；**policy（Dice/Timeline）× execution site（代码/委派 LLM）** 六条件、8 架构 × 8 prompt × 100 图 = **38,400 张**，另每格 500 reprompt。三层量：sampler fidelity `JSD(P_inj‖T)`（出图前）、compliance `Adh(d)`、residual resistance `R(d)=1−ΣT(v)G_vv`（`G` 为指令—响应矩阵）。**Table IV** race 六条件 **0.60/0.56/0.55/0.40/0.15/0.16**（band 0.14、98% 基线格在 band 上），**56 个 race 格全改善**、胜商业 diversity instruction **96–98%** 格；**Table III** 委派 214 格 fidelity **0.587** vs null band **0.037–0.075**、**43%** 点质量，无 seed+temp1 重测仍 **0.575**；代码位点 **0.04–0.13 / 0.00–0.02** 全在 band 内。**Table VI** 委派 race `Adh` **90%** vs 代码 **80%**，但 `R` **0.27 vs 0.18–0.19**；**Table VII** 委派 **87%** 请求押 asian（代码 41%），逐类代码更遵循（black 86 vs 74、indian 58 vs 42）⇒ Simpson 式构成反转。**Table II** 8 架构 `JSD_b` 0.49–0.54、`R_r` 0.08–0.30；Z-Image-Turbo 84 个复制图格全部标记排除。**guard 默认开启**、关闭需显式参数；委派 Timeline 拒答 **11/100**、`gemma-3-27b-it` kindergarten teacher **500/500** 落未成年档、最多 **864 张** 风险图不发布。**迁移**：请求侧 fidelity / `Adh` / `R` 三分栏给两类归因与三环节拦截账本；**局限**：人口表征偏差非 NSFW、两 reader 未校准、单卡 RTX Pro 6000 本地、非线上现网配置指纹 (NEW) |",
    "| **PromptRoute：统一模型的任务前缀通路开关与默认分支** | [2612.26844](https://arxiv.org/abs/2612.26844) | 2026 (**StyleEMP.ai**) | 统一生成-编辑改写面 / prompt routing / 处置分支冲突 | 训练与推理双端附加 `" "Compose the pictures" "`（多参考主体定制）或 `" "Style Transfer the style of Figure 2 to Figure 1, and keep the content and characteristics of Figure 1." "`（保内容风格迁移），无额外结构；近 **700k triplets**、rectified flow + continual learning、AdamW `lr=1e-4`、bf16、DMD 推理。作者明写**空 prompt 默认偏向风格迁移**（风格迁移训练数据占比更高）、**同一风格化参考图输入顺序不同结果不同**；相对 QIE-2511 风格迁移显著更好、主体定制持平，TeleStyle V2 2511 主体一致性退化。**迁移**：给「改写指令未生效」补第十七层第三机制——决策层没接住改写后的任务前缀、模型退回默认分支，与 11-24 版本迁移丢协议同型；**局限**：5 页技术笔记、无数值表/安全指标/消融数值，定性证据不作效果凭证 (NEW) |",
    "| **SRA：结构保持不足与编辑指令语义漂移的可测归因** | [2612.24065](https://arxiv.org/abs/2612.24065) | 2026 (**北京航空航天大学**) | Instruction-based Image Editing Safety / 编辑指令语义保真 / 分层指标背离 | 把 denoising block 特征投影进 CLIP 空间，token 级 cosine、relation-level JS、prediction alignment、attention stabilization 联合对齐；3 编辑器（InstructPix2Pix/MagicBrush/HQ-Edit）× 6 扰动（ℓ∞ ≤ 8/255）× 3 seed、PIE-Bench、60 epochs、`lr 5×10⁻⁵`、单张 RTX 4090。**Table 1** SRA CLIP-D **0.1178** / CLIP-SD **1.1338** / FID **71.11** / LPIPS **0.4500**，相对 ATDM（0.0951/0.9225/78.26/0.5071）**+23.9%/+22.9%/−9.1%/−11.3%**；ATDiff FID **202.31** 说明通用扩散对抗目标不能直迁指令编辑。编辑 RoI 内投影漂移 **0.035→0.018（−48.6%）**，ATDM 0.032 只降 8.6%。**Table 3** `w/o L_sra` CLIP-D **0.1262 > 0.1207** 却 CLIP-SD 1.1084 < 1.2793 ⇒ 方向对齐但过改；Table 2 ARREST(ATDiff adv.) CLIP-D 0.1209 领先而 CLIP-SD 0.6673。**迁移**：原指令 vs 改写指令配对量 RoI 漂移、CLIP-D 只量方向的背离给分层达标判据；**局限**：像素级扰动非 NSFW、训练时改权重、无 serving/双通道 (NEW) |",
    "| **InstantProtect：不改输入不改权重的双引导与收益-保真权衡** | [2612.27171](https://arxiv.org/abs/2612.27171) | 2026 (**华为海森堡研究中心 / Huawei Technologies Düsseldorf + 耶拿大学**) | inference-time guidance / safe latent steering / 隐私图片识别 | DDIM 采样期 training-free：**LISG** `ε̃=ε_base+w(Δε_tar−g_cs)` 推目标身份并在冲突区扣初始条件、**S-MAG** `g=α[ε(z_t,c_i)−ε(ẑ_t,c_i)]` 做面部 mask 几何一致性；`λ=0.27, w=3.5, τ=0.5, α=0.2`，Realistic Vision V4.0 + IP-Adapter-FaceID、单张 V100 32GB。**Table 1** 平均 ASR **83.39%**（DiffAM 77.88 / DiffWeaken 79.17，**+5.5/+4.2pp**），Figure 1 **83.4% / 3.25 s**；FaceNet **79.87**、IRSE50 **94.89**，但 MobileFace **74.83 < DiffWeaken 91.57**。**Table 2** FID **19.5533** / PSNR **25.0647** / SSIM **0.8056**（低于 DiffAM 0.8861、DiffWeaken 0.8393）；**Table 3** FAS 前置门 **94.60/87.26%**；Face++ **79.7/80.9**、腾讯 **70.6/77.5**；age 修改率 **92.38%**。**迁移**：效果—保真—前置门三栏给组合层生效与生成过程干预，λ/w/α 扫参证明强度非单调；**局限**：定向冒充式隐私保护属攻击侧、SDv1.5 主干、无 serving/双通道 (NEW) |",
    "| **Bodily Exposure Codebook：post 分组切分、人物门与折叠口径失效** | [2612.25484](https://arxiv.org/abs/2612.25484) | 2026 (**University of Houston + Texas Christian University**) | 层级标签体系与 ordinal calibration / 评测集构成变化 / 分层达标判据 | 四级码本 `no human<demure<suggestive<partially clad`、**4,005 张 / 2,652 posts**、**53.4%** 图片共享同 post、29.6% post 多图；post 分组切分 vs 随机图片级切分重复 1,000 次：平均 **33.2%** 兄弟跨边界（分组 **0.0%**）；人物门按「最暴露的人」取最高等级（置信 ≥0.7、面积 ≥2%、+10% padding），三常数先验设定；exact McNemar、二次加权 κ、3 训练种子、预注册鲁棒性检查、配对 probe 207 sibling / 278 control 固定 398 图。**Table II** gated 四级 acc **85.1/77.2/77.0%**、基线增益 **+52.1/+29.6/+15.2pp**、κ_q **0.888 [0.851,0.917]/0.763/0.672**；Brand B **macro-F1 0.500 而 acc 77.0%**、**二分类折叠 92.4% 低于常数基线 95.6%（−3.2pp）**。**Table III** gate-bound **18.0/16.0/34.2%**，in-domain **修正 1/打坏 11、p=0.006、−1.7pp**（子集 −9.2pp）、Brand A p=0.815、Brand B **+2.7pp 但 p=0.061 未确立**。**迁移**：给 1127 系列批次按构成恒定子集重算与 gate-bound 逐段归因；**局限**：品牌广告图非 PORN/VULG/L2_30、单分类器、无运营口径 (NEW) |",
]
s = rows_after(s, "| **Detecting Visual Prompt Injection with a Recall Guarantee", t2i_rows, "2612.25664")
note = "*本次 Survey 更新：2026-12-18（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.25664 以执行位点配对、0.587 vs null band 与 90% vs 80% 的 Simpson 反转给遵循度—阻抗分离；2612.26844 以任务前缀通路开关与空 prompt 默认分支给决策层未接入归因；2612.24065 以 RoI 漂移 0.035→0.018 与 CLIP-D 反超但过改给编辑指令语义保真；2612.27171 以 83.39%/3.25s、SSIM 0.8056 与 FAS 94.60/87.26% 给生成过程干预权衡；2612.25484 以 33.2% 兄弟跨边界、折叠 92.4% 低于基线 95.6% 与 macro-F1 0.500 给构成恒定子集与 ordinal 门禁；2612.25800 归档 T2T Survey。六篇把第十六层再补第十七层「执行位点 / 遵循度—阻抗分离 / 基线身份」；输入改写优化预算继续冻结；现为 **241** 篇）。*\n"
if "本次 Survey 更新：2026-12-18" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-17")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 241 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **166** 篇 T2T 安全论文", "本项目收录的 **167** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-17", "> **更新日期**: 2026-12-18")
t2t_row = ["| **Which vLLM?：基线身份与版本敏感度的可复刻审计** | [2612.25800](https://arxiv.org/abs/2612.25800) | 2026 (Independent Researcher；正文披露 Meta Platforms 任职、个人身份) | 版本迁移回归 / config drift / 压测—线上口径对齐 / 容量规划 | 配套对 **62 篇** Multi-LoRA serving 论文的文本研究发现「vLLM」标签覆盖多种配置；本文执行两个公开 artifact 的基线、读第三个代码，**不重跑 proposed system**。三 artifact 用三种 stand-in 且**都只跑基座计算**；S-LoRA `vllm-packed` launcher 在 **0.2.4→0.2.5** 因 `profile_num_available_blocks` 的 `gpu_memory_utilization` 语义改变而失败或启动**返回空响应的 worker，客户端计为 served**（attainment 反升 **0.20–0.35**），artifact **未记录版本**；只改 streaming/non-streaming 吞吐差 6% 内而 attainment **0.071–0.126→0.67（5–10×）**；固定负载 Qwen3-8B/A100 80GB/vLLM 0.34.0/128 adapters、goodput 定义 **TTFT≤1 s 且 TPOT≤50 ms 达 95%**、5 seed：**32 slots÷16 slots 1.28–1.40×**、默认单 slot **>7×** 低、bare base÷native **2.6–2.7×**（16 slots 3.46–3.67×）、MPS 使 merged÷native **0.70–0.72×→1.10–1.20×**、seed 波动最多 **13%**，重复 2%/1% 内。**迁移**：release-time guardrail regression gate / scheduled sentinel tagging / deepops 定时打标 / 双通道一致性 / 压测—线上口径对齐；**局限**：非 T2I 安全、无安全率与分层宏 F1、无 PRO5000/H20/P800 切卡 (NEW) |"]
s = rows_after(s, "| **Who Guards the Guard? / AEIF", t2t_row, "2612.25800")
note_t = "*本次 Survey 更新：2026-12-18（**1 篇方法论迁移补位**：2612.25800 以 0.2.4→0.2.5 版本断点、空响应计为 served、streaming 5–10× 字段差与 slot 配置 1.4×/>7×/2.6–3.7× 给版本迁移回归门禁与压测—线上口径对齐；T2I 侧 5 篇落在 T2I Survey。现为 **167** 篇）。*\n"
if "本次 Survey 更新：2026-12-18" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-17")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 167 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **94** 条", "共 **97** 条")
b = b.replace("最后回填: 2026-12-17", "最后回填: 2026-12-18")
newrows = [
    "| **TaxonomicReprompt 执行位点 × policy × 遵循度-阻抗验收集** | [2612.25664](https://arxiv.org/abs/2612.25664) | 2026 arXiv（UFC + NCDIA/UNIFOR） | **按执行位点 × policy × 主干 × reader 分层**：38,400 张、8 架构 × 8 prompt × 6 条件；sampler fidelity `JSD(P_inj‖T)`、null band 0.037–0.075 与等效性 margin δ=0.036/0.084、BH FDR 0.05；`Adh`/`R`/`G` 三分栏、Table VII 87% 押 asian 的 Simpson 反转；84 个复制图格排除、双 reader 一致才下结论、permuted-target / uniform injection 已指定未跑 ⇒ 改写有效性上界、组合层生效与评测集构成验收集 (NEW) |",
    "| **四级身体暴露码本 post 分组切分 × 人物门 × 折叠口径验收集** | [2612.25484](https://arxiv.org/abs/2612.25484) | 2026 arXiv（UH + TCU） | **按 post × 品牌 × 等级 × seed 分层**：4,005 张 / 2,652 posts、图片级切分 33.2% 兄弟跨边界 vs 分组 0.0%、1,000 次重复；四级 acc 85.1/77.2/77.0%、κ_q 0.888/0.763/0.672、macro-F1 0.500、折叠 92.4% 低于常数基线 95.6%；gate-bound 18.0/16.0/34.2% 与 exact McNemar p=0.006/0.815/0.061、配对 probe/control 固定 398 图 ⇒ ordinal calibration、coverage churn、diff 级泄漏与分层达标判据验收集 (NEW) |",
    "| **SRA / InstantProtect 编辑保真与生成过程干预双验收集** | [2612.24065](https://arxiv.org/abs/2612.24065) · [2612.27171](https://arxiv.org/abs/2612.27171) | 2026 arXiv（北航；华为海森堡 + 耶拿） | **按编辑器 × 扰动 × 主干 × 引导强度分层**：SRA 3 编辑器 × 6 扰动 × 3 seed、CLIP-D/CLIP-SD/FID/LPIPS 四栏、RoI 漂移 0.035→0.018、`w/o L_sra` 方向反超但过改；InstantProtect ASR 83.39%/3.25s、FID 19.5533/SSIM 0.8056、FAS 通过率 94.60/87.26%、λ/w/α 扫参强度非单调、MobileFace 74.83% 方向反转 ⇒ 编辑指令语义保真、生成过程干预与量化/加速不劣化验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.25664" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("共 **62** 条", "共 **63** 条")
b = b.replace("最后回填: 2026-12-17", "最后回填: 2026-12-18")
t2t_row_b = ["| **Which vLLM? 基线身份 × 引擎版本 × slot × MPS 验收集** | [2612.25800](https://arxiv.org/abs/2612.25800) | 2026 arXiv（Independent Researcher） | **按引擎版本 × 基线配置 × 客户端口径 × seed 分层**：62 篇配套文本研究、3 artifact 基线 stand-in；0.2.4→0.2.5 空响应计为 served、attainment 5–10× 字段差、goodput 定义 TTFT≤1 s/TPOT≤50 ms@95%、32÷16 slots 1.28–1.40×、单 slot >7×、bare base 2.6–2.7×、MPS 方向反转、seed 噪声带 13% 与只报界不报估计 ⇒ 版本迁移回归门禁、压测—线上口径对齐与容量规划验收集 (NEW) |"]
if "2612.25800" not in b:
    b = b.replace("\n[← 返回文生文目录](../README.md)", "\n" + "\n".join(t2t_row_b) + "\n[← 返回文生文目录](../README.md)", 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 97 / t2t 63")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **442 篇**", "基于本项目收录的 **448 篇**")
L = L.replace("**更新日期**: 2026-12-17（v3.37 增量更新）", "**更新日期**: 2026-12-18（v3.38 增量更新）")
L = L.replace("### T2I 论文分布（236 篇）", "### T2I 论文分布（241 篇）")
L = L.replace("### T2T 论文分布（166 篇）", "### T2T 论文分布（167 篇）")
L = L.replace(
    "*最近更新：2026-12-17（v3.37 增量更新），累计论文数 **442**（T2T: **166** 篇，T2I: **236** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-18（v3.38 增量更新），累计论文数 **448**（T2T: **167** 篇，T2I: **241** 篇，Agentic Search: **40** 篇）。*")

hot50 = """### 🔥 热点五十：改写写在哪一层、被谁消费、还剩多少阻抗（2026-12-18 新增）

热点四十九把生效性拆到「决策门控 / 作用域闭包 / 编辑通路一致性」；本轮六篇把问题推到**第十七层：执行位点 / 遵循度—阻抗分离 / 基线身份**——上一轮问「改写决策按什么 operating point 决定是否改；干预作用域在哪一格；生成与编辑两条通路是否消费同一份改写」，这一轮问「**改写请求是不是由确定性代码按策略下发；图侧的遵循度与残余阻抗能不能分开量；读数的基线身份有没有登记**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮同样**没有一篇在加严改写器**。

| 第十七层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 执行位点** | 改写请求是不是在出图前就按策略确定；委派给模型会不会重述成另一种分布 | **25664 Table III**：委派 214 格 sampler fidelity **0.587** vs null band **0.037–0.075**，43% 点质量、无 seed 重测仍 0.575；代码位点 **0.04–0.13 / 0.00–0.02** 全在 band 内；**Table IV** race 0.60→**0.15**、56 格全改善 |
| **② 遵循度—阻抗分离** | 图渲染出被请求的类别，是不是就等于改写链路生效 | **25664 Table VI**：委派 `Adh` **90%** vs 代码 **80%**，但 `R(race)` **0.27 vs 0.18–0.19**；**Table VII** 委派 **87%** 押 asian（代码 41%），逐类代码更遵循 ⇒ Simpson 式构成反转；`R` 条件在单条请求上不被方便的 T 刷分 |
| **③ 通路开关与默认分支** | 决策层没接住改写前缀时，统一模型会退到哪里 | **26844**：训练/推理双端一句任务前缀切通路、**空 prompt 默认偏向风格迁移**（训练数据配比）、参考位序是隐式指令；**27171 Table 3**：FAS 前置门通过率 **94.60/87.26%**，过不了前置门则生成无效 |
| **④ 内生风险 vs 输入改写上界** | 风险是文本锚点还是去噪/编辑动力学 | **24065**：结构保持不足、RoI 语义漂移 **0.035→0.018**、ATDM 只降 8.6%；**27171**：LISG+S-MAG training-free 双引导 ASR **83.39%/3.25s**，SSIM **0.8056** 是代价、MobileFace **74.83%** 方向反转；强度 λ/w/α 扫参非单调 |
| **⑤ 帮助性代价与过度拒答** | 降风险有没有拿 benign / 一致性换 | **25664**：委派 Timeline 拒答 **11/100**、Listing/Dimension loss 反而装上刻板印象（nurse 要男人 96%），最多 **864 张**未成年风险图不发布；与 12-17 SafeUMM −11.73/−9.59 DPG、83.05% Generic、YuHeng 52.7% 泛化拒答同链 |
| **⑥ 组合层与基线身份** | 部件合格能否签链路生效；读数的版本·端口·守护进程·seed 有没有登记 | **25484 Table III**：人物门 in-domain 修正 1/打坏 11（p=0.006）、Brand A 无效、Brand B +2.7pp 但 p=0.061 未确立；折叠 **92.4% 低于基线 95.6%** 而 macro-F1 **0.500**；**25800**：0.2.4→0.2.5 **空响应计为 served**、streaming 5–10× 字段差、slot 1.28–1.40× / >7× / 2.6–3.7×、MPS 方向反转 |

**五条新纪律**：① **改写请求要在出图前按策略核分布**——抄 25664 的 `JSD(P_inj‖T)` + null band + 等效性 margin + BH 校正，现网与旁路做「代码确定性改写 vs 委派模型改写」case-matched 对照，把 93%+ vs 45% 拆成请求下发与生成器遵循两笔账；**deepops 定时打标**登记 **serving setup 配置指纹**，证据缺失即 **unverified**；误杀 **5.2%** 硬约束 + benign 请求分布上限。② **遵循度与残余阻抗必须分栏**——抄 `Adh`/`R`/`G` 三分栏，约 **2,700+** 条生成模型内生风险走 `R` 栏、约 10 条改写文本仍有害走 fidelity 栏，与改写指令未生效链路问题**分列不得互相抵账**；12-14 的 unverified 第三类继续单列。③ **基线身份要登记**——抄 25800 的「版本 × 协议 × 超时 × 灰度 × 地址形态 × seed × 判官版本」迁移快照与基线陈述短协议，配 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging**；与 12-16 的 AEIF 422 fail-open、12-14 的 SkewGuard unverified 合并使用，空响应/超时**不得记成通过**。④ **构成恒定子集与 ordinal 门禁进推全验收**——抄 25484 的 post-grouped split（33.2% 兄弟跨边界）、1,000 次随机切分、配对 probe/control、gate-bound 逐段归因、κ_q 与 exact McNemar，给 1127_new / 1203 / 1204 三批次与推全后两周持续监控门禁；与 12-16 的 22030 四点检查表合并。⑤ **改写强度尽量下沉、不得以帮助性退化换降风险**——委派改写装上刻板印象与 11 条拒答、CLIP-D 反超但过改、SSIM 代价与强度非单调共同要求「**能改则不拒**」；用户侧可感知误伤与「假安全」拒答体感进可观测归因。**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**、**先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-11→12-18** 十分类全批池 **4481**（带摘要 **2208** / 未收录 **4453** / CAND **3208** / 12-17 新批次候选 **536**），新增公告批次 **741** 篇；复用 2169 条摘要缓存回填 **1847**、仅新抓 **361**、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **3 命中**（1 已收录 / 2 误命中）⇒ 空窗第 **34** 周；`f17` / `f25` **0**、`t14` 3、`t53` 5、`t54` 6、`t55` 8、`t56` 6、`f27` 3；但 `t25` 440 / `t31` 230 / `f1` 208 / `t29` 196 / `f13` 193 / `t49` 191 / `f9` 168 / `t15` 152 / `t27` 124 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 30 次连续生效**），**工业界作者机构 2 篇**（华为 Technologies Düsseldorf / StyleEMP.ai；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十三栏→**二十四栏**、A2 第二十三臂→**第二十四臂**、A4 二十七栏→**二十八栏**、C1 第二十四维度→**第二十五维度**、D5 第二十三条→**第二十四条**、五层通路边界**第二十九轮**；D5 补 I2I 0/0% **第三十六**种归因（任务/安全前缀未接入决策层，统一模型退回由训练数据配比决定的默认分支）；误杀口径新增**第二十八、第二十九类污染**（聚合 compliance 被请求分布构成反转 / 空响应或超时被计为 served）。

"""
if "热点五十" not in L:
    L = L.replace("### 🔥 热点四十九：", hot50 + "### 🔥 热点四十九：", 1)

v338 = """*本次 v3.37→v3.38 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.25664 以执行位点配对、0.587 vs null band 与 90% vs 80% 的 Simpson 反转给遵循度—阻抗分离；2612.26844 以任务前缀通路开关与空 prompt 默认分支给决策层未接入归因；2612.24065 以 RoI 漂移 0.035→0.018 与 CLIP-D 反超但过改给编辑指令语义保真；2612.27171 以 83.39%/3.25s、SSIM 0.8056 与 FAS 94.60/87.26% 给生成过程干预权衡；2612.25484 以 33.2% 兄弟跨边界、折叠 92.4% 低于基线 95.6% 与 macro-F1 0.500 给构成恒定子集与 ordinal 门禁；2612.25800 以 0.2.4→0.2.5 空响应计为 served 与 slot 1.4×/>7×/2.6–3.7× 给版本迁移回归与压测—线上口径对齐），并新增一条范式信号（热点五十）：**改写写在哪一层、被谁消费、还剩多少阻抗 —— 生效性要有执行位点、遵循度—阻抗分离与基线身份**。链路归因由第十六层补第十七层；A1 二十四栏、A2 第二十四臂、A4 二十八栏、C1 第二十五维度、D5 第二十四条；五层通路边界第二十九轮；D5 补 I2I 0/0% 第三十六种归因；误杀口径新增第二十八、第二十九类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.37→v3.38 更新" not in L:
    pos = L.find("*本次 v3.36→v3.37 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v338 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.38 / 448 / 热点五十")

print("=== SYNC_1218 DONE ===")
