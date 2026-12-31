set -eu
mkdir -p measured
cp -r ON/dist/data measured/
g++ -std=c++20 -I"$F/lib/database" -I"$F/lib/sqlite" -c measure.cpp -o measure.o
cd ON
python3 - <<'PY'
from pathlib import Path
import shlex, subprocess
args=shlex.split(Path('CMakeFiles/fujinet.dir/link.txt').read_text())
args=[a for a in args if not a.startswith('-Wl,--dependency-file=')]
args[args.index('-o')+1]='../measured/fujinet'
subprocess.run([args[0],'-Wl,--wrap=_ZN12TableRebuild6finishERK10SqlOutcome,--wrap=sqlite3_exec','../measure.o',*args[1:]],check=True)
PY
