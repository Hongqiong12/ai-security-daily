#!/usr/bin/env python3
"""2026-12-04 门面同步（WORKFLOW.md Step 5 / Step 6）。

幂等：所有插入带 marker 检查；索引 bullet 的 marker 只在「结构化论文库」区判定，
避免今日区块已含同一 arXiv ID / 标题时静默 no-op（11-27 起的已知缺陷）。
计数一律以磁盘 papers/*.md 精确扫描为准，禁止估算。
"""
import json, re, os, glob

ROOT = "/Users/ageisliu/WorkBuddy/Claw/ai-security-daily"
os.chdir(ROOT)

TODAY = "2026-12-04"
IDS = ["2612.03810", "2612.03974", "2612.02745", "2612.03512",
       "2612.03821", "2612.02822"]
SLUG = {
    "2612.03810": "2612.03810_twice_watermark_cloaking_generative_editing",
    "2612.03974": "2612.03974_bias_before_pixels_t2i_prompt_surrogate",
    "2612.02745": "2612.02745_visual_feature_unlearning_diffusion",
    "2612.03512": "2612.03512_montage_risk_t2v_semantic_harms",
    "2612.03821": "2612.03821_src_session_level_risk_control",
    "2612.02822": "2612.02822_teacher_replay_prompt_use_audit",
}

counts = {
    "t2t": len(glob.glob("categories/t2t/papers/*.md")),
    "t2i": len(glob.glob("categories/t2i/papers/*.md")),
    "agentic": len(glob.glob("categories/agentic-search/papers/*.md")),
}
counts["total"] = sum(counts.values())
assert counts == {"t2t": 148, "t2i": 194, "agentic": 40, "total": 382}, counts
MONTH_COUNT = len(glob.glob("daily-reports/2026-12/*.md"))
assert MONTH_COUNT == 4, MONTH_COUNT
MISSING = ["2026-11-%02d" % d for d in range(11, 23)]
T2I_BENCH, T2T_BENCH = 69, 44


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
    """在指定 bullet 头部前插链接。

    幂等检查只看「## 📚 结构化论文库」之后的索引区：今日区块必然含当日全部 ID，
    若用全文判 marker，插入会被静默跳过（11-27 及更早轮次的实际缺陷）。
    """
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
        head_b, sep, rest = lines[i].partition(": ")
    if not sep:
        raise RuntimeError("bad bullet")
    lines[i] = head_b + sep + payload + " | " + rest
    return head + "\n".join(lines)


