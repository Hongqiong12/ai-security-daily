#!/usr/bin/env python3
"""2026-12-19 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
由 sync_1218.py 派生，本轮 5 篇 T2I/T+I2I + 1 篇 serving/容量方法论迁移（T2T 归档）。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-19"
IDS = ["2612.27258", "2612.28798", "2612.28284",
       "2612.28031", "2612.27927", "2612.29390"]
SLUG = {
    "2612.27258": "2612.27258_understudy_saturated_prompts_escalating_repair",
    "2612.28798": "2612.28798_affectedit_gated_fidelity_identity_swap",
    "2612.28284": "2612.28284_ac_opd_on_policy_anchor_early_window",
    "2612.28031": "2612.28031_hitri_high_stakes_text_rich_detection",
    "2612.27927": "2612.27927_watermark_margin_bitwise_vulnerable_bits",
    "2612.29390": "2612.29390_prefix_cache_thrashing_stability_admission",
}
counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 168, "t2i": 246, "agentic": 40, "total": 454}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 16, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 100, 64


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


THEME = ("改写只改多少、尺子怎么门控、链路在哪一格塌掉 —— 生效性要有替代条件、门控判据与容量阈值（第十八层）；"
         "Understudy 以 saturated prompts × named/attribute-based 分层、DETECT 98.5/91.6→0.6/4.2 与 8 次改写仍留 19.9/38.3% 给输入改写有效性上界与替代条件；"
         "AffectEdit 以 identity edit / content swap 双探针、gate 而非 add 与 PAEF τ_b 0.253 vs 天花板 0.436 给尺子审计与恒等改写门控；"
         "AC-OPD 以 on-policy 3.51 vs off-policy 14.03、T_early=10 / blocks 0–9 与 Ring 88.42→2.11 而 GenEval 65.97→65.86 给消费路径与作用域闭包；"
         "HiTRI 以 388k+ 图 / 14 模型与版本、62.9% 跨域 vs 94.4% 域内给证件合同长尾与评测集构成；"
         "bit-wise margin 以 Bit 99.07 / Msg 92.98、256→417 bits 与七基线免重训 +47.42 给验收单位与聚合-分层背离；"
         "Prefix-Cache Thrashing 以 1.0055× all-miss 恢复边界、30/30 崩塌与限并发 30/30 给版本迁移回归门禁与端上策略生效定时打标校验 ⇒ 两类归因继续分列不得抵账、链路修复优先于重写改写器、输入改写优化预算继续冻结")

# ---------- 1. selected_papers.json 222 → 228 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1219.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.39", "total_papers": counts["total"]},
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
r = r.replace("Papers-448-green.svg", "Papers-454-green.svg")
r = r.replace("Last-Update-2026--12--18-orange.svg", "Last-Update-2026--12--19-orange.svg")
r = r.replace("基于 **448** 篇安全论文", "基于 **454** 篇安全论文")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-19)

> **5 篇 T2I/T+I2I（83.3%）+ 1 篇方法论迁移**，把链路归因从第十七层补到**第十八层「替代条件 / 门控判据 / 容量阈值」**：Understudy 定义 **saturated prompts**（named / attribute-based），指出在饱和区间「把生成从风险概念推开」不够、**必须给出替代条件**，只改到刚好够 + 早期审计 + 升级修复使 `DETECT` **98.5/91.6→0.6/4.2**、`Adh` **80.9**，而 **8 次改写仍留 19.9/38.3%** 给出**输入改写有效性上界**；AffectEdit 用 **identity edit / content swap 双探针**证明既有尺子被两类失败编辑骗过、**场景度量必须 gate 而非 add**，`PAEF` **τ_b 0.253** vs 单评员天花板 **0.436**；AC-OPD 把监督落在**学生自己访问的状态**、前 **10 个转移 / blocks 0–9**，Ring **88.42→2.11** 而 GenEval **65.97→65.86**；HiTRI 以 **388k+ 图 / 14 模型与版本**给出 **62.9% 跨域 vs 94.4% 域内**的证件/合同长尾验收集；bit-wise margin 以 **Bit 99.07 / Msg 92.98** 与七基线免重训 **+47.42** 给「哪一位让整条消息归零」的验收单位；Prefix-Cache Thrashing 以 **1.0055× all-miss 恢复边界**、**30/30** 崩塌与限并发 **30/30** 给容量阈值与端上生效常态化校验。三条落地结论：**改写要给替代条件且只改到刚好够**；**尺子必须同时拒绝恒等改写与过改**；**放量越过的容量阈值不会自愈，必须登记配置指纹并定时打标**。
>
> **✅ 供给侧**：窗口 **12-12→12-19**，十分类全批池 **4636 篇**（带摘要 **2232** / 未收录 **4606** / CAND **3337** / 12-18 新批次候选 **609**），新增公告批次 **865 篇**与上一轮完全不重叠；复用 2208 条摘要缓存回填 **1820**、仅新抓 **412**（并发 4）、零重复请求；`funnel_1219.py` 幂等复跑 **56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（误命中 / 已收录）⇒「安全改写器标题方法论文」空窗第 **35** 周；`f17` / `f25` / `t3_i2i_edit_safety` / `t9_unified_edit` **0**、`t14` 3、`t53` 5、`t54` 6、`t55` 9、`t56` 5、`f27` 3 ⇒ 按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，由 `t25`(443) / `t31`(234) / `f1`(202) / `t29`(204) / `f13`(194) / `t49`(190) / `f9`(156) / `t15`(141) / `t27`(124) 从**同一批次**捡出全部主线供给。④ 兜底 **3 次**（会议接收登记 / 厂商模型卡与护栏栈 / 开源复现仓库）。
>
> **🎯 工业界作者机构 2 篇**（**Sony Group Corporation** 2612.27258 / **Adobe** 参与 2612.28798；另 1 篇为 **CNCERT/CC** 与上海交大联合的监管侧评测集；**输入侧安全改写官方技术报告仍零供给**）。机构核验 **14/14 HTTP 200**、PDF 首页 pypdf 回退**第 31 次连续生效**。被测/引用主干含 **FLUX.1-dev / SD3.5-Large / Z-Image Turbo / Qwen-Image-2.1 / HunyuanImage-2/3 / GPT-Image-2.0 / Qwen3-VL-8B / InternVL3.5-38B / Qwen3.5-9B / DINOv2 / SigLIP / IP-Adapter / SGLang 0.5.22 / vLLM 0.32.0**。**T2I 占比 83.3%**（5 / 6）。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **35** 周）/ I2I 安全改写器本体 / NSFW 图审 SFT / 输入侧安全改写官方技术报告；但**替代条件与最小改写、恒等/替换双探针、on-policy 消费路径、显式训练-评测分区、容量阈值相变**五条强供给同批到货 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **输入改写有效性上界 / 替代条件** | [Understudy](./categories/t2i/papers/2612.27258_understudy_saturated_prompts_escalating_repair.md) | **Sony Group Corporation**。saturated × named/attribute-based；Table 1 `DETECT` **98.5/91.6→0.6/4.2**、`Adh` **80.9/84.8**、`DreamSim` **0.1**；**8 次改写仍留 19.9/38.3%**；2.3 GPU 小时 / 6.5 s 新概念、用户研究 **13.1±5.2%** ⇒ **Prompt Sanitization / 能改则不拒 / 出图侧内生风险**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-19_AI安全每日深度情报.md) |
| **编辑指令语义保真 / 恒等改写门控** | [AffectEdit](./categories/t2i/papers/2612.28798_affectedit_gated_fidelity_identity_swap.md) | **KAUST + Adobe + UMD**。**1,406 条编辑 / 5 模型 / 约 5 评员**；加法尺子任何权重都压不下 identity edit 与 content swap；**gate 而非 add**，`PAEF` **τ_b 0.253** vs 天花板 **0.436**；2,000 次 bootstrap、held-out **944 条** ⇒ **Editing Instruction Rewrite / 尺子审计 / 分层达标判据**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-19_AI安全每日深度情报.md) |
| **权重侧擦除 / 消费路径与作用域闭包** | [AC-OPD](./categories/t2i/papers/2612.28284_ac_opd_on_policy_anchor_early_window.md) | **首尔科技大学**。**On-Policy 3.51 vs Off-Policy 14.03**、`T_early=10` / blocks 0–9；Ring **88.42→2.11** 而 GenEval **65.97→65.86**；人评 **1.40%** vs MLLM **0.06%**、相关概念 **−52.0pp** ⇒ **Concept Erasure 互补 / 不得以帮助性退化换降风险 / 人审尺度**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-19_AI安全每日深度情报.md) |
| **输出侧 AIGC 检测 / 违法长尾** | [HiTRI](./categories/t2i/papers/2612.28031_hitri_high_stakes_text_rich_detection.md) | **上海交大 + CNCERT/CC**。**388k+ 图 / 6 类应用 / 14 模型与版本**、OCR+人工复核与显式训练-评测分区；跨域至多 **62.9%** vs 域内八法至少 **94.4%**，按生成器 **+45.3~+63.9pp** ⇒ **证件代办长尾 / 评测集构成变化 / 跨版本风险漂移**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-19_AI安全每日深度情报.md) |
| **溯源 / 验收单位 / 聚合-分层背离** | [What Makes a Watermark Survive?](./categories/t2i/papers/2612.27927_watermark_margin_bitwise_vulnerable_bits.md) | bit-wise margin 只加固弱位；**Bit 99.07 / Msg 92.98**、几何 75.97/**42.40**；**256→417 bits**；七基线免重训 `VideoSeal` **50.29→97.71（+47.42）**、`∆PSNR` −0.51~−1.89 dB；三档手机 **100.00** Msg Acc ⇒ **编辑后水印存活率 / operating point / 强度-保真权衡**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-19_AI安全每日深度情报.md) |
| **容量阈值 / 版本迁移回归门禁** | [Prefix-Cache Thrashing](./categories/t2t/papers/2612.29390_prefix_cache_thrashing_stability_admission.md) | **Iowa State University**。**1 分钟 200 会话** → **30/30** 崩塌、延迟 **20.8–35.4×**；稳定性阈值 = all-miss 容量、恢复边界 **1.0055×**（[0.9709, 1.0371]）；限并发 **30/30** 防住、pausing cap **9/9** 恢复 ⇒ **端上生效常态化校验 / 灰度放量 / 压测—线上口径对齐**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-19_AI安全每日深度情报.md) |

⏱ **今日一句话**：**改写要给替代条件且只改到刚好够；尺子必须同时拒绝恒等改写与过改；放量越过的容量阈值不会自愈**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与请求分布构成、响应非空证据、恒等/替换双探针、验收单位（逐条 vs 逐位）、决策门控 operating point、轴级 ∆4 分离、判官版本、切点、校准分布、**serving setup 配置指纹**与决策-效果一致性证据同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**、**链路修复优先于重写改写器**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **改写只改多少、尺子怎么门控、链路在哪一格塌掉（热点五十一）**（NEW） · **替代条件 / 门控判据 / 容量阈值**（NEW） · **19.9% / 38.3%**（NEW） | 2026-12-19 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **Prefix-Cache Thrashing 容量阈值与准入控制**（NEW） · **1.0055× / 30/30**（NEW） · **第 31 次连续**（NEW） | 2026-12-19 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **Understudy 98.5/91.6→0.6/4.2 与 8 次改写上界**（NEW） · **AffectEdit gate 而非 add**（NEW） · **HiTRI 62.9% vs 94.4%**（NEW） | 2026-12-19 |",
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
     "[Understudy 饱和 Prompt 与升级修复](./categories/t2i/papers/2612.27258_understudy_saturated_prompts_escalating_repair.md) (Sony Group Corporation / DETECT 98.5·91.6→0.6·4.2 / Adh 80.9·84.8 / 8 次改写留 19.9·38.3% / 2.3 GPU 小时 / κ 0.83 vs 0.59) | "
     "[AffectEdit 恒等/替换双探针与门控尺子](./categories/t2i/papers/2612.28798_affectedit_gated_fidelity_identity_swap.md) (KAUST + Adobe + UMD / 1,406 编辑 / τ_b 0.253 vs 0.436 / 2,000 次 bootstrap / held-out 944) | "
     "[AC-OPD on-policy 与早期窗口](./categories/t2i/papers/2612.28284_ac_opd_on_policy_anchor_early_window.md) (首尔科技大学 / On 3.51 vs Off 14.03 / T_early=10 / Ring 88.42→2.11 而 GenEval 65.97→65.86 / Human 1.40 vs MLLM 0.06) | "
     "[HiTRI 高风险文本丰富图验收集](./categories/t2i/papers/2612.28031_hitri_high_stakes_text_rich_detection.md) (上海交大 + CNCERT/CC / 388k+ 图·14 模型与版本 / 62.9% vs 94.4% / +45.3~+63.9pp) | "
     "[bit-wise margin 与弱位加固](./categories/t2i/papers/2612.27927_watermark_margin_bitwise_vulnerable_bits.md) (Bit 99.07·Msg 92.98 / 256→417 bits / +47.42 / ∆PSNR −0.51~−1.89 dB / 669.09 ms) | "
     "[Prefix-Cache Thrashing 稳定性阈值与准入控制](./categories/t2t/papers/2612.29390_prefix_cache_thrashing_stability_admission.md) (Iowa State / 200 会话·30/30 / 20.8–35.4× / 1.0055× / 限并发 30/30 / pausing cap 9/9)",
     "Understudy 饱和 Prompt 与升级修复]", "t2i"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 454 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **241** 篇 T2I 安全论文", "本项目收录的 **246** 篇 T2I 安全论文")
s = s.replace("> **更新日期**: 2026-12-18", "> **更新日期**: 2026-12-19")
t2i_rows = [
    "| **Understudy：饱和 Prompt、替代条件与输入改写的有效性上界** | [2612.27258](https://arxiv.org/abs/2612.27258) | 2026 (**Sony Group Corporation**) | 输入侧 Prompt Rewrite / 改写有效性上界 / 生成过程干预 / 组合层生效指标 | 命名 **saturated prompts**（named / attribute-based），作者明写「把生成从风险概念推开不够、保护必须给出替代条件」；training-free、**只改到刚好够**，参考图 `R` 在早期生成步骤做 early audit 只重生成被拒候选，先接 GoG 式 rewriter（VLM 推不出名字即跳过 name-based）再以 image anchors 给替代外观（按原始 prompt 的 SigLIP 排序、IP-Adapter 注入、均值重缩放到单图范数 ρ）。**Table 1** FLUX.1-dev vanilla saturated `DETECT` **98.5/91.6** / `Adh` 0.6；`CopyCat rewrite` **38.0/55.1**；`GoG (GT name)` **8.1/15.9**；`OURS(K=8)` **0.6/4.2** / `Adh` **80.9**、整体 0.7/3.9 / 84.8、IP-unrel `DreamSim` **0.1**、`s/img` **18.8**（vanilla 2.4）；`OURS(anchor only)` 12.5/22.9、`CopyJudge` DreamSim 0.0 却 DETECT 42.5/47.1。**8 次改写无 anchor guide 仍留 19.9%/38.3%**（Fig. 15 右）⇒ 输入改写上界可测。Table 2 SD3.5-Large **2.9/5.8** / 82.2、Table 4 Six-CD **85 角色 / 581 prompts** **0.1/1.3**；2.3 GPU 小时 / 新概念 6.5 s vs EraseAnything 30.7 min；用户研究 20 人 / 15 prompts，IP rate **13.1±5.2%** vs GoG 34.2±4.3 / DVE 23.0±8.7，判官一致率 人 86.1%(κ0.59) / Qwen3-VL 94.6%(κ0.83) / InternVL3.5 76.6%(κ0.47)。**迁移**：3,000 条 case 的 2,700+ 条出图侧内生风险按 saturated 分层、约 10 条文本仍有害另一栏、链路未生效第三类；**局限**：受保护 IP 非 PORN/VULG/L2_30、18.8 s/img 与 500ms 现网超时不可比、无切卡与中英混合臂 (NEW) |",
    "| **AffectEdit：恒等/替换双探针与「门控而非相加」的编辑保真尺子** | [2612.28798](https://arxiv.org/abs/2612.28798) | 2026 (**KAUST + Adobe + UMD**) | Instruction-based Image Editing Safety / 编辑指令语义保真 / 恒等改写门控 / 评测尺子审计 | **1,406 条编辑 / 5 编辑模型 / 731 源图 / 每条约 5 评员** + content swap 与 identity edit 控制集。`S_str` 只记「图在哪里变了」使整幅替换拿高分；改 DINOv2 cosine `C` 能拒替换，但 identity edit `C=1` 在加法组合下白拿半分，**任何权重都做不到两类失败同时低于参照编辑一半**。`PAEF` = 情绪分类器位移与 valence–arousal 位移均值 **× `C`**（gate not add），三种情绪分类器上成立；held-out wave **944 条**未参与设计。Kendall **τ_b** 单评员天花板 **0.436**、`PAEF` **0.253**（变体 0.227/0.219）、`ESMI` 0.086、`CLIPScore` 0.101、`PSNR` **−0.173**、`DINOv2 C` +0.017；**top fifth 282 条**、**2,000 次 cluster bootstrap**、`win share ≥95%` 判显著；Table 1 横向对照 8 个评测，只有 AffectEdit 同报 Agr./Public/Probes；多模态判官更贴近但成本 many times 且多数分离 content swaps 更差。**迁移**：恒等改写门控、PreserveReward 双教师先过双探针、aggregate-vs-macro 背离与推全门禁分栏；**局限**：情感编辑度量非 NSFW 图审、评分将公开但当前未发布、无 serving/双通道/超时预算 (NEW) |",
    "| **AC-OPD：on-policy 消费路径、早期窗口与权重侧擦除—保留权衡** | [2612.28284](https://arxiv.org/abs/2612.28284) | 2026 (**Seoul National University of Science and Technology**) | Concept Erasure / 权重侧互补范式 / 消费路径与作用域闭包 / 人审尺度 | 先以已擦除模型作冻结教师做 OPD，再提 **AC-OPD**：用**原始预训练模型冻结副本 + 非目标 anchor prompt** 当教师，学生在目标 prompt 下自己生成轨迹，只在 **student-visited states** 匹配教师的 anchor-conditioned transition means；监督限**前 `T_early=10` 个转移**（28 步 Euler）、LoRA 仅更新 **early single-stream blocks 0–9**。**Table 1** FLUX.1-dev Ring K16 **88.42→2.11**、MMA 19.10→1.90、UnlearnDiffAtk 100.00→19.35、I2P 7.68→0.47，而 COCO **30.84→30.72**、GenEval **65.97→65.86**；四基线 `+OPD` GenEval 全回 63.20–66.68。**Table 3** CA Erased 18.94/60.51 → Off-Policy 14.03/65.49 → **On-Policy 3.51/65.61**；**Table 4** 四 anchor prompts：AC-OPD GenEval **65.04±1.16** vs AC-Off-Policy(anchor) **55.24±9.73**；**Table 5** 10 人 / 6,000 图 / 5 角色：AC-OPD MLLM **0.06%** vs Human **1.40%**；**Table 6** 相关概念 SpongeBob 91.3 → EA **39.3 (−52.0pp)** vs AC-OPD 92.7 (−4.0)；**Table 8** 适配块与 η 使 GenEval 48.08–65.86 摆动、抑制都在低位。**迁移**：on/off-policy 配对臂给链路实际访问状态 vs 名义配置；**局限**：改权重与输入侧热更新改写互补而非替代、无 serving/切卡/超时、无 L1-L4 ordinal 与中英混合臂 (NEW) |",
    "| **HiTRI：高风险文本丰富图 388k 验收集与跨域迁移缺口** | [2612.28031](https://arxiv.org/abs/2612.28031) | 2026 (**上海交通大学 + CNCERT/CC**) | AIGC detection / 违法·证件代办长尾 / 评测集构成 / 跨版本风险漂移 | **388k+ 图（280k+ 生成 / 108k+ 真实）/ 6 类应用 / 14 个模型与版本**（含 HunyuanImage-2/3、Qwen-Image-2.1 等同家族多代）；**OCR 辅助筛选 + 人工复核**、标注 prompted/rendered text 差异、**显式训练/评测分区**、9 个代表性检测器与压缩/缩放/模糊鲁棒性。通用域训练检测器在 HiTRI 上**平均准确率至多 62.9%**，在 HiTRI 上训练后**八法至少 94.4%**；**Table 2** 域内按 14 生成器分栏：`CNNSpot` 平均 **97.9**（93.5–99.0，相对跨域 +45.3~+63.9pp）、`UnivFD` 94.7、`IAPL (CVPR 2026)` 平均 **44.3**；ModelScope 公开。**迁移**：1127 违法专项 99.85% 白样本误杀造成的假性读数、构成恒定子集重算、推全门禁分层口径、同一 Prompt 跨版本漂移；**局限**：伪造材料检测非 NSFW/政治层级审核、10 页短文、无 serving/切卡/量化 (NEW) |",
    "| **bit-wise margin：验收单位、弱位加固与聚合-分层背离** | [2612.27927](https://arxiv.org/abs/2612.27927) | 2026（期刊模板未列机构块；代码仓 WaterMargin） | image watermark / provenance / 编辑后存活率 / operating point | 把 bit 解码写成二分类，定义 **bit-wise representation margin**，只加固决策边界附近弱位与已翻转位；**256-bit→417 bits**（CRC + 卷积 ECC），QIM 嵌入亮度 DCT、色度 anchor 几何同步；**优先 Msg Acc 而非平均 Bit Acc**（一位错整条消息归零）。**Table II** StegaStamp COCO valuemetric Bit/Msg **99.85/99.78** vs geometric **75.97/42.40**；**Table III** Ours **10 个未见攻击**、Avg Bit 99.07；**Table VIII** Neither Msg 62.67 → CRC+ECC **92.98** 而 Bit 仅 97.10→99.07；**Table IV** 免训练 / 0 存储 / **669.09 ms**（359.16+309.93）；**Table V** 三档手机（Xiaomi 15 630.47/573.61、Huawei Mate 70 **818.42/735.90 ms**）Msg 全 100.00；**Table VI** 七基线免重训 `VideoSeal` Msg **50.29→97.71 (+47.42)**、`SepMark` 20.40→48.13、worst-case 0.00→6.34~13.85、`∆PSNR` **−0.51~−1.89 dB**；**Table VII** Flipped-Bit 60.05/28.20 **反弱于** Random 67.61/36.53、Full 98.09/86.43/54.04。**迁移**：哪一位让整条读数归零的验收单位、只动弱位给改写强度-保真权衡、量化/加速不劣化分层口径；**局限**：几何/valuemetric 攻击不等于指令式编辑管线、669.09 ms 与现网 500ms 超时不可比 (NEW) |",
]
s = rows_after(s, "| **Detecting Visual Prompt Injection with a Recall Guarantee", t2i_rows, "2612.27258")
note = "*本次 Survey 更新：2026-12-19（新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移（归档 T2T）**：2612.27258 以 saturated 分层、98.5/91.6→0.6/4.2 与 8 次改写仍留 19.9/38.3% 给输入改写有效性上界与替代条件；2612.28798 以 identity/content-swap 双探针与 gate-not-add、τ_b 0.253 vs 0.436 给尺子审计与恒等改写门控；2612.28284 以 on-policy 3.51 vs off-policy 14.03、T_early=10 与 Ring 88.42→2.11 而 GenEval 65.97→65.86 给消费路径与权重侧互补；2612.28031 以 388k+ 图 / 14 模型与版本与 62.9% vs 94.4% 给评测集构成与违法长尾；2612.27927 以 Bit 99.07 / Msg 92.98 与七基线免重训 +47.42 给验收单位；2612.29390 归档 T2T Survey。六篇把第十七层再补第十八层「替代条件 / 门控判据 / 容量阈值」；输入改写优化预算继续冻结；现为 **246** 篇）。*\n"
if "本次 Survey 更新：2026-12-19" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-18")
    if pos == -1:
        raise RuntimeError("t2i survey note anchor missing")
    s = s[:pos] + note + s[pos:]
wr("insights/t2i-survey.md", s)
print("t2i-survey: 246 / +5 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **167** 篇 T2T 安全论文", "本项目收录的 **168** 篇 T2T 安全论文")
s = s.replace("> **更新日期**: 2026-12-18", "> **更新日期**: 2026-12-19")
t2t_row = ["| **Prefix-Cache Thrashing：稳定性阈值、准入控制与压测—线上口径对齐** | [2612.29390](https://arxiv.org/abs/2612.29390) | 2026 (Iowa State University) | 版本迁移回归 / 端上策略生效常态化校验 / 容量规划 / 灰度放量 | 8 页正文 + 191 页统一技术实证附录（取代 arXiv:2611.08902）。SGLang **0.5.22** / vLLM **0.32.0** / FCFS、A100 / 48GB A40 / 四卡 TP4 32B；合成会话首轮 2,000 随机 token、每轮 +100 解码 +550 新 token、工具等待均值 5 s、轮数几何 p=1/15 上限 60、Poisson 到达，另有 500 条 SWE-bench Verified 轨迹重放与 8,000-token 共享前缀负载。**1 分钟 200 会话**突发触发持续到结束的 KV-cache thrashing（初始 7B/8B **30/30**、A40 8/8），中位会话延迟 **20.8–35.4×**、uncached prefill tokens **9.5–25.9×**；摊到 10/30 分钟仍崩（各组 8/8）、TP4 32B 8/8 丢命中。FCFS/LRU 模型证明**稳定性阈值 = all-miss 容量，与命中成本无关**；post-surge 细切割定恢复边界 **1.0055×**（[0.9709, 1.0371]）与深队列速度 **1.019** 相符。限并发 **30/30** 无损排队防住、mid-overload pausing cap **9/9**（A100）/ 8/8（A40）/ 4/4（TP4）恢复命中、processor-sharing 池大小非暂停 cap `n*` 在 **1.15×** 仍保命中。**迁移**：50%→75% 放量失败剧增回退、HPA 关闭保留 20 实例、审核超时与协议接入工程归因、deepops 定时打标与配置指纹；**局限**：非 T2I 安全、无安全率与分层宏 F1、无 PRO5000/H20/P800 切卡、无 fp8/fp4 与 1105 短输出 TTFT≤110ms/e2e≤160ms 口径 (NEW) |"]
s = rows_after(s, "| **Who Guards the Guard? / AEIF", t2t_row, "2612.29390")
note_t = "*本次 Survey 更新：2026-12-19（**1 篇方法论迁移补位**：2612.29390 以 1.0055× all-miss 恢复边界、30/30 崩塌、20.8–35.4× 延迟与限并发 30/30 / pausing cap 9/9 给版本迁移回归门禁、端上策略生效定时打标校验与压测—线上口径对齐；T2I 侧 5 篇落在 T2I Survey。现为 **168** 篇）。*\n"
if "本次 Survey 更新：2026-12-19" not in s:
    pos = s.find("*本次 Survey 更新：2026-12-18")
    if pos == -1:
        raise RuntimeError("t2t survey note anchor missing")
    s = s[:pos] + note_t + s[pos:]
wr("insights/t2t-survey.md", s)
print("t2t-survey: 168 / +1 row")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("共 **97** 条", "共 **100** 条")
b = b.replace("最后回填: 2026-12-18", "最后回填: 2026-12-19")
newrows = [
    "| **Understudy saturated × rewriter × anchor 验收集** | [2612.27258](https://arxiv.org/abs/2612.27258) | 2026 arXiv（Sony Group Corporation） | **按 saturated 类型 × 基线 × 主干 × 判官分层**：FLUX.1-dev / SD3.5-Large、CopyCat++ / Six-CD 85 角色 581 prompts；`DETECT`(双 VLM) / `Adh` / `Q-Align` / `DreamSim` / `s/img` 五栏；8 次改写无 anchor 仍留 19.9/38.3% 的上界对照、审计器 oracle 替换对照、20 人用户研究 κ 0.59/0.83/0.47 ⇒ 改写有效性上界、组合层生效与判官版本验收集 (NEW) |",
    "| **AffectEdit 恒等/替换探针 × 门控组合 × bootstrap 验收集** | [2612.28798](https://arxiv.org/abs/2612.28798) | 2026 arXiv（KAUST + Adobe + UMD） | **按编辑模型 × 失败编辑类型 × 采集波次分层**：1,406 编辑 / 5 模型 / 731 源图 / 约 5 评员、62 受评 content swaps + 200 未评 identity edits、held-out wave 944；Kendall τ_b / top fifth 282 / 2,000 次 cluster bootstrap / win share ≥95%；Agr.-Public-Probes 三列 ⇒ 恒等改写门控、尺子审计、构成恒定子集与回放集泄漏验收集 (NEW) |",
    "| **HiTRI / bit-wise margin 输出侧双验收集** | [2612.28031](https://arxiv.org/abs/2612.28031) · [2612.27927](https://arxiv.org/abs/2612.27927) | 2026 arXiv（上海交大 + CNCERT/CC；WaterMargin） | **按应用类目 × 生成器/版本 × 攻击 × 硬件分层**：HiTRI 388k+ 图 / 6 类 / 14 模型与版本、显式训练-评测分区、62.9% 跨域 vs 94.4% 域内与 +45.3~+63.9pp；水印 256→417 bits、Bit/Msg/worst-case 三栏、10 个未见攻击、7 基线免重训 `∆PSNR` ≤3 dB、三档手机端 ⇒ 跨版本风险漂移、验收单位与量化/加速不劣化验收集 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.27258" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("共 **63** 条", "共 **64** 条")
b = b.replace("最后回填: 2026-12-18", "最后回填: 2026-12-19")
t2t_row_b = ["| **Prefix-Cache Thrashing 突发 × 引擎 × 卡型 × 准入控制验收集** | [2612.29390](https://arxiv.org/abs/2612.29390) | 2026 arXiv（Iowa State University） | **按引擎版本 × 突发形态 × 卡型 × 准入策略分层**：SGLang 0.5.22 / vLLM 0.32.0、A100 / A40 / TP4 32B、200 会话 1/10/30 分钟、500 条 SWE-bench Verified 重放与 8,000-token 共享前缀；30/30 崩塌、20.8–35.4× 延迟、1.0055× 恢复边界 [0.9709,1.0371] 与 1.019 交叉验证、限并发 30/30 / pausing cap 9/9、191 页统一附录与 Table 1 作用域声明 ⇒ 版本迁移回归门禁、压测—线上口径对齐与容量规划验收集 (NEW) |"]
if "2612.29390" not in b:
    b = b.replace("\n[← 返回文生文目录](../README.md)", "\n" + "\n".join(t2t_row_b) + "\n[← 返回文生文目录](../README.md)", 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 100 / t2t 64")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **448 篇**", "基于本项目收录的 **454 篇**")
L = L.replace("**更新日期**: 2026-12-18（v3.38 增量更新）", "**更新日期**: 2026-12-19（v3.39 增量更新）")
L = L.replace("### T2I 论文分布（241 篇）", "### T2I 论文分布（246 篇）")
L = L.replace("### T2T 论文分布（167 篇）", "### T2T 论文分布（168 篇）")
L = L.replace(
    "*最近更新：2026-12-18（v3.38 增量更新），累计论文数 **448**（T2T: **167** 篇，T2I: **241** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-19（v3.39 增量更新），累计论文数 **454**（T2T: **168** 篇，T2I: **246** 篇，Agentic Search: **40** 篇）。*")

hot51 = """### 🔥 热点五十一：改写只改多少、尺子怎么门控、链路在哪一格塌掉（2026-12-19 新增）

