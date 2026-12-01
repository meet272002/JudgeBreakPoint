# Reddit governance decision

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
