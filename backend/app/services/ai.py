"""AI categorisation with the Anthropic API.

Used only for what the rules and the product catalogue do not already know:
  - bank descriptions no rule matches  -> merchant, category, subcategory
  - receipt products seen for the first time -> everyday name, brand, product category

What is sent: the bank description text and whether it was money in or out, or the printed product
name and size. Amounts, balances, account numbers and whole statements are never sent.

Every suggestion is applied and flagged "needs review". Nothing here raises: if the key is missing
or the API is down, the rows stay Uncategorised and the import still succeeds.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

import anthropic

from ..config import get_settings

log = logging.getLogger("metrogoose.ai")
CHUNK = 60
NATURES = ["fixed", "variable", "one_time"]
FREQUENCIES = ["Weekly", "Fortnightly", "Monthly", "Quarterly", "Termly", "Yearly", "Ad hoc", "One-off"]
# Models that support server-side refusal fallbacks (see the Anthropic refusals guide).
FALLBACK_MODELS = ("claude-opus-5", "claude-fable-5-1", "claude-fable-5-2", "claude-sonnet-5-5")
FALLBACK_BETA = "server-side-fallback-2026-07-01"


@dataclass
class AiOutcome:
    results: list[dict] = field(default_factory=list)
    error: str | None = None
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def ok(self) -> bool:
        return self.error is None


def status() -> dict:
    s = get_settings()
    return {"enabled": s.ai_enabled, "model": s.anthropic_model if s.ai_enabled else None}


def _call(system: str, payload: list[dict], schema: dict) -> AiOutcome:
    s = get_settings()
    out = AiOutcome(model=s.anthropic_model)
    if not s.ai_enabled:
        out.error = "AI is off: add ANTHROPIC_API_KEY to .env to categorise new merchants and products automatically."
        return out
    client = anthropic.Anthropic(api_key=s.anthropic_api_key)
    try:
        for start in range(0, len(payload), CHUNK):
            chunk = payload[start:start + CHUNK]
            kwargs = dict(
                model=s.anthropic_model,
                max_tokens=16000,
                system=system,
                messages=[{"role": "user", "content": "Categorise every item in this JSON list:\n" + json.dumps(chunk, ensure_ascii=False)}],
                # classification is routine work: low effort keeps it quick and cheap without hurting accuracy
                output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
            )
            if s.anthropic_model.startswith(FALLBACK_MODELS):
                # if a safety classifier declines the request, the API re-runs it on a fallback model in the same call
                response = client.beta.messages.create(**kwargs, betas=[FALLBACK_BETA], fallbacks="default")
            else:
                response = client.messages.create(**kwargs)
            out.input_tokens += response.usage.input_tokens
            out.output_tokens += response.usage.output_tokens
            if response.stop_reason == "refusal":
                out.error = "The AI declined to categorise these items."
                return out
            if response.stop_reason == "max_tokens":
                out.error = "The AI answer was cut off. Try again with fewer items."
                return out
            text = next((b.text for b in response.content if b.type == "text"), None)
            if not text:
                out.error = "The AI returned no answer."
                return out
            out.results.extend(json.loads(text).get("results", []))
    except anthropic.AuthenticationError:
        out.error = "The Anthropic API key was rejected. Check ANTHROPIC_API_KEY in .env."
    except anthropic.PermissionDeniedError:
        out.error = f"This Anthropic API key cannot use {s.anthropic_model}."
    except anthropic.NotFoundError:
        out.error = f"Anthropic does not know the model {s.anthropic_model!r}. Check ANTHROPIC_MODEL in .env."
    except anthropic.RateLimitError:
        out.error = "Anthropic rate limit reached. Run the categoriser again in a minute."
    except anthropic.APIStatusError as e:
        out.error = f"Anthropic API error {e.status_code}: {e.message}"
    except anthropic.APIConnectionError:
        out.error = "Could not reach the Anthropic API. Check the internet connection."
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        out.error = f"The AI answer could not be read ({e.__class__.__name__})."
    if out.error:
        log.warning("AI categorisation failed: %s", out.error)
    return out


# ------------------------------------------------------------------ bank transactions

TXN_SYSTEM = """You categorise bank transactions for an Australian household{location} that banks with CommBank.
Each item is the description printed on the statement and whether it was money in or money out.

