"""Napredek branja: pretvorba odstotka v stran izdaje."""

from decimal import ROUND_HALF_UP, Decimal


def percent_to_page(percent: Decimal, page_count: int) -> int:
    """Stran, zaokrozena navzgor pri polovici (50 % od 349 je 175, round() bi dal 174)."""
    return int((percent * page_count / 100).quantize(Decimal(1), ROUND_HALF_UP))
