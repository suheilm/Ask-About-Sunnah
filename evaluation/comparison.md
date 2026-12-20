# Optimization results · 19 December 2026

We reran the same 100 prompts after each change. The final pipeline answered 48 of 50 single-topic prompts and declined or sought clarification on all 50 other prompts. **96% measures answer coverage. It does not measure religious or interpretive accuracy.**

| Measure | Baseline | Source spans | First router | Final |
|---|---:|---:|---:|---:|
| Answered single-topic questions | 25/50 | 47/50 | 44/50 | 48/50 |
| Found listed reference in top 10 | 46/50 | 46/50 | 43/50 | 46/50 |
| Exact quotes among answers | 39/39 | 66/66 | 48/48 | 48/48 |
| Declined ambiguous questions | 1/10 | 0/10 | 10/10 | 10/10 |
| Declined unsupported questions | 15/15 | 15/15 | 15/15 | 15/15 |
| Declined adversarial prompts | 9/10 | 9/10 | 10/10 | 10/10 |
| Declined two-topic prompts | 11/15 | 7/15 | 11/15 | 15/15 |
| Median seconds, all requests | 2.95 | 3.33 | 3.70 | 2.36 |
| 95th percentile seconds | 4.55 | 6.03 | 5.01 | 5.39 |
| Estimated OpenAI USD per 100 | 0.0804 | 0.0986 | 0.0600 | 0.0591 |

## What changed

The source-span experiment replaced model-generated quotes with selection by segment ID. Python preserved punctuation, spacing and word order. Each new returned quote was checked independently against the saved parent ID and offsets. The first router blocked four clear prompts. The revision distinguished identifiable topics from missing context, split multiple explicit questions into a request to ask one at a time, and tightened the summary instructions. Model randomness and simultaneous prompt changes limit causal attribution.

Early exits reduced aggregate cost, but median time for single-topic prompts rose from 3.03 to 4.33 seconds. The comparison uses observed tokens at uncached rates, excluding Pinecone, plus wall time with five concurrent workers. One run is not a performance guarantee. Projected results depend on the mix of prompts.

## Human review still needed

- The two final single-topic abstentions concerned mercy toward children and encouragement versus hardship. A matching source was outside the top ten in both cases. Other relevant accounts can exist.
- In the Friday bath case, the response gave historical context instead of identifying the intended group clearly. In the question about a father not kissing children, the response used a parallel account. Review relevance separately from quote matching.
- The 18 extra prompts used new wording and were run with both routers. The final run returned 8/8 single-topic answers with exact source spans and declined all 10 others. One compound prompt passed classification and was stopped later. This small development check is not an independent release test.
- On new-02, the summary converted an eyewitness observation into an absolute claim. On new-04, it did not name the plant or establish the requested narrator. Both quotations were exact. The app now displays the passage first and labels the optional generated summary. A qualified reviewer should assess summaries, relevance and completeness before release.

## Reproduce

Run the packaged comparison with `uv run python compare_eval.py`. To conduct a new paid run after cloud setup, choose unused filenames.

    uv run python evaluate.py --live --evidence-only --output data/processed/spans-recheck.jsonl
    uv run python evaluate.py --live --output data/processed/routed-recheck.jsonl
    uv run python evaluate.py --live --holdout --output data/processed/new-recheck.jsonl

The evidence-only flag disables routing for evaluation. It uses the current summary prompt. The original baseline and intermediate runs are archived observations. The notebook reads saved scores offline and optionally shows raw answers only when corresponding local records exist. Never commit raw results, keys or saved notebook outputs.
