import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from financial_models.financial_calculations import convert_currency,MissingInputs
@pytest.mark.parametrize('value,origin,target,expected',[(10,'USD','CNY',71),(71,'CNY','USD',10),(8,'HKD','CNY',7.2)])
def test_rate_paths(value,origin,target,expected):
    assert convert_currency(value,origin,target,7.1,{'HKD':.9})==pytest.approx(expected)

def test_no_rate_guess():
    with pytest.raises(MissingInputs):convert_currency(5,'USD','CNY')
