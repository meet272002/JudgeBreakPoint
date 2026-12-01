# Pending review templates

`review_header.csv` contains the completed-review field names with no reviewer records.
`synthetic_pending_review.jsonl` contains blank review records bound to the
explicitly synthetic TASK03 pre-QA demonstration. Reviewer, time, labels and
approval are blank. References are absent because no QA was generated.
These are incomplete templates, not valid completed annotations or real reviews.

Use `Scripts/review_dataset.py export` on final frozen local QA pairs to create
the actual CSV or JSONL review batch. Complete fields only after independent
review. Do not put real/private reviews in this directory, Git or review archives.
See `docs/task03/HUMAN_ANNOTATION_GUIDE.md`.
