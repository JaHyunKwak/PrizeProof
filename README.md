# PrizeProof

**What does first place pay?** A student office receives a notice advertising $12,000. The winning team gets $1,800. An editor who copies the headline overstates the award by $10,200 and may also imply that each student gets it.

PrizeProof prepares one verifiable sentence about a **gross first prize in whole US dollars**. It reads short English excerpts supplied by the editor. The local app neither retrieves websites nor posts a listing. The examples are synthetic.

## Try it

Use a fresh CPython 3.12 environment. The pinned environment was tested with 3.12.7 on Windows. Installation needs package downloads or a warm cache. No API key, browser account or hosted inference is required.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --prefer-binary -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B server.py
~~~

On macOS or Linux, use `.venv/bin/python` for the last three commands. These platforms have not been tested. Open **http://127.0.0.1:8765/**. Stop the server with Ctrl+C. Set PRIZEPROOF_PORT before startup if the port is busy. The server listens on loopback for one request at a time. Use short public excerpts, never personal submissions.

1. Click **Check evidence**. Select a quoted sentence to jump to the exact source. Check the current official terms, recipient and date before clicking **Confirm claim**.
2. Add “The published amount is a printing error.” in the FAQ. Confirmation disappears immediately. Run again to see the hold.
3. Choose **FAQ conflict** and check again. Both amounts match but the units disagree. Open **Run trace** and compare it with the first run. The extra FAQ span shows when the second source was consulted.
4. Enter “First prize is USD 3,200 in cash.” alone. The app holds. Supply “Each team receives a single payment.” in the FAQ and rerun. The same amount can now be reviewed. A confirmation only enables copying.

## What the agent decides

A deterministic Python agent starts with an empty evidence ledger. It separates award ranks, prior editions, pools, conditional payouts and benefits, preserving the source and quoted clauses. A blocker in the rules stops the search. If the first prize is identifiable and an FAQ is available, the agent seeks missing evidence or cross-checks both sources. A two-part payment schedule can corroborate a separately stated total. The agent cannot manufacture a total from a schedule alone. Conflicts trigger a hold. Browser edits cancel pending work and invalidate any prior approval.

**Future AGI.** The server uses FITracer from fi-instrumentation-otel and an in-memory OpenTelemetry exporter to record the actual rule, FAQ, reconciliation and evaluation steps. Durations near the clock resolution may display as zero. LocalEvaluator from ai-evaluation runs four equals checks on output structure, quotation presence, amount support and decision state. A failed check blocks drafting. These are internal consistency checks. Even a correct hold can pass all four. The benchmark uses the same evaluator against independent expected amount and recipient labels and verifies that it agrees with Python equality. No hosted platform run or bonus eligibility is claimed.

A generative model could rephrase fluent but unsupported numbers. The rule engine limits what it can propose and trades coverage for inspectable evidence. AI coding assistance was used to design, implement, test and document this project and prepare the demonstration. Runtime decisions use rules and the local SDK.

## Reproduce the comparison

Run the following with the virtual environment's Python from the project root.

~~~sh
python -B -m unittest -v test_agent
python -B benchmark.py examples.json challenge.json extra.json
python -B compare.py
~~~

| Same 44 synthetic inputs | Amount correct | Amount and unit correct | Wrong amount proposed | Right amount, wrong unit | Missed amount |
|---|---:|---:|---:|---:|---:|
| Largest dollar-like figure | 22 | — | 22 | — | 0 |
| Ledger on rules only | 37 | 36 | 5 | 1 | 2 |
| Ledger with FAQ | 43 | 43 | 0 | 0 | 1 |
| After requiring a known recipient | 37 | 37 | 0 | 0 | 7 |

An expected hold also counts as correct. The largest-figure shortcut does not identify recipients. The last row measures eligibility for confirmation. It withholds six more amounts with unspecified recipients. It does not measure how people would use the app. On these data removing the FAQ creates six incorrect proposals. Run compare.py to see their IDs.

The first 26 examples are regression tests. A separate set of 18 initially gave 13 exact matches with two incorrect amounts, one unit error and two misses. Handling corrections, award stages and recipient language improved the replay to 17. Case t05 still requires calculating half a pool. The checker intentionally requires an explicit award. No field study, user time saving or population accuracy is claimed.

## Public-source check

A separate researcher selected eight short organizer passages before the engine saw them. We checked only these passages. The labels concern the specified prize in the excerpt, including historical announcements. The engine is designed for current notices. Initially five pairs matched and three amounts were missed. A word-to-digit comparison for redundant English currency restored one. Six of eight pairs now match, with zero incorrect amounts proposed. The copy gate permits only one of these eight because two recognized amounts have no named recipient type. This is a small diagnostic set. The revised result reuses the sources.

