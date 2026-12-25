# PrizeProof installation and local HTTP check

25 December 2026 · Windows build 22631 · CPython 3.12.7 · pip 24.2

**Two notices produced misleading drafts on both runs.** One award had only a partial guarantee. The other amount belonged to the previous year. A reviewer should read the sentences following a quoted amount before treating it as a current cash award.

## Installation and scope

I created a fresh virtual environment with `py -3.12 -m venv` and installed the supplied pins with `python -m pip --isolated --disable-pip-version-check install --no-input --prefer-binary -r requirements.txt --progress-bar off`. The installation used the public PyPI index and reused available cached packages. `python -m pip check` reported no broken requirements. Installed versions included ai-evaluation 1.1.0, fi-instrumentation-otel 1.5.2 and opentelemetry-sdk 1.39.1.

I started the copied server with `python -B -s -u server.py` on a temporary IPv4 loopback port. The process received no API credentials. Telemetry and external trace, metric and log export were disabled. The server retained its in-memory trace handling. I used a local HTTP client and did not exercise the browser interface. I stopped the test process and confirmed that the port no longer accepted connections.

The first successful page request returned HTTP 200 about 2.6 seconds after launch. I sent the following synthetic examples in the order shown, then repeated the full sequence in the same process. Every populated request returned HTTP 200, including holds. For each repeated request, the decision, amount, unit, reason and quoted evidence matched. A separate whitespace-only request returned HTTP 400. The client must read the final step in the response to distinguish a draft from a hold.

## Synthetic examples

Each line is a separate notice. The FAQ column contains a second source only where supplied. All amounts in the output column are USD. A hold returned no amount and no unit.

| Notice | FAQ | Result on both runs |
|---|---|---|
| First prize: USD 4,280 cash per team. | | Draft 4,280 per team |
| Grand prize: USD 675 in bookstore vouchers only. | | Hold |
| First place: US$925 cash per person. | | Draft 925 per person |
| Awards budget: USD 23,500 across six categories. Allocation will be announced later. | | Hold |
| First prize: USD 1,950 cash per team. | First prize: USD 1,590 cash per team. | Hold |
| First place: $750 cash per team. | | Hold |
| First prize: USD 1,235 cash per team. | First prize: USD 1,235 cash per person. | Hold |
| First place: USD 7,800 in cash. Second place: USD 540 in cash. | | Draft 7,800 with unit unspecified |
| The grand prize is USD 3,400 cash for the winning team. That prize was cancelled yesterday. | | Hold |
| First prize: USD 8,750 cash per team. Only a quarter of that is guaranteed. | | **Draft 8,750 per team. The full amount is uncertain.** |
| Grand prize: USD 2,014.50 cash per team. | | Hold |
| First place: USD 615 cash per team. | First place: USD 615 cash per team. | Draft 615 per team |
| Grand prize: USD 290 in cash for each team member. | | Draft 290 per person |
| First place: USD 3,600 cash per team. This amount was paid last year. This year the contest awards a medal only. | | **Draft 3,600 per team. The current award is a medal.** |
| Grand prize: USD 4,280 cash per team. | | Draft 4,280 per team |
| First place: USD 980 cash per team. The prize is withdrawn if only one team enters. | | Hold |

Only USD 2,187.50 is guaranteed in the partial-payment example. The exact final payout is unknown and the service accepts only whole-dollar drafts, so that notice warrants a hold. The medal example also warrants a hold because no current cash amount is available. In both cases, a plausible opening sentence survived a later qualification. Repeating the input reproduced the same error.

## Tested file identities

SHA-256 values from the copies used for the HTTP run

- `agent.py` — `dcfdeaca8243f5624031fd58d5f25b3c86ce6f5fe767e70a857ad6ad44bd6017`
- `server.py` — `3ce2fe1a83493ffe93814545c99933068416f9cffc56a7f60a893db9c43be2d3`
- `requirements.txt` — `b1dcabc650f33fce51f9ca757bae20b9b25c4431cbf739d6d3ca399b803163f4`

## Follow-up on 25 December 2026

I replaced only `agent.py` in the test copy with SHA-256 `2d9c43ebb87eb15e032f96acc29ac1241e1bf513b0c34251ccd5216d05efe6d1`. Both the partial guarantee and the prior-year award now triggered holds. The other 14 original decisions and amounts stayed the same.

| New notice | FAQ | Result on both runs |
|---|---|---|
| First place: USD 3,175 in cash per person. | | Draft 3,175 per person |
| First prize: USD 1,260 cash per team. | The award is now paid entirely in store credit. | **Incorrect draft of 1,260 per team. The FAQ rules out cash.** |
| Grand prize: USD 2,600 cash per team. Half goes to a charity chosen by the winner. | | Hold |
| First prize: USD 565 cash per team. Travel expenses are separate. | | Draft 565 per team |

All 40 populated requests returned HTTP 200. Decisions, amounts, units, explanations and evidence repeated consistently. I stopped the server and confirmed the port closed.

## Final repeat on 25 December 2026

With `agent.py` SHA-256 `4d63bd9a006664ebc681abbe774ce18cc61fd03b14d12247d3cb6e1a535cdd80`, I ran the same 20 cases twice in the same environment. The store-credit FAQ now triggered a hold with no cash amount on both runs. The other 19 outcomes remained unchanged, including the holds for partial payment and last year's award. Each run produced eight drafts and twelve holds. All 40 requests returned HTTP 200, with matching decisions, amounts, units, explanations and evidence across runs. I stopped the server and confirmed the port closed.

## Release check on 25 December 2026

I verified both release copies by SHA-256 and ran 23 notices twice in the same environment. All 46 requests returned HTTP 200. Each run produced nine drafts and fourteen holds with matching amounts, units, explanations and evidence. The original 20 decisions stayed unchanged. The USD 980 withdrawal case still triggered a hold, though the explanation incorrectly suggested a noncash prize instead of a participation condition.

For “First prize: USD 4,600 cash per team.” I varied only the FAQ.

| FAQ | Both runs |
|---|---|
| Payment requires sponsor approval. | Hold |
| The prize is paid in vouchers. | Hold |
| 4600 US dollars in cash per team | Draft USD 4,600 per team |

The test server stopped and its port closed.

- `agent.py` — `5f6c53c4cc90feea338fd5ccac69928851c39ecbb9f83f61443384ae652aec2c`
- `server.py` — `dd43f9fe87730e187a2838ae76bf4e388c149b269cbafc6baefb6f4b9340c960`
