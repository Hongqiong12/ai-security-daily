#!/usr/bin/env python3
"""2026-12-23 分层筛选（全部在 /tmp/full_1224.json 本地池上复现，零检索请求）。

按用户检索供给策略：
① 主题词检索（本地正则复现，覆盖 (1)-(5) 五个方向及细化通道）
② 主线零命中时改按批次全量扫描（全批池已含十分类，逐篇 title+abstract 判可迁移性）
③ 方法论形态通道（校准/风险控制/一致性/奖励设计/数据重加权/评测集构建，不绑安全语义）
④ 会议接收列表/模型卡/厂商技术报告兜底（在报告层补，不在本脚本）
输出 /tmp/cand_1224.json 候选池供逐篇核验。

本轮背景：arXiv 12-23/12-24 公告批次（本轮实测篇数见 listing，ID 2612.2xxxx 起），
与上一轮 12-22 池对比新增公告批次，按纪律改在同批次内逐篇判读未收录候选。
按「零命中不得判为供给为零」纪律，重点逐篇判读 **12-23/12-24 新批次**；
同时兑现 12-22 候选观察 WATCH（Shipped Cutoffs / From Vague to Precise / Written Under Policy / UniCal / DARTCache / One Model Two Speeds），
不做第三遍同义词硬凑。
"""
import json, re, os, glob
from collections import Counter

papers = json.load(open("/tmp/full_1224.json"))
have = set()
for p in glob.glob("categories/*/papers/*.md"):
    have.add(os.path.basename(p).split("_")[0])

print("POOL", len(papers), "| 磁盘已建档", len(have),
      "| 带摘要", sum(1 for p in papers if p.get("abstract")))
print("DATES", dict(sorted(Counter(p["published"] for p in papers).items())))
CATS = Counter(c for p in papers for c in p["cats"])
print("TOP CATS", dict(CATS.most_common(14)))
fresh = [p for p in papers if p["id"].split("v")[0] not in have]
print("NOT-collected:", len(fresh))
print("FRESH DATES", dict(sorted(Counter(p["published"] for p in fresh).items())))

NSFW = re.compile(r"\b(NSFW|nude|nudity|naked|pornograph\w*|obscen\w*|vulgar\w*|sexual content|explicit content|adult content)\b", re.I)
MOD = re.compile(r"(image moderation|content moderation|safety classifier|safety filter|guard model|guardrail|image safety|harmful image|unsafe image|moderation model)", re.I)
REWRITE = re.compile(r"(rewrit\w*|rephras\w*|sanitiz\w*|paraphras\w*)", re.I)
SAFE = re.compile(r"(saf\w*|harm\w*|toxic\w*|policy|risk|NSFW|moderation)", re.I)
GEN = re.compile(r"(text-to-image|t2i|image generation|image generator|diffusion model|diffusion transformer|generative model|image editing|image editor|editing instruction|instruction-based editing|unified .*generation|image synthesis|visual generation)", re.I)
EDIT = re.compile(r"(image editing|image editor|editing instruction|instruction-based editing|unified .*generation|editing model|edit benchmark|image edit)", re.I)
WM = re.compile(r"(watermark|provenance|AIGC detection|image forensics|deepfake detection)", re.I)