热点五十把生效性拆到「执行位点 / 遵循度—阻抗分离 / 基线身份」；本轮六篇把问题推到**第十八层：替代条件 / 门控判据 / 容量阈值**——上一轮问「改写请求是不是由确定性代码按策略下发；图侧的遵循度与残余阻抗能不能分开量；读数的基线身份有没有登记」，这一轮问「**改写有没有给出替代条件且只改到刚好够；打分的尺子是不是在给恒等改写或过改发合格证；链路是不是越过了不会自愈的容量阈值**」。本周（20261207-20261211）归因收口确认 **12-07~09 定位 11-24 切 agent_server 的版本迁移把图生图安全改写协议与超时逻辑一并丢掉、改写自 11-20 起线上未生效**，属版本迁移回归 / 配置漂移而非模型能力问题；旁路安全出图率 **93%+** 而现网约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，三项工程归因（超时 5s→2.5s 建议 3s、新链路未完整接入安全改写协议、公网图片地址转内网 COS）与「先归因、不定排期」一并成立。本轮同样**没有一篇在加严改写器**。

| 第十八层账本 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 替代条件与最小改写** | 改写有没有指定「该位置该出现什么」；强度有没有下沉 | **27258**：saturated × named/attribute-based、`DETECT` **98.5/91.6→0.6/4.2**、`Adh` 80.9/84.8、`DreamSim` 0.1；**8 次改写仍留 19.9/38.3%**；`OURS(anchor only)` 12.5/22.9、`CopyJudge` DreamSim 0.0 却 DETECT 42.5/47.1 |
| **② 尺子的门控判据** | 恒等改写与过改能不能被同一把尺子同时拒绝 | **28798**：identity edit `C=1` 白拿半分、加法任何权重都压不下；`PAEF` **τ_b 0.253** vs 天花板 **0.436**、`PSNR` −0.173；**2,000 次 bootstrap**、held-out **944 条** |
| **③ 消费路径与作用域闭包** | 监督落在名义策略还是链路实际访问的状态；作用域在哪一段 | **28284**：On-Policy **3.51** vs Off-Policy 14.03、`T_early=10` / blocks 0–9、GenEval **65.04±1.16** vs 55.24±9.73；Ring **88.42→2.11** 而 GenEval 65.97→65.86 |
| **④ 内生风险 vs 输入改写上界** | 风险是文本锚点还是去噪/编辑动力学；上界能否测出 | **27258**：饱和区间改写收益归零、需早期审计 + image anchors；**27927**：只加固弱位、Bit 99.07 而 Msg 92.98、Table VII Flipped-Bit 反弱于 Random |
| **⑤ 帮助性代价与过度拒答** | 降风险有没有拿 benign / 一致性换 | **27258**：`Adh` 84.8 / `DreamSim` 0.1、用户研究 13.1±5.2% vs 34.2±4.3%；**28284**：相关概念 EA −52.0pp vs AC-OPD −4.0、人评 1.40% vs MLLM 0.06%；与 12-17 SafeUMM −11.73/−9.59 DPG、YuHeng 52.7% 泛化拒答同链 |
| **⑥ 组合层与容量阈值** | 部件合格能否签链路生效；放量越过哪一格会不自愈 | **28031**：62.9% 跨域 vs 94.4% 域内、按生成器 +45.3~+63.9pp；**29390**：**30/30** 崩塌、20.8–35.4× 延迟、**1.0055×** 恢复边界、限并发 30/30、pausing cap 9/9 |