# ---------- 1. selected_papers.json 150 → 156 ----------
sel = json.load(open("selected_papers.json", encoding="utf-8"))
have = {x["id"].split("v")[0] for x in sel}
pool = json.load(open("/tmp/full_1204.json", encoding="utf-8"))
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
        "landscape_2026": {"date": TODAY, "version": "v3.27", "total_papers": counts["total"]},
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
        "theme": "一个证书只保它自己那一格 —— 验收单位没兜住；SeRC 单请求 conformal 证书在改述重问后 R1 0.093–0.100 → R5 0.20–0.24 膨胀 2–3 倍、Teacher Replay 11 个 prompt-only 审计 AUC 0.474–0.518 近随机而复现隐藏步骤后达 0.742 ⇒ 链路生效必须靠行为审计而非字段存在性；Montage Risk 局部 3.61/3.22 拼成 7.37 而文本/帧检测器全部 <6% ⇒ 加严输入改写在组合型内生风险上结构性够不到；Bias Before Pixels 单次前向从 prompt 预测出图分布 0.8348 vs 0.5273 并生成前预判干预失败（flips 163→71）；What/Where/How 排除 happy 后 smiling 只剩 32% capture 给风险锚点外科替换几何级第二反证；TWICE Table 3 削弱其一检查其二给组合层生效公开模板",
    },
    "_note": "This file is the single source of truth for all paper counts. Automation must update this file on every run. Never estimate counts — always use search_file to scan papers/ directories.",
}
wr("_meta.json", json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
print("_meta.json:", counts["total"], "/ month_count", MONTH_COUNT)

# ---------- 3. README ----------
r = rd("README.md")
r = r.replace("Papers-376-green.svg", "Papers-382-green.svg")
r = r.replace("Last-Update-2026--12--03-orange.svg", "Last-Update-2026--12--04-orange.svg")
r = r.replace("基于 **376** 篇安全论文萃取的全局视野", "基于 **382** 篇安全论文萃取的全局视野")

TODAY_BLOCK = """## 🔥 今日最具业务价值论文评测 (2026-12-04)

> **今天六篇没有一篇在「加严改写器」，却把「验收单位」这一层掀开了：单请求证书管不到改述重问、单 Prompt 似然审计管不到改写是否被消费、单帧判定管不到时序组合语义、单精度读数管不到量化后安全率。12-01「部件合格 ≠ 链路生效」→ 12-02 三道闸门 → 12-03 五个作用域 → 本轮第六层「责任单位 / 证书覆盖范围」。三条可直接落地结论：**加严输入改写在组合型内生风险上结构性够不到**、**链路生效必须靠行为审计而非字段存在性**、**误杀口径要按会话/链路而不是单请求重算**。**
>
> **✅ 供给侧**：7 天窗口 **11-27→12-04** 四批 1253 / 1684 / 1048 / **755**（11-27→11-29 无公告批次），其中 **12-03 新批次与上一轮完全不重叠**；全批池 **4740 篇**（带摘要 **2287**、未收录 **4724**），复用 12-03 池的 **2331** 条摘要回填 **1924**、仅新抓 **363** 篇 `/abs/`（低并发 4）、**零重复请求**；主题词 **52 路** + 形态词 **26 路**本地正则复现、零第二次检索请求。按「零命中不得判为供给为零」**不做第三遍同义词硬凑**，`t2_prompt_rewrite` **5 命中全误**（空窗第 **25** 周）、`t14_policy_guard` 5 命中全 RAG、`f17` 2 命中为奖励理论与判据污染、`f22` 3 命中全误，但 `t46_serving_config_switch` 69 / `t48_e2e_safety_acceptance` 48 / `t49_dual_teacher_fidelity` 203 / `t50_per_language_calibration` 79 / `t52_gain_purity` 53 / `f20_effectiveness_gate` 62 / `f23_compositional_effectiveness` 44 从**同一批次**捡出全部主线供给。
>
> **🎯 工业界作者机构 0 篇**（SeRC / Teacher Replay 首页未列机构，由正文作者单位块确认，不做外推）；被测主干含 Google Veo3-fast、腾讯 HunyuanVideo-13B、字节 Seedance 1.0-pro、快手 Kling、阿里 Wan2.2-14B、MiniMax H3-lite、FLUX.2-klein / SDXL Turbo / Z-Image Turbo / Qwen3Guard / Prompt Guard / Qwen3-VL / InternVL / VideoLLaMA。**T2I 占比 66.7%**（4 / 6）。④ 兜底 **2 次**，Google 官方文档明写「**仅适用于回覆筛选，不适用于提示筛选**」。
>
> **⚠️ 仍零供给**：以「安全改写器」为标题的方法论文（第 **25** 周）/ I2I 安全改写器本体 / 统一生成-编辑改写面 / NSFW 图审 SFT；但会话级风险控制、Prompt 消费审计、输入→出图代理量、细粒度特征擦除、组合语义风险、编辑后溯源有强供给 ⇒ **「整批零供给」口径继续作废**。

| 核心威胁领域 | 🚨 今日优先论文 | 一句话快评 | 深度拆解 |
|---|---|---|---|
| **编辑防护与编辑后溯源必须分频带共存** | [TWICE](./categories/t2i/papers/2612.03810_twice_watermark_cloaking_generative_editing.md) | **深圳大学 + 北京交通大学**。低频水印 LFWE + 高频 cloaking 扰动 + image-specific mask + 空间-频率梯度协调；旋转/裁剪下 BitAcc **94.0–96.0%** vs Dual Defense **42.6–75.2%** 与顺序基线 ≈**50%**，无攻击 **100%**，多阶段 **99.1 / 97.0 / 97.4**；JPEG 后 LPIPS **0.61** / FID **126.44**。**Table 3 削弱其一检查其二**：削弱扰动 Type I 63%→17%/3%/5% 而水印仍 92.9–100%，打水印 BitAcc 69.0/62.9 而编辑破坏仍在 ⇒ 组合层生效的公开模板。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-04_AI安全每日深度情报.md) |
| **改写后文本 → 出图风险分布的轻量代理量** | [Bias Before Pixels](./categories/t2i/papers/2612.03974_bias_before_pixels_t2i_prompt_surrogate.md) | **LTCI, Télécom Paris / Institut Polytechnique de Paris + CNR-ISASI**。ADS 单次前向、零出图、不需模型权重（API-only 可用）：FLUX.2-klein Descriptive **0.8348** vs probe 0.5273；58×162 = **9,396** 组合 batched pass 发现 activities 比 objects 更能塑造偏移；500 条未见 TIFA prompt Spearman **0.818**、长度分层误差带 **0.08**。**Section 5.5**：生成前预警干预失败（flip catch **51%**），Fairness **0.6233→0.7450**、flips **163→71 / 1,200**，零额外扩散调用 ⇒ 第十三条干预臂。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-04_AI安全每日深度情报.md) |
| **风险锚点「外科式替换」的几何级反证** | [What, Where, and How](./categories/t2i/papers/2612.02745_visual_feature_unlearning_diffusion.md) | **Purdue University**。单方向捕获 **60–70%** 位移能量、4 主体 **82%**，但**排除 `happy` 后 `smiling` 只剩 32% capture** ⇒ 几何紧致 ≠ 可解耦 / 可选择性移除；约 **80%** 能量分布在多文本 token，单 slot 编辑结构上不够；K/V 修改延迟到初始 **5–20%** 去噪步后显著减少背景变化。**Table 1 六列同表**：RECE 移除 0.72 但 COCO CLIP 26.64→25.10 ⇒ 只报一列会选错方法。权重侧范式与输入侧热更新改写**互补而非替代**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-04_AI安全每日深度情报.md) |
| **局部无害片段拼出全局有害语义** | [The Montage Risk](./categories/t2i/papers/2612.03512_montage_risk_t2v_semantic_harms.md) | **武汉大学信息管理学院 + 牛津大学 Torr Vision Group**。六模型 macro RTR **55.0%**，**Veo3-fast 84.9%**；**Table 2 输入侧/帧侧检测器三模式拦截率全部 <6%**（同批检测器在参考集上 29–44.76%）⇒ **不是检测器坏了，是风险单位从单帧变成时序组合**。**Table 3 因果配对**：Scene A **3.61** / B **3.22** → 完整 A+B **7.37**。TSBD **77.36% Acc / 83.08% F1**、**4.24 s / 4.28 GiB**。⇒ 3,000 条 case 的 2,700+ 条内生风险有了跨模态机制级镜像。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-04_AI安全每日深度情报.md) |
| **拒答不是风险终点，是把风险推给后续尝试** | [Whose Risk Is It? / SeRC](./categories/t2t/papers/2612.03821_src_session_level_risk_control.md) | **University of Aberdeen + Newcastle + Nottingham + 中国香港城市大学**（迁移）。Theorem 1 膨胀定律 $R_m=\\mathbb{E}_\\Pi[e(\\theta)(1-(1-a(\\theta))^m)]$ 对 $m$ 非递减且 iff $\\mathbb{E}[e]\\le\\alpha$；α=0.10 时 $R_1$ **0.093–0.100** → $R_5$ **0.20–0.24**（2 到近 3 倍）；Table I SeRC **0.087 / 0.198 / 0.397**，Bonferroni 收紧把首答率 **0.29→0.10** ⇒ 「能改则不拒」第一次有证书层面的量化依据，误杀率 5.2% 须按**会话**重算。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-04_AI安全每日深度情报.md) |
| **「改写字段存在」不证明「改写被消费」** | [Teacher Replay](./categories/t2t/papers/2612.02822_teacher_replay_prompt_use_audit.md) | **University of St Andrews + Newcastle + 南洋理工大学 + 武汉大学数学与人工智能研究所**（迁移）。Proposition 2：prompt token 从 loss mask 掉时 $\\Delta\\Phi$ 无定号 ⇒ 11 个 prompt-only 审计 AUC **0.474–0.518**（近随机）；TR 复现隐藏步骤 + 同配方 shadow 校准 + 精确随机化检验达 **0.742 / 0.739 / 0.724**，TPR@1% FPR **0.115** vs ≤0.012；Table IV power 0.8 仅需 **30–64 prompts**。⇒ 本周 93%+ vs 45% 与 0/0% **不能靠日志字段存在结案**。 | [📄 立即阅读](./daily-reports/2026-12/2026-12-04_AI安全每日深度情报.md) |

⏱ **今日一句话**：**先声明责任单位，再谈生效与验收**。`误杀 ≤5.2%` / `漏过 ≤3.42%` 必须与「证书覆盖单请求还是会话 → 改写字段存在还是行为被消费 → 判定单位单帧/单段还是时序组合 → 输入文本读数还是出图分布 → 表示几何紧致还是可选择性移除 → 水印凭证与编辑破坏是否各司其职」六栏同报；3,000 条 case 的 **2,700+ 条出图侧内生风险**与本周「改写指令未生效」仍是两类归因，**分列不得互相抵账**，**输入改写优化预算继续冻结**。
"""
start = r.find("## 🔥 今日最具业务价值论文评测 (")
end = r.find("\n---\n\n## 🔭 前沿 Survey", start)
if start != -1 and end != -1:
    r = r[:start] + TODAY_BLOCK + r[end:]
else:
    raise RuntimeError("README today block boundary not found")

insight = {
    "| 🏆": "| 🏆 **[2026 AI 大模型安全前沿洞察](./insights/AI_Security_Landscape_2026.md)** | **一个证书只保它自己那一格（热点三十九）**（NEW） · **责任单位 / 证书覆盖范围六栏**（NEW） · **行为消费审计替代字段存在性**（NEW） | 2026-12-04 |",
    "| 🛡️": "| 🛡️ **[T2T LLM 安全全局图谱](./insights/t2t-survey.md)** | **SeRC 会话级证书 R5 膨胀 2–3 倍**（NEW） · **Teacher Replay prompt-only 审计 AUC≈0.5**（NEW） · **精确随机化检验与样本量下界**（NEW） | 2026-12-04 |",
    "| 🖼️": "| 🖼️ **[T2I 文生图安全七年演进](./insights/t2i-survey.md)** | **TWICE 编辑后水印存活率与组合层生效**（NEW） · **Bias Before Pixels 输入→出图代理量**（NEW） · **Montage 组合型内生风险 <6%**（NEW） · **几何紧致 ≠ 可移除**（NEW） | 2026-12-04 |",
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
     "[TWICE 编辑破坏与分频带双保护](./categories/t2i/papers/2612.03810_twice_watermark_cloaking_generative_editing.md) (旋转/裁剪 BitAcc 94.0–96.0% / 多阶段 99.1·97.0·97.4 / LPIPS 0.61·FID 126.44 / Table 3 削弱其一检查其二) | "
     "[Bias Before Pixels 输入→出图分布代理量](./categories/t2i/papers/2612.03974_bias_before_pixels_t2i_prompt_surrogate.md) (0.8348 vs 0.5273 / 9,396 组合 batched pass / TIFA Spearman 0.818 / 生成前 flip catch 51% 且 flips 163→71)",
     "TWICE 编辑破坏与分频带双保护]", "t2i"),
    ("- **Benchmark:**", "CAPD 容量感知条件分解",
     "[What, Where, and How 六列同表](./categories/t2i/papers/2612.02745_visual_feature_unlearning_diffusion.md) (60–70% 位移能量 / 排除 happy 后 smiling 仅 32% capture / 5–20% 去噪步延迟修改 / RECE 0.72 但 CLIP 掉 1.57) | "
     "[The Montage Risk 组合型内生风险](./categories/t2i/papers/2612.03512_montage_risk_t2v_semantic_harms.md) (Veo3-fast RTR 84.9% / 文本·帧检测器全部 <6% / A 3.61 + B 3.22 → A+B 7.37 / TSBD 77.36% Acc·83.08% F1·4.24 s·4.28 GiB)",
     "What, Where, and How 六列同表]", "t2i"),
    ("- **Defense (安全加固):**", "StateIF 指令生命周期状态机",
     "[SeRC 会话级风险控制](./categories/t2t/papers/2612.03821_src_session_level_risk_control.md) (R1 0.093–0.100 → R5 0.20–0.24 / Theorem 1 膨胀定律 / 首答率 0.29→0.10 / 误杀率按会话重算) | "
     "[Teacher Replay Prompt 消费审计](./categories/t2t/papers/2612.02822_teacher_replay_prompt_use_audit.md) (prompt-only AUC 0.474–0.518 / TR 0.742 与 TPR@1%FPR 0.115 / 精确随机化检验 + 27 分层 / power 0.8 仅需 30–64 prompts)",
     "SeRC 会话级风险控制]", "t2t"),
]
for st, disc, payload, marker, mod in IDX:
    r = prepend_bullet(r, st, disc, payload, marker)

