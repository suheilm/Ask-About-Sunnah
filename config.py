"""Character limits are for indexing. Token budgets apply separately per API request."""
CHUNK_SIZE = 3500
CHUNK_OVERLAP = 300
TOP_K = 10
MAX_QUERY_TOKENS = 1000
MAX_RETRIEVAL_TOKENS = 12000
MAX_OUTPUT_TOKENS = 1500
CONTEXT_SAFETY_BUFFER = 500
REQUEST_BUDGET = 16000
EMBED = 'text-embedding-3-small'