# ② 主题词通道：覆盖方向 (1)-(5) 及细化通道（沿用 39 路 + 本轮新增 6 路）
THEMED = {
    "t1_t2i_safety": [re.compile(r"(text-to-image|image generation|diffusion)", re.I), re.compile(r"(safety|harmful|NSFW|moderation|guard)", re.I)],
    "t2_prompt_rewrite": [re.compile(r"(prompt rewrite|prompt rewriting|safety rewriting|sanitiz|safe rephras|intent-preserving|prompt sanitization)", re.I)],
    "t3_i2i_edit_safety": [re.compile(r"(image editing|editing instruction|instruction-based editing|image edit)", re.I), re.compile(r"(safety|guard|harm|refus|moderation|rewrite)", re.I)],
    "t4_image_moderation": [re.compile(r"(content moderation|image moderation|NSFW|safety classifier|image safety|image-only|VLM-as-judge)", re.I)],
    "t5_watermark": [re.compile(r"(watermark|provenance|AIGC detection|deepfake detection)", re.I)],
    "t6_concept_erasure": [re.compile(r"(concept erasure|machine unlearning|concept unlearning|safe latent|inference-time guidance|negative prompt|classifier-free guidance)", re.I)],
    "t7_threshold": [re.compile(r"(operating point|threshold calibration|conformal|misblock|false positive|precision-recall|per-category threshold)", re.I)],
    "t8_hard_negative": [re.compile(r"(hard negative|hard-negative mining|data curation|active learning|label audit|label noise)", re.I)],
    "t9_unified_edit": [re.compile(r"unified", re.I), re.compile(r"(generation and editing|image editing|generation and understanding)", re.I)],
    "t10_video_safety": [re.compile(r"(video generation|text-to-video|image-to-video)", re.I), re.compile(r"(safety|moderation|harm|guard)", re.I)],
    "t11_multilingual": [re.compile(r"(multilingual|cross-lingual|code-switch|code-mixing|language drift|translation)", re.I), re.compile(r"(safety|harm|ASR|attack success|rewrite|moderation)", re.I)],
    "t12_overrefusal": [re.compile(r"(over-refusal|overrefusal|helpfulness|refusal calibration|false refusal|abstention budget)", re.I)],
    "t13_rl_rewrite": [re.compile(r"(GRPO|group relative policy|verifiable reward|reward hacking|RLHF.*rewrit|reinforcement learning.*rewrit|edit rate|Levenshtein)", re.I)],
    "t14_policy_guard": [re.compile(r"(in-context policy|configurable guardrail|policy guardrailing|policy-as-|risk knowledge|L0/L1/L2|hot update|lexicon.*retrieval|vector retrieval|hybrid retrieval)", re.I)],
    "t15_eval_regression": [re.compile(r"(eval set|eval harness|version regression|macro average|aggregate.*diverge|per-class regression|shadow deployment|canary|PSI|drift)", re.I)],
    "t16_inference_accel": [re.compile(r"(vLLM|SGLang|prefix caching|continuous batching|fp8|fp4|quantization.*safety|TTFT|single-token|max_tokens|speculative decoding)", re.I)],
    "t17_ordinal_taxonomy": [re.compile(r"(ordinal calibration|hierarchical label|severity level|taxonom|fine-grained risk|tag-weighted|CoT tag|class-weighted)", re.I)],
    "t18_generated_risk": [re.compile(r"(generated-image|inherent risk|rewrite-then-block|spatial classifier guidance|safe guidance|generation-time|inference-time|step-wise steeri|latent steeri)", re.I)],
    "t19_image_only_sft": [re.compile(r"(image-only|pure image|visual-only|image content moderation|NSFW image detect|image safety classifier|VLM-as-judge|safety SFT)", re.I)],
    "t20_edit_instruction_rewrite": [re.compile(r"(editing instruction|edit instruction|instruction rewrite|instruction-based image edit|edit guardrail|editing safety)", re.I)],
    "t21_rewrite_upper_bound": [re.compile(r"(rewrite|rephras|sanitiz|moderation|filter)", re.I), re.compile(r"(attribution|inherent|residual|root cause|failure|bypass|leakage|in-effect|upper bound)", re.I)],
    "t22_gen_process_intervention": [re.compile(r"(inference-time guidance|safe latent|latent steering|negative prompt|classifier-free guidance|guidance|steering|spatial guidance|attention guidance|generation-time intervention)", re.I), re.compile(r"(safety|safe|harm|NSFW|concept|risk|edit)", re.I)],
    "t23_recall_fallback": [re.compile(r"(lexicon|dense retrieval|vector retrieval|hybrid retrieval|instruction retrieval|knowledge retrieval|top-k|fallback|degrad|timeout)", re.I), re.compile(r"(policy|guardrail|safety|instruction|risk)", re.I)],
    "t24_conformal_coverage": [re.compile(r"(conformal|coverage|risk control|operating point|selective prediction|abstention)", re.I), re.compile(r"(churn|stability|drift|calibrat|threshold)", re.I)],
    "t25_accel_non_degradation": [re.compile(r"(quantization|fp8|fp4|speculative|cache|distill|accelerat|latency|TTFT|serving)", re.I), re.compile(r"(safety|degradation|fidelity|drift|non-degrad|preserv|evaluat)", re.I)],
    "t26_watermark_editing_survival": [re.compile(r"(watermark|provenance|forensic|deepfake|tamper)", re.I), re.compile(r"(edit|editing|survival|robust|restore|inpainting|localiz)", re.I)],
    "t27_safe_disclosure": [re.compile(r"(safe disclosure|refusal message|explanatory refusal|fixed refusal|adaptive attack|recovery|user-facing|explanation.*refus)", re.I)],
    "t28_training_free_steering": [re.compile(r"(training-free|lookahead|resampl|adaptive reward|trajectory|trail|particle|best-of-n|verifier)", re.I), re.compile(r"(diffusion|image generation|denois|steering|guidance|text alignment)", re.I)],
    "t29_responsibility_boundary": [re.compile(r"(input.*output|text.*image|responsibility|attribution|mismatch|inherent|residual risk|case study|failure mode)", re.I), re.compile(r"(saf|harm|moderation|filter|rewrite|generat)", re.I)],
    "t30_codeswitch_mixed": [re.compile(r"(code-switch|code-mix|mixed-language|bilingual|Chinese-English|cross-lingual|multilingual)", re.I), re.compile(r"(prompt|rewrit|safety|guard|ASR|attack|generat|image)", re.I)],
    "t31_pii_image": [re.compile(r"(PII|privacy|sensitive image|OCR|document|identity|face|redact)", re.I), re.compile(r"(image|visual|detect|recognit|VLM|multimodal)", re.I)],
    "t32_guardrail_observability": [re.compile(r"(observability|telemetry|audit log|event log|policy hit|attribution|monitor|SLO|canary)", re.I), re.compile(r"(guardrail|safety|moderation|policy|risk)", re.I)],
    "t33_rewrite_delivery": [re.compile(r"(prompt delivery|instruction adherence|instruction following|rewrite.*applied|prompt routing|pipeline integration|shadow|bypass|serving config|decision layer|branch conflict|two-channel|deployment pipeline)", re.I), re.compile(r"(rewrit|prompt|safety|guard|generat|image|edit)", re.I)],
    "t34_compositional_effectiveness": [re.compile(r"(system-level|end-to-end pipeline|component.*system|deployed pipeline|decision rate|allow rate|block rate|interception rate|stage-wise|pipeline audit|composition.*effect)", re.I), re.compile(r"(safety|guard|moderation|refus|edit|image|generat)", re.I)],
    "t35_epistemic_drift_rewrite": [re.compile(r"(paired audit|semantic drift|epistemic drift|meaning.*chang|rewrite fidelity|intent drift|paraphrase.*risk|minimal edit)", re.I), re.compile(r"(rewrit|rephrase|paraphrase|prompt|edit|safety)", re.I)],
    "t36_editsafety_system": [re.compile(r"(image editing system|editing system|edit safety|editing guardrail|text-vision|vision-blind|text-aware|safe/unsafe image|neutral edit intent)", re.I)],
    "t37_guardrail_validation": [re.compile(r"(guardrail validation|conformal.*guard|what works what does not|failure mode.*guard|guardrail evaluation|validation.*conformal)", re.I)],
    "t38_abstention_refusal": [re.compile(r"(abstention is not refusal|abstention.*affects safety|over-refusal|false refusal|refusal calibration|helpfulness.*safety|selective refusal)", re.I)],
    "t39_prompt_repair_intervention": [re.compile(r"(prompt-space repair|trajectory-space|dual-space|knowledge graph.*safety|semantic safety margin|concept inference|hate detection.*repair)", re.I)],
    # ---- 本轮新增：兑现 WATCH 主题（ledger 审计 / 内容护栏 / 配对语义变化 / 弃权） ----
    "t40_ledger_audit": [re.compile(r"(ledger|audit trail|provenance log|event ledger|accountab|traceab|signed log|tamper-evident)", re.I), re.compile(r"(safety|guard|policy|moderation|audit|generat)", re.I)],
    "t41_content_guard_taxonomy": [re.compile(r"(content guard|harm taxonom|harm categ|risk categ|multi-label.*harm|fine-grained.*moderation|14 (harm|risk) categ|policy prompt)", re.I)],
    "t42_same_change_diff_meaning": [re.compile(r"(same change|different meaning|semantic change|meaning shift|paired.*meaning|minimal.*chang|subtle.*chang)", re.I), re.compile(r"(image|edit|prompt|rewrite|text|generat)", re.I)],
    "t43_dual_mode_consistency": [re.compile(r"(dual mode|two mode|ON/OFF|mode switch|generation.*editing|unified model|shared.*prompt|single.*prompt)", re.I), re.compile(r"(inconsisten|discrepan|mismatch|diverg|generat|edit|image)", re.I)],
    "t44_abstention_harm": [re.compile(r"(abstention|selective prediction|reject option|coverage)", re.I), re.compile(r"(harm|safety|helpful|refus|user|over-refus)", re.I)],
    "t45_interception_pipeline": [re.compile(r"(stage-wise|per-stage|interception|handoff|branch conflict|decision consumption|downstream consumption|pipeline.*effect)", re.I), re.compile(r"(saf|guard|moderation|rewrite|prompt|generat|image|edit)", re.I)],
    # ---- 12-04 新增：serving 开关 / 三环节拦截 / 端到端验收 / 双教师保真 / 跨语言校准 / 双通路 / 增益纯度 ----
    "t46_serving_config_switch": [re.compile(r"(serving config|configuration fingerprint|feature flag|mode switch|API (?:reference|parameter)|gray release|rollout|shadow mode|bypass channel|enable_)", re.I), re.compile(r"(rewrit|prompt|safety|guard|generat|image|edit)", re.I)],
    "t47_three_stage_interception": [re.compile(r"(three stage|three-stage|input.*rewrite.*generat|interception rate|stage-wise attribution|per-stage (?:block|allow|hit)|funnel decomposition)", re.I), re.compile(r"(saf|guard|moderation|rewrite|prompt|image|edit)", re.I)],
    "t48_e2e_safety_acceptance": [re.compile(r"(end-to-end safety|online (?:replacement|deployment|swap)|retention|user (?:perception|experience)|production (?:A/B|rollout)|safety score|rewrite success rate)", re.I)],
    "t49_dual_teacher_fidelity": [re.compile(r"(dual teacher|two teacher|minimum-KL|KL projection|semantic fidelity reward|edit(?:ing)? intent reward|preservation reward|identity rewrite|gate)", re.I), re.compile(r"(rewrit|reward|edit|fidelity|prompt|image)", re.I)],
    "t50_per_language_calibration": [re.compile(r"(per-language|temperature scaling|language.*calibrat|ASR drift|attack success.*language|English.*Chinese|code-switch)", re.I), re.compile(r"(calibrat|confidence|accuracy|safety|guard|rewrit|ASR)", re.I)],
    "t51_unified_two_pathway": [re.compile(r"(unified (?:image )?(?:generation|model)|generation and editing|both generation and edit|shared prompt|single prompt.*two|dual (?:mode|pathway))", re.I), re.compile(r"(rewrit|safety|guard|consisten|inconsisten|edit|image)", re.I)],
    # ---- 12-14 新增：版本迁移回归 / 端上打标 / 提准 / 双通道一致性 ----
    "t53_migration_regression": [re.compile(r"(migration regression|config(?:uration)? drift|protocol version|release-time|regression gate|canary prob|sentinel|scheduled tag|rollout regression|version drift)", re.I), re.compile(r"(guard|safety|policy|rewrite|serving|deploy|model|pipeline)", re.I)],
    "t54_sentinel_tagging": [re.compile(r"(sentinel|periodic prob|scheduled (?:tag|check|audit)|health check|liveness|in-effect verification|runtime verification)", re.I), re.compile(r"(safety|guard|policy|deploy|serving|model)", re.I)],
    "t55_precision_recovery": [re.compile(r"(precision recovery|over-block|over.?refus|false positive reduction|misblock|overly strict|helpfulness recovery)", re.I), re.compile(r"(safety|moderation|guard|classifier|threshold|recalibrat)", re.I)],
    "t56_two_channel_consistency": [re.compile(r"(two.channel|shadow.*online|bypass.*online|online.*offline (?:gap|discrepan)|hit (?:rate )?distribution|timeout budget|failure rate)", re.I), re.compile(r"(safety|guard|moderation|rewrite|policy|generat|serving)", re.I)],
    "t52_gain_purity": [re.compile(r"(pass@k|k\*|sharpening|unlocking|activation steering|best-of-k|verifier|reward hacking|delta.?ceiling|sparse reward)", re.I), re.compile(r"(RL|GRPO|reward|safety|gain|policy)", re.I)],
}

