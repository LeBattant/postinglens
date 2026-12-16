"""Estimated cost per call, from a static price table.

The figures are estimates for dashboards and the eval report, not billing: the OpenAI usage page
is the source of truth. Prices change, so the table records when it was checked.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal

from app.llm.types import Usage

logger = logging.getLogger(__name__)

PER_TOKEN = Decimal(1) / Decimal(1_000_000)


@dataclass(frozen=True, slots=True)
class Price:
    """USD per 1M tokens, standard (non-batch) tier."""

    input: Decimal
    output: Decimal
    cached_input: Decimal | None = None  # None: cached tokens cost the same as other input


# Checked 2026-11-27. Verify at https://developers.openai.com/api/docs/pricing when changing models.
PRICES: dict[str, Price] = {
    # The default chat model since gpt-5-mini was shut down (ADR-029). Checked 2026-12-14.
    "gpt-5.4-mini": Price(
        input=Decimal("0.75"), output=Decimal("4.50"), cached_input=Decimal("0.075")
    ),
    # Shut down 2026-12-11; kept so the saved eval runs that used it still get their cost.
    "gpt-5-mini": Price(
        input=Decimal("0.25"), output=Decimal("2.00"), cached_input=Decimal("0.025")
    ),
    # The judge's default (eval/run_judge.py). Checked 2026-11-30.
    "gpt-5.1": Price(input=Decimal("1.25"), output=Decimal("10.00"), cached_input=Decimal("0.125")),
    # The candidate to replace gpt-5.1, the judge, which shuts down 2027-04-01. Checked 2026-12-16.
    "gpt-6.2-sol": Price(
        input=Decimal("2.00"), output=Decimal("10.00"), cached_input=Decimal("0.10")
    ),
    "gpt-5-nano": Price(
        input=Decimal("0.05"), output=Decimal("0.40"), cached_input=Decimal("0.005")
    ),
    "text-embedding-3-small": Price(input=Decimal("0.02"), output=Decimal(0)),
}


def find_price(model: str) -> Price | None:
    # Responses name a dated snapshot ("gpt-5-mini-2025-08-07"): match the longest known prefix.
    # Longest first, so "gpt-5-mini-..." never matches a shorter key such as "gpt-5".
    for name in sorted(PRICES, key=len, reverse=True):
        if model == name or model.startswith(name + "-"):
            return PRICES[name]
    return None


def estimate_cost(model: str, usage: Usage) -> Decimal:
    price = find_price(model)
    if price is None:
        logger.warning("no price for model; cost recorded as 0", extra={"model": model})
        return Decimal(0)
    cached = usage.cached_input_tokens
    cached_rate = price.cached_input if price.cached_input is not None else price.input
    cost = (
        (usage.input_tokens - cached) * price.input
        + cached * cached_rate
        + usage.output_tokens * price.output
    ) * PER_TOKEN
    return cost.quantize(Decimal("0.000001"))  # the llm_calls.cost_usd column has 6 decimals
