#!/usr/bin/env python3
"""Upload one JSONL file to the staged-upload target returned by Shopify's stagedUploadsCreate.

  upload_staged.py TARGET.json FILE.jsonl

TARGET.json is the saved result of the stagedUploadsCreate call. Prints the HTTP status and the
`key` parameter, which is the stagedUploadPath for bulkOperationRunMutation. Uses curl so that the
session's proxy and CA settings apply.
"""
import json, subprocess, sys

t = json.load(open(sys.argv[1]))['data']['stagedUploadsCreate']['stagedTargets'][0]
cmd = ['curl', '-sS', '-o', '/dev/stderr', '-w', '%{http_code}', '--max-time', '300', '-X', 'POST', t['url']]
for p in t['parameters']:
    cmd += ['--form-string', '%s=%s' % (p['name'], p['value'])]
cmd += ['-F', 'file=@%s' % sys.argv[2]]
r = subprocess.run(cmd, capture_output=True, text=True)
print('HTTP', r.stdout)
print(r.stderr[:600])
print('stagedUploadPath:', [p['value'] for p in t['parameters'] if p['name'] == 'key'][0])
sys.exit(0 if r.stdout.strip() == '201' else 1)