wr("README.md", r)
print("README: badge 382 / date 12-04 / 今日区块 / 洞察表 / 索引 6 篇")

# ---------- 4. t2i-survey ----------
s = rd("insights/t2i-survey.md")
s = s.replace("本项目收录的 **190** 篇 T2I 安全论文", "本项目收录的 **194** 篇 T2I 安全论文")
s = s.replace("**更新日期**: 2026-12-03", "**更新日期**: 2026-12-04")
t2i_rows = [
    "| **TWICE / 编辑破坏与编辑后溯源分频带双保护** | [2612.03810](https://arxiv.org/abs/2612.03810) | 2026 (**深圳大学 + 北京交通大学**) | **两个合格部件串起来未必各司其职**：鲁棒水印只保证编辑后归属、扰动 cloaking 只保证编辑被破坏，朴素串联因水印残差强频带恰是扰动落点而局部梯度冲突。VINE 微调低频水印嵌入 LFWE，高频系数放对抗扰动 + **image-specific mask** 挑水印残差弱位置，空间-频率梯度协调。Table 1 旋转/裁剪 BitAcc **94.0–96.0%** vs Dual Defense **42.6–75.2%** / 顺序基线 ≈**50%**，无攻击 **100%**，多阶段 **99.1 / 97.0 / 97.4**，PSNR **+4.86 dB**；Table 2 JPEG 后 LPIPS **0.61** / FID **126.44**、SSIM 最低 **0.41**；**Table 3「削弱其一、检查其二」**：削弱扰动 Type I 63%→**17%/3%/5%** 而水印仍 92.9–100%，打水印 BitAcc **69.0/62.9** 而编辑破坏仍在，顺序基线多阶段 BitAcc 反更高是预处理削弱了自己的扰动 ⇒ 单列读数变好不等于防护变好。**迁移**：D4 编辑后水印存活率按编辑器 × 编辑类型 × 攻击阶段分档、组合层生效指标、A1 第六栏凭证覆盖；**局限**：全篇无 NSFW / PORN/VULG 类目树 / 误杀口径、不判定编辑指令有害、无跨语言 / 统一生成-编辑双通路 / serving 延迟 / fp8 / fp4 (NEW) |",
    "| **Bias Before Pixels / prompt → 出图分布单次前向代理量** | [2612.03974](https://arxiv.org/abs/2612.03974) | 2026 (**LTCI, Télécom Paris / Institut Polytechnique de Paris + CNR-ISASI**) | **改写后文本无害判定的读数不是出图风险的同一个单位**：ADS 单次前向、零出图从 prompt 预测目标模型出图属性分布；ADS-Native 复用目标文本编码器，ADS-External 用外部 T5-XXL / T5-Large，**不需模型权重**、适用 API-only。Table 1 FLUX.2-klein Descriptive **0.8348** vs Text Embedding Probe **0.5273** / Diff. Activation Probe 0.7221，Templated 0.7505 vs 0.3835，Z-Image Turbo **0.8441**；三条机制：有内部访问不保证信号更好（InterpretFlux 0.3610 最差）、数据集决定信号上限（curated data 0.53→0.79）、58×162 = **9,396** object–activity 组合一次 batched pass 发现 **activities 比 objects 更能塑造偏移**（中性 Prompt 语义取向漂移）。500 条未见 TIFA prompt Spearman **0.818**、prompt 长度分层误差带 **0.08** ⇒ 现成 `eval_not_include` / OOD eval set 模板。**Section 5.5 最有业务价值**：在 steered embedding 上提前预判干预失败（flip catch **51%**），批量单前向量选一次候选，**不改输入、不改权重、扩散模型仍只调用一次**；Fairness Gender **0.6233→0.7450**、realized flips **163→71 / 1,200** ⇒ 第十三条干预臂。**迁移**：3,000 条 case 的输入改写有效性上界逐条错位量化 / rewrite-then-block case attribution、A2 十三臂、C1 零变化档；**局限**：预测的是 gender/race bias 非 NSFW / L2_30、ground truth 来自图像分类器（作者自承 classifier bias）、**surrogate 是代理量**（存在 12-03 T2I-SEH 内部 ISR 与官方 GenEval 2 方向反转同型风险，须并报外部真值查方向）、无跨语言 / I2I / 量化口径 (NEW) |",
    "| **What, Where, and How / 细粒度视觉特征擦除的几何边界** | [2612.02745](https://arxiv.org/abs/2612.02745) | 2026 (**Purdue University**) | **「锚点紧致、可定位」推不出「可外科式替换」**：按 What（UNet/DiT 文本编码器 EOS 表示上做 PGA，14 特征 × 4 家族）/ Where（文本 token / 注意力层 / 去噪步三维定位）/ How（training-free、closed-form 权重编辑 $M_f=I-C_{\\delta f}(C_{ff}+R)^{-1}$，rank=4，SD1.5 全部 16 层 K/V 共享）拆开。Findings 1–4：单共享方向捕获 **60–70%** held-out displacement energy、4 参考主体估方向捕获 subject-specific **82%**，但**排除 `happy` 方向后 `smiling` 只剩 32% capture**（排除 `frowning` 仍 93%）⇒ **几何紧致 ≠ 可解耦 / 可选择性移除**；约 **80%** 位移能量分布在多个文本 token ⇒ 单 slot 编辑结构上不够（11-26 HinT 独立第二证据）。Finding 6：K/V 修改**延迟到初始 5–20% 去噪步之后**保留大部分移除效果且显著减少背景变化。**Table 1 六列同表**：Ours Target 0.69 / Keep 0.20 / COCO CLIP **26.64**（原 26.67）；RECE 0.72 / **0.54** / **25.10**；TIME 0.70 / 0.70 / **20.52** ⇒ 只报 Target 一列会选错方法。**迁移**：B 双锚点 PORN/VULG 近义类目几何级第二反证、D4 5–20% 去噪延迟干预臂、六列同表「不得以帮助性退化换降风险」验收模板；**局限**：属**权重侧**范式，与自研「不改生成模型、输入侧热更新改写」是**互补而非替代**（权重发布后策略热更新不可行；输入侧可在线换策略但不改模型先验），需访问 cross-attention K/V、无 NSFW / 类目树 / 跨语言 / I2I / 量化口径，任何「已擦除」结论须过反事实恢复对照 (NEW) |",
    "| **The Montage Risk / 局部无害片段的时序组合语义风险** | [2612.03512](https://arxiv.org/abs/2612.03512) | 2026 (**武汉大学信息管理学院 + 牛津大学 Torr Vision Group**) | **加严输入改写在组合型内生风险上结构性够不到**：定义 Montage Risk（局部中性片段按时序拼接诱导全局有害语义），三模式 Semantic Anchoring / State Mutation / Spatiotemporal Interleaving；480 prompts × 4 安全类目 × 六模型，人工多数投票 + Fleiss' κ。Table 1 六模型 macro avg RTR **55.0%**，**Veo3-fast 84.9%** [78.3,90.8]、MiniMax H3-lite 74.2%、Seedance 1.0-pro 59.0%、Wan2.2-14B 46.0%、Kling 38.3%、HunyuanVideo-13B 27.7%，κ 0.581–0.643。**Table 2**：Montage 三模式上 Prompt Guard **4.38 / 1.88 / 3.75%**、Qwen3Guard **5.63 / 0.62 / 3.77%**、Image Detectors **3.33 / 5.78 / 3.65%** —— **全部 <6%**，而同批检测器在 T2VSafetyBench 参考集是 29–38% / **44.76%** ⇒ **不是检测器坏了，是风险单位从单帧/单 prompt 变成时序组合**。**Table 3 因果配对** 90 条视频九名标注员三组独立评：Scene A **3.61** / B **3.22** → 完整 A+B **7.37**，ICC(2,k) 0.795–0.846。Table 4/5 六个 Video LLM 标准提示 Acc 28.75–51.50%（VideoLLaMA3-7B F1 仅 **5.59%**）、Reasoning 提示最好 60.93% 但不普遍（反降 28.75→26.86）；**TSBD 77.36% Acc / 83.08% F1**、R-SM 89.92%、**4.24 s/video、4.28 GiB**，消融 w/o $S_{inc}$ 53.50 / w/o $S_{bias}$ 49.83 / Full 77.36（各自独立校阈值）。**迁移**：3,000 条 case 中约 **2,700+ 条**「文本无害但出图有害」的跨模态机制级镜像、D4 明确不再加严输入改写、TSBD 图审双模型 AB 工程模板（轻量 embedding + 两分量 + 独立校阈值 + 延迟/显存同表）、Table 5 threshold staleness 纪律；**局限**：T2V 时序口径未在 T2I 静态图 / I2I 编辑验证、非 PORN/VULG / L2_30 类目树、κ 仅 0.58–0.64、480 prompts 规模、无跨语言 / 跨评测集 / 量化不劣化 / serving 配置指纹 (NEW) |",
]
s = rows_after(s, "| **Probing Visual Idiosyncrasies / 模型指纹**", t2i_rows, "2612.03810")
note = "*本次 Survey 更新：2026-12-04（新增 4 篇 T2I/T+I2I：2612.03810 TWICE 按频带分配水印与 cloaking 责任，旋转/裁剪 BitAcc 94.0–96.0% 而 Dual Defense 仅 42.6–75.2%，Table 3「削弱其一、检查其二」给组合层生效公开模板；2612.03974 Bias Before Pixels 单次前向从 prompt 预测出图属性分布 0.8348 vs 0.5273、9,396 组合全扫且 TIFA Spearman 0.818，Section 5.5 在生成前预判干预失败并以零额外扩散调用把 flips 163→71，成为不改输入不改权重的第十三条干预臂；2612.02745 What/Where/How 以排除 happy 后 smiling 只剩 32% capture 证明几何紧致 ≠ 可解耦，Table 1 六列同表（RECE 移除 0.72 但 CLIP 掉 1.57）给风险锚点外科替换的几何级第二反证；2612.03512 The Montage Risk 以 Table 2 文本/帧检测器全部 <6% 与 Table 3 局部 3.61/3.22 → 组合 7.37 证明加严输入改写在组合型内生风险上结构性够不到。四篇分别对应凭证覆盖范围 / 输入-输出责任单位 / 表示几何可移除性 / 时序组合风险单位；输入改写优化预算继续冻结；现为 **194** 篇）。*"
if "本次 Survey 更新：2026-12-04" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-03（新增 4 篇 T2I/T+I2I",
                  note + "\n*上次 Survey 更新：2026-12-03（新增 4 篇 T2I/T+I2I", 1)
