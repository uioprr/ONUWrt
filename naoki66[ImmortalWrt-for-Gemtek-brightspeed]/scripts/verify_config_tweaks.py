#!/usr/bin/env python3
"""Hard-check the software tweaks survived `make defconfig` and the build.

Usage: verify_config_tweaks.py --config .config [--manifest FILE]
                               [--require-target CONFIG_TARGET_...=y]
"""
import argparse
import re
import sys
from pathlib import Path

REQUIRED = [
    'kmod-wireguard',
    'wireguard-tools',
    'luci-proto-wireguard',
    'luci-theme-argon',
]

FORBIDDEN = [
    'luci-app-openclash',
    'luci-app-easytier',
    'luci-i18n-easytier-zh-cn',
    'easytier',
    'easytier-noweb',
    'luci-app-zerotier',
    'luci-i18n-zerotier-zh-cn',
    'zerotier',
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', required=True)
    ap.add_argument('--manifest')
    ap.add_argument('--require-target', action='append', default=[])
    args = ap.parse_args()

    failed = False
    config = Path(args.config).read_text()

    for sym in REQUIRED:
        if not re.search(rf'^CONFIG_PACKAGE_{re.escape(sym)}=y$', config, re.M):
            print(f'error: required package not enabled: {sym}', file=sys.stderr)
            failed = True

    for sym in FORBIDDEN:
        if re.search(rf'^CONFIG_(?:PACKAGE|DEFAULT)_{re.escape(sym)}=[ym]$', config, re.M):
            print(f'error: forbidden package still enabled: {sym}', file=sys.stderr)
            failed = True

    for target in args.require_target:
        if not re.search(rf'^{re.escape(target)}$', config, re.M):
            print(f'error: target symbol missing: {target}', file=sys.stderr)
            failed = True

    if args.manifest:
        lines = Path(args.manifest).read_text().splitlines()
        names = {line.split()[0] for line in lines if line.strip()}
        for sym in REQUIRED:
            if sym not in names:
                print(f'error: manifest is missing package: {sym}', file=sys.stderr)
                failed = True
        for sym in FORBIDDEN:
            if sym in names:
                print(f'error: manifest contains forbidden package: {sym}', file=sys.stderr)
                failed = True

    if failed:
        sys.exit(1)
    print('software tweaks verified: wireguard present, openclash/easytier/zerotier absent')


if __name__ == '__main__':
    main()