For every item return:
- merchant: the clean, everyday name of the business or person (for example "Woolworths", "Chemist Warehouse", "Linkt"). Drop store numbers, suburbs, card suffixes and payment-processor prefixes such as "SP ", "SQ *", "PAYPAL *".
- keyword: the shortest stable piece of the description, in upper case, that would identify this merchant on future statements (for example "CHEMIST WAREHOUSE"). It must appear in the description exactly. Never use a date, an amount or a reference number.
- category: exactly one name from the category list.
- subcategory: a short label within the category. Use the merchant name unless something more useful applies, such as "Electricity - Alinta" or "Parking - Westfield".
- nature: fixed for a regular bill of a predictable amount, one_time for a one-off large purchase, otherwise variable.
- frequency: how often this kind of payment usually happens.
- confidence: 0 to 1. Use below 0.6 when the description does not identify the merchant, such as a transfer to a person with no reference.
- reason: one short sentence a person can check.

Categories for money out:
{expense_categories}

Categories for money in:
{income_categories}

Transfers to or from a private person are usually not shopping: when nothing indicates what they were for, choose {unsure} with low confidence so a person decides. Savings and transfers between the household's own accounts are not in the list; those are set by household rules."""


def _txn_schema(categories: list[str]) -> dict:
    item = {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "merchant": {"type": "string"},
            "keyword": {"type": "string"},
            "category": {"type": "string", "enum": categories},
            "subcategory": {"type": "string"},
            "nature": {"type": "string", "enum": NATURES},
            "frequency": {"type": "string", "enum": FREQUENCIES},
            "confidence": {"type": "number"},
            "reason": {"type": "string"},
        },
        "required": ["id", "merchant", "keyword", "category", "subcategory", "nature", "frequency", "confidence", "reason"],
        "additionalProperties": False,
    }
    return {"type": "object", "properties": {"results": {"type": "array", "items": item}}, "required": ["results"], "additionalProperties": False}


def categorise_transactions(items: list[dict], categories: list[dict], location: str | None = None, unsure: str = "Uncategorised") -> AiOutcome:
    """items: [{id, description, direction}]. categories: [{name, kind, description}] the AI may choose from.

    location: where the household lives ("Newcastle, New South Wales"), which helps with local shop names. unsure: the name of the
    category to fall back on when the description says too little."""
    if not items:
        return AiOutcome()
    line = lambda c: f"- {c['name']}: {c.get('description') or ''}".rstrip(": ")  # noqa: E731
    system = TXN_SYSTEM.format(
        location=f" ({location.strip()})" if location and location.strip() else "", unsure=unsure,
        expense_categories="\n".join(line(c) for c in categories if c["kind"] == "expense"),
        income_categories="\n".join(line(c) for c in categories if c["kind"] == "income"),
    )
    return _call(system, items, _txn_schema([c["name"] for c in categories]))


# ------------------------------------------------------------------ receipt products

PRODUCT_SYSTEM = """You tidy up product lines printed on Australian supermarket receipts (Coles).
Each item is the abbreviated name printed on the receipt and its pack size.

For every item return:
- standard_name: the everyday generic name of the product, without brand or size, in sentence case ("Instant coffee", "Greek yoghurt", "Toilet cleaner gel").
- brand: the brand, properly capitalised ("Arnott's", "Sunny Queen"), or null for fresh produce and unbranded items. Names starting COLES, CLS, CL, COL or CS, and "I'M PERFECT", are the store brand: use "Coles".
- category: exactly one key from the category list.
- confidence: 0 to 1. Use below 0.6 when the abbreviation is unclear.

Category keys (key: group > category > subcategory):
{categories}

Examples from this household's catalogue (receipt name -> standard name | brand | category):
{examples}"""


def _product_schema(keys: list[str]) -> dict:
    item = {
        "type": "object",
        "properties": {
            "id": {"type": "integer"},
            "standard_name": {"type": "string"},
            "brand": {"type": ["string", "null"]},
            "category": {"type": "string", "enum": keys},
            "confidence": {"type": "number"},
        },
        "required": ["id", "standard_name", "brand", "category", "confidence"],
        "additionalProperties": False,
    }
    return {"type": "object", "properties": {"results": {"type": "array", "items": item}}, "required": ["results"], "additionalProperties": False}


def categorise_products(items: list[dict], categories: list[dict], examples: list[dict]) -> AiOutcome:
    """items: [{id, receipt_name, size}]. categories: product_category rows. examples: known products."""
    if not items:
        return AiOutcome()
    system = PRODUCT_SYSTEM.format(
        categories="\n".join(f"- {c['key']}: {c['group_name']} > {c['category_name']} > {c['subcategory_name']}" for c in categories),
        examples="\n".join(f"- {e['receipt_name']} -> {e['standard_name']} | {e['brand'] or 'none'} | {e['category']}" for e in examples),
    )
    return _call(system, items, _product_schema([c["key"] for c in categories]))
