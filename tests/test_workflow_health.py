import pathlib
import yaml

ROOT=pathlib.Path(__file__).resolve().parents[1]

def test_all_workflows_have_triggers_permissions_and_valid_jobs():
    files=list((ROOT/'.github/workflows').glob('*.yml'))
    assert len(files)>=8
    for f in files:
        obj=yaml.safe_load(f.read_text())
        # yaml.safe_load (YAML 1.1) resolves 'on' to boolean True: handle both forms.
        assert obj.get('on',obj.get(True)) and obj.get('permissions')
        assert obj['jobs']
        for job in obj['jobs'].values():
            assert job.get('steps')

def test_data_writers_serialised_and_pages_read_only():
    for f in (ROOT/'.github/workflows').glob('*.yml'):
        doc=yaml.safe_load(f.read_text());perms=doc['permissions']
        if perms.get('contents')=='write':
            assert doc['concurrency']['group']=='dashboard-data-writes',f.name
    page=yaml.safe_load((ROOT/'.github/workflows/pages.yml').read_text())
    assert page['permissions']['contents']=='read'