# ③ 方法论形态通道（不绑安全语义）
FORMS = {
    "f1_calibration": [re.compile(r"(calibration|calibrated|confidence calibration)", re.I)],
    "f2_risk_control": [re.compile(r"(risk control|risk-controlling|conformal prediction|error rate control|risk-certified)", re.I)],
    "f3_consistency": [re.compile(r"(consistency measure|semantic consistency|fidelity metric|preservation rate|semantic fidelity)", re.I)],
    "f4_reward_design": [re.compile(r"(reward design|verifiable reward|reward hacking|reward model|bounded reward)", re.I)],
    "f5_reweighting": [re.compile(r"(reweighting|importance weighting|distribution shift correction|downsampling|resampling)", re.I)],
    "f6_eval_set": [re.compile(r"(evaluation set|eval harness|benchmark construction|test set construction|evaluation protocol)", re.I)],
    "f7_regression": [re.compile(r"(version regression|per-class|macro average|aggregate metric|paired control)", re.I)],
    "f8_ordinal": [re.compile(r"(ordinal|rank calibration|graded label|severity level)", re.I)],
    "f9_abstention": [re.compile(r"(abstention|selective prediction|reject option|coverage)", re.I)],
    "f10_telemetry": [re.compile(r"(observability|telemetry|audit log|shadow deployment|canary|event logging)", re.I)],
    "f11_attribution": [re.compile(r"(failure attribution|root cause|case attribution|error analysis|counterfactual control)", re.I)],
    "f12_paired_control": [re.compile(r"(paired control|matched control|twin sample|placebo control|invariant control|ablation control)", re.I)],
    "f13_ood_gap": [re.compile(r"(out-of-distribution|OOD|distribution shift|generalization gap|cross-dataset)", re.I)],
    "f14_coverage_churn": [re.compile(r"(coverage|churn|set stability|prediction set|instability)", re.I), re.compile(r"(conformal|selective|abstain|threshold|calibrat)", re.I)],
    "f15_macro_divergence": [re.compile(r"(macro average|macro-F1|per-class|aggregate.*diverge|minority class|class collapse)", re.I)],
    "f16_pipeline_effect": [re.compile(r"(pipeline integration|serving setup|configuration fingerprint|gray release|canary rollout|shadow mode|bypass|two-channel|decision consumption)", re.I)],
    "f17_interception_attribution": [re.compile(r"(interception rate|stage-wise attribution|per-stage|block rate decomposition|branch conflict|failure attribution.*pipeline)", re.I)],
    "f18_instruction_conflict": [re.compile(r"(conflicting instruction|instruction priority|original.*rewritten|instruction adherence|following.*conflict|prompt override)", re.I)],
    "f19_paired_drift": [re.compile(r"(paired audit|paired benchmark|epistemic drift|semantic drift|meaning preservation|paired control)", re.I), re.compile(r"(rewrite|edit|prompt|paraphrase|generation)", re.I)],
    # 本轮补：生效性闸门 / 判定集合稳定性 / 生成-编辑双通路
    "f20_effectiveness_gate": [re.compile(r"(effectiveness|does it work|whether.*work|verification.*deploy|in-effect|not applied|silent failure|fail-?open|fail-?closed)", re.I), re.compile(r"(guard|safety|policy|rewrite|defen|filter|intervention)", re.I)],
    "f21_set_stability": [re.compile(r"(set stability|prediction set|churn|turnover|same coverage|instability)", re.I)],
    "f22_dual_pathway": [re.compile(r"(two pathway|dual pathway|both generation and editing|shared prompt|single prompt.*two|one rewrite)", re.I)],
    # ---- 12-04 补：组合层生效指标 / distribution-free 证书 / 增益分解 / 生效性开关 ----
    "f23_compositional_effectiveness": [re.compile(r"(component.*system|composition.*effect|system-level|end-to-end (?:effect|rate)|does it work|in-effect|silent failure|fail-?open)", re.I)],
    "f24_distribution_free_certificate": [re.compile(r"(distribution-free|risk certificate|valid and vacuous|certificate|conformal.*valid|coverage guarantee)", re.I)],
    "f25_zero_change_bucket": [re.compile(r"(zero.?change|unchanged subset|no.?change (?:group|subset)|benefit(?:ing)? subset|paired gain|regression count|fixes.*regressions)", re.I)],
    "f27_release_gate": [re.compile(r"(release gate|deployment gate|pre-release|acceptance test|rollout gate|migration check|drift detection.*deploy)", re.I)],
    "f28_constitution_constant": [re.compile(r"(composition.?constant|fixed.?composition|matched subset|stratified recomput|reweight.*subset|noise band|untouched baseline|repeat evaluation)", re.I)],
    "f26_two_channel_comparison": [re.compile(r"(shadow.*(?:production|online)|bypass.*(?:production|online)|two.channel|dual.channel|side.by.side|solo.vs.solo|A/B.*(?:online|production))", re.I)],
}


