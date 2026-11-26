"""Currency conversion (v2).

IMPORTANT: these are SAMPLE rates written by hand so the feature works offline.
They are NOT live and will drift away from real exchange rates. To make this real, replace
SAMPLE_RATES_PER_USD with a call to an exchange-rate service (and cache the answer).
Every converted amount shown to the user is labelled as an estimate.

Each number means "how many of this currency equal 1 US dollar".
"""
from decimal import ROUND_HALF_UP, Decimal

SAMPLE_RATES_PER_USD = {
    "USD": Decimal("1"),
    "EUR": Decimal("0.92"),
    "GBP": Decimal("0.79"),
    "CAD": Decimal("1.36"),
    "AUD": Decimal("1.52"),
    "JPY": Decimal("150"),
    "MXN": Decimal("17.2"),
}

RATES_NOTE = "Sample exchange rates (not live). Treat converted amounts as estimates."


def rate_between(from_currency, to_currency):
    """How many `to` units you get for 1 `from` unit."""
    return SAMPLE_RATES_PER_USD[to_currency] / SAMPLE_RATES_PER_USD[from_currency]


def convert_cents(cents, from_currency, to_currency):
    """Convert a whole number of cents. Decimal (not float) avoids tiny rounding errors."""
    converted = Decimal(cents) * rate_between(from_currency, to_currency)
    return int(converted.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
