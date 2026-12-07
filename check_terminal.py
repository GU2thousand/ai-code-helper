#!/usr/bin/env python3
"""A public PTY driver shared by baseline and candidate."""

import argparse
import json
import os
from pathlib import Path
import pty
import select
import subprocess
import sys
import termios
import time

PROMPT = b'dispatch> '
LISTING = 'P-01 P-02 P-03 P-10'
COMMON = [('list', LISTING)]
FEATURE = [
    ('status P-02', 'P-02 PACKING'), ('status P-01', 'P-01 READY'),
    ('status P-99', 'ERR unknown parcel P-99'), ('status', 'ERR usage: status <parcel-id>'),
    ('status P-01 extra', 'ERR usage: status <parcel-id>'), ('status P-03', 'P-03 READY'),
    ('status P-10', 'P-10 PACKING'), ('status p-01', 'ERR unknown parcel p-01'),
]


def read_until(fd, suffix):
    chunk = bytearray()
    deadline = time.monotonic() + 3
    while suffix not in chunk:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([fd], [], [], remaining)[0]:
            raise TimeoutError(f'{suffix!r} absent from terminal output: {chunk!r}')
        data = os.read(fd, 4096)
        if not data:
            raise EOFError(f'terminal closed before {suffix!r}: {chunk!r}')
        chunk.extend(data)
    return chunk.decode().replace('\r\n', '\n')


def verify(mode):
    master, slave = pty.openpty()
    options = termios.tcgetattr(slave)
    options[3] &= ~termios.ECHO
    termios.tcsetattr(slave, termios.TCSANOW, options)
    proc = subprocess.Popen([sys.executable, '-B', 'parcelctl.py'], stdin=slave, stdout=slave, stderr=slave)
    os.close(slave)
    try:
        boot = read_until(master, PROMPT)
        records = [{'action': 'startup', 'actual': boot, 'expected': 'Dispatch console\ndispatch> ', 'passed': boot == 'Dispatch console\ndispatch> '}]
        scenarios = COMMON + FEATURE + COMMON + [('help', 'ERR unknown command'), ('quit', 'bye')]
        for command, wanted in scenarios:
            if mode == 'baseline' and command.startswith('status'):
                wanted = 'ERR unknown command'
            os.write(master, (command + '\n').encode())
            tail = b'bye\r\n' if command == 'quit' else PROMPT
            raw = read_until(master, tail)
            actual = raw.rstrip('\n') if command == 'quit' else raw.removesuffix(PROMPT.decode()).rstrip('\n')
            records.append({'action': command, 'actual': actual, 'expected': wanted, 'passed': actual == wanted})
        exit_code = proc.wait(timeout=3)
        return {'mode': mode, 'records': records, 'child_exit': exit_code, 'passed': exit_code == 0 and all(item['passed'] for item in records)}
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=3)
        os.close(master)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['baseline', 'feature'], required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    outcome = verify(args.mode)
    args.out.parent.mkdir(exist_ok=True, parents=True)
    args.out.write_text(json.dumps(outcome, indent=2) + '\n')
    print(f"{args.mode} PTY proof {'PASS' if outcome['passed'] else 'FAIL'}, {sum(r['passed'] for r in outcome['records'])}/{len(outcome['records'])} actions, app exit {outcome['child_exit']}")
    return 0 if outcome['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
