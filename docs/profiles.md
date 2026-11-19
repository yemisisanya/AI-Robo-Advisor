# Profiles, questionnaire, filters and building blocks

Everything here is defined in code (`app/core/profiles.py`, `risk.py`, `selection.py`) and served by the
API, so the app never needs its own copy.

## Risk levels (`GET /risk-levels`)

`key` is the assignment's risk **aversion**: `high` = cautious, `low` = adventurous. The API also accepts
`cautious`, `balanced`, `adventurous`.

| | Cautious (high) | Balanced (mid) | Adventurous (low) |
|---|---|---|---|
| lambda | 11.2 | 6.1 | 4.1 |
| Stocks | 20 to 40% (target 30%) | 50 to 70% (target 60%) | 80 to 97% (target 90%) |
| Minimum bonds + cash | 55% | 25% | 3% |
| Max in one fund | 40% | 35% | 35% |
| Max cash | 25% | 10% | 5% |
| Max sector / theme | 0% | 10% | 20% |
| Max commodities | 5% | 10% | 10% |
| Max real estate | 5% | 10% | 15% |
| Building blocks | CA, US, intl equity; CA, global, inflation-linked bonds; cash | CA, US, intl, EM equity; CA, global bonds; cash | CA, US, intl, EM equity; CA bonds |

## Questionnaire (`GET /risk-questions`, `POST /risk-profile`)

| id | Group | Question | Answers (points) |
|---|---|---|---|
| `horizon` | capacity | When do you expect to need most of this money? | `lt3` 0, `3to7` 1, `7to15` 2, `gt15` 3 |
| `withdrawals` | capacity | Will you need to take money out regularly? | `most` 0, `some` 1, `none` 2 |
| `emergency_fund` | capacity | Savings set aside for emergencies? | `no` 0, `lt3m` 1, `gte3m` 2 |
| `income` | capacity | How steady is your income? | `none` 0, `variable` 1, `steady` 2 |
| `drop_reaction` | willingness | If your investments fell 20% in a few months? | `sell_all` 0, `sell_some` 1, `hold` 2, `buy_more` 3 |
| `range_choice` | willingness | Which one-year range for $10,000? | `a` 0 ($9,700 to $11,200), `b` 1 ($9,200 to $12,100), `c` 2 ($8,900 to $12,600), `d` 3 ($8,500 to $13,500) |
| `goal` | willingness | What matters most for this money? | `preserve` 0, `income` 1, `balanced` 2, `growth` 3 |
| `experience` | willingness | Investing experience? | `none` 0, `some` 1, `a_lot` 2 |

**Scoring:** capacity (0 to 9) and willingness (0 to 11) each map to a level (below 40% of the maximum =
cautious, below 75% = balanced, otherwise adventurous). The **more cautious** of the two wins.

**Overrides:** horizon under 3 years = cautious. Withdrawing most of the money, no emergency savings, or
"sell everything" = no higher than balanced.

**Contradictions** (returned for the chat to ask about): growth goal but would sell after a fall; long
horizon but withdrawing most of it; willingness higher than capacity.

**Client adjustment:** `client_adjustment: "more_cautious"` moves one level towards caution. There is no
way to move more adventurous than the answers allow.

The `range_choice` ranges and the confirmation text come from `scripts/calibrate.py`.

## Personas (`GET /personas`)

Personas pre-fill likely answers; `drop_reaction` and `range_choice` are always asked, because feelings
about risk can't be assumed from age.

| key | Pre-fills | Filters / extra blocks |
|---|---|---|
| `pensioner` | horizon 3 to 7, some withdrawals, no income, goal income | no sector / theme funds; adds dividend income equity |
| `pre_retiree` | horizon 7 to 15, no withdrawals, steady income, balanced | adds inflation-linked bonds |
| `mid_career` | horizon 15+, no withdrawals, steady income | none |
| `young_professional` | horizon 15+, steady income, growth | none |
| `home_saver` | horizon under 3, goal preserve | no sector / theme funds; adds short-term bonds |
| `values_investor` | none | ESG funds ranked first |

## Filters (`FundFilters`, used by `/etfs`, `/suggest`, `/advise`)

`asset_classes`, `regions`, `exclude_regions`, `cad_only`, `hedged` (true / false), `esg_only`,
`esg_preferred`, `exclude_sector_theme`, `exclude_sectors`, `max_fee` (decimal), `passive_only`,
`exclude_crypto`, `search`.

Note on fees: for about 70 funds the source does not confirm whether the fee is the full MER or only the
management fee (`expense_ratio_basis`). Use `max_fee` as a guide, not a hard rule.

## Building blocks (`GET /building-blocks`)

| key | Rule |
|---|---|
| `ca_equity` | Equity, Canada, diversified, broad index |
| `us_equity` | Equity, US, diversified, not Nasdaq-only |
| `intl_equity` | Equity, international developed, diversified |
| `em_equity` | Equity, emerging markets, diversified |
| `income_equity` | Diversified dividend equity (in this data these write covered calls) |
| `ca_bonds` | Core / aggregate bonds, Canada |
| `global_bonds` | Core / aggregate or government bonds, US or global, CAD-hedged |
| `inflation_bonds` | Inflation-linked bonds |
| `short_bonds` | Short or ultra-short bonds trading in CAD |
| `cash` | Cash trading in CAD |
