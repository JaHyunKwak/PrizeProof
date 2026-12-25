# PrizeProof installation and HTTP check

On 25 December 2026, a fresh Windows AMD64 virtual environment installed all 82 pinned packages on the first attempt. The tester had contributed to the checker. This exercise tests reproducibility in a separate environment and makes no independent claim about prediction quality.

All times are KST (UTC+9). The environment used CPython 3.12.7 and pip 24.2.

| Check | Start | Elapsed | Result |
| --- | --- | ---: | --- |
| Copy application files and create the virtual environment | 14:03:53 | 2.813 s | The initial copy contained four Python files, one HTML file, one JSON file and the unchanged dependency pins. |
| `python -m pip install --prefer-binary -r requirements.txt` | 14:03:56.401 | 26.263 s | Exit 0. No retry or dependency changes. |
| `python -m pip check` | 14:04:22.664 | 0.447 s | Exit 0. “No broken requirements found.” |
| Initial startup | 14:04:53.071 | 2.811 s | The initial snapshot passed 9 unit tests, 26 benchmark examples, 29 valid HTTP checks and five rejection checks. |
| Refreshed snapshot verification | 14:05:10.425 | 0.099 s for the unit test process | All 82 installed versions matched their pins. All 11 unit tests passed. |
| Refreshed benchmark | 14:05:10–14:05:13 | 2.950 s | Exit 0. All 26 labeled pairs matched, with no wrong amounts or missed payouts. |
| Refreshed startup | 14:05:13.568 | 2.909 s | The server accepted loopback requests. It stopped at 14:05:16.684. |

The project changed during the first run. The tester copied the updated application files and a second JSON file into the same isolated environment and repeated the checks. The dependency list remained byte-identical. The refreshed files matched their sources before and after the run. The additional JSON file was outside the default benchmark.

## Refreshed HTTP results

The server ran as a separate process on an ephemeral loopback port. The test supplied no API credentials. Telemetry and remote exporters were disabled. Tracing used an in-memory exporter. The application restricted network connections to loopback.

| Request | HTTP result | Observed behavior |
| --- | --- | --- |
| Home page | 200 | All 26,818 bytes matched the HTML file. |
| Prize pool sample | 200 | USD 1,800 per team, four trace spans, 2.206 ms. |
| Contradictory FAQ sample | 200 | Held for review, five spans including the FAQ check, 1.227 ms. |
| In-kind sample | 200 | Held for review, four spans, 0.791 ms. |
| 26 bundled examples | 26 × 200 | Every amount and recipient matched the label. Combined client time was 190.602 ms, with a median of 0.959 ms and a maximum of 27.965 ms. |
| Malformed JSON, empty text and 6,001 characters | 3 × 400 | All three inputs were rejected. |
| Mismatched origin | 403 | The server rejected the request. |
| Unknown page | 404 | The server rejected the request. |

All 29 valid review responses passed four local consistency checks. The tester also checked that each evidence quote occurred in the supplied excerpt and that each trace contained the expected sequence of spans. All sampled responses included a no-store directive, a content security policy and MIME sniffing protection.

## Limits

Pip reused cached packages, including a locally cached wheel for `rouge_score`. A machine with an empty package cache may need additional download or build time. The test covered one operating system and Python version. It exercised HTTP responses and did not test browser rendering. The benchmark and HTTP replay used the same 26 examples. Local consistency checks cannot establish whether an organizer's statement is true.
