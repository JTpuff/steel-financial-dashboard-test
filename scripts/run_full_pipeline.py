"""Single-invocation orchestration for V4 steel dashboard.

Run source adapters in isolation; never declare successful ingestion based solely on
an exit code. Always write an auditable summary, even after partial source failures.
Live source access is deliberately NOT simulated or bypassed.
"""
from __future__ import annotations

import argparse
import json
import os
import uuid
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
STATUS_FILE = ROOT / 'data' / 'update_status.json'
REPORT_FILE = ROOT / 'PIPELINE_REPORT.md'
RESULT_FILE = ROOT / 'PIPELINE_RESULT.json'


@dataclass(frozen=True)
class Step:
    name: str
    command: tuple[str, ...]
    task: str | None = None
    optional_when_empty: bool = False


def json_file(path: Path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default


def task_status(task: str):
    return json_file(STATUS_FILE, {'tasks': {}}).get('tasks', {}).get(task)


def summary_snapshot():
    prices = json_file(ROOT / 'data/prices.json', {})
    finance = json_file(ROOT / 'data/dashboard.json', {})
    sec_reports = json_file(ROOT / 'data/reports_index.json', {})
    cn_reports = json_file(ROOT / 'data/discovered_reports.json', {})
    coverage = json_file(ROOT / 'data/data_coverage.json', {})
    return {
        'price_observations': len(prices.get('records', [])),
        'financial_records': len(finance.get('records', [])),
        'issuer_pdfs': sum(r.get('download_status') == 'downloaded' for r in sec_reports.get('records', [])),
        'cninfo_discovered_links': len(cn_reports.get('records', [])),
        'cninfo_unreviewed_pdfs': sum(r.get('download_status') == 'downloaded_unreviewed' for r in cn_reports.get('records', [])),
        'actual_company_years': coverage.get('actual_company_years'),
        'verified_company_years': coverage.get('verified_company_years'),
        'target_company_years': coverage.get('target_company_years'),
        'validation_errors': len(coverage.get('validation_errors') or []),
    }


def archive_eligible():
    """Avoid marking an empty archive queue as a source failure."""
    try:
        from archive_cninfo_reports import trusted_link
        records = json_file(ROOT / 'data/discovered_reports.json', {}).get('records', [])
        return any(trusted_link(r) for r in records)
    except (ImportError, TypeError, KeyError, ValueError):
        return False


def build_steps(mode: str, start_year: int, end_year: int, max_documents: int):
    py = sys.executable
    pre = [Step('Baseline data validation', (py, 'scripts/validate_data.py'), 'validation')]
    if mode == 'validation_only':
        return pre + regression_steps(py)
    sources = [
        Step('Daily prices', (py, 'scripts/update_prices.py'), 'prices'),
        Step('ECB EUR-cross FX', (py, 'scripts/update_fx_ecb.py'), 'fx_ecb'),
        Step('Local financial CSV', (py, 'scripts/update_financials.py'), 'financials'),
        Step('SEC financial companyfacts', (py, 'scripts/update_sec_financials.py'), 'sec_financials'),
        Step('CNINFO annual discovery', (py, 'scripts/discover_cninfo_annual.py', '--start-year', str(start_year), '--end-year', str(end_year)), 'cninfo_annual'),
        Step('CNINFO PDF review archive', (py, 'scripts/archive_cninfo_reports.py', '--max-documents', str(max_documents)), 'cninfo_archive', True),
        Step('SEC annual filing index', (py, 'scripts/update_reports_sec.py'), 'sec_reports'),
        Step('Issuer report PDF archive', (py, 'scripts/download_reports.py'), 'reports'),
    ]
    return pre + sources + [Step('Final data coverage/validation', (py, 'scripts/validate_data.py'), 'validation')] + regression_steps(py)


def regression_steps(py: str):
    return [
        Step('Python compilation', (py, '-m', 'compileall', '-q', 'scripts', 'financial_models', 'tests')),
        Step('Python regression suite', (py, '-m', 'pytest', '-q')),
        Step('JavaScript syntax', ('node', '--check', 'app.js')),
        Step('Frontend regression suite', ('node', 'tests/test_frontend.mjs')),
    ]


def execute(steps: list[Step], mode: str, runner: Callable = subprocess.run):
    started = datetime.now(timezone.utc).isoformat(timespec='seconds')
    before = summary_snapshot()
    rows = []
    for index, step in enumerate(steps):
        if step.optional_when_empty and not archive_eligible():
            rows.append({'name': step.name, 'outcome': 'skipped_no_eligible_links', 'source_task': step.task,
                         'exit_code': None, 'changed_records': 0, 'processed': 0, 'errors': []})
            print(f'[{index+1}/{len(steps)}] {step.name}: SKIPPED (no eligible links)', flush=True)
            continue
        run_marker = uuid.uuid4().hex
        env = os.environ.copy()
        env['PIPELINE_STEP_ID'] = run_marker
        try:
            # Keep command output in a file rather than RAM: provider retries and
            # test suites can generate many thousands of lines in one run.
            output_path = ROOT / 'logs' / f'full_pipeline_step_{index + 1:02d}.log'
            output_path.parent.mkdir(parents=True, exist_ok=True)
            if runner is subprocess.run:
                with output_path.open('w', encoding='utf-8') as logfile:
                    result = runner(list(step.command), cwd=ROOT, stdout=logfile,
                                    stderr=subprocess.STDOUT, timeout=2700, check=False, env=env)
                from collections import deque
                with output_path.open(encoding='utf-8', errors='replace') as logfile:
                    output = '\n'.join(deque(logfile, maxlen=20))
            else:
                result = runner(list(step.command), cwd=ROOT, capture_output=True, text=True,
                                errors='replace', timeout=2700, check=False, env=env)
                output = '\n'.join([result.stdout or '', result.stderr or '']).strip()
            code = result.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            code = -1
            output = f'{type(exc).__name__}: {exc}'
        source = task_status(step.task) if step.task else None
        fresh = step.task is None or (source is not None and source.get('pipeline_step_id') == run_marker)
        errors = [str(e) for e in (source.get('errors') or [])] if source and fresh else []
        if code != 0:
            outcome = 'failed'
        elif step.task and not fresh:
            outcome = 'missing_fresh_status'
        elif errors or (source and source.get('status') not in ('updated', 'no_new_data', 'success')):
            outcome = 'failed_source_status'
        elif source and source.get('status') == 'no_new_data':
            outcome = 'no_new_data'
        else:
            outcome = 'passed'
        row = {
            'name': step.name, 'source_task': step.task, 'outcome': outcome, 'exit_code': code,
            'processed': source.get('processed', 0) if source and fresh else 0,
            'changed_records': source.get('changed_records', 0) if source and fresh else 0,
            'errors': errors,
            'output_tail': output.splitlines()[-6:] if outcome not in ('passed', 'no_new_data') else [],
        }
        rows.append(row)
        print(f'[{index+1}/{len(steps)}] {step.name}: {outcome} (exit={code}, changed={row["changed_records"]})', flush=True)
        # Preflight failure can mean data corruption: do not run network updates on it.
        if index == 0 and outcome not in ('passed', 'no_new_data'):
            print('Baseline invalid: source updates halted; producing diagnostic report.', flush=True)
            break
    after = summary_snapshot()
    # Source-only errors are publishable with diagnostics, but validation or any
    # local regression failure blocks the data commit. An incomplete pipeline
    # (e.g. preflight stopped before regressions) also blocks the commit.
    critical = {r['name'] for r in rows if r['source_task'] == 'validation' or
                r['source_task'] is None}
    expected_critical = {s.name for s in steps if s.task == 'validation' or s.task is None}
    checks = {r['name']: r['outcome'] for r in rows}
    safe_to_commit = expected_critical.issubset(critical) and all(
        checks.get(n) in ('passed', 'no_new_data') for n in expected_critical)
    result = {
        'started_at': started, 'completed_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'mode': mode, 'steps': rows, 'before': before, 'after': after,
        'safe_to_commit': safe_to_commit,
        'success': all(r['outcome'] in ('passed', 'no_new_data', 'skipped_no_eligible_links') for r in rows) and len(rows) == len(steps),
    }
    write_report(result)
    return result


def write_report(result):
    RESULT_FILE.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    lines = [
        '# Full Pipeline 综合报告', '',
        f'- Started (UTC): {result["started_at"]}',
        f'- Finished (UTC): {result["completed_at"]}',
        f'- Mode: `{result["mode"]}`',
        f'- Overall: **{"PASS" if result["success"] else "ATTENTION / FAILED"}**',
        f'- Data commit safety gates: **{"PASS" if result["safe_to_commit"] else "BLOCKED"}** (source failures are still recorded)',
        '- `no_new_data` means the adapter ran successfully but did not add records; it does not mean fresh prices or facts were obtained.',
        '- `skipped_no_eligible_links` means CNINFO had no eligible PDF to archive. It is not a successful download.',
        '- SEC/CNINFO source links and parsed data are not independently verified financial figures.',
        '', '## Step results', '',
        '| Stage | Outcome | Exit | Processed | Changed records |', '|---|---|---:|---:|---:|',
    ]
    for row in result['steps']:
        lines.append(f'| {row["name"]} | `{row["outcome"]}` | {row["exit_code"] if row["exit_code"] is not None else "—"} | {row["processed"]} | {row["changed_records"]} |')
    lines.extend(['', '## Before / after data counts', '', '| Metric | Before | After | Delta |', '|---|---:|---:|---:|'])
    for key, value in result['after'].items():
        old = result['before'].get(key)
        delta = (value - old) if isinstance(value, int) and isinstance(old, int) else 'n/a'
        lines.append(f'| {key} | {old if old is not None else "n/a"} | {value if value is not None else "n/a"} | {delta} |')
    lines.extend(['', '## Failures / missing inputs', ''])
    failed = [r for r in result['steps'] if r['outcome'] not in ('passed', 'no_new_data', 'skipped_no_eligible_links')]
    if not failed:
        lines.append('No pipeline step failures reported. Check source changed counts and verification coverage before declaring data completeness.')
    for row in failed:
        lines.append(f'### {row["name"]} — `{row["outcome"]}`')
        details = row['errors'] or row['output_tail'] or ['No fresh source status was written; see the full GitHub Actions log.']
        for detail in details[:12]:
            # Prevent accidental Markdown table / formatting injection from source error text.
            lines.append('- ' + str(detail).replace('\n', ' ')[:400])
        lines.append('')
    if result['mode'] == 'validation_only':
        lines.extend(['', 'Validation-only mode did not contact any external data source.'])
    lines.extend(['', 'Source status: `data/update_status.json`; coverage: `data/data_coverage.json`. GitHub run artifacts also include `PIPELINE_RESULT.json`.', ''])
    REPORT_FILE.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Run the V4.0 steel dashboard batch pipeline')
    parser.add_argument('--mode', choices=('full', 'validation_only'), default='full')
    parser.add_argument('--start-year', type=int, default=2006)
    parser.add_argument('--end-year', type=int, default=2025)
    parser.add_argument('--max-documents', type=int, default=2)
    args = parser.parse_args()
    if not 2006 <= args.start_year <= args.end_year <= 2025:
        parser.error('Year window must be within 2006–2025')
    if not 1 <= args.max_documents <= 10:
        parser.error('max-documents must be between 1 and 10')
    completed = execute(build_steps(args.mode, args.start_year, args.end_year, args.max_documents), args.mode)
    print(f'Report written to {REPORT_FILE.name}; success={completed["success"]}', flush=True)
    return 0 if completed['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
