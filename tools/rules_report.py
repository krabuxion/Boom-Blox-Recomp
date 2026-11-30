#!/usr/bin/env python3
"""Report matched code two ways: bytes matched (the byte gate's view) and matched under the rules
(bytes minus units listed MATCH-PENDING in config/RBKP69/match_status.txt).
Run after `./build.sh`. Reads build/RBKP69/report.json."""
import json, sys, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rep = json.load(open(os.path.join(root, 'build/RBKP69/report.json')))
status = {}
for line in open(os.path.join(root, 'config/RBKP69/match_status.txt')):
    if line.startswith('#') or not line.strip(): continue
    unit, st, why = (line.rstrip('\n').split('\t') + ['', ''])[:3]
    status[unit] = (st, why)
total = int(rep['measures']['total_code'])
matched = int(rep['measures']['matched_code'])
pending = 0
for u in rep['units']:
    name = u['name'].replace('main/', '', 1)
    if name in status and status[name][0] == 'MATCH-PENDING':
        pending += int(u['measures'].get('matched_code', 0))
        print('  MATCH-PENDING %-34s %s' % (name, status[name][1][:70]))
partial=sum(1 for v in status.values() if v[0]=='PARTIAL-TU')
print('partial-TU units (valid, subset of a file): %d' % partial)
print('bytes matched (byte gate):      %7d  (%.2f%%)' % (matched, 100 * matched / total))
print('matched under the rules:        %7d  (%.2f%%)' % (matched - pending, 100 * (matched - pending) / total))
print('match-pending (hack in source): %7d' % pending)