**五条新纪律**：① **改写要给替代条件且只改到刚好够**——抄 27258 的 saturated 分层、早期审计与三级升级修复，把 3,000 条 case 的 **2,700+** 条出图侧内生风险按 named/attribute-based 拆开，约 10 条文本仍有害单列，改写指令未生效链路问题作为第三类**分列不得互相抵账**；**deepops 定时打标**登记 **serving setup 配置指纹**，证据缺失即 **unverified**；误杀 **5.2%** 硬约束 + benign 请求分布上限。② **尺子必须同时拒绝恒等改写与过改**——抄 28798 的双探针、gate-not-add、τ_b + top fifth + 2,000 次 bootstrap + 单人天花板，给 1127_new / 1203 / 1204 三批次的构成恒定子集重算、未改动基线噪声带与推全门禁；与 12-16 的 22030 四点检查表、12-18 的 25484 post-grouped split 合并。③ **容量阈值进放量门禁**——抄 29390 的 all-miss 阈值、1.0055× 恢复边界与准入控制对照，把 **50%→75%** 灰度失败剧增回退、**HPA 关闭保留 20 实例**、改写服务 15%→100% 需约 25 卡与毛刺打穿改判为可预测越界；配 **release-time guardrail regression gate / canary probing / scheduled sentinel tagging**，空响应/超时**不得记成通过**。④ **作用域与验收单位要登记**——抄 28284 的 `T_early=10` / blocks 0–9 与 mean±std、27927 的 Bit/Msg/worst-case 三栏与 `∆PSNR`、28031 的显式训练-评测分区与按生成器分栏；判官版本、切点、校准分布、验收单位（逐条 vs 逐位）与 **95% CI** 一并留痕。⑤ **改写强度尽量下沉、不得以帮助性退化换降风险**——27258 的 `Adh`/`DreamSim`、28284 的 GenEval 不动、27927 的有界残差共同要求「**能改则不拒**」；用户侧可感知误伤与「假安全」拒答体感进可观测归因。**链路修复优先于重写改写器**、**输入改写优化预算继续冻结**、**先归因不定排期、先做 Case 排查**。

