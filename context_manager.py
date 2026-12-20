"""Budget complete, ranked narrations. Never truncate a question or narration."""
import json
from functools import lru_cache
import tiktoken
import config as cfg


class BudgetError(ValueError):
    pass


@lru_cache
def encoding(model):
    try:
        return tiktoken.encoding_for_model(model)
    except KeyError as exc:
        raise BudgetError("Unknown tokenizer. Check OPENAI_MODEL in .env.") from exc


def count(text, model):
    return len(encoding(model).encode_ordinary(text))


def validate_question(question, model):
    q = question.strip()
    if not q:
        raise BudgetError("Enter a question first.")
    if max(count(q, model), count(q, cfg.EMBED)) > cfg.MAX_QUERY_TOKENS:
        raise BudgetError(f"Please shorten your question to {cfg.MAX_QUERY_TOKENS:,} tokens or fewer. Try asking one question at a time.")
    return q


def serialize(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def prepare(model, schema, instructions, payload):
    body = serialize(payload)
    # Count serialized JSON and schema. Leave headroom for provider framing.
    estimate = sum(count(s, model) for s in (instructions, body, serialize(schema.model_json_schema())))
    if estimate + cfg.MAX_OUTPUT_TOKENS + cfg.CONTEXT_SAFETY_BUFFER > cfg.REQUEST_BUDGET:
        raise BudgetError("The evidence exceeds the request budget. Please ask a more specific question.")
    return body, estimate


def select(records, question, model, schema, instructions, *, render=str):
    chosen, sources = [], {}
    for r in records:
        if r['id'] in sources:
            continue
        candidate = {**sources, r['id']: render(r['text'])}
        try:
            if count(serialize(candidate), model) > cfg.MAX_RETRIEVAL_TOKENS:
                raise BudgetError("The leading narration exceeds the evidence budget. Please narrow the question.")
            prepare(model, schema, instructions, dict(question=question, sources=candidate))
        except BudgetError:
            if not chosen:
                raise
            # Keep a ranked prefix rather than replacing stronger evidence with weaker hits.
            break
        sources = candidate
        chosen.append(r)
    return chosen