| Source | Expected interpretation | Revised checker |
|---|---|---|
| [geneva-g2-2021](https://www.graduateinstitute.ch/communications/events/g-2-conference-and-hackathon-challenge-2021-how-make-wto-fit-future-trade) | USD 3,000 per team | Matched |
| [canva-integrations-2024](https://canva.devpost.com/rules) | Hold travel benefits | Matched |
| [beautiful-bizarre-2026](https://beautifulbizarreartprize.art/enter-beautiful-bizarre-art-prize/?v=f77d8ed2dc48) | USD 10,000, recipient type unspecified | Matched |
| [crag-mm-2025](https://www.aicrowd.com/challenges/multi-turn-qa/challenge_rules) | Hold total retail value | Matched |
| [sony-world-photo-2024](https://www.worldphoto.org/blogs/08-04-24/overall-winners-sony-world-photography-awards-2024-revealed) | USD 25,000 per person | Held historical winner announcement |
| [reelflix-series-2026](https://reelflix.app/competition) | Hold unqualified dollar sign | Matched |
| [clarity-camp-2021](https://clarity-camp-hackathon.devpost.com/rules) | USD 1,000, recipient type unspecified | Matched |
| [xfigura-rework-2026](https://xfigura.ai/rework-competition/terms/) | USD 8,000, recipient type unspecified | Held multi-clause pool breakdown |


### Six more organizer excerpts

After that correction, a second blind batch of six organizer excerpts produced four exact pairs. Three holds were expected. One of the three amounts was recognized. The other two were withheld, including a cash amount on its own line under a first-place heading. The number of proposals is too small to establish reliability. They were unseen on first use. A subsequent change links an isolated first-place heading to an immediately following line with a cash amount. This raises the replay to five of six. The remaining miss lacks an explicit first-place cash label.

| Source | Reference | Observed |
|---|---|---|
| [automation-anywhere-botathon](https://aai-covid19-botathon.devpost.com/) | USD 5,000 / team | Matched |
| [aurelia-lunar-urbanism](https://www.aureliainstitute.org/prize-rules) | Hold | Matched |
| [cine-las-americas-poster](https://cinelasamericas.org/film-festival/claiff29/poster-competition/) | USD 1,000 / person | Missed |
| [tohacks-courier](https://tohacks2021.devpost.com/) | Hold | Matched |
| [lma-edge](https://lmaedgehackathon.devpost.com/rules) | USD 12,500 / unspecified | Matched on replay |
| [pharos-essay](https://pharosprize.org/rules/) | Hold | Matched |

The synthetic suite is redistributed for repeatability. The table links to the original sources instead of bundling their text. Tests do not verify whether an organizer is trustworthy, whether a reader is eligible, or whether funds will arrive. Short excerpts can omit exceptions. Unfamiliar phrasing, lists, unsupported currencies and negations can defeat pattern matching. Review the full terms before publication.

## Failing examples and repeat checks

A draft is eligible for confirmation only when a recipient is specified. Of six wrong or incomplete ledger proposals without the FAQ, four could reach confirmation. Two were already blocked due to a missing unit. Adding the FAQ prevents all four in this suite. Of the 43 correct pairs, 22 are holds, six have no explicit recipient and 15 are eligible for confirmation.

A cash denial once produced a positive amount. A team entry limit once supplied a payment unit. Two stated installments could disagree with the advertised total. The checker now reviews exceptions before rank filtering, requires payment evidence for a separate recipient clause, and reconciles installment count and amount with a stated total. The implementation is conservative. A mention of uncertainty elsewhere can withhold an otherwise valid award.

In a later synthetic set of 16 notices, the first run matched 11 pairs. Two payouts were missed, two lost their units, and an incomplete total was extracted despite a required cash supplement. All three wrong or incomplete proposals lacked a recipient and were blocked in the browser. After additional payment and unit checks the replay matches 14 pairs. A permitted spending choice and the estimated value of a housing benefit still lead to holds. These examples are in extra.json. The diagnostic sets are small, deliberately challenging and reused for development.

## Reproducibility

[Installation notes](install-check.md) describe an early snapshot. A separate tester who did not build the code installed the pinned environment and sent 16 fresh requests twice, later adding four. [HTTP replay](second-check.md) records the file identities, the two initial errors on partial guarantees and historical payments, and a subsequent store-credit substitution failure. The final replay uses the same inputs. Repeated requests test stability, not additional independent cases.

The [walkthrough data](capture.json) contains synthetic inputs, responses and observed controls. The silent 144-second video uses 26 paced captures of the running app. At 02:00 a deliberately injected service failure tests recovery. The following retry calls the working service. A check that passes can still contain a semantic error. The publishing decision stays with the editor.

## Conditions that can change a decision

A later check showed that small changes in vocabulary could evade the initial screening. “Payment requires sponsor approval” and payment in vouchers could still leave a cash draft. A per-member amount at the end of a sentence could look like a team total. The checker now inspects prerequisites, a statement of the payment medium, the position of “each” and payment terms it could not link to an award. The server also accepts an explicit “US dollars” label in the supporting quote. See test_equivalent_payment_terms in test_agent.py for examples.

The video was captured before this language update. All 12 successful recorded responses were rerun with the release code. Amounts, units, decisions, evidence, verification and ordered trace names match. Durations vary. The injected outage is outside this comparison. The rules cannot exhaust every phrasing. A person must read the surrounding conditions even when the draft looks correct.
