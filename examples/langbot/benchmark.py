"""Compare paired checks on the same two public modules, with no downloads."""
import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CASES = json.loads((HERE / 'experiment.json').read_text())['cases']
PAYLOAD = json.dumps({k: spec['input'] for k, spec in CASES.items()}).encode()


def check(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def call(args, *, env=None, code=0, payload=b''):
    settings = dict(os.environ, PYTHONDONTWRITEBYTECODE='1',
                    PYTEST_DISABLE_PLUGIN_AUTOLOAD='1')
    settings.update(env or {})
    result = subprocess.run([sys.executable, '-B', *args], cwd=ROOT, env=settings,
                            input=payload, capture_output=True, timeout=60)
    text = result.stdout.decode()
    check(result.returncode == code, f'{args} exited {result.returncode}: '
          f'{text[-400:]} {result.stderr.decode(errors="replace")[-400:]}')
    return text


def pytest_pair(before, after):
    for old, path in [(True, before), (False, after)]:
        out = call(['-m', 'pytest', '-p', 'no:cacheprovider', '--tb=line', '-q',
                    str(HERE / 'reference_test.py')], env={'SUBJECT_ROOT': str(path)},
                   code=int(old))
        if old:
            check('1 failed, 1 passed, 1 skipped' in out and 'test_target' in out
                  and 'red，green，blue' in out and 'unexpected target result' not in out,
                  'unexpected pytest baseline')
        else:
            check('2 passed, 1 skipped' in out, 'unexpected pytest candidate')


def direct_pair(before, after):
    for old, path in [(True, before), (False, after)]:
        report = json.loads(call([str(HERE / 'driver.py'), '--subject', str(path)],
                                 payload=PAYLOAD))
        check(report.keys() == CASES.keys(), 'wrong case set')
        for name, record in report.items():
            spec = CASES[name]
            result = 'failure' if old and name == 'target' else 'expected'
            check(record['observed'] == spec[result], 'wrong direct result')
            events = ['fullwidth_comma' if name == 'target' else 'ascii_comma',
                      'form_fields_returned']
            check(record['events'] == events, 'wrong direct evidence')


def verify_pair(before, after):
    report = json.loads(call(['-m', 'runtwice', 'verify', str(HERE),
                              '--before', str(before), '--after', str(after), '--json']))
    check(report['ok'] and not report['errors'], 'verification failed')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--before', required=True, type=Path)
    p.add_argument('--after', required=True, type=Path)
    p.add_argument('--rounds', type=int, default=7)
    a = p.parse_args()
    if a.rounds < 1:
        p.error('rounds must be positive')
    subjects = a.before.resolve(), a.after.resolve()
    methods = [pytest_pair, direct_pair, verify_pair]
    samples = {fn.__name__: [] for fn in methods}
    for index in range(a.rounds + 1):
        first = index % len(methods)
        for fn in methods[first:] + methods[:first]:
            start = time.perf_counter()
            fn(*subjects)
            elapsed = time.perf_counter() - start
            if index:
                samples[fn.__name__].append(round(elapsed, 5))
    print(json.dumps({'seconds': samples, 'median': {
        k: statistics.median(v) for k, v in samples.items()}}, indent=2))


if __name__ == '__main__':
    main()
