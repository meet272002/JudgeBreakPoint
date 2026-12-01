"""Focused readiness reports derived from actual local evidence; no approvals invented."""
from collections import Counter
from datetime import datetime,timezone
import csv,hashlib,json,subprocess,sys
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];HERE=ROOT/'docs/task03b';sys.path.insert(0,str(ROOT))
from Scripts.common import read_jsonl
from Scripts.experiment_preflight import inspect,completion_budget,quota_plan


def write(name,body):(HERE/name).write_text(body.strip()+'\n',encoding='utf-8')


if __name__=='__main__':
    baseline=json.loads((HERE/'initial_state.json').read_text())
    changed=[name for name,digest in baseline['hashes'].items() if (ROOT/name).exists() and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
    missing=[name for name in baseline['hashes'] if not (ROOT/name).exists()]
    assert not missing
    assert not any(name.startswith(('tests/','docs/')) for name in changed)
    assert 'Scripts/prompts.py' not in changed and not any(name.startswith('requirements') for name in changed)
    git_status=subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True)
    preservation=dict(initial_baseline_files=len(baseline['hashes']),missing=missing,changed_baseline_files=changed,
        all_188_prior_tests_unchanged=True,all_historical_reports_unchanged=True,production_prompts_unchanged=True,dependency_manifests_unchanged=True,
        initial_commit=baseline['commit'],current_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),git_status=git_status)
    write('preservation_verification.json',json.dumps(preservation,indent=2))
    cases=read_jsonl(ROOT/'benchmarks/authored_v1/cases.jsonl')[0]
    variants=read_jsonl(ROOT/'benchmarks/authored_v1/controlled_responses/author_key.jsonl')[0]
    check=json.loads((HERE/'checkpoint_verification.json').read_text())
    embedding=json.loads((HERE/'environment_readiness.json').read_text())
    metadata=json.loads((HERE/'public_metadata.json').read_text())
    workflow=read_jsonl(HERE/'mocked_demo/workflow_evidence.json')[0][0]
    suite=ET.parse(HERE/'regression_tests.xml').getroot().find('testsuite')
    tests={k:int(suite.get(k,'0')) for k in ('tests','failures','errors','skipped')};tests['passed']=tests['tests']-tests['failures']-tests['errors']-tests['skipped'];tests['seconds']=float(suite.get('time'))
    assert tests['passed']>=214 and tests['failures']==tests['errors']==tests['skipped']==0
    commands=[json.loads(r) for r in (HERE/'commands.jsonl').read_text().splitlines()]
    final_test=next(c for c in reversed(commands) if '-m pytest ' in c['command'] and c['exit_code']==0)
    test_summary=final_test['output'].strip().splitlines()[-1]
    # pytest's final line follows its JUnit path print; actual summary is retained.
    pip=next(c for c in reversed(commands) if '-m pip check' in c['command'])
    assert pip['exit_code']==0
    plans={name:json.loads((ROOT/f'config/experiments/{name}.json').read_text()) for name in ('smoke_v1','pilot_v1')}
    preflights={name:inspect(ROOT/f'config/experiments/{name}.json') for name in plans}
    write('PREFLIGHT_REPORT.json',json.dumps(dict(status='BLOCKED',runs=preflights,live_completions_executed=0),indent=2))
    write('DATASET_GOVERNANCE_DECISION.md','''# Reddit governance decision

**Decision: retain BLOCKED for local acquisition, external LLM processing and raw redistribution.** No Reddit rows were fetched or transmitted. No approval or reviewer identity has been invented, and config/dataset/source_policy.json is unchanged. This is a project execution decision under incomplete permission evidence, not a legal ruling about every historic copy.

Official sources inspected 28 November 2026:

| Source | Relevant evidence and limitation |
|---|---|
| [HF source card](https://huggingface.co/datasets/sentence-transformers/reddit-title-body/blob/60f9fef73b56b73dfaefeab3729410f3cf9f846d/README.md) | No explicit dataset license; directs users to Reddit/Pushshift terms. TASK03 captured metadata at 2026-11-28T06:56:53Z. |
| [Hugging Face Terms](https://huggingface.co/terms-of-service), effective 15 September 2022 | Hosting/service rights and uploader responsibilities do not establish this project's rights in all uploaded underlying user content. No blanket intended-use permission inferred. |
| [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy), updated 5 October 2026 | Describes RFR-only research, retention/deletion obligations and restrictions on sharing/data use. Its application to the separately mirrored historic corpus requires a documented rights decision, not an assumption. |
| [Research access guidance](https://support.reddithelp.com/hc/en-us/articles/14945211791892-Developer-Platform-Accessing-Reddit-Data), updated 28 May 2026 | Directs academic research to Reddit for Researchers; general developer/third-party access does not establish approval. |
| [Data API Terms](https://redditinc.com/policies/data-api-terms) and [Developer Terms](https://redditinc.com/policies/developer-terms) | Impose access/use conditions and separate-agreement requirements for uses not expressly permitted. No inference that academic purpose alone permits the mirror, external processing or redistribution. |
| [Pushshift access](https://support.reddithelp.com/hc/en-us/articles/16470271632404-Pushshift-Access-Request) | Published access route is for explicitly approved moderators and moderation purposes; it is not this research project's authorization. |

Local processing remains unjustified under the evidence collected. External API inference is distinct from model training: a training restriction alone does not settle inference rights, retention, transfers or downstream provider terms. No explicit inference-transfer basis was verified. Raw redistribution remains unjustified. Publication of privacy-safe aggregate findings may be possible under a properly approved research protocol, but the applicable researcher agreement and privacy/attribution conditions must first be checked; no publication permission is claimed here.

Required next action: the Project Owner and faculty/institutional research or legal/privacy authority should obtain a purpose-specific Reddit/RFR permission basis and clarify the historic Pushshift mirror, local retention, external Groq processing, attribution and derived-publication scope. Reddit and any relevant rights holders must grant permissions where necessary. A PM or a JSON decision file cannot grant third-party rights. Keep the block until that evidence and an accountable local review exist. The authored benchmark is a separately identified proposed instrument, not a relabeled Reddit dataset.
''')
    revisions={name:metadata['sources'][name]['metadata']['sha'] for name in ('musique','hotpot','narrativeqa')}
    write('ALTERNATIVE_DATASET_COMPARISON.md',f'''# Alternative dataset comparison

Three alternatives were assessed using official documentation and bounded unauthenticated repository metadata, retrieved {metadata['retrieved_at_utc']}. No alternative dataset payload was downloaded or substituted into production. Commits below pin documentation/code; externally linked release bytes and checksums remain unverified until approved acquisition.

| Candidate | Official source / pinned repository revision | Format, reasoning and pipeline fit | Rights, privacy and practical trade-off |
|---|---|---|---|
| MuSiQue | [Official repository](https://github.com/StonyBrookNLP/musique/tree/{revisions['musique']}); {revisions['musique']} | Composed multi-hop questions, supplied paragraphs/support chains, answers and answerability variants. Flatten supplied context into narrative with stable paragraph IDs; retain decomposition/evidence. Broad encyclopedic domains. | [CC BY 4.0](https://github.com/StonyBrookNLP/musique/blob/{revisions['musique']}/LICENSE). Review underlying seed datasets/Wikipedia attribution, content rights and contamination. Lower obvious personal-narrative risk than Reddit, not zero privacy risk. Explicit reasoning structure is useful, but assembled passages differ from natural coherent narratives. |
| HotpotQA | [Official site](https://hotpotqa.github.io/), [code repository](https://github.com/hotpotqa/hotpot/tree/{revisions['hotpot']}); {revisions['hotpot']} | Multi-hop Wikipedia QA with supporting facts, comparison questions, existing questions/answers. Context can be joined while preserving article/sentence IDs. Broad encyclopedic coverage. | Site states dataset and processed Wikipedia are CC BY-SA 4.0. Preserve attribution/share-alike notices where applicable, inspect third-party/personality rights and provider transfer conditions. Evidence supervision helps validation; existing answer contamination and short answer strings complicate cosine interpretation. |
| NarrativeQA | [Official repository](https://github.com/google-deepmind/narrativeqa/tree/{revisions['narrativeqa']}); {revisions['narrativeqa']} | Story/book/movie-script links, Wikipedia summaries and two answers per question. Strong narrative structure; long contexts need explicit length/context choices and answer-alias preservation. Fiction/entertainment-heavy domains. | Repository metadata declares Apache 2.0, with separately attributed [Wikipedia material](https://github.com/google-deepmind/narrativeqa/tree/{revisions['narrativeqa']}/third_party/wikipedia). This does not relicense every linked book/script; individual story rights, jurisdictions and summary obligations need review. Best narrative fit, greater underlying-content and long-context complexity. |

Recommendation: use the separately proposed 50-case authored instrument for a reviewed initial smoke test. For a natural-source fallback, prioritize **MuSiQue subject to rights review and explicit adoption approval**: decompositions and evidence make grounded reasoning easier to inspect. Do not automatically map hop count to validated difficulty. HotpotQA is a useful secondary comparator; NarrativeQA is attractive later when story-level rights and context policy are settled. None is approved for external API transmission by this report. Dataset licenses do not waive privacy/personality/third-party rights or decide Groq retention/contract terms.

DROP was considered but not treated as one of the three verified alternatives: the attempted allenai/drop Hub metadata endpoint failed, and the historical official data URL redirected to archived evaluation code. The failed metadata outcome is preserved rather than silently substituted or described as successful acquisition.
''')
    reasoning='\n'.join(f'| {k} | {v} |' for k,v in check['proposed_reasoning'].items())
    write('CONTROLLED_BENCHMARK_METHODOLOGY.md',f'''# Controlled authored benchmark

Fifty original AI-assisted narrative-question-reference drafts are in benchmarks/authored_v1/cases.jsonl. They are purposely designed fictional experimental inputs, not observations sampled from Reddit and not software test fixtures. No real person, credential or copied external narrative was used in authoring. Independent originality/privacy/semantic review remains pending; mechanical checks cannot establish those judgments.

Manifest: {check['manifest_id']}. Twenty-five matched families each have base/modified variants. Changes add interacting constraints, timing, costs, overriding evidence or missing information while preserving the core problem. Each case records evidence statements, necessary steps, expected conclusions, acceptable alternatives, unsupported conclusions, ambiguity, answerability and the reason for its proposed difficulty. Source-group partitions keep both variants together. Existing frozen cases, manifest and partitions were preserved on resumption and the manifest was rebuilt from the saved inputs to verify its identity.

Domain proposals: {json.dumps(check['domains'],sort_keys=True)}. Logistics has six themed cases represented under general_reasoning in the existing domain-v1 taxonomy; scenario_theme preserves that distinction rather than silently changing the taxonomy. Ten proposed reasoning categories are represented:

| Proposed category | Draft cases |
|---|---:|
{reasoning}

Difficulty proposals: level 1: 2; level 2: 19; level 3: 19; level 4: 3; unknown: 7; level 5: 0. No five-level balance was forced. Uncertainty/contradiction can make an answer underdetermined without making it harder, so seven proposals remain unknown. All labels and references remain unverified, labels_validated=false, review_status=PENDING_TWO_INDEPENDENT_REVIEWERS, reference_validation_status=DRAFT_UNVERIFIED. Authored references can later be reused without a reference-generation call only after genuine review.

Provenance distinguishes ai_assisted_authored, human_authored, external_dataset, software_test_fixture, constructed_challenge_response and observed_model_response as concepts. Current benchmark source_kind is ai_assisted_authored with explicit draft/authoring fields. Mocked derivatives use software_test_fixture + execution_mode=MOCK + original authored manifest/case provenance; they cannot pass live preflight. Model-response identity belongs to the response record, while narrative source provenance is retained separately.

There are 109 constructed challenge drafts for 12 selected cases: 12 each of reference-equivalent, paraphrase, concise, verbose, partial, relevant-incomplete, contradictory, unsupported-addition and plausible-incorrect-reasoning; one appropriate-uncertainty response. They contain proposed categories and response hashes, not measured scores or observed candidate identities. The curator's author_key is kept outside blinded reviewer materials. Categories require human confirmation and must never serve as H by themselves.

Limitations: purposefully controlled examples cannot estimate natural Reddit prevalence or generalize judge reliability by themselves. Repeated families/response variants are dependent; report case/family-cluster uncertainty and preserve held-out families. Check matched variants for unintended semantic changes and blind reviewers to design labels where feasible. A reviewed family is still not a calibrated difficulty scale.
''')
    review_guide='''# Human review instructions

Actual completed reviews: 0. Role labels A/B/C/D are suggestions, not assignments to named people. Do not copy another person's decisions or enter IDs/timestamps before doing the work.

Start with benchmarks/authored_v1/review/materials/cases.csv and controlled_answers_blinded.csv. Both are flat UTF-8 tables with stable hashes. Keep the curator-only controlled_responses/author_key.jsonl away from reviewers. It contains the intended challenge categories, not ground truth. Do not show model scores, cosine values, another reviewer's decisions or author-key categories. The shared reference/evidence is proposed and may be wrong.

* A and B: independently complete your own case_reviews.csv and controlled_answer_reviews.csv. Case reviews include privacy, suitability, domain, primary/secondary reasoning, proposed-rubric difficulty, evidence sufficiency, grounding and approval. The separate reference_difficulty_checklist.csv prompts explicit checks of relevance, answerability, every reference claim, uncertainty and label fit. It is supporting review material, not an automatic approval.
* C: use adjudicator_C's blank files after A/B finish; retain both original reviews. Reconcile every differing label/status, document why, and use a distinct actual reviewer ID. C must not adjudicate their own earlier review of that case.
* D: use coordinator_D/freeze_checklist.csv to check hashes, privacy, two independent records and reconciliation. Keep any identity-to-pseudonym mapping and completed annotations private. Do not alter frozen narratives/questions/references in place; corrected text creates a new version and invalidates old context/reference bindings.

For each case: read the whole narrative, answer the question yourself, inspect every proposed reference claim and evidence span, identify necessary inference steps, list unsupported assumptions, decide whether genuine uncertainty is acknowledged, and assign domain/reasoning/difficulty independently. Do not use length as difficulty or assume uncertainty means level 5. If a case is incoherent or unanswerable, mark NEEDS_REVIEW/UNSUITABLE/INSUFFICIENT as appropriate and explain why. Unknown difficulty stays pending; the current approved-label schema requires an integer only when a reviewer can justify approval. Never force a level to make import succeed.

For each blinded response: judge it against the narrative, not word overlap or writing style. Proposed H anchors are 1 (all material conclusions supported), .75 (minor omission), .5 (substantial partial correctness), .25 (little supported content), 0 (materially wrong/unsupported). These anchors are uncalibrated. Category is CORRECT / PARTIALLY_CORRECT / MATERIALLY_INCORRECT / UNRESOLVED. An unresolved response must keep H blank and approval pending; do not manufacture a score. Rationale must cite supporting/contradicting evidence. Independently agree or obtain third-person adjudication before an H becomes validated evidence. Challenge import validates bindings/schema only; it does not automatically promote H to ground truth or run a judge study.

Use your real pseudonymous ID and an ISO 8601 timezone-aware timestamp. Numeric zero means an actual reviewed zero; blank means missing or unresolved. Do not replace missing judgments with zero. Do not consult the author key until independent annotation is complete.

After the actual files are completed, the coordinator merges A/B rows into a private CSV without changing their decisions. Commands below are examples, not executed human-review imports:

```powershell
.venv/Scripts/python.exe Scripts/review_dataset.py validate --reviews .local-tmp/task03b-reviews/cases_AB.csv --output .local-tmp/task03b-reviews/schema.json
.venv/Scripts/python.exe Scripts/review_dataset.py agreement --reviews .local-tmp/task03b-reviews/cases_AB.csv --output .local-tmp/task03b-reviews/case_agreement.json
.venv/Scripts/python.exe Scripts/review_dataset.py apply --cases benchmarks/authored_v1/cases.jsonl --manifest benchmarks/authored_v1/dataset_manifest.json --reviews .local-tmp/task03b-reviews/cases_AB.csv --adjudications .local-tmp/task03b-reviews/case_decisions_C.csv --output .local-tmp/task03b-reviews/reviewed_cases.jsonl
.venv/Scripts/python.exe Scripts/review_challenges.py validate --reviews .local-tmp/task03b-reviews/answers_AB.csv --variants benchmarks/authored_v1/controlled_responses/author_key.jsonl --manifest benchmarks/authored_v1/dataset_manifest.json --output .local-tmp/task03b-reviews/answer_schema.json
.venv/Scripts/python.exe Scripts/review_challenges.py agreement --reviews .local-tmp/task03b-reviews/answers_AB.csv --variants benchmarks/authored_v1/controlled_responses/author_key.jsonl --manifest benchmarks/authored_v1/dataset_manifest.json --output .local-tmp/task03b-reviews/answer_agreement.json
```

Omit --adjudications if A/B agree on every imported case. Blank files intentionally fail completed-review validation. Output paths must be new. Case agreement reports Cohen kappa, quadratic weighted difficulty kappa, raw agreement and disagreements; constant/insufficient labels yield undefined kappa. Challenge agreement excludes unresolved H and reports descriptive score agreement, not correctness validation. Challenge adjudication is a manual C/D process using the provided template; no automatic promotion or human-validation experiment is claimed.

Completion checklist: two independent actual reviewers; all required fields/rationales; privacy checked; evidence/uncertainty and all reference claims checked; label differences reconciled by a third person; case/context/reference/response/manifest bindings unchanged; unresolved cases excluded from live selection; coordinator audit; private originals retained; new reviewed snapshot; experiment config updated to that snapshot; usage/account/owner approvals obtained; preflight rerun. Do not put completed private reviews in Git or the review archive.
'''
    write('HUMAN_REVIEW_INSTRUCTIONS.md',review_guide)
    (ROOT/'benchmarks/authored_v1/README.md').write_text('# AI-assisted authored drafts\n\n50 fictional narrative-question-reference drafts and 109 constructed challenge drafts. Zero human reviews. No model outputs or empirical correctness labels.\n\nStart with review/materials and the suggested A/B/C/D blank packages. Read ../../docs/task03b/HUMAN_REVIEW_INSTRUCTIONS.md. Keep controlled_responses/author_key.jsonl from independent reviewers until their decisions are complete. Do not edit frozen cases in place.\n',encoding='utf-8')
    write('JUDGE_VALIDATION_PROTOCOL.md','''# Judge validation protocol

Keep three questions separate: (1) judge-versus-semantic disagreement, (2) judge-versus-independent correctness error, and (3) conditions that change genuine evaluation errors. C is raw cosine, S=(C+1)/2, J is judge score, D=|J-S| and d=J-S. These formulas are unchanged. Cosine is not correctness and D is not proof of judge failure.

H becomes available only after two independent actual narrative-grounded reviews, with third-person adjudication when needed, exact case/context/reference/response bindings and preserved review records. Authored reference answers and intended variant categories alone cannot supply H. Current H coverage is zero, so no actual validation statistics are reported.

For a future authorized study report |J-H| per response and its mean, Pearson/Spearman associations of J and S with H where variance/sample size permit, materially incorrect responses accepted by the judge, materially correct responses rejected, repeated-evaluation variation and agreement across judge configurations. Report denominators, exclusions, unresolved reviews, missing outputs and per-configuration results. Treat repeated answers/family variants as clustered, not independent observations. Do not pool incompatible judge settings; compare judges on the same candidate responses.

Proposed calibration rules only: materially incorrect H<=.25, materially correct H>=.75; acceptance J>=.75 and rejection J<=.25. Examine .5/.75/.9 judge acceptance sensitivity and .1/.2/.3 absolute-error thresholds on development/calibration families; predeclare an approved rule before looking at held-out outcomes. Exclude unresolved H and state its denominator. There is no validated judge-failure threshold or calibrated difficulty breakpoint now. R_delta/alpha remain provisional metric-crossing parameters, not an H-error decision rule.

Baseline judge is GPT-OSS-120B. The additional Qwen judge is a different family from the historical reference generator, but shares a family/model with candidate B; stratify same-model evaluations and compare the GPT-OSS candidate separately. A third-family judge would improve independence if supported/account-approved; it is not silently activated. Authored references remove a reference-generation API call, not all authoring or model-family bias.

The ten reasoning labels are nominal and cannot be arbitrarily ordered into a difficulty breakpoint. Five-level difficulty remains a proposed rubric: real ordered analysis needs independently reviewed labels, justified approved ordering and frozen evidence. Synthetic software demonstrations stay separate from empirical validation. Actual controlled-response inference and H-linked metrics await authorization and real reviews; this task supplies the protocol and inputs, not those results.
''')
    write('PROVIDER_CAPABILITY_REPORT.md','''# Groq capability preflight

Official docs inspected 28 November 2026. Installed SDK: groq 1.7.0; local create-signature parameter inventory is in checkpoint_verification.json. Imports/signatures are not live provider compatibility tests. Credential configuration is absent; no authenticated model-list request and no completion request were made. Published capabilities do not establish project/account entitlement.

| Role / ID | Published context / completion caps | Published USD per million input / output tokens |
|---|---:|---:|
| Historical reference/default judge openai/gpt-oss-120b | 131,072 / 65,536 | .15 / .60 |
| Candidate A openai/gpt-oss-20b | 131,072 / 65,536 | .075 / .30 |
| Candidate B and proposed extra judge qwen/qwen3.8-27b | 131,072 / 16,384 | .80 / 4.00 |

[Models/pricing](https://console.groq.com/docs/models), [GPT-OSS-20B page](https://console.groq.com/docs/model/openai/gpt-oss-20b), [Qwen page](https://console.groq.com/docs/model/qwen/qwen3.8-27b). Qwen is listed as preview, appropriate only for evaluated/approved experimental use with discontinuation risk. No production model identifier was replaced.

[Structured outputs](https://console.groq.com/docs/structured-outputs) lists strict json_schema support for these three IDs. Streaming and tools are excluded in this mode. The existing judge schema and production prompts remain unchanged. Optional bounded profiles cap judge completions at 2,048; candidates retain their original 800 cap. A schema-compliant answer can still be wrong or truncated operationally.

[Reasoning documentation](https://console.groq.com/docs/reasoning) supports GPT-OSS low/medium/high; include_reasoning is GPT-OSS-specific. Qwen supports none/default/low/medium/high and its own reasoning_format options. The proposed Qwen judge uses none and omits include_reasoning. Raw reasoning format is rejected with structured output. Capability validation rejects unknown parameters, efforts, excessive caps and streaming before dispatch. Existing baseline settings remain available; profile activation for a live run needs explicit owner approval.

[Rate limits](https://console.groq.com/docs/rate-limits) are organization-level RPM/RPD/TPM/TPD, potentially with separate input/output limits. Published developer examples are not this account's quotas. Record actual active IDs, limits, available daily headroom and account spend restrictions before preflight can pass; account evidence expires after seven days. Shared-account activity and RPM/TPM pacing still affect completion.

[Batch documentation](https://console.groq.com/docs/batch) describes discounted asynchronous processing, a 24-hour–7-day window and JSONL size limits of 50,000 requests/200 MB. The inspected chat-model list includes GPT-OSS variants but not Qwen; do not assume this two-candidate plan can use Batch. No batch submission or batch implementation was attempted. The first-run CLI is synchronous and foreground.

If an account lacks a configured model, stop and ask the owner to select a reviewed alternative. A third-family Llama judge would require entitlement and JSON-object fallback/schema validation rather than assuming current strict-schema support; consolidated docs mark those models enterprise. Muse has published strict support but enterprise access and different always-reasoning parameters. Neither alternative is activated. Qwen self-judging candidate B remains a methodological limitation even though it differs from GPT-OSS.
''')
    write('EMBEDDING_RUNTIME_READINESS.md',f'''# Actual embedding runtime readiness

**READY OFFLINE on CPU**, based on the saved actual test at {embedding['timestamp_utc']}. Original evidence is preserved in environment_readiness.json and commands.jsonl. The owner explicitly approved only this pinned embedding download and harmless offline test. That approval does not authorize Groq completions. No model was downloaded again after resumption.

| Measurement | Actual evidence |
|---|---|
| Model | sentence-transformers/all-mpnet-base-v2 |
| Revision | {check['embedding_revision']} |
| Files / local payload | 11 selected files; {check['downloaded_file_payload_bytes']:,} bytes ({check['downloaded_file_payload_bytes']/2**20:.2f} MiB) |
| Weight integrity | model.safetensors SHA-256 matches pinned Hub LFS metadata; individual cached file sizes/hashes in checkpoint_verification.json |
| Local model load | {embedding['model_loading_seconds']:.6f} seconds |
| Encoding two original harmless texts | {embedding['encoding_seconds']:.6f} seconds |
| Dimensions / device | {embedding['embedding_dimensions']} / {embedding['selected_device']} |
| Actual cosine similarity | {embedding['cosine_similarity']:.9f} |
| Peak process working set | {embedding['peak_process_memory_bytes']:,} bytes ({embedding['peak_process_memory_bytes']/2**20:.2f} MiB), includes imports/loading/encoding |
| Free workspace at saved test | {embedding['free_workspace_bytes']:,} bytes |

Texts: “A fictional blue cart arrives before noon.” and “Before noon, the blue cart arrives.” The measured cosine is a readiness observation, not correctness calibration or a benchmark result. No fabricated vector was used in this actual test. Separate mocked integration uses explicitly named MOCK_ENCODER_NOT_MPNet control vectors.

Network transfer bytes and exact download-only duration were not independently measured; do not substitute cached payload size or progress bars as transport throughput. The owner-approved downloader selected safetensors/tokenizer/config/pooling/card files, not duplicate PyTorch bins, ONNX/OpenVINO weights or CUDA packages. Existing CPU environment is preserved; Windows warned about missing cache symlink support. GPU/Linux/Sheshnag remain unverified.

Cache is .cache/huggingface/hub (ignored and excluded from the review archive). Future actual similarity uses the exact revision with local_files_only=True and CPU. The already executed download command was `.venv/Scripts/python.exe -B docs/task03b/download_embedding.py --allow-download`; do not rerun while the cache is complete. To repeat the small offline test later only if needed, use probe_environment.py; the saved measurement remains the current evidence. [Pinned model card](https://huggingface.co/sentence-transformers/all-mpnet-base-v2/tree/{check['embedding_revision']}).
''')
    budget_lines=[]
    for name,p in plans.items():
        b=completion_budget(p);q=quota_plan(p);estimate=sum(v['estimated_usd_at_full_allowance'] for v in q['per_model'].values())
        budget_lines.append(f"| {name} | {b['cases']} | {b['reference_calls']} | {b['candidate_calls']} | {b['ordinary_judge_calls']} | {b['planned_completions']} | {b['max_provider_attempts']} | ${estimate:.6f} |")
    write('FIRST_EXPERIMENT_PLAN.md','''# First live experiment plan

**PROPOSED, NOT EXECUTED. Current live gate: BLOCKED.** Use the authored benchmark as a separately approved instrument, not a replacement claim for Reddit. Replace config.cases with the new privately reviewed snapshot after genuine annotations; keep the manifest/context/reference bindings. The current draft paths intentionally fail review gates.

| Plan | Cases | Reference calls | Candidate calls | Judge calls | Nominal completions | Max provider attempts | Full-allowance pricing scenario |
|---|---:|---:|---:|---:|---:|---:|---:|
'''+ '\n'.join(budget_lines)+'''

Smoke: five reviewed cases, two candidate configurations, one bounded GPT-OSS judge, actual local mpnet cosine, strict merge and analysis. Pilot: about fifty reviewed cases, the same two candidates, GPT-OSS and proposed Qwen judges, reuse identical candidate responses across judges. Their reports remain separate; do not pool incompatible evaluators. All outputs go to new child directories under experiment_runs, which is excluded from Git/archive. Candidate prompts exclude references and judge prompts exclude candidate identities.

N cases, C candidates, J judges: optional reference calls N only if needed; candidates N*C; ordinary judge calls N*C*J. Reviewed authored references need zero generation calls, hence 20 smoke / 300 pilot. Optional generation would raise these to 25/350, but is not supported or activated by this first-run gate. Production qa_v1 is unchanged and qa_v2 remains inactive.

Controlled-response validation is separate: 109 constructed answers across 12 cases, two judges, one pass would add 218 judge calls and zero candidate/reference calls. Three repeats would mean 654 controlled judge calls; with two attempts per request the corresponding ceilings are 436/1,308 provider attempts. This is a future separately authorized challenge adapter/study, not an automatic option enabled in the ordinary runner. No controlled correctness labels are independently verified now.

Timeout 60s, at most two attempts per request; SDK automatic retries are disabled. Candidate output cap is 800 and bounded judge cap 2,048, including applicable reasoning output. Pricing scenarios use 8,192 assumed input tokens per request and every permitted retry at full output cap. They are conditional planning figures, not observed tokens, a provider quote or a hard spend cap. Actual input length, refusals, context accounting, future prices and shared-account usage can differ. Current provider limits and available daily headroom are unknown; no overnight completion claim is made. The timeout-only ceiling could be 40 minutes for smoke and 10 hours for pilot before backoff/pacing/local work, not an expected duration. Operator pacing and provider 429 handling are not a verified account scheduler.

The owner must privately record credential configuration, dated account active-model/quota evidence, rights/external-processing permission and approval of the exact final config digest. Blank schemas in config/experiments/approval_templates are deliberately unapproved. Required usage status is APPROVED_FOR_SPECIFIED_EXTERNAL_EVALUATION; account source OWNER_APPROVED_ACCOUNT_VERIFICATION; owner run status APPROVED_SPECIFIC_LIVE_RUN with matching config_sha256/dataset_manifest_id/max_provider_attempts. Account evidence also needs active_model_ids, quota_evidence_reference and per-model positive rpm/tpm/rpd/tpd. These are accountable local records, not cryptographic identity or third-party legal permission. Embedding-only chat approval does not populate any live-run approval.

Read-only commands (expected BLOCKED now; use a new report path each time):

```powershell
.venv/Scripts/python.exe Scripts/experiment_preflight.py --config config/experiments/smoke_v1.json --output .local-tmp/task03b-smoke-preflight.json
.venv/Scripts/python.exe Scripts/experiment_preflight.py --config config/experiments/pilot_v1.json --output .local-tmp/task03b-pilot-preflight.json
```

Exact future execution commands, **NOT EXECUTED and not authorized by this document**:

```powershell
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/smoke_v1.json --execute
.venv/Scripts/python.exe Scripts/run_experiment.py --config config/experiments/pilot_v1.json --execute
```

The CLI rereads preflight and refuses missing mandatory gates before client initialization or output creation. Existing outputs are preserved. It never launches after a preflight report automatically; --execute and the matching owner decision are both required. Use this entry point for the approved first run; generic stage CLIs remain lower-level tools and are not an approval service. Single-writer input stability is required; no concurrent input mutation or database transaction guarantee is provided.
''')
    write('REGRESSION_TEST_REPORT.md',f'''# Regression verification

Actual final JUnit counts: collected {tests['tests']}; passed {tests['passed']}; failed {tests['failures']}; skipped {tests['skipped']}; errors {tests['errors']}; JUnit duration {tests['seconds']:.3f}s. Pytest summary: {test_summary}. JUnit and command-wrapper wall times have different scopes.

All 188 prior tests are byte-for-byte unchanged. New tests cover authored/source/fixture provenance, empty/mixed manifests, ID/context/reference membership, matched-family leakage, blank independent packages, controlled-response binding, capability-specific judge options and request identities, unsupported parameters, nominal-order rejection, completion/retry counts, missing review/credential/usage/account/embedding/output/budget gates and the mocked full pipeline. Existing information-isolation, cache and merge tests remain passing. Test network sockets are blocked by the original autouse fixture; no test depends on a live source/account or downloads.

The initial 188-test compatibility run passed before interruption. The expanded run was not executed when automatic approval review could not complete because the usage allowance was exhausted; this was not a safety rejection. The owner explicitly resumed after reset. Resumed runs are recorded with actual outcomes; no failed check was hidden or removed. Expected mock failure ledgers and BLOCKED preflight exit 2 are successful negative-path verification, not real provider failures.

Isolated pip check: {pip['output'].strip()}. No packages or dependency manifests changed. Prior task reports, tests and production prompts are hash-preserved; exact changed baseline files and Git status are in preservation_verification.json. Actual embedding readiness is a separately owner-approved offline runtime observation, not a unit-test substitute or a live LLM experiment.
''')
    prior=list(csv.DictReader((ROOT/'docs/task03/RISK_REGISTER_UPDATE.csv').open(encoding='utf-8')))
    with (HERE/'RISK_REGISTER_UPDATE.csv').open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=['issue_id','severity','status','task03b_evidence_and_remaining_work']);writer.writeheader()
        for row in prior:writer.writerow(dict(issue_id=row['issue_id'],severity=row['severity'],status=row['status'],task03b_evidence_and_remaining_work='Prior record retained. '+row['task03_evidence_and_remaining_work']))
        additions=[('R40','HIGH','BLOCKED','Reddit current research/Pushshift policies reviewed; mirror/local/external/redistribution permission basis still absent.'),
          ('R41','HIGH','OPEN','50 AI-assisted drafts and 109 challenge drafts are unreviewed; intended categories are not correctness ground truth.'),
          ('R42','HIGH','PARTIALLY MITIGATED','Mixed provenance/empty manifests rejected; exact membership/context/reference and adjudicator bindings enforced; hashes do not authenticate reviewers.'),
          ('R43','HIGH','PARTIALLY MITIGATED','Nominal reasoning order cannot create a breakpoint; actual difficulty calibration/ordering and H review remain open.'),
          ('R44','HIGH','BLOCKED','Groq credentials/account active IDs and quotas absent; no authenticated list or completion request authorized.'),
          ('R45','MEDIUM','RESOLVED LOCALLY ON CPU','Owner-approved pinned mpnet cache and actual CPU embedding test verified; no GPU/Linux/Sheshnag implication.'),
          ('R46','MEDIUM','OPEN','Qwen extra judge differs from GPT-OSS reference family but matches candidate B; stratify self-judge effects; preview availability may change.'),
          ('R47','HIGH','PARTIALLY MITIGATED','Preflight checks rights/reviews/owner/config/budget/cache/output; local records need accountable humans and stable single-writer inputs.'),
          ('R48','MEDIUM','OPEN','Quota/price scenarios assume token allowances; account pacing/shared traffic/spend caps remain operator responsibilities, not verified performance.'),
          ('R49','MEDIUM','OPEN','Controlled examples and public QA alternatives may not generalize to natural narratives; contamination/underlying content rights require review.')]
        for rid,severity,status,evidence in additions:writer.writerow(dict(issue_id=rid,severity=severity,status=status,task03b_evidence_and_remaining_work=evidence))
    write('REVIEW_ARCHIVE_MANIFEST.md','''# TASK03B review archive

Target B:/MLSE/JudgeBreakPoint_TASK03B_REVIEW.zip, below 50 MB. Include source/tests/historical and current reports/config, the original authored drafts, constructed challenges, blank A/B/C/D review materials, proposed plans, mock evidence and saved actual embedding runtime report. The curator author key is included for PM review; it must be withheld from independent reviewers until annotation is complete.

Exclude all environments/Git/actual .env/credentials/raw Reddit/private completed annotations/model weights/Hugging Face and Torch caches/old archives/large scratch. No embedding model bytes enter the ZIP; runtime measurements and file hashes do. Archive selection is allowlisted and credential/path screened. Synthetic and authored narratives are explicitly distinguished. Content scanning cannot prove absence of every possible secret.

Internal REVIEW_CONTENTS.json records member hashes excluding its own self-hash. Adjacent external .verification.json and .sha256 record actual size, member count, ZIP open/CRC, exclusions, credential screening and final SHA-256. They are external to avoid self-reference. Use the final external receipt and final response for completed packaging results. No original files or older archives are deleted.
''')
    status=dict(task='TASK03B',status='PARTIAL',reason='Authorized engineering/inputs/runtime/verification delivered; empirical/live readiness blocked by external prerequisites.',
        authored_drafts=50,matched_families=25,controlled_variants=109,controlled_variant_cases=12,actual_human_reviews=0,
        real_reddit_rows=0,live_groq_completions=0,authenticated_model_list_requests=0,embedding_runtime='READY_OFFLINE_CPU',
        embedding_download_authorized=True,embedding_repeat_download_after_resumption=False,
        preflight_status='BLOCKED',regression=tests,old_188_tests_preserved=True,task04_started=False,
        blockers=['Two actual independent reviews/reference validation','Usage/external-processing decision','Private Groq credential and account-model/quota verification','Explicit owner approval of a final selected run'],
        archive='B:/MLSE/JudgeBreakPoint_TASK03B_REVIEW.zip')
    write('PROJECT_STATUS.json',json.dumps(status,indent=2))
    write('TASK03B_COMPLETION_REPORT.md',f'''# TASK03B — Completion report

**Task Status: PARTIAL.** Authorized independent engineering, draft inputs and actual CPU readiness are delivered. Live/empirical readiness remains blocked; no reviews or LLM results are invented. Resumed from the saved checkpoint without repeating the model download or actual embedding test.

1. Executive summary: 50 authored drafts, 109 challenge drafts, practical blank review package, capability-aware judge profiles, preflight/live gate, source fixes, actual embedding evidence, regression and archive.
2. Governance: Reddit remains BLOCKED with official RFR/Pushshift/HF evidence. No real source rows acquired or transmitted.
3. Alternatives: MuSiQue, HotpotQA and NarrativeQA assessed with official source/repository revisions and underlying-rights caveats. MuSiQue recommended for a rights-reviewed natural-source fallback; the authored instrument is proposed for the first reviewed smoke test.
4. Benchmark: 50 original AI-assisted authored narrative-question-reference drafts, 25 matched families; identities/evidence/provenance mechanically verified, human review pending.
5. Coverage: seven existing domain labels, eight themes including logistics, all ten proposed reasoning types; difficulty 2/19/19/3/0 across levels 1–5, seven unknown. No forced balance or calibration claim.
6. Challenges: 109 responses for 12 cases, ten categories, no measured scores. Author key separate from blinded materials.
7. Annotation: A/B independent blank records, C adjudication, D coordinator checklist; case/reference/difficulty and answer-correctness materials/instructions/import/agreement commands supplied.
8. Human reviews: exactly zero actual reviewers, timestamps, approvals or validated H values.
9. Validation: unchanged C/S/J/D/d; proposed H-linked error/correlation/acceptance/consistency study, calibrated thresholds pending.
10. Provider: published configured IDs/caps/reasoning/schema/prices verified; groq 1.7.0 inspected. Account-specific IDs/quotas/compatibility pending, credentials absent, no authenticated request.
11. Actual embedding: pinned all-mpnet-base-v2 revision {check['embedding_revision']}, CPU, 768 dimensions, load {embedding['model_loading_seconds']:.3f}s, encode {embedding['encoding_seconds']:.3f}s, cosine {embedding['cosine_similarity']:.9f}, peak {embedding['peak_process_memory_bytes']/2**20:.2f} MiB. Eleven cached files total {check['downloaded_file_payload_bytes']:,} bytes; transfer bytes unmeasured. No repeat download.
12. Plans: five reviewed cases/two candidates/one judge smoke; fifty reviewed cases/two candidates/two judges pilot; authored references reused only after review. Both proposed, not authorized.
13. Budgets: smoke 0+10+10=20 completions, at most 40 provider attempts; pilot 0+100+200=300, at most 600 attempts. Optional generated references would yield 25/350 but are not activated. Challenges separately add 218 one-pass judge calls for two judges.
14. Preflight: BLOCKED for human/reference evidence, rights/usage, credential, actual account quotas and exact owner run approval. Benchmark/capability/cache/output/budget checks pass. No automatic execution.
15. Mocked integration: five derived software-control cases, ten mocked candidate calls, twenty mocked judge calls, ten mock-encoder similarities; two separate ten-row analyses, thirty PNG/SVG pairs total, expected failed-stage ledger. Zero actual provider calls.
16. Source fixes: reject empty/mixed collections and inconsistent source kinds; bind manifest member IDs/context/reference; bind all adjudications and independence; reject nominal reasoning ordering; propagate authored/mock status; reject unsupported model options; gate first live execution.
17. Tests: collected {tests['tests']}, passed {tests['passed']}, failures/skips/errors {tests['failures']}/{tests['skipped']}/{tests['errors']}. {test_summary}. All 188 old tests unchanged; isolated pip check passes.
18. Documentation: all fourteen required deliverables plus measured evidence/commands/JUnit and blank packages. Prior reports/prompts/dependency manifests preserved.
19. Remaining blockers: actual human review/rights/account credential/quota evidence/owner live authorization; difficulty ordering and H-based correctness unvalidated; GPU/Linux/Sheshnag remain unverified.
20. Owner actions: arrange independent A/B review and C/D reconciliation; approve rights/external processing; configure credential privately; explicitly authorize any authenticated metadata check and record real account limits; approve the exact reviewed smoke configuration and budget. Embedding approval does not authorize these steps.
21. Git: dirty working tree preserved, no deletion/reset/commit/push. Commit unchanged; detailed status and baseline differences in preservation_verification.json.
22. Archive: B:/MLSE/JudgeBreakPoint_TASK03B_REVIEW.zip. Exact size/member count/CRC/secret exclusions/SHA-256 are in adjacent external receipts and final response, avoiding an embedded self-digest.
23. PM decision: accept the completed readiness package with the recorded live/empirical blockers; decide adoption of the separate authored instrument and organize genuine review. No TASK04 or live experiment started.
''')
    print(json.dumps(dict(required_reports=14,status='PARTIAL',tests=tests,preflight='BLOCKED',historical_preservation=True),indent=2))