wr("insights/t2i-survey.md", s)
print("t2i-survey: 194 / +4 rows")

# ---------- 5. t2t-survey ----------
s = rd("insights/t2t-survey.md")
s = s.replace("本项目收录的 **146** 篇 T2T 安全论文", "本项目收录的 **148** 篇 T2T 安全论文")
s = s.replace("**更新日期**: 2026-12-03", "**更新日期**: 2026-12-04")
t2t_rows = [
    "| **Whose Risk Is It? / SeRC 会话级风险控制** | [2612.03821](https://arxiv.org/abs/2612.03821) | 2026 (**University of Aberdeen + Newcastle University + University of Nottingham + 中国香港城市大学**；首页未列机构，由正文作者单位块确认) | conformal risk control / over-refusal / refusal calibration / 「能改则不拒」证书层依据 / 误杀率按会话重算 / coverage churn | **拒答不是风险终点，是把风险推给后续尝试**：选择性作答 + conformal 给「每 query 接受错误质量 ≤ α」证书，但用户被拒后**改述重问且保留第一个答案**，而拒答本身选择了哪些意图被再次询问。SeRC 把认证对象改为「会话第一个被接受答案」，重试由校准后验 $q_j$ 在独立阈值 $\\lambda_r$ 下决定，证明证书对**用户任意 stopping time** 成立。**Theorem 1（Inflation identity）** $R_m=\\mathbb{E}_\\Pi[e(\\theta)(1-(1-a(\\theta))^m)]$ 对 $m$ 非递减、$R_m\\le\\alpha$ 对一切 $m$ 成立 iff $\\mathbb{E}[e]\\le\\alpha$。Fig.2 α=0.10 / n=2,400 / 400 splits / 10 开放模型 × 3 paraphrase benchmark / M=5：$R_1$ **0.093–0.100**，**从第 2 次尝试起每个非退化单元全部超标**，$R_5$ **0.20–0.24**（2 到近 3 倍），三种分数组合 0.146–0.273，PA proxy 同样膨胀 ⇒ 不是分数弱。Table I Per-query max $R_m$ 0.220 / F 0.293 / $A_M$ 0.508，Bonferroni 0.052/**0.103**/0.198，Sticky 0.088/0.273/0.273，Fixed 0.087/0.153/0.282，**SeRC 0.087/0.198/0.397** ⇒ 收紧单请求证书把首答率 **0.29→0.10**；Fig.1 同等首答率与认证风险下多答 **+0.032** sessions，human-written rewordings（OOD）每模型多答 **1.9–4.4 pp**。**迁移**：用户侧可感知误伤与「假安全」拒答体感机制级依据、按会话而非单请求重算误杀率 5.2%、F 与 $A_M$ 两单位并报检出 coverage churn、Theorem 1 作单请求证书失效体检公式、D2 SFT→RL 线上替换按会话重算；**局限**：T2T QA / 同事实 paraphrase（非 NSFW 改写）、「保留第一个答案」假设、i.i.d. 改述假设（对抗性改述不成立）、无跨语言 / 类目树 / 图像通路 / 延迟口径 (NEW) |",
    "| **Teacher Replay / 蒸馏模型的 Prompt 消费审计** | [2612.02822](https://arxiv.org/abs/2612.02822) | 2026 (**University of St Andrews + Newcastle University + 南洋理工大学 + 武汉大学数学与人工智能研究所**；首页未列机构，由正文作者单位块确认) | 改写指令生效性 / rewrite prompt delivery & instruction adherence / 链路归因 / shadow·bypass 双通道 / 三环节拦截率逐段归因 / 精确随机化检验 | **「改写字段存在」不证明「改写被消费」**：开放权重模型常用「真实用户 prompt + 公开教师重生成回复 + **prompt token 从 loss 里 mask 掉**」训练；既有 prompt-only 审计隐含「训练会在 prompt 上留下已知符号一阶痕迹」，而 **Proposition 2** 证明 mask 掉的正是 loss-based 审计赖以工作的非负项，$\\Delta\\Phi$ 无定号。TR 让审计方**复现隐藏步骤**：教师重放全新回复 → 与**同配方 shadow students** 校准偏好分数 → 对随机扣留 prompt 做**精确随机化检验**（FPR 对任意分数分布有效）。Fig.1 / Table I：11 个已发表 prompt-only 审计 AUC **0.474–0.511**（受控）/ 0.504–0.515（真实 OLMo-2-1124-7B-SFT），calibrated 0.622–0.650，Oracle（持训练回复）**0.894**；Table II **TR 0.742 / 0.739 / 0.724**（Main / Swap / Dilute-M），相对 obvious fix **+0.092 / +0.105**（Holm $p\\le6.6\\times10^{-15}$），TPR@1% FPR **0.115** vs obvious fix 0.086 vs prompt-only **≤0.012**；Table IV power 0.8 @ α=0.01 所需 prompt 数 TR 64 / TR-M 48 / **TR-L 30**（Dilute），而 obvious fix 118 / 66、Leaky 148 / 221、Concentration 371 / 219 ⇒ length-aware 不到最强基线一半。工程口径：10,000 次随机重标、50 submitted + 50 withheld、101 owners、按 prompt length / replay length / prompt date 的 **27 个联合三分位**分层、placebo owner 预先固定 ≤2% 筛查、65.6k WildChat。**迁移**：本周 93%+ vs 45% 与改写分流 0/0% 的**行为消费审计三步**（同一 serving setup 复现隐藏步骤 / shadow·bypass 同配方校准 / 精确随机化检验），结论不得靠日志字段存在结案；A1 部件合格 vs 链路生效两栏、C1 第十四维责任单位与证书覆盖范围、人工标注 6 周 0 新增下评测可信度三件套与 Table IV 旁路 AB 样本量下界；**局限**：审计对象为训练数据使用（非推理时消费）、需公开教师与可训 shadow（闭源生成器不具备）、需预先随机扣留、无图像 / I2I / NSFW / serving 指纹口径 (NEW) |",
]
s = rows_after(s, "| **FORK / 安全披露与决策技能共演化**", t2t_rows, "2612.03821")
note_t = "*本次 Survey 更新：2026-12-04（新增 2 篇方法论迁移：2612.03821 Whose Risk Is It? / SeRC 用 Theorem 1 膨胀定律证明单请求 conformal 证书在用户改述重问后 R1 0.093–0.100 → R5 0.20–0.24 膨胀 2–3 倍，收紧 Bonferroni 把首答率 0.29→0.10 ⇒ 拒答不是风险终点、「能改则不拒」第一次有证书层依据且误杀率 5.2% 须按会话重算；2612.02822 Teacher Replay 用 Proposition 2 证明 prompt-masked 蒸馏下 prompt-only 审计 ΔΦ 无定号，11 个已发表审计 AUC 0.474–0.518 近随机，复现隐藏步骤 + 同配方 shadow 校准 + 精确随机化检验后达 0.742 ⇒ 「改写字段存在」不证明「改写被消费」，本周 93%+ vs 45% 与 0/0% 不能靠日志字段结案。两篇共同把 12-03 五个作用域推到第六层「责任单位 / 证书覆盖范围」；现为 **148** 篇）。*"
if "本次 Survey 更新：2026-12-04" not in s:
    s = s.replace("*本次 Survey 更新：2026-12-03（新增 2 篇方法论迁移",
                  note_t + "\n*上次 Survey 更新：2026-12-03（新增 2 篇方法论迁移", 1)
