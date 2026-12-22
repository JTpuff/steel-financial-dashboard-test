"""Contract tests for the one-shot workflow, using fixtures instead of live networks."""
import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import yaml

SPEC = importlib.util.spec_from_file_location('run_full_pipeline', Path(__file__).resolve().parents[1] / 'scripts' / 'run_full_pipeline.py')
mod = importlib.util.module_from_spec(SPEC)
import sys
sys.modules[SPEC.name] = mod
SPEC.loader.exec_module(mod)


def fixture(tmp_path, monkeypatch):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'scripts').mkdir()
    (tmp_path / 'data' / 'update_status.json').write_text('{"tasks": {}}')
    (tmp_path / 'data' / 'dashboard.json').write_text('{"records": []}')
    (tmp_path / 'data' / 'prices.json').write_text('{"records": []}')
    (tmp_path / 'data' / 'discovered_reports.json').write_text('{"records": []}')
    monkeypatch.setattr(mod, 'ROOT', tmp_path)
    monkeypatch.setattr(mod, 'STATUS_FILE', tmp_path / 'data' / 'update_status.json')
    monkeypatch.setattr(mod, 'REPORT_FILE', tmp_path / 'PIPELINE_REPORT.md')
    monkeypatch.setattr(mod, 'RESULT_FILE', tmp_path / 'PIPELINE_RESULT.json')
    return tmp_path


def scripted_runner(root, *, fail_task=None, source_error_task=None):
    def run(command, **kwargs):
        script = next((arg for arg in command if arg.endswith('.py')), None)
        task = {'scripts/update_prices.py': 'prices', 'scripts/validate_data.py': 'validation',
                'scripts/update_fx_ecb.py': 'fx_ecb'}.get(script)
        if task:
            path = root / 'data' / 'update_status.json'
            state = json.loads(path.read_text())
            state['tasks'][task] = {
                'last_attempt': f'fixture-{len(state["tasks"])}',
                'pipeline_step_id': kwargs['env'].get('PIPELINE_STEP_ID'),
                'processed': 5, 'changed_records': 1,
                'errors': ['simulated provider rejection'] if task == source_error_task else [],
                'status': 'partial_error' if task == source_error_task else 'updated',
            }
            path.write_text(json.dumps(state))
        return SimpleNamespace(returncode=1 if fail_task is not None and task == fail_task else 0, stdout='Mock complete', stderr='')
    return run


def test_validation_mode_runs_only_local_checks(tmp_path, monkeypatch):
    root = fixture(tmp_path, monkeypatch)
    steps = mod.build_steps('validation_only', 2006, 2025, 2)
    assert len(steps) == 5
    assert not any(s.task in ('prices', 'fx_ecb', 'sec_financials', 'cninfo_annual') for s in steps)
    report = mod.execute(steps, 'validation_only', runner=scripted_runner(root))
    assert report['success']
    assert 'Validation-only mode' in (root / 'PIPELINE_REPORT.md').read_text()


def test_one_remote_failure_does_not_cancel_next_stage(tmp_path, monkeypatch):
    root = fixture(tmp_path, monkeypatch)
    steps = [mod.Step('Validation', ('python', 'scripts/validate_data.py'), 'validation'),
             mod.Step('Price', ('python', 'scripts/update_prices.py'), 'prices'),
             mod.Step('FX', ('python', 'scripts/update_fx_ecb.py'), 'fx_ecb')]
    report = mod.execute(steps, 'full', runner=scripted_runner(root, source_error_task='prices'))
    assert not report['success']
    assert report['safe_to_commit']  # Valid partial results may be persisted with failure diagnostics.
    assert [x['outcome'] for x in report['steps']] == ['passed', 'failed_source_status', 'passed']
    assert 'simulated provider rejection' in (root / 'PIPELINE_REPORT.md').read_text()
    assert json.loads((root / 'PIPELINE_RESULT.json').read_text())['success'] is False


def test_failed_baseline_prevents_network_updates(tmp_path, monkeypatch):
    root = fixture(tmp_path, monkeypatch)
    steps = [mod.Step('Validation', ('python', 'scripts/validate_data.py'), 'validation'),
             mod.Step('Price', ('python', 'scripts/update_prices.py'), 'prices')]
    report = mod.execute(steps, 'full', runner=scripted_runner(root, fail_task='validation'))
    assert len(report['steps']) == 1
    assert not report['success']
    assert not report['safe_to_commit']
    assert not (root / 'data' / 'prices.json').read_text() != '{"records": []}'


def test_no_status_after_successful_exit_is_not_pass(tmp_path, monkeypatch):
    root = fixture(tmp_path, monkeypatch)
    steps = [mod.Step('Validation', ('python', 'scripts/validate_data.py'), 'validation'),
             mod.Step('Unreported', ('python', 'scripts/non_reporting_adapter.py'), 'prices')]
    report = mod.execute(steps, 'full', runner=scripted_runner(root))
    assert report['steps'][1]['outcome'] == 'missing_fresh_status'


def test_workflow_has_single_install_lock_and_diagnostic_artifact():
    text = (Path(__file__).resolve().parents[1] / '.github/workflows/full_pipeline.yml').read_text()
    yml = yaml.safe_load(text)
    assert 'workflow_dispatch' in (yml.get('on') or yml.get(True) or {})
    assert yml['concurrency']['group'] == 'dashboard-data-writes'
    steps = yml['jobs']['full-pipeline']['steps']
    assert sum('pip install' in step.get('run', '') for step in steps) == 1
    artifact_steps = [step for step in steps if step.get('uses', '').startswith('actions/upload-artifact@')]
    assert len(artifact_steps) == 1
    assert 'PIPELINE_REPORT.md' in artifact_steps[0]['with']['path']
    assert 'SEC_USER_AGENT' in text
    assert 'schedule:' not in text


def test_date_and_document_limits():
    steps = mod.build_steps('full', 2006, 2025, 2)
    assert any('scripts/discover_cninfo_annual.py' in s.command for s in steps)
    archive = next(s for s in steps if s.task == 'cninfo_archive')
    assert archive.optional_when_empty
    assert archive.command[-1] == '2'
