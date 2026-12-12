import unittest
from pathlib import Path
from unittest.mock import patch
import run


class LauncherTests(unittest.TestCase):
    def test_launcher_disables_telemetry_and_uses_project_folder(self):
        with patch('run.subprocess.run') as launch:
            launch.return_value.returncode = 0
            self.assertEqual(run.main(), 0)
            args = launch.call_args.args[0]
            self.assertIn('--browser.gatherUsageStats=false', args)
            self.assertEqual(launch.call_args.kwargs['cwd'], Path(run.__file__).resolve().parent)
            self.assertTrue(Path(args[4]).is_absolute())
