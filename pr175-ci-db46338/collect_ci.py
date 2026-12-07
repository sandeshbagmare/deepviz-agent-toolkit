"""Collect normal exact-head CI verdicts/logs once the single watcher finishes."""
import json
import re
import subprocess
from pathlib import Path

out = Path(__file__).parent
root = Path('C:/Users/bagma/dv-v1/wt/R1-vega-line-legend-175')
gh = 'C:/Program Files/GitHub CLI/gh.exe'
head = 'db463383bd72cb75ac8ce4fbffd3fc71b1994f54'


def call(*args):
    return subprocess.check_output([gh, *args], cwd=root, text=True, encoding='utf-8', timeout=90)


pr = json.loads(call('pr', 'view', '177', '--json', 'headRefOid,baseRefOid,isDraft,url,statusCheckRollup'))
assert pr['headRefOid'] == head and pr['isDraft']
checks = pr['statusCheckRollup']
assert len(checks) == 12, (len(checks), checks)
assert all(c['status'] == 'COMPLETED' and c['conclusion'] == 'SUCCESS' for c in checks)
runs = json.loads(call('run', 'list', '--commit', head, '--limit', '10', '--json',
                       'databaseId,headSha,status,conclusion,name,url'))
runs = [r for r in runs if r['name'] in ('Python release', 'npm package')]
assert len(runs) == 2
assert all(r['headSha'] == head and r['status'] == 'completed' and r['conclusion'] == 'success' for r in runs)
summaries = []
for run in runs:
    log = call('run', 'view', str(run['databaseId']), '--log')
    (out / f"normal-{run['databaseId']}.log").write_text(log, encoding='utf-8')
    summary = [line for line in log.splitlines()
               if re.search(r'\d+ passed|\d+ skipped|\d+ xfailed|tests \d+|# fail |# pass |All checks passed|Success: no issues|git rev-parse HEAD|db463383bd72cb75ac8ce4fbffd3fc71b1994f54', line)]
    summaries.append({'run': run, 'summary_lines': summary})
proof = {'source_head': head, 'pr': pr, 'normal_run_count': len(runs), 'normal_checks_passed': len(checks),
         'normal_runs': summaries}
(out / 'normal-ci-proof.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'source_head': head, 'checks_passed': len(checks), 'runs': runs}, indent=2))
for entry in summaries:
    for line in entry['summary_lines']:
        if re.search(r'\d+ passed|# fail |# pass |Success: no issues', line):
            print(line)
