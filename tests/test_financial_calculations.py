import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from financial_models import financial_calculations as f

def test_gross_profit_margin():
    assert f.gross_profit({'revenue':100,'cost_of_sales':75})==25
    assert f.ratio(25,100)==.25

def test_ebitda_2019_with_model_inputs():
    # Reconciles P&L + reconciliations row 33, 2023 4Q values.
    x={'operating_income':-1980,'depreciation_signed':-703,'impairment_signed':-112,
       'exceptional_signed':0,'kazakhstan_disposal_signed':-2431,'associates_income':188}
    assert f.ebitda_am(x)==1454

def test_ebitda_2025_annual():
    x={'operating_income':3628,'depreciation_signed':-2945,'impairment_signed':-204,
       'exceptional_signed':871,'kazakhstan_disposal_signed':0,'associates_income':635}
    assert f.ebitda_am(x)==6541

def test_missing_not_zero():
    with pytest.raises(f.MissingInputs) as e:f.ebitda_am({'operating_income':100})
    assert 'depreciation_signed' in e.value.names

def test_nfd_group_reference():
    x={'short_debt':2739,'long_debt':10671,'cash':5476,'cash_held_for_sale':3,'assets_held_for_sale_applicable':True}
    assert f.gross_debt(x)==13410
    assert f.net_financial_debt(x)==7931
    assert f.capital_employed({**x,'total_equity':56536})==64467

def test_held_for_sale_requires_explicit_data():
    with pytest.raises(f.MissingInputs):f.net_financial_debt({'short_debt':10,'long_debt':20,'cash':5,'assets_held_for_sale_applicable':True})

def test_roce_model_reference_2025():
    assert f.roce({'nopat':3738,'capital_employed_start':56365,'capital_employed_end':64467})==pytest.approx(3738/60416)

def test_roce_nopat_model_2025():
    inp={'operating_income':3628,'impairment_addback':204,'exceptional_addback':-871,
         'kazakhstan_addback':0,'associates_income':635,'tax_expense_signed':-359,'oneoff_tax_addback':501}
    assert f.nopat_am(inp)==3738

def test_roe_five_equity_observations():
    x={'parent_equity_begin':50,'parent_equity_q1':54,'parent_equity_q2':56,'parent_equity_q3':57,'parent_equity_end':58,'parent_net_income':6,'adjusted_parent_net_income':5}
    assert f.average_parent_equity(x)==55
    assert f.roe(x)==pytest.approx(6/55)
    assert f.adjusted_roe(x)==pytest.approx(5/55)
    del x['parent_equity_q2']
    with pytest.raises(f.MissingInputs):f.roe(x)

def test_cashflow_model_reference_2025():
    assert f.fcf_am({'operating_cash_flow':4808,'capex_signed':-4337,'minority_dividends_signed':-121})==350
    assert f.investable_cash_flow({'operating_cash_flow':4808,'maintenance_capex_signed':-2867})==1941

def test_shares_market_cap():
    x={'share_price':10,'actual_shares_outstanding':2e9,'share_count_type':'issued_outstanding','share_price_date':'2025-09-01','share_count_date':'2025-08-01','share_count_market':'NYSE','price_market':'NYSE'}
    assert f.market_cap(x)==2e10
    x['share_count_type']='weighted_average'
    with pytest.raises(ValueError):f.market_cap(x)

def test_standalone_quarter_ttm():
    assert f.standalone_quarter(70,40)==30
    assert f.ttm(75,100,60)==115
    with pytest.raises(f.MissingInputs):f.ttm(75,100,None)

def test_currency():
    assert f.convert_currency(10,'USD','CNY',7.1)==pytest.approx(71)
    assert f.convert_currency(71,'CNY','USD',7.1)==pytest.approx(10)
    with pytest.raises(f.MissingInputs):f.convert_currency(10,'HKD','USD',7.1)
    assert f.convert_currency(10,'HKD','USD',7.1,{'HKD':0.9})==pytest.approx(9/7.1)

def test_derived_source_lineage_and_complete_components():
    from scripts.derive_financials import derive_all
    names={'operating_cash_flow':4808,'capex_signed':-4337,'minority_dividends_signed':-121}
    rows=[dict(company='arcelormittal',metric=k,value=v,unit='USD million',currency='USD',period='2025A',scope='ArcelorMittal consolidated group',reporting_basis='GAAP',verification_status='validated',source_url='https://example.com/report.pdf',source_document='2025 Annual Report') for k,v in names.items()]
    new=derive_all(rows)
    fcf=next(x for x in new if x['metric']=='fcf')
    assert fcf['value']==350
    assert len(fcf['components'])==3
    assert fcf['source_type']=='calculated_from_source_facts'
    assert not any(x['metric']=='ebitda' for x in new)
