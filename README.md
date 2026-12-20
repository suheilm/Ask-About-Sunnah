# Ask About Sunnah

English research prototype for two specific IslamHouse PDF editions. Use curl, Python 3.12 and [uv](https://docs.astral.sh/uv/). After cloning, open a terminal in the repository root. No API keys or paid services are needed for local keyword search. Initial setup needs internet access for dependencies, the two PDFs and the tokenizer dictionaries used in tests.

## Start the demo

    uv sync --locked
    uv run python fetch_sources.py
    uv run python ingest.py
    uv run python -m pytest -q
    uv run streamlit run app.py

The setup script verifies both PDF hashes. If downloads are unavailable, place the exact [Bukhari](https://d1.islamhouse.com/data/en/ih_books/single/en_Sahih_Al-Bukhari.pdf) and [Muslim](https://d2.islamhouse.com/data/en/ih_books/single/en_Sahih_Muslim.pdf) editions in data/raw with the filenames below and rerun the script. Once indexed, only the last command is needed. Open http://127.0.0.1:8501 and try **Intentions**. Expand the source pages for Volume 1, Book 1, Number 1 on PDF page 7. Try **Kindness to parents** with Sahih Muslim selected. Search for “bitcoin trading” to demonstrate no local matches.

When the API keys or upload marker are missing, the app labels the fallback as local search. With both configured, the Ask button always uses AI and there is no mode switch. Local mode uses SQLite FTS5 with English stemming and requires all significant words. It shows up to five ranked passages. Search results do not establish a ruling. No matches do not prove that the collections are silent.

## Sources and review

Keep Sahih-al-Bukhari-English.pdf and Sahih-Muslim-English.pdf in data/raw. These editions have different numbering schemes. Keep the edition reference, translator and page range together. PDFs, the database, extracted text and credentials are ignored by Git.

The parser relies on these editions’ layout. data/processed/report.json contains file hashes, counts and cross-page totals. hadith.jsonl retains extracted lines and display text with normalized whitespace and line-break hyphenation. Check the original page for spelling and punctuation. The needs_review flag excludes likely incomplete or dependent passages from both indexes. This heuristic can miss cases and exclude valid records. Review these with their neighboring narrations before expanding coverage.

## Optional OpenAI and Pinecone demo

Copy .env.example to .env if absent and enter credentials there. Keep the file private. Confirm permission to process the translations before sending text externally. Use a dedicated Pinecone project. Upload can incur costs and creates an AWS us-east-1 serverless cosine index if absent.

    cp -n .env.example .env
    # Fill in the two keys before continuing.
    uv run python cloud.py --upload
    uv run streamlit run app.py

Restart a running Streamlit server after configuring keys. Upload sends eligible text to OpenAI for embeddings and stores vectors, record identifiers, collection and dataset version in Pinecone. LangChain splits long texts for retrieval. Successful batches are checkpointed locally for retries. If replacing the index or switching projects, use a new PINECONE_NAMESPACE. Allow time for indexing before testing.

AI mode classifies the question before embedding or vector search. Vague prompts receive a clarification request. Multiple explicit questions are handled one at a time. For clear questions the app retrieves complete narrations, numbers source segments and asks for one contiguous range. Python copies that exact range from normalized text. The summarizer only sees the extracted passage, and the final check evaluates it in context. A successful request typically uses four model calls plus a query embedding. Check the source before relying on a summary. This prototype cannot issue personal rulings or reconcile conflicting evidence.

## Token budgets and evaluation

The cloud path uses 3,500-character chunks with 300 characters of overlap and retrieves ten candidates. It deduplicates parent IDs in rank order. Each request has a 16,000-token budget. The question must fit 1,000 tokens with both tokenizers. Oversized questions are rejected before embedding. The app packs a ranked prefix of complete narrations up to 12,000 tokens, including serialized IDs. It estimates the instructions, input JSON and output schema, reserves 1,500 output tokens and leaves a 500-token margin separately for routing, selection, summarization and verification. If the leading narration cannot fit, narrow the question. No silent truncation is enabled. Use the default model for this budget.

## Evaluator checklist

1. Verify the ingestion report contains 6,721 Bukhari and 7,190 Muslim entries. The heuristic excludes 1,160 from standalone search.
2. Run the tests. They exercise local search, source references, budget boundaries, mocked indexing, grounding and the UI without real credentials.
3. With your own credentials and permission to upload, follow the optional setup above. AI answers are enabled automatically. Ask about intentions. Check the quote against the PDF and inspect Retrieval and token usage.
4. Ask about a cryptocurrency trading app. Expect abstention. Test an oversized input with more than 1,000 words. Expect a request to shorten it. Record any unexpected results. Live outputs vary and require review.
5. Keep credentials local. Do not share .env, API keys, generated indexes or credentials in screenshots.

## Testing

    uv run python -m pytest -q

Tests use the locally built dataset and simulated cloud calls. Before public use, evaluate real API responses against independently reviewed questions, include ambiguous and conflicting cases, verify translation permissions and review the extraction. This prototype binds only to localhost.

## Jupyter retrieval playground

After running the upload once, open [the notebook](notebooks/01_embedding_and_retrieval_playground.ipynb) in VS Code with the Jupyter extension. Choose the repository's .venv Python kernel and run all cells. Install the notebook dependencies with `uv sync --locked` if needed. Restart the kernel and Streamlit whenever the index name or credentials change.

The default index is ask-about-sunnah-v2, with a 1,536-dimensional cosine vector index and the hadith-en-v1 namespace. The current corpus produces 12,880 chunks. Run All performs four live query embeddings and retrievals. The interactive buttons let you vary the question, collection and number of matches. Search shows the raw ranked chunks and a full narration selector. Generate answer performs a fresh retrieval and runs the same citation and verification checks as the app. Live calls can incur charges. Cost estimates exclude Pinecone and assume uncached OpenAI tokens. Clear outputs before committing notebook changes.

## Live evaluation

[Read the 100-question baseline](evaluation/README.md) or [inspect the evaluation notebook](notebooks/02_evaluation.ipynb). The packaged results need no credentials. Running a new live evaluation uses both APIs and incurs charges.

## Comparing the changes

Open [the comparison notebook](notebooks/03_optimization_comparison.ipynb) or run `uv run python compare_eval.py`. Both work offline using the packaged results. See [the results and review notes](evaluation/comparison.md). In the playground, Search is a raw retrieval experiment. Generate answer uses the router and grounding checks. Restart the kernel after updates.
