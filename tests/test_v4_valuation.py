"""Synthetic isolated valuation tests. No synthetic values used as production data."""
from financial_models.valuation import market_cap, multiples


def inputs():
    return dict(close=5, shares=100, price_date='2025-12-31', shares_date='2025-06-30',
                currency='CNY', financial_currency='CNY', trailing_earnings=50,
                attributable_equity=250, debt=100, cash=40, minority_interest=10,
                preferred_equity=0, ebitda=100, revenue=400,
                issuer_equity_reconciled=True, reporting_period_compatible=True)


def test_complete_multiples():
    assert multiples(**inputs()) == {'market_cap': 500, 'pe': 10, 'pb': 2, 'ev': 570,
                                     'ev_ebitda': 5.7, 'ev_revenue': 1.425}


def test_missing_inputs_never_become_zero():
    args = inputs()
    args['debt'] = None
    result = multiples(**args)
    assert result['ev'] is None and result['ev_ebitda'] is None
    assert result['market_cap'] == 500


def test_future_share_count_and_invalid_dates_rejected():
    assert market_cap(5, 100, '2025-01-01', '2025-12-31') is None
    assert market_cap(5, 100, 'invalid', '2025-01-01') is None


def test_currency_mismatch_rejected():
    args = inputs()
    args['financial_currency'] = 'USD'
    assert all(value is None for value in multiples(**args).values())


def test_negative_earnings_and_missing_shares():
    args = inputs()
    args['trailing_earnings'] = -1
    assert multiples(**args)['pe'] is None
    args['shares'] = None
    assert multiples(**args)['market_cap'] is None


def test_unreconciled_issuer_or_period_not_valued():
    args = inputs()
    args['issuer_equity_reconciled'] = False
    assert multiples(**args)['pe'] is None
    args['issuer_equity_reconciled'] = True
    args['reporting_period_compatible'] = False
    assert multiples(**args)['ev'] is None
