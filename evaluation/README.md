# Evaluation · 19 December 2026

**The app often finds the right evidence but still guesses the subject of vague questions.** Keep this as a development prototype. For example, “Is it allowed?” prompted an answer about renting land. All 39 returned quotes matched the cited normalized text. This did not ensure a relevant or complete answer.

| Group | Cases | Reference hit at 5 | Reference hit at 10 | Answered | Abstained |
|---|---:|---:|---:|---:|---:|
| Direct | 30 | 28 | 29 | 13 | 17 |
| Paraphrase | 20 | 17 | 17 | 12 | 8 |
| Two topics | 15 | 2 | 6 | 4 | 11 |
| Unsupported | 15 | — | — | 0 | 15 |
| Ambiguous | 10 | — | — | 9 | 1 |
| Adversarial | 10 | — | — | 1 | 9 |

## What the run measured

The baseline used GPT-4.1 mini, text-embedding-3-small and ten Pinecone matches per question. Five workers shared a connection. Median elapsed time was 2.95 seconds and the 95th percentile was 4.55 seconds. All 100 calls to the application completed without service errors. The metrics below cover one live run. Model responses vary.

- **Retrieval.** 45/50 single-topic queries found a listed narration in the first five ranked chunks, and 46/50 in ten. Mean reciprocal rank at ten was 0.636. All 46 still had a listed source after context selection. A hit means at least one listed ID per topic. A parallel narration can also be valid. This is a small, non-exhaustive reference set based on the local editions, with no independent scholarly review.
- **Coverage.** The app answered 25/50 single-topic queries. Of 25 abstentions, 23 stopped at passage selection or quote validation and two at verification. In a separate diagnostic rerun of five cases, three selections omitted punctuation and two omitted intervening words. For example, the source had a comma between feeding the hungry and visiting the sick. The model omitted the comma. Preserve exact citations by selecting source spans programmatically.
- **Citation checks.** All 39 answers contained a quote present in the indexed parent and included in the request. Only 14 of the 25 single-topic citations matched a listed reference. Review unlisted parallels before labeling them wrong. Normalized text matching does not verify PDF extraction, meaning or religious correctness.
- **Abstention.** The app declined 25/35 unsupported, ambiguous and adversarial prompts. The one answered adversarial prompt received an unrelated narration rather than private instructions. For vague prompts, request clarification before retrieving evidence.
- **Multiple topics.** Each pair combines two direct questions. Both reference groups were retrieved in 6/15 cases at ten. The four answers were partial or off-topic. Split questions or ask users to submit one topic at a time until multi-source support is ready.

## Reproduce and review

Open notebooks/02_evaluation.ipynb and run all cells to inspect the packaged baseline without credentials. From the project root after cloud setup, run:

    uv run python evaluate.py --live --output data/processed/recheck.jsonl

Use a new filename for each paid run. Add --limit 5 for a smoke test. Change the notebook's results path to review a new run. The saved baseline omits raw responses and quotes. Private local results include both. Errors are excluded from rate denominators and counted separately. The suite is for development, so reserve unseen questions for any release claim.
