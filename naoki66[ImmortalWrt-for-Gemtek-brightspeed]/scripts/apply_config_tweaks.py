#!/usr/bin/env python3
"""Merge a Kconfig override fragment into an OpenWrt .config.

Each key in the fragment replaces any existing assignment of that key in the
seed (last assignment wins), and is appended when the seed does not mention it.
Comment lines that are not `# CONFIG_FOO is not set` entries are ignored.
"""
import re
import sys
from pathlib import Path

_ASSIGN = re.compile(r'^(CONFIG_[A-Za-z0-9_.+-]+)=')
_UNSET = re.compile(r'^# (CONFIG_[A-Za-z0-9_.+-]+) is not set$')


def key_of(line):
    m = _ASSIGN.match(line) or _UNSET.match(line)
    return m.group(1) if m else None


def main():
    if len(sys.argv) != 3:
        sys.exit('usage: apply_config_tweaks.py <tweaks.conf> <config>')
    tweak_spans = {}
    order = []
    for raw in Path(sys.argv[1]).read_text().splitlines():
        line = raw.rstrip()
        key = key_of(line)
        if not key:
            continue
        if key not in tweak_spans:
            order.append(key)
        tweak_spans[key] = line

    cfg_path = Path(sys.argv[2])
    out = []
    applied = set()
    for line in cfg_path.read_text().splitlines():
        key = key_of(line.rstrip())
        if key and key in tweak_spans:
            if key not in applied:
                out.append(tweak_spans[key])
                applied.add(key)
            continue
        out.append(line)
    missing = [key for key in order if key not in applied]
    for key in missing:
        out.append(tweak_spans[key])

    cfg_path.write_text('\n'.join(out) + '\n')
    print(f'config tweaks: {len(tweak_spans)} keys, {len(missing)} appended')


if __name__ == '__main__':
    main()
