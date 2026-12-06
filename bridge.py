#!/usr/bin/env python3
"""Project OpenClaw session file activity into a small, local desktop pulse frame."""
import argparse
import hashlib
import json
import os
import math
import tempfile
import stat
import time
from pathlib import Path


def snapshot(root: Path, now: float, active_seconds: float) -> dict:
    agents = []
    if root.is_dir():
        for directory in sorted(root.iterdir()):
            session_dir = directory / 'sessions'
            if directory.is_symlink() or session_dir.is_symlink() or not directory.is_dir() or not session_dir.is_dir():
                continue
            latest = 0
            try:
                for path in session_dir.glob('*.jsonl'):
                    try:
                        info = path.lstat()
                        if stat.S_ISREG(info.st_mode):
                            latest = max(latest, info.st_mtime)
                    except OSError:
                        continue  # session may be rotated while scanning
            except OSError:
                continue
            if latest:
                agents.append({'name': directory.name, 'last_activity': latest})
    agents.sort(key=lambda item: item['last_activity'], reverse=True)
    recent = [item for item in agents if 0 <= now - item['last_activity'] <= active_seconds]
    leader = recent[0] if recent else None
    color = '#' + hashlib.sha256(leader['name'].encode()).hexdigest()[:6] if leader else '#8092ad'
    return {
        'schema_version': 1,
        'updated_at': now,
        'state': 'processing' if leader else 'available',
        'agent': leader['name'] if leader else None,
        'cue': f"{leader['name']} · activity observed" if leader else 'Waiting for activity',
        'color': color,
        'active_agents': [item['name'] for item in recent],
        'agents': agents,
        'source': 'openclaw-session-mtime',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sessions-root', type=Path, default=Path.home() / '.openclaw' / 'agents')
    runtime = Path(os.environ.get('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}'))
    parser.add_argument('--frame-path', type=Path, default=runtime / 'openclaw-desktop-pulse' / 'frame.json')
    parser.add_argument('--active-seconds', type=float, default=20)
    parser.add_argument('--interval', type=float, default=2)
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()
    if not all(math.isfinite(x) and x > 0 for x in (args.active_seconds, args.interval)):
        parser.error('intervals must be positive')
    frame_path = args.frame_path.expanduser()
    frame_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    while True:
        frame = snapshot(args.sessions_root.expanduser(), time.time(), args.active_seconds)
        with tempfile.NamedTemporaryFile(mode='w', dir=frame_path.parent, prefix='.frame-', delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(json.dumps(frame, separators=(',', ':')) + '\n')
                stream.flush()
                os.fsync(stream.fileno())
                temporary.replace(frame_path)
            finally:
                temporary.unlink(missing_ok=True)
        if args.once:
            break
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