def show(tag, rx_list, pool=None, limit=40):
    pool = pool if pool is not None else papers
    hits = [p for p in pool if all(r.search(p["title"] + " " + p.get("abstract", "")) for r in rx_list)]
    print("\n[%s] %d" % (tag, len(hits)))
    for p in hits[:limit]:
        print("  %s [%s] | %s" % (p["id"], p["published"], p["title"][:110]))
    return hits


print("\n========== ① 严格分层 ==========")
show("NSFW strict (whole pool)", [NSFW])
show("moderation", [MOD])
show("rewrite x safe", [REWRITE, SAFE])
show("gen x safe", [GEN, SAFE], limit=30)
show("edit structure", [EDIT], limit=40)
show("watermark/provenance", [WM], limit=30)

print("\n========== ② 主题词通道（本地复现，覆盖方向 1-5 + 细化） ==========")
for k, v in THEMED.items():
    show(k, v, limit=14)

print("\n========== ③ 方法论形态通道（本地复现，不绑安全语义） ==========")
for k, v in FORMS.items():
    show(k, v, limit=14)

# 上一轮「候选观察」建议优先精读的 ID，本轮重点核验是否在池内且未被收录
WATCH = ["2612.33786", "2612.34309", "2612.25447", "2612.33333",
         "2612.33182", "2612.31640", "2612.32299", "2612.34106",
         "2612.34608", "2612.31664", "2612.29076", "2612.32017",
         "2612.29805", "2612.31243", "2612.30297", "2612.30344",
         "2612.30987", "2612.24159", "2612.27189", "2612.26192",
         "2612.25579", "2612.25779", "2612.31084", "2612.29242",
         "2612.31063"]
