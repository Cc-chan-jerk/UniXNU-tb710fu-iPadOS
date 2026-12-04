#!/usr/bin/env python3
"""校验 artifact 里的 kernel.json 是 strict prelink 记录（G3/G4 workflow 使用）。"""
import json
import sys

record = json.load(open(sys.argv[1]))
if record.get('format') != 'MH_FILESET':
    raise SystemExit(f'not a fileset record: format={record.get("format")!r}')
if record.get('candidate_written') is not True:
    raise SystemExit('not a strict prelink record: candidate_written')
if record.get('prelink_skipped') is True:
    raise SystemExit('this is the native-only record')
missing = sum(sum(t.values()) for t in (record.get('missing') or {}).values())
stubbed = sum(len(t) for t in (record.get('stubbed') or {}).values())
print(f'kernel.json: strict prelink OK  missing={missing}  stubbed={stubbed}  '
      f'allow_missing={record.get("allow_missing")}')