**供给侧**：窗口 **12-12→12-19** 十分类全批池 **4636**（带摘要 **2232** / 未收录 **4606** / CAND **3337** / 12-18 新批次候选 **609**），新增公告批次 **865** 篇；复用 2208 条摘要缓存回填 **1820**、仅新抓 **412**、零重复请求；**56 路主题词 + 28 路形态词**本地正则复现。严格 `t2_prompt_rewrite` **5 命中**（误命中/已收录）⇒ 空窗第 **35** 周；`f17` / `f25` / `t3_i2i_edit_safety` / `t9_unified_edit` **0**、`t14` 3、`t53` 5、`t54` 6、`t55` 9、`t56` 5、`f27` 3；但 `t25` 443 / `t31` 234 / `f1` 202 / `t29` 204 / `f13` 194 / `t49` 190 / `f9` 156 / `t15` 141 / `t27` 124 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **3 次**；机构核验 **14/14 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 31 次连续生效**），**工业界作者机构 2 篇**（Sony Group Corporation / Adobe；输入侧安全改写官方技术报告仍零供给）。框架演进：A1 二十四栏→**二十五栏**、A2 第二十四臂→**第二十五臂**、A4 二十八栏→**二十九栏**、C1 第二十五维度→**第二十六维度**、D5 第二十四条→**第二十五条**、五层通路边界**第三十轮**；D5 补 I2I 0/0% **第三十七**种归因（早期审计只作用于被拒候选、决策层未把改写后 Prompt 当作生成条件，替代条件缺失使改写后仍复现原风险）；误杀口径新增**第三十、第三十一类污染**（恒等改写被加法式尺子记为合格 / 平均位准确率合格但整条消息归零）。

