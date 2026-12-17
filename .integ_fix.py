import subprocess, sys
d = sys.argv[1]
br = subprocess.run(['git', '-C', d, 'show', 'c4830541c7d92f5aa598cfe86d74d1f9f5fa464a:STATUS.md'], capture_output=True, text=True).stdout
mn = subprocess.run(['git', '-C', d, 'show', 'origin/main:STATUS.md'], capture_output=True, text=True).stdout
rows = [l for l in br.splitlines() if l.startswith('| 2026-12-1') and 'on `claude/project-thread-kcj243`' in l]
i = mn.index('## Change log'); j = mn.index('|---|---|\n', i) + len('|---|---|\n')
open(d + '/STATUS.md', 'w').write(mn[:j] + '\n'.join(rows) + '\n' + mn[j:])
print(len(rows), 'rows')