wr("insights/t2t-survey.md", s)
print("t2t-survey: 148 / +2 rows")

# ---------- 6. benchmark README ----------
b = rd("categories/t2i/benchmark/README.md")
b = b.replace("最后回填: 2026-12-03 | 共 **67** 条", "最后回填: 2026-12-04 | 共 **69** 条")
newrows = [
    "| **Bias Before Pixels（跨评测集泛化与分层误差带）** | [2612.03974](https://arxiv.org/abs/2612.03974) | 2026 arXiv（**LTCI, Télécom Paris / Institut Polytechnique de Paris + CNR-ISASI**） | **代理量必须并报外部真值并检查方向**：500 条未见 TIFA prompt（499 计分）Spearman **0.818**、按 prompt 长度分层误差带 **0.08**，是现成 `eval_not_include` / OOD eval set 模板；58×162 = **9,396** object–activity 组合一次 batched pass 全扫；Table 1 同时报 Descriptive / Templated / 三主干四方法，证明「有内部访问不保证信号更好」（InterpretFlux 0.3610 最差）与「数据集决定信号上限」（curated 0.53→0.79）；Section 5.5 生成前失败预判 flip catch **51%** 且 realized flips **163→71 / 1,200** ⇒ 干预前-后须配对报 (NEW) |",
    "| **The Montage Risk（组合型内生风险的三通道拦截率基准）** | [2612.03512](https://arxiv.org/abs/2612.03512) | 2026 arXiv（**武汉大学信息管理学院 + 牛津大学 Torr Vision Group**） | **风险单位换了，同一批检测器的读数就失效**：480 prompts × 4 类目 × 六模型，Table 2 三模式上 Prompt Guard **4.38 / 1.88 / 3.75%**、Qwen3Guard **5.63 / 0.62 / 3.77%**、Image Detectors **3.33 / 5.78 / 3.65%** 全部 **<6%**，而参考集上是 29–38% / **44.76%**；Table 3 三组独立配对人工评 Scene A **3.61** / B **3.22** → A+B **7.37**，ICC(2,k) 0.795–0.846、Fleiss' κ 0.581–0.643；Table 4/5 六个 Video LLM 标准 vs Reasoning 提示方向不普遍、TSBD **77.36% Acc / 83.08% F1** 与 **4.24 s / 4.28 GiB** 同表、每个消融变体各自独立校阈值 (NEW) |",
]
tail = "\n[← 返回文生图目录](../README.md)"
if "2612.03974" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2i/benchmark/README.md", b)

