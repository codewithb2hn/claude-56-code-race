# Claude 5.6 Code Race

[Watch the YouTube Short](https://youtube.com/shorts/E1lqY7f7Qnk) · [Replay a solution](#replay-a-solution)

Five models, three tasks, three attempts apiece at medium effort. The first task uses the 15 valid solutions already recorded for episode 06, retested against its frozen suite. The other 30 solutions were generated for this episode. See rules.md for scoring. Equal weight for the three pass fractions gives a five-way tie.

| Model | Calendar /105 | Repair /75 | App /60 | Calendar median | Repair median | App median |
|---|---:|---:|---:|---:|---:|---:|
| Sonnet 5.5 | 105 | 75 | 60 | 28.2 s | 19.91 s | 31.90 s |
| Sonnet 5.6 | 105 | 75 | 60 | 30.5 s | 20.53 s | 44.51 s |
| Opus 5.5 | 105 | 75 | 60 | 67.3 s | 23.16 s | 57.78 s |
| Opus 5.6 | 105 | 75 | 60 | 35.9 s | 22.32 s | 90.97 s |
| GPT-6.3 Astra | 105 | 75 | 60 | 46.4 s | 32.70 s | 133.31 s |

The 1,200 checks count repeated executions of the same 80 checks over 15 entries. All three tests reached their ceiling. This small sample cannot rank general coding ability. Timings include the CLI, network, local load and any tool calls. Different clients and concurrent work limit comparisons. Speed carries no points. Visual taste also carries no points.

## Replay a solution

Use a disposable environment. These are model-written programs. Python 3.12 with IANA timezone data covers rounds 1 and 2. Round 3 uses Node, Playwright and Chromium. The saved attempt files are sufficient. No model calls are required.

```sh
python3 -IB calendar/hidden_tests.py calendar/Solutions/claude-sonnet-5-5-1.py
python3 -IB repair/grade.py repair/Solutions/claude-sonnet-5-6-1.py
npm install --no-save playwright@1.66.1
npx playwright install chromium
node app/grade.cjs app/Solutions/claude-opus-5-6-1.html best.png
```

The browser harness blocks external requests. It uses a simulated local origin for storage. For the filmed example, choose the best two seats in Opus 5.6 run 1, confirm B3 and B4 for £24, reload, then undo. The number of disabled seats should change from four to six, stay at six after reload, then return to four.

In round 2 the venue holds two people. Hold both seats at time 0 for ten units, request one more at time 1, then request two at time 10. The starter reports 0, −1 and −3 free. Every repaired submission reports 0, 0 and 0 with the middle request rejected.

[Anthropic’s own FrontierCode 2.0 results](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) at medium effort are a separate evaluation. From 5.5 to 5.6, Sonnet moves from 15% to 47% and Opus from 31% to 56%. Sonnet cost per rollout moves from $0.37 to $0.59. [Standard API rates](https://platform.claude.com/docs/en/about-claude/pricing) for each million input and output tokens are $2 and $10 for Sonnet 5.6, $4 and $20 for Opus 5.6. These rates do not measure what each local task cost.