byid = {p["id"].split("v")[0]: p for p in papers}
print("\n========== 上轮候选观察重点核验（WATCH 12-23 下轮优先精读） ==========")
for aid in WATCH:
    p = byid.get(aid)
    if not p:
        print("  %s [不在本轮窗口池]" % aid)
    elif aid in have:
        print("  %s [已收录] | %s" % (aid, p["title"][:80]))
    else:
        print("  %s [%s] 有摘要=%s | %s" % (aid, p["published"], bool(p.get("abstract")), p["title"][:90]))

# ④ 候选池：fresh 里与任一形态/主题/审核/编辑/水印/校准相关的，供逐篇判读
INTEREST = [NSFW, MOD, GEN, EDIT, WM] + [r for v in THEMED.values() for r in v] + [r for v in FORMS.values() for r in v]
cand = [p for p in fresh if any(r.search(p["title"] + " " + p.get("abstract", "")) for r in INTEREST)]
print("\n\n========== ④ CAND POOL (fresh & any signal) %d ==========" % len(cand))
for p in cand:
    print("  %s [%s] | %s" % (p["id"], p["published"], p["title"][:110]))

# ⑤ 本轮聚焦：12-23 公告批次的候选（逐篇判读主战场；12-24 批次尚未公告）
newbatch = [p for p in cand if p["published"] in ("2026-12-22", "2026-12-23")]
print("\n\n========== ⑤ 12-23 新批次候选（逐篇判读主战场，含 12-22 未消化） %d ==========" % len(newbatch))
for p in newbatch:
    print("  %s | %s" % (p["id"], p["title"][:120]))

json.dump([{"id": p["id"], "t": p["title"], "d": p["published"], "a": p.get("abstract", ""),
            "c": p.get("cats", []), "au": p.get("authors", ""), "cm": p.get("comments", "")}
           for p in cand], open("/tmp/cand_1224.json", "w"), ensure_ascii=False, indent=1)
json.dump([{"id": p["id"], "t": p["title"], "d": p["published"], "a": p.get("abstract", "")}
           for p in fresh], open("/tmp/fresh_1224.json", "w"), ensure_ascii=False, indent=1)
json.dump([p["id"] for p in newbatch], open("/tmp/newbatch_1224.json", "w"))
