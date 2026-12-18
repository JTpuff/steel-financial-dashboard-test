"""Exact reference cells (4q25 model), not invented forecast records.

Inputs transcribed from the user's workbook for numerical regression ONLY;
these values are not imported into the public historical financials.
"""
import pytest
from financial_models.financial_calculations import (
    ebitda_am,net_financial_debt,capital_employed,nopat_am,fcf_am,roce,roe)

def test_pnl_2023_q1_model_cells():
    # P&L + reconciliations G6:G14, target G33; early 2022 displays rounded component residuals.
    inputs={'operating_income':1192,'depreciation_signed':-630,
            'impairment_signed':0,'exceptional_signed':0,'kazakhstan_disposal_signed':0,
            'associates_income':318}
    assert ebitda_am(inputs)==2140

def test_bs_2022_q1_model_cells():
    # BS E46:E51; held-for-sale cash explicitly reported as zero
    inputs={'short_debt':2413,'long_debt':6309,'cash':5570,'cash_held_for_sale':0,
            'assets_held_for_sale_applicable':True,'total_equity':56195}
    assert net_financial_debt(inputs)==3152
    assert capital_employed(inputs)==59347

def test_cashflow_2022_q1_model_cells():
    # Cashflow C44:C47
    assert fcf_am({'operating_cash_flow':2034,'capex_signed':-529,'minority_dividends_signed':-12})==1493

def test_roce_2013_model_cells():
    # ROCE and ROE D4:D16: NOPAT=2026, average capital=70745.5
    components={'operating_income':1197,'impairment_addback':444,'exceptional_addback':552,
                'kazakhstan_addback':0,'associates_income':48,'tax_expense_signed':-215,'oneoff_tax_addback':0}
    assert nopat_am(components)==2026
    assert roce({'nopat':2026,'capital_employed_start':72239,'capital_employed_end':69252})==pytest.approx(0.02863786389240305)
