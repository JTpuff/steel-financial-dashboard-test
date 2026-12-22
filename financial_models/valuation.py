"""Conservative valuation calculations; never replace unavailable inputs with zero.

All monetary inputs must use the same currency and absolute units. A security's
share count is not automatically equivalent to total issuer equity value.
"""
from datetime import date
from math import isfinite


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def ratio(numerator, denominator):
    if not number(numerator) or not number(denominator) or denominator <= 0:
        return None
    return numerator / denominator


def market_cap(close, outstanding_shares, price_date, shares_effective_date):
    if not number(close) or close <= 0 or not number(outstanding_shares) or outstanding_shares <= 0:
        return None
    try:
        price_day = date.fromisoformat(price_date)
        shares_day = date.fromisoformat(shares_effective_date)
    except (TypeError, ValueError):
        return None
    if shares_day > price_day:
        return None
    return close * outstanding_shares


def multiples(*, close, shares, price_date, shares_date, currency, financial_currency,
              trailing_earnings=None, attributable_equity=None, debt=None, cash=None,
              ebitda=None, revenue=None, minority_interest=None, preferred_equity=None,
              issuer_equity_reconciled=False, reporting_period_compatible=False):
    """Multiples require issuer-level equity reconciliation and compatible TTM facts.

    `issuer_equity_reconciled` must be explicitly true for issuer valuation,
    particularly where multiple listed share classes exist. This function does
    not perform corporate-action, FX, or reporting-period normalization.
    """
    result = {'market_cap': None, 'pe': None, 'pb': None, 'ev': None,
              'ev_ebitda': None, 'ev_revenue': None}
    if not currency or currency != financial_currency:
        return result
    cap = market_cap(close, shares, price_date, shares_date)
    result['market_cap'] = cap
    if cap is None or not issuer_equity_reconciled or not reporting_period_compatible:
        return result
    result['pe'] = ratio(cap, trailing_earnings)
    result['pb'] = ratio(cap, attributable_equity)
    if not all(number(x) for x in (debt, cash, minority_interest, preferred_equity)):
        return result
    ev = cap + debt - cash + minority_interest + preferred_equity
    if ev <= 0:
        return result
    result['ev'] = ev
    result['ev_ebitda'] = ratio(ev, ebitda)
    result['ev_revenue'] = ratio(ev, revenue)
    return result
