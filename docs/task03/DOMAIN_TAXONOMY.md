# Domain taxonomy

domain-v1 is a proposed metadata mapping, not validated topic understanding. The actual source exposes subreddit; no real rows were acquired to estimate mapping accuracy or topic prevalence. Suggested benchmark domains are retained provisionally rather than claimed corpus discoveries.

| Domain | Example mapped subreddits |
|---|---|
| finance | personalfinance, financialindependence, investing |
| technology | programming, technology, apple, buildapc |
| career | careerguidance, jobs, careeradvice |
| education | college, teachers, learnprogramming |
| relationships | relationships, relationship_advice |
| consumer_decisions | buyitforlife, frugal |
| travel | travel, solotravel |
| entertainment | gaming, movies, books, music |
| general_reasoning | askreddit |
| unknown | Unmapped/ambiguous |

Preserve original subreddit, assigned domain, method, mapping version, status and uncertainty string. Status is HEURISTIC_PROPOSAL or UNKNOWN. Unmapped and ambiguous advice remain unknown. Exact confidence probabilities are not fabricated. A subreddit topic may differ from an individual post; reviewers may correct the domain in a separately versioned annotation overlay. Candidates receive narrative/question only; domain is analysis metadata (and existing QA-generation metadata).

Synthetic before/after distributions are in synthetic_demo/preprocessing_summary.json. Real distributions are unavailable. Automatic classes require human confirmation and coverage analysis before sampling claims.
