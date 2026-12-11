set -u
export HERMES_HOME=/opt/data
echo "### $(python -V 2>&1), $(hermes --version 2>&1 | head -1)"
echo "### 1. unit tests"
cp -r /plugin /tmp/ut && cd /tmp/ut && PYTHONPATH=/tmp/ut:/opt/hermes python -m pytest -q -p no:cacheprovider tests 2>&1 | tail -12; cd /
echo "### 2. validate"
hermes plugins validate /plugin --install-deps 2>&1 | tail -30
echo "### 3. doctor"
hermes plugins doctor /plugin --ci 2>&1 | tail -30
echo "### 4. install + enable"
hermes plugins install file:///plugin --no-enable 2>&1 | tail -12 || true
hermes plugins enable browser-clearcote 2>&1 | tail -6
hermes plugins list 2>&1 | grep -i -E "clearcote" | head -5
python -c "import clearcote,importlib.metadata as m;print('clearcote SDK in hermes venv:',m.version('clearcote'))" 2>&1 | tail -1
printf 'browser:\n  cloud_provider: clearcote\n' >> $HERMES_HOME/config.yaml
echo "### 5. end to end through browser_exec"
cd /opt/hermes && timeout 900 python /test/e2e.py 2>&1 | grep -v "^clearcote: note" | tail -70
echo "### 6. leftover browser processes"
ps -eo pid,args | grep -i -E "clearcote|chrom" | grep -v grep | cut -c1-150 || true
echo "### done"
