# Bounded acquisition methodology

Real pilot: BLOCKED before source-row access. Actual real rows scanned/retained/written: 0/0/0; requests for dataset narrative files: 0. Governance blocking is not a transport failure. Metadata requests are recorded separately. Real streaming throughput and failure behavior remain unmeasured.

get_data.py now uses revision-pinned yearly gzip JSONL streams, no full dataset download, and no implicit client or network initialization on import/help. Defaults: revision 60f9fef73b56b73dfaefeab3729410f3cf9f846d, seed 635, buffer 128, scan 5,000, retain 10 (configurable to 1,000), HTTP body budget 20 MiB, cooperative deadline 120 seconds, socket timeout 10 seconds, decompressed line cap 1 MiB, output 16 MiB. Every requested source filename must be one of the twelve verified yearly files. max-scan and max-retained cannot exceed 5,000/1,000. Set buffer <= max-scan.

An independent seeded Random permutes a bounded input prefix with a streaming buffer. The whole prefix is consumed to make scan accounting explicit, including retention-limit exclusions. Rows scanned equal selected + filtered + duplicates + invalid. Selected equals written on successful publication; failure ledgers record exception type and no raw exception message. Filters support subreddit, proposed domain, and maximum per-domain retention. Duplicate detection hashes title/body/subreddit at acquisition; preprocessing separately deduplicates narratives across subreddit.

This is not a perfectly uniform corpus sample. Ordering of years/files, within-file order, prefix size, buffer size, upstream collection filters, topic quotas and schema failures all affect inclusion. Reproduce with identical pinned bytes, file order, limits, seed and configuration; a different transport failure may prevent completion. Thresholds do not guarantee representative topics. Hash collisions are theoretically possible. The upstream revision may later become inaccessible.

HTTP accounting measures response-body bytes, excluding TLS/headers/kernel buffering. Deadlines are cooperative and may include a bounded blocking socket read beyond the last check; they are not a hard OS kill. No partial raw output is published on errors; a privacy-safe failure ledger is retained. Existing raw outputs are refused even with overwrite flags. Manifest records actual bytes/time and source revision. Network rows are never fetched without both an explicit reviewed governance decision and --allow-network. The current decision remains absent; do not run a real pilot merely because this interface exists.

After a reviewed purpose-specific approval, a proposed command is:

```powershell
.venv/Scripts/python.exe Scripts/get_data.py --allow-network --governance-approval PRIVATE_DECISION.json --revision 60f9fef73b56b73dfaefeab3729410f3cf9f846d --seed 635 --shuffle-buffer 128 --max-scan 5000 --samples 1000 --output data/pilots/task03/raw/reddit_raw.jsonl
```

PRIVATE_DECISION.json must contain status=APPROVED_LOCAL_PILOT, dataset, revision, reviewer_id, reviewed_at_utc, basis_reference and purpose. No approved example is shipped. Neither tests nor this report constitute approval.
