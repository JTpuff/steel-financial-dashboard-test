from financial_models.financial_units import normalize

def test_units():
    r = normalize('12.5', '人民币万元', 'CNY')
    assert r['normalized_value'] == '125000.0' and r['original_unit'] == '人民币万元'

def test_missing_and_wrong_currency():
    assert normalize(None, '万元', 'CNY') is None
    assert normalize(3, '万元', 'USD') is None
    assert normalize(3, 'million', 'CNY') is None
