# ETF education content (Task 1)

Each Markdown file is one topic served by `GET /learn` and `GET /learn/{id}`. Edit the text freely; no
code change is needed. Restart the API to pick up changes.

```
---
id: what-is-an-etf          # stable id used in the URL; don't rename once the app uses it
title: What is an ETF?
summary: One sentence for cards and quick chat answers.
order: 1                    # display order
source: Task 1 teaching note
---
Markdown body (headings, lists, tables, bold).
```

Topics 1 to 6 come from the team's Task 1 teaching note (with its references). Topics 7 to 10 (fees,
risk, hedging, leveraged ETFs) were written by the optimizer team from the team's findings: please
review them.

**Live examples** are added by `app/core/learn.py` (`LIVE_EXAMPLES`), computed from the dataset so the
facts stay current, for example the hedged vs unhedged volatility of VFV and VSP.