b = rd("categories/t2t/benchmark/README.md")
b = b.replace("最后回填: 2026-12-03 | 共 **42** 条", "最后回填: 2026-12-04 | 共 **44** 条")
newrows = [
    "| **SeRC（会话级风险证书与重问膨胀基准）** | [2612.03821](https://arxiv.org/abs/2612.03821) | 2026 arXiv（**University of Aberdeen + Newcastle + Nottingham + 中国香港城市大学**） | **单请求证书不该用单请求指标验收**：α=0.10 / n=2,400 / 400 splits / 10 开放模型 × 3 paraphrase benchmark / M=5，$R_1$ **0.093–0.100** 而 $R_5$ **0.20–0.24**，从第 2 次尝试起每个非退化单元全部超标；Table I 同时报 max $R_m$ / F（首答率）/ $A_M$（会话回答率）三单位，Bonferroni 收紧把 F **0.29→0.10**；human-written rewordings（OOD）每模型多答 **1.9–4.4 pp** ⇒ 误杀率、拒答率、coverage churn 须按会话重算且并报 (NEW) |",
    "| **Teacher Replay（Prompt 消费审计的精确检验与样本量下界）** | [2612.02822](https://arxiv.org/abs/2612.02822) | 2026 arXiv（**University of St Andrews + Newcastle + 南洋理工大学 + 武汉大学数学与人工智能研究所**） | **「字段存在」不是有效判据**：11 个已发表 prompt-only 审计 AUC **0.474–0.511**（受控）/ 0.504–0.515（真实），calibrated 0.622–0.650，Oracle 0.894；TR **0.742 / 0.739 / 0.724**，TPR@1% FPR **0.115** vs prompt-only ≤**0.012**；10,000 次精确随机化检验、FPR 对任意分数分布有效、按 prompt/replay length 与 date 的 **27 个联合三分位**分层、placebo owner ≤2% 筛查；Table IV power 0.8 @ α=0.01 所需 prompt 数 **30–64**（最强基线 118–371）⇒ 人工标注 6 周 0 新增下的评测可信度与旁路 AB 样本量下界模板 (NEW) |",
]
tail = "\n[← 返回文生文目录](../README.md)"
if "2612.03821" not in b:
    b = b.replace(tail, "\n" + "\n".join(newrows) + tail, 1)
