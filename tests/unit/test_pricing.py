from decimal import Decimal

import pytest

from app.llm.pricing import PRICES, estimate_cost, find_price
from app.llm.types import Usage


@pytest.mark.parametrize(
    ("model", "expected"),
    [
        ("gpt-5-mini", "gpt-5-mini"),
        ("gpt-5-mini-2025-08-07", "gpt-5-mini"),  # dated snapshot names from responses
        ("gpt-5-nano-2025-08-07", "gpt-5-nano"),
        ("gpt-6.2-sol", "gpt-6.2-sol"),
        ("text-embedding-3-small", "text-embedding-3-small"),
    ],
)
def test_find_price_matches_snapshots(model: str, expected: str) -> None:
    assert find_price(model) is PRICES[expected]


@pytest.mark.parametrize("model", ["gpt-4o", "gpt-5-minimal", "unknown"])
def test_unknown_models_have_no_price(model: str) -> None:
    assert find_price(model) is None


def test_cost_counts_cached_input_at_the_cached_rate() -> None:
    usage = Usage(input_tokens=1_000_000, output_tokens=1_000_000, cached_input_tokens=400_000)

    # 600k x 0.25 + 400k x 0.025 + 1M x 2.00 = 0.15 + 0.01 + 2.00
    assert estimate_cost("gpt-5-mini", usage) == Decimal("2.160000")


def test_unknown_model_costs_zero_and_warns(caplog: pytest.LogCaptureFixture) -> None:
    assert estimate_cost("some-new-model", Usage(1000, 1000)) == Decimal(0)
    assert "no price for model" in caplog.text