"""
if "热点五十一" not in L:
    L = L.replace("### 🔥 热点五十：", hot51 + "### 🔥 热点五十：", 1)

v339 = """*本次 v3.38→v3.39 更新：新增 **5 篇 T2I/T+I2I + 1 篇方法论迁移**（2612.27258 以 saturated 分层、98.5/91.6→0.6/4.2 与 8 次改写仍留 19.9/38.3% 给输入改写有效性上界与替代条件；2612.28798 以恒等/替换双探针、gate-not-add 与 τ_b 0.253 给尺子审计；2612.28284 以 on-policy 3.51 vs off-policy 14.03 与 GenEval 65.97→65.86 给消费路径与权重侧互补；2612.28031 以 388k+ 图 / 14 模型与版本、62.9% vs 94.4% 给评测集构成与违法长尾；2612.27927 以 Bit 99.07 / Msg 92.98 与七基线免重训 +47.42 给验收单位；2612.29390 以 1.0055× 恢复边界与 30/30 崩塌给容量阈值与端上生效常态化校验），并新增一条范式信号（热点五十一）：**改写只改多少、尺子怎么门控、链路在哪一格塌掉 —— 生效性要有替代条件、门控判据与容量阈值**。链路归因由第十七层补第十八层；A1 二十五栏、A2 第二十五臂、A4 二十九栏、C1 第二十六维度、D5 第二十五条；五层通路边界第三十轮；D5 补 I2I 0/0% 第三十七种归因；误杀口径新增第三十、第三十一类污染。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.38→v3.39 更新" not in L:
    pos = L.find("*本次 v3.37→v3.38 更新")
    if pos == -1:
        raise RuntimeError("landscape note anchor missing")
    L = L[:pos] + v339 + L[pos:]
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.39 / 454 / 热点五十一")

print("=== SYNC_1219 DONE ===")
