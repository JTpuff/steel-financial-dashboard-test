"""Compute ArcelorMittal-method indicators from complete, same-basis source components.

Derived rows include explicit input sources; zero appears only if an actual input value is zero.
No derived row replaces a reported value for the same period and source scope.
"""
import sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from financial_models.financial_calculations import (
    MissingInputs, gross_profit, ebitda_am, net_financial_debt,
    capital_employed, nopat_am, fcf_am, investable_cash_flow, ratio)

CALCS={
    'gross_profit':(gross_profit,['revenue','cost_of_sales']),
    'ebitda':(ebitda_am,['operating_income','depreciation_signed','impairment_signed','exceptional_signed','kazakhstan_disposal_signed','associates_income']),
    'nfd':(net_financial_debt,['short_debt','long_debt','cash']),
    'nopat':(nopat_am,['operating_income','impairment_addback','exceptional_addback','kazakhstan_addback','associates_income','tax_expense_signed','oneoff_tax_addback']),
    'fcf':(fcf_am,['operating_cash_flow','capex_signed','minority_dividends_signed']),
    'investable_cash_flow':(investable_cash_flow,['operating_cash_flow','maintenance_capex_signed'])
}
RATIOS={
 'gross_margin':('gross_profit','revenue'),
 'ebitda_margin':('ebitda','revenue'),
 'operating_margin':('operating_income','revenue')
}

def derive_all(records):
    groups=defaultdict(dict)
    for r in records:
        k=tuple(r.get(x) for x in ('company','period','scope','reporting_basis','currency','unit'))
        groups[k].setdefault(r['metric'],r)
    new=[]
    for (company,period,scope,basis,currency,unit), values in groups.items():
        def emit(metric,value,components,formula):
            if value is None or not (-1e15<value<1e15):return
            sources=[values[x].get('source_url') for x in components]
            if not all(sources):return
            first=values[components[0]]
            r={**first, 'metric':metric,'value':value,'verification_status':'validated' if all(values[x]['verification_status']=='validated' for x in components) else 'parsed',
               'calculation_method':formula,'components':[{key:values[x].get(key) for key in ('metric','value','unit','source_url','source_document','period')} for x in components],
               'source_urls':sorted(set(sources)), 'source_type':'calculated_from_source_facts'}
            values[metric]=r;new.append(r)
        for metric,(fn,parts) in CALCS.items():
            if metric in values or not all(k in values for k in parts):continue
            inp={m:values[m]['value'] for m in parts}
            if metric=='nfd':
                # No implicit zero when held-for-sale cash is applicable or status unknown.
                if 'assets_held_for_sale_applicable' not in values:continue
                applicable=bool(values['assets_held_for_sale_applicable']['value'])
                inp['assets_held_for_sale_applicable']=applicable
                if applicable:
                    if 'cash_held_for_sale' not in values:continue
                    inp['cash_held_for_sale']=values['cash_held_for_sale']['value'];parts=parts+['cash_held_for_sale']
            try:emit(metric,fn(inp),parts,fn.__name__)
            except (MissingInputs,ValueError,ZeroDivisionError):pass
        if 'total_equity' in values and 'nfd' in values and 'capital_employed' not in values:
            try:emit('capital_employed',values['total_equity']['value']+values['nfd']['value'],['total_equity','nfd'],'total_equity + nfd')
            except (MissingInputs,ValueError):pass
        # Dated balance-sheet returns must be computed using multi-period equity and capital.
        # These are keyed by explicit annual period and scope, not current-year intermediates.
        for metric,(num,den) in RATIOS.items():
            if metric in values or num not in values or den not in values:continue
            try:
                # Ratio loses currency dimension; but both financial source records are in matching original currency & unit.
                emit(metric,ratio(values[num]['value'],values[den]['value']),[num,den],f'{num}/{den}')
                if metric in values:values[metric]['unit']='ratio'
            except (MissingInputs,ZeroDivisionError):pass
    return new
