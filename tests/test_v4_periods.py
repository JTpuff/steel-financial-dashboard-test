import pytest
from financial_models.periods import parse, standalone_quarter

def test_q4_from_ytd():
    assert standalone_quarter(120, 90, '2025YTD4', '2025YTD3') == 30

def test_missing_not_zero():
    assert standalone_quarter(None, 90, '2025YTD4', '2025YTD3') is None

def test_cross_year_rejected():
    with pytest.raises(ValueError):
        standalone_quarter(120, 90, '2025YTD4', '2024YTD3')

def test_period_outside_range():
    with pytest.raises(ValueError):
        parse('2026A')
