import tempfile
import subprocess
import os
import json
import time
import unittest
from pathlib import Path
from bridge import snapshot


class SnapshotTests(unittest.TestCase):
    def test_recent_session_metadata_only(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sessions = root / 'agent-a' / 'sessions'
            sessions.mkdir(parents=True)
            (sessions / 'one.jsonl').write_text('private transcript is not parsed')
            now = time.time()
            frame = snapshot(root, now, 20)
            self.assertEqual(frame['active_agents'], ['agent-a'])
            self.assertEqual(frame['state'], 'processing')
            self.assertNotIn('private transcript', str(frame))
            archived = sessions / 'old.jsonl.deleted.zst'
            archived.write_text('ignore archive')
            self.assertEqual(len(snapshot(root, now, 20)['agents']), 1)

    def test_stale_session_is_quiet(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sessions = root / 'agent-b' / 'sessions'
            sessions.mkdir(parents=True)
            file = sessions / 'one.jsonl'
            file.write_text('{}')
            now = time.time()
            import os
            os.utime(file, (now - 100, now - 100))
            frame = snapshot(root, now, 20)
            self.assertEqual(frame['active_agents'], [])
            self.assertEqual(frame['state'], 'available')

    def test_private_frame_and_invalid_interval(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            frame = root / 'runtime' / 'frame.json'
            bridge = Path(__file__).with_name('bridge.py')
            command = ['python3', str(bridge), '--once', '--sessions-root', str(root / 'agents'), '--frame-path', str(frame)]
            subprocess.run(command, check=True)
            self.assertEqual(frame.stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(frame.read_text())['state'], 'available')
            self.assertNotEqual(subprocess.run(command + ['--interval', 'nan'], capture_output=True).returncode, 0)

    def test_scoped_install_remove(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fake = root / 'bin'; fake.mkdir()
            for executable in ['systemctl', 'gnome-extensions']:
                program = fake / executable
                program.write_text('#!/bin/sh\nprintf "%s %s\\n" "$0" "$*" >> "$COMMAND_LOG"\n')
                program.chmod(0o755)
            env = dict(os.environ, HOME=str(root), XDG_DATA_HOME=str(root/'data'), XDG_CONFIG_HOME=str(root/'config'), PATH=str(fake)+':'+os.environ['PATH'], COMMAND_LOG=str(root/'commands'))
            src = Path(__file__).resolve().parent
            subprocess.run([str(src/'install.sh')],env=env,check=True,capture_output=True)
            unit = root/'config/systemd/user/openclaw-desktop-pulse.service'
            ext = root/'data/gnome-shell/extensions/openclaw-desktop-pulse@progretech.com'
            self.assertTrue((ext/'presence.js').exists())
            original = unit.read_text()
            subprocess.run([str(src/'install.sh')],env=env,check=True,capture_output=True)
            self.assertEqual(unit.read_text(),original)
            unrelated = ext.parent/'unrelated'; unrelated.mkdir()
            sessions = root/'.openclaw/agents'; sessions.mkdir(parents=True)
            subprocess.run([str(src/'uninstall.sh')],env=env,check=True,capture_output=True)
            self.assertFalse(unit.exists())
            self.assertTrue(unrelated.exists() and sessions.exists())
            self.assertFalse((ext/'presence.js').exists())


if __name__ == '__main__':
    unittest.main()
