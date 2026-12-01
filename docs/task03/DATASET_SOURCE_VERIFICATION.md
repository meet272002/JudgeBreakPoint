# Dataset source verification

TASK03 engineering evidence; real source acquisition BLOCKED; actual human reviews 0. Synthetic controls are not research results.

Retrieved 2026-11-28T06:56:53.700841+00:00 (12:26:53 IST on 28 November 2026). The four bounded metadata/card requests returned HTTP 200. No dataset rows or authentication were requested. Exact URLs, response byte counts and SHA-256 digests are in source_verification.json.

| Property | Verified evidence |
|---|---|
| Dataset / owner | sentence-transformers/reddit-title-body / sentence-transformers |
| Revision | 60f9fef73b56b73dfaefeab3729410f3cf9f846d |
| Availability | Public, ungated, enabled at retrieval |
| Config / split | default / train (viewer metadata) |
| Schema | title, body, subreddit: string |
| Source IDs | No post ID, author or permalink field in verified schema |
| Viewer size | 7,011,989 examples; 5,009,210,755 bytes; explicitly partial=true |
| Repository display | Approximately 39.5 GB on the Hub tree; a separate compressed-storage display, not a verified row count |
| Files | Twelve yearly gzip JSONL files, 2010 through 2021, plus extraction scripts/card |
| License | No explicit license in card metadata/tags or pinned README |
| Decision | BLOCKED: intended processing/redistribution/API use permission basis remains unverified |

The card refers users to respective Reddit and Pushshift terms. Public availability does not establish permission for this intended use. This report makes no assertion that the corpus is prohibited or unrestricted. Obtain and record a reviewed, purpose-specific usage basis before acquisition. Do not silently substitute another source.

The card describes prior title/body, comment and upvote filters and monthly shuffling. Therefore this is a historically filtered collection, not an unfiltered representative sample of Reddit. The viewer is a partial service view; its counts cannot be extrapolated as the full corpus size. Schema-compatible gzip JSONL permits incremental reading; local mocked gzip streaming passes, but a real source stream was deliberately not attempted. The Datasets documentation also describes streaming and buffered shuffle limitations.

Primary sources: [dataset card](https://huggingface.co/datasets/sentence-transformers/reddit-title-body), [pinned README](https://huggingface.co/datasets/sentence-transformers/reddit-title-body/blob/60f9fef73b56b73dfaefeab3729410f3cf9f846d/README.md), [repository tree](https://huggingface.co/datasets/sentence-transformers/reddit-title-body/tree/main), [streaming documentation](https://huggingface.co/docs/datasets/stream). Captured API evidence is authoritative for the retrieval time, not a guarantee of future availability.