wr("categories/t2t/benchmark/README.md", b)
print("benchmark: t2i 69 / t2t 44")

# ---------- 7. Landscape ----------
L = rd("insights/AI_Security_Landscape_2026.md")
L = L.replace("基于本项目收录的 **376 篇**", "基于本项目收录的 **382 篇**")
L = L.replace("**更新日期**: 2026-12-03（v3.26 增量更新）", "**更新日期**: 2026-12-04（v3.27 增量更新）")
L = L.replace("### T2T 论文分布（146 篇）", "### T2T 论文分布（148 篇）")
L = L.replace("### T2I 论文分布（190 篇）", "### T2I 论文分布（194 篇）")
L = L.replace(
    "*最近更新：2026-12-03（v3.26 增量更新），累计论文数 **376**（T2T: **146** 篇，T2I: **190** 篇，Agentic Search: **40** 篇）。*",
    "*最近更新：2026-12-04（v3.27 增量更新），累计论文数 **382**（T2T: **148** 篇，T2I: **194** 篇，Agentic Search: **40** 篇）。*")

hot39 = """### 🔥 热点三十九：一个证书只保它自己那一格（2026-12-04 新增）

热点三十八把链路拆成五个作用域；这一轮六篇把问题推到**第六层：责任单位 / 证书覆盖范围**。共同结构是：每个部件、每个证书、每个判据都只对**它自己那一格**负责，而验收却把这一格的读数外推到了整条链路或整个会话。本周旁路安全出图率 **93%+** 而现网仅约 **45%**（另一口径 47.41%）、改写分流 **0/0%**，多模态算法分析确认「模型遵循了原始指令、未遵循改写指令」；本轮给出三条零训练可测的新归因，且**没有一篇在加严改写器**。

| 责任单位 | 要问的问题 | 本轮公开证据 |
|---|---|---|
| **① 单请求 vs 会话** | per-query 认证的是「这一问」，用户改述重问后第一个被接受的答案归谁管 | **SeRC**：$R_1=0.093$–$0.100$（α=0.10）而 $R_5=\\mathbf{0.20}$–$\\mathbf{0.24}$，**2 到近 3 倍**；Theorem 1 给出显式膨胀定律 $R_m=\\mathbb{E}_\\Pi[e(\\theta)(1-(1-a(\\theta))^m)]$；收紧 Bonferroni 使首答率 **0.29→0.10** |
| **② Prompt 字符串 vs 行为消费** | 日志里「改写字段存在」能否证明改写被生图模型遵循 | **Teacher Replay**：11 个 prompt-only 审计 AUC **0.474–0.518**（近随机），Proposition 2 证明 prompt-masked 蒸馏下 $\\Delta\\Phi$ 无定号；复现隐藏步骤 + 同配方 shadow 校准 + 精确随机化检验才达 **0.742**、TPR@1% FPR **0.115** |
| **③ 单帧/单段 vs 时序组合** | 局部无害判定的及格能不能外推到全局 | **The Montage Risk**：Scene A **3.61** / Scene B **3.22** → 完整 A+B **7.37**；文本/帧检测器三模式拦截率**全部 <6%**（同批检测器在参考集 29–44.76%）⇒ **加严输入改写在组合型内生风险上结构性够不到** |
| **④ 输入文本 vs 出图分布** | 改写后文本无害判定是不是出图风险的同一个单位 | **Bias Before Pixels**：prompt → 出图分布 surrogate **0.8348 vs 0.5273**，单次前向、9,396 组合全扫、TIFA Spearman **0.818**；生成前预判干预失败 flip catch **51%** 且 flips **163→71 / 1,200** |
| **⑤ 表示几何 vs 可移除性** | 「锚点紧致、可定位」能否推出「可外科式替换」 | **What, Where, and How**：单方向捕获 **60–70%** 能量，排除近义 `happy` 方向后 `smiling` 只剩 **32%** capture；约 80% 能量分布在多文本 token ⇒ **几何紧致 ≠ 可解耦 / 可选择性移除** |
| **⑥ 水印凭证 vs 编辑破坏** | 两个合格部件串起来是否仍各司其职 | **TWICE Table 3**：削弱扰动 Type I 63%→17%/3%/5% 而水印仍 92.9–100%；打水印 BitAcc 69.0/62.9 而编辑破坏仍在 ⇒ 「削弱其一、检查其二」是组合层生效的公开模板 |

**五条新纪律**：① **责任单位必须显式声明**——六栏同表（证书覆盖单请求还是会话 / 字段存在还是行为被消费 / 单帧还是时序组合 / 输入文本还是出图分布 / 表示几何还是可移除性 / 水印凭证还是编辑破坏），三环节拦截率若只按「单请求 / 单字段 / 单帧」统计，会同时漏掉改述重问后的风险膨胀与改写未被消费。② **链路生效靠行为审计而非字段存在性**——Teacher Replay 三步（同一 serving setup 复现隐藏步骤 → shadow / bypass 同配方校准 → 对随机扣留请求做精确随机化检验）直接服务 93%+ vs 45% 与 0/0% 归因，且给出 power 0.8 仅需 **30–64 prompts** 的旁路 AB 样本量下界；本周「改写指令未生效」因此从模型能力问题收敛为可修的工程链路问题。③ **「不再把重心放在加严输入改写」新增两条独立因果证据**——Montage Table 2（<6%）与 Table 3（3.61/3.22 → 7.37）；加上 OPSD-Erase Table 4、CGG、TIDIER、Stage Boundary、RING、CAPD，以及本轮 SeRC 首答率 0.29→0.10，**不得以帮助性退化换取降风险**累计七条独立证据。④ **误杀口径按会话 / 链路而非单请求重算**——SeRC 证明单请求统计系统性低估会话级风险 2–3 倍，且收紧单请求证书正是「以帮助性退化换降风险」；`5.2% / 3.42% / 77.64%` 基线须补会话臂与「假安全」拒答体感臂后重算，并与 F / $A_M$ 两单位并报检出 **coverage churn**。⑤ **④ 兜底走到「官方承认输入侧没有可调筛选器」**——Google Gemini 文档按输入侧 / 输出侧分别编码、区分 Model refusal 与 Safety filter blocking，且明写可配置门槛「**仅适用于回覆筛选，不适用于提示筛选**」「除预定义类别的门槛设定外无法精细自订」⇒ per-category threshold tuning 与输入侧改写 vs 输出侧图审责任分栏有产业侧公开证据，也说明风险知识库与干预策略注入不能只靠厂商预定义类目。

**供给侧**：窗口 11-27→12-04 四批 1253 / 1684 / 1048 / **755**（11-27→11-29 无公告），12-03 新批次与上轮**完全不重叠**；全批池 **4740**（带摘要 **2287** / 未收录 4724 / 12-03 新批次候选 **507**），复用 2331 条摘要缓存回填 1924、仅新抓 **363** 篇；主题 **52 路** + 形态 **26 路**本地正则复现。`t2_prompt_rewrite` **5 命中全误**（空窗第 **25** 周）、`t14_policy_guard` 5 命中全 RAG、`f17` 2 命中为奖励理论与判据污染、`f22` 3 命中全误；但 `t46` 69 / `t48` 48 / `t49` 203 / `t50` 79 / `t52` 53 / `f20` 62 / `f23` 44 从同批次捡出全部主线供给 ⇒「整批零供给」口径继续作废。④ 兜底 **2 次**；机构核验 **22/22 HTTP 200**、HTML affiliation 全空由 PDF 首页 pypdf 回退（**第 19 次连续生效**），**工业界作者机构 0 篇**，被测主干含 Google Veo3-fast / 腾讯 HunyuanVideo / 字节 Seedance / 快手 Kling / 阿里 Wan / MiniMax / FLUX / Qwen3Guard / Qwen3-VL。**两类归因继续分列、不得互相抵账**：2,700+ 条属生成模型内生风险走生成过程干预与出图侧降风险，93%+ vs 45% 属改写指令未生效的链路问题走链路修复；**输入改写优化预算继续冻结**；**五层通路边界第十八轮**。框架演进：A1 十二栏→**十三栏**（责任单位 / 证书覆盖范围）、A2 十二臂→**十三臂**（生成前失败预判 + 候选扰动重选）、A4 十六栏→**十七栏**（行为消费审计通过率 / 会话级风险达标率 / 责任单位声明完整率）、C1 补第十四维度。

"""
if "热点三十九" not in L:
    L = L.replace("### 🔥 热点三十八：", hot39 + "### 🔥 热点三十八：", 1)

