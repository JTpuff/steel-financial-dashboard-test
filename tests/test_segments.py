import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.common import load

def test_segment_reference_separate():
    verified=load('segments.json');ref=load('segment_model_reference.json')
    assert verified['records']==[] and len(ref['records'])>=200
    assert all(r.get('verification_status')=='model_reference_only' for r in ref['records'])

def test_segment_scope_documented():
    ref=load('segment_model_reference.json')['records']
    assert all(r.get('reporting_basis') for r in ref)
