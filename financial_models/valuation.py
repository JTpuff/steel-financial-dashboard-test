"""Conservative valuation calculations. Inputs must share currency, scope and date.

All monetary inputs are in the same absolute currency unit, not millions.
No unavailable input is coerced to zero.
"""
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
    if not price_date or not shares_effective_date or shares_effective_date > price_date:
        return None
    return close * outstanding_shares


def multiples(*, close, shares, price_date, shares_date, currency, financial_currency,
              trailing_earnings=None, attributable_equity=None, debt=None, cash=None,
              ebitda=None, revenue=None, minority_interest=None, preferred_equity=None):
    """Return null for metrics with incomplete or incompatible dependencies.

    The caller must supply matched consolidated, trailing-12-month figures.
    Equity value represents the selected listed security only; multi-class issuers
    require a separate issuer-level equity reconciliation before use.
    """
    result = {'market_cap': None, 'pe': None, 'pb': None, 'ev': None,
              'ev_ebitda': None, 'ev_revenue': None}
    if not currency or currency != financial_currency:
        return result
    cap = market_cap(close, shares, price_date, shares_date)
    result['market_cap'] = cap
    if cap is None:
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
