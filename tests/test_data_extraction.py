import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.common import upsert_existing,load
from scripts.import_model_reference import model_tables

def test_no_null_overwrite():
    orig=[{'company':'a','metric':'revenue','period':'2025A','value':5,'verification_status':'validated'}]
    rows,count=upsert_existing(orig,[{**orig[0],'value':None}],('company','metric','period'))
    assert count==0 and rows[0]['value']==5

def test_no_verification_downgrade():
    orig=[{'company':'a','metric':'ebitda','period':'2025A','value':10,'verification_status':'independently_verified'}]
    rows,count=upsert_existing(orig,[{**orig[0],'value':99,'verification_status':'parsed'}],('company','metric','period'))
    assert count==0 and rows[0]['value']==10

def test_reference_segregation():
    data=load('dashboard.json');refs=load('model_reference.json');assert len(refs['records'])>100
    assert all(r['verification_status']!='model_reference_only' for r in data['records'])
    assert all(r['verification_status']=='model_reference_only' for r in refs['records'])

def test_all_ten_companies():
    cs=load('companies.json');assert len(cs)==10 and len({x['id'] for x in cs})==10
