"""Strict ArcelorMittal model-aware calculations; missing inputs are never zero-filled."""
from dataclasses import dataclass
from typing import Mapping

class MissingInputs(ValueError):
    def __init__(self, names):
        self.names = list(names)
        super().__init__('Unavailable: ' + ', '.join(self.names))


def require(inputs: Mapping, *keys):
    missing = [k for k in keys if k not in inputs or inputs[k] is None or isinstance(inputs[k], bool)]
    if missing:
        raise MissingInputs(missing)
    return [float(inputs[k]) for k in keys]


def ratio(numerator, denominator):
    if numerator is None or denominator is None:
        raise MissingInputs(['numerator' if numerator is None else 'denominator'])
    if denominator == 0:
        raise ZeroDivisionError('denominator is zero')
    return numerator / denominator


def gross_profit(x):
    revenue, cogs = require(x, 'revenue', 'cost_of_sales')  # COGS: positive expense
    return revenue - cogs


def ebitda_am(x):
    """Model P&L row 33: A - B + C, with B being signed expenses.

    Adjustment elements may be explicitly zero only when *reported* zero, not absent.
    """
    op, dep, impair, exception, kazakhstan, associates = require(
        x, 'operating_income', 'depreciation_signed', 'impairment_signed',
        'exceptional_signed', 'kazakhstan_disposal_signed', 'associates_income')
    return op - dep - impair - exception - kazakhstan + associates


def gross_debt(x):
    short, long = require(x, 'short_debt', 'long_debt')
    return short + long


def net_financial_debt(x):
    short, long, cash = require(x, 'short_debt', 'long_debt', 'cash')
    if x.get('assets_held_for_sale_applicable', False):
        (held,) = require(x, 'cash_held_for_sale')
    else:
        held = 0.0  # documented not applicable, not missing
    return short + long - cash - held


def capital_employed(x):
    (equity,) = require(x, 'total_equity')
    return equity + net_financial_debt(x)


def nopat_am(x):
    """ROCE and ROE rows 8-15; tax rows signed as published.

    Adjustment and tax inputs explicitly needed; do not silently use simplistic NOPAT.
    """
    op, impairment, exceptional, kazakhstan, associates, tax, oneoff = require(
        x, 'operating_income', 'impairment_addback', 'exceptional_addback',
        'kazakhstan_addback', 'associates_income', 'tax_expense_signed', 'oneoff_tax_addback')
    return op + impairment + exceptional + kazakhstan + associates + tax + oneoff


def roce(x):
    (nopat,) = require(x, 'nopat')
    start, end = require(x, 'capital_employed_start', 'capital_employed_end')
    return ratio(nopat, (start + end) / 2)


def average_parent_equity(x):
    observations = require(x, 'parent_equity_begin', 'parent_equity_q1',
                           'parent_equity_q2', 'parent_equity_q3', 'parent_equity_end')
    return sum(observations) / len(observations)


def roe(x):
    (net,) = require(x, 'parent_net_income')
    return ratio(net, average_parent_equity(x))


def adjusted_roe(x):
    (net,) = require(x, 'adjusted_parent_net_income')
    return ratio(net, average_parent_equity(x))


def fcf_am(x):
    """Cashflow row 47: OCF + signed capex + signed minority dividends."""
    ocf, capex_signed, dividend_signed = require(x, 'operating_cash_flow',
                                                  'capex_signed', 'minority_dividends_signed')
    return ocf + capex_signed + dividend_signed


def investable_cash_flow(x):
    ocf, maintenance_capex_signed = require(x, 'operating_cash_flow', 'maintenance_capex_signed')
    return ocf + maintenance_capex_signed


def market_cap(x):
    price, shares = require(x, 'share_price', 'actual_shares_outstanding')
    if x.get('share_count_type') != 'issued_outstanding':
        raise ValueError('Requires dated issued outstanding shares, not weighted-average EPS shares')
    if x.get('share_count_date') is None or x.get('share_price_date') is None:
        raise MissingInputs(['share_count_date', 'share_price_date'])
    if x.get('share_count_market') != x.get('price_market'):
        raise ValueError('Share count and price listing must match')
    return price * shares


def standalone_quarter(ytd_current, ytd_previous):
    if ytd_current is None or ytd_previous is None:
        raise MissingInputs(['YTD current', 'YTD previous'])
    return ytd_current - ytd_previous


def ttm(current_ytd, prior_year_annual, prior_year_same_ytd):
    vals = [current_ytd, prior_year_annual, prior_year_same_ytd]
    if any(v is None for v in vals):
        raise MissingInputs(['current YTD', 'prior year annual', 'prior year same YTD'])
    return current_ytd + prior_year_annual - prior_year_same_ytd


def convert_currency(value, origin, target, cny_per_usd=None, cny_per_other=None):
    if value is None:
        raise MissingInputs(['value'])
    if origin == target:
        return value
    if cny_per_usd is None or cny_per_usd <= 0:
        raise MissingInputs(['CNY per USD official or manual rate'])
    if origin not in ('USD', 'CNY'):
        if not cny_per_other or origin not in cny_per_other or cny_per_other[origin] <= 0:
            raise MissingInputs([f'CNY per {origin} direct/cross rate'])
        cny = value * cny_per_other[origin]
    elif origin == 'USD':
        cny = value * cny_per_usd
    else:
        cny = value
    return cny if target == 'CNY' else cny / cny_per_usd
