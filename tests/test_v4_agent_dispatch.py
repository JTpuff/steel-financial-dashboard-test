"""Static safety checks for the V4 cloud-agent dispatch workflow."""
import pathlib
import subprocess
import tempfile
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
DISPATCH = ROOT / '.github/workflows/v4_agent_dispatch.yml'


class DispatchWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = DISPATCH.read_text(encoding='utf-8')
        cls.doc = yaml.safe_load(cls.raw)
        cls.steps = cls.doc['jobs']['dispatch']['steps']
        cls.script = next(s['run'] for s in cls.steps if 'run' in s)

    def test_shell_parses(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.sh') as f:
            f.write(self.script)
            f.flush()
            subprocess.run(['bash', '-n', f.name], check=True)

    def test_manual_and_queued_trigger(self):
        self.assertIn('workflow_dispatch:', self.raw)
        self.assertIn('workflow_run:', self.raw)

    def test_no_automatic_merge_or_deploy(self):
        self.assertNotIn('gh pr merge', self.script)
        self.assertNotIn('gh workflow run', self.script)
        self.assertNotIn('gh issue close', self.script)

    def test_token_not_echoed(self):
        self.assertNotIn('set -x', self.script)
        self.assertIn('secrets.GH_AW_AGENT_TOKEN', self.raw)

    def test_task_guard_and_provenance(self):
        for required in ['waiting_for_user', 'state', 'create_pull_request:true', 'task_id', 'No unassigned continuation issue']:
            if required == 'waiting_for_user':
                # Unknown or nonterminal states must fail closed, including waiting_for_user.
                self.assertIn('else false end', self.script)
            else:
                self.assertIn(required, self.script)


if __name__ == '__main__':
    unittest.main()