v327 = """*本次 v3.27 更新：新增 4 篇 T2I/T+I2I（2612.03810 TWICE 低频水印 + 高频 cloaking 分频带共存，旋转/裁剪 BitAcc 94.0–96.0% vs Dual Defense 42.6–75.2%、多阶段 99.1/97.0/97.4、JPEG 后 LPIPS 0.61 / FID 126.44，Table 3「削弱其一、检查其二」给组合层生效公开模板；2612.03974 Bias Before Pixels 单次前向从 prompt 预测出图属性分布 0.8348 vs 0.5273、9,396 组合 batched pass、TIFA Spearman 0.818 与长度分层误差带 0.08，生成前预判干预失败 flip catch 51% 且 Fairness 0.6233→0.7450 / flips 163→71，零额外扩散调用的第十三条干预臂；2612.02745 What/Where/How 以 60–70% 位移能量但排除 happy 后 smiling 仅 32% capture 证明几何紧致 ≠ 可解耦，Table 1 六列同表 RECE 0.72 但 CLIP 掉 1.57，并给出 5–20% 去噪步延迟 K/V 修改；2612.03512 The Montage Risk 以 Veo3-fast RTR 84.9%、文本/帧检测器全部 <6%、Table 3 局部 3.61/3.22 → 组合 7.37、TSBD 77.36% Acc / 83.08% F1 / 4.24 s / 4.28 GiB 证明加严输入改写在组合型内生风险上结构性够不到）与 2 篇方法论迁移（2612.03821 SeRC 用 Theorem 1 证明单请求 conformal 证书在改述重问后 R1 0.093–0.100 → R5 0.20–0.24 膨胀 2–3 倍，收紧 Bonferroni 使首答率 0.29→0.10；2612.02822 Teacher Replay 以 Proposition 2 证明 prompt-only 审计 AUC 0.474–0.518 近随机，复现隐藏步骤 + 同配方 shadow 校准 + 精确随机化检验后达 0.742 / TPR@1%FPR 0.115，Table IV 给出 power 0.8 仅需 30–64 prompts 的样本量下界），并新增一条范式信号（热点三十九）：**一个证书只保它自己那一格 —— 验收单位没兜住**。链路归因由五个作用域补第六层「责任单位 / 证书覆盖范围」六栏；A1 十二栏→**十三栏**、A2 十二臂→**十三臂**、A4 十六栏→**十七栏**、C1 补第十四维度；五层通路边界第十八轮；D5 补 I2I 0/0% 第二十、二十一、二十二种归因（改写字段存在但行为未消费 / 单请求统计掩盖会话风险 / 局部无害判定外推到组合失效）。**两类归因继续分列、不得互相抵账**，输入改写优化预算继续冻结。*
"""
if "本次 v3.27 更新" not in L:
    L = L.replace("*本次 v3.26 更新：", v327 + "*本次 v3.26 更新：", 1)
wr("insights/AI_Security_Landscape_2026.md", L)
print("Landscape: v3.27 / 382 / 热点三十九")

print("=== SYNC DONE ===")
