"""
parse_results.py  -  Doc ket qua benchmark k6 va in bao cao
python benchmark\parse_results.py 
------------------------------------------------------------------------
Ho tro 2 dinh dang file dau ra cua k6:

  1. JSONL streaming  (--out json=<file>):
     Moi dong la 1 JSON object {"type":..., "metric":..., "data":...}

  2. JSON summary (tu handleSummary() trong k6 script):
     1 JSON object lon { "metrics": { ... } }

Script tu dong nhan dang dinh dang va xu ly dung cach.
------------------------------------------------------------------------
"""

import os
import json
import glob
from collections import defaultdict


# -- Nhan dang dinh dang file -----------------------------------------

def detect_format(path):
    """Phan biet JSONL streaming va JSON summary."""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            first = f.readline().strip()
        try:
            obj = json.loads(first)
            if 'type' in obj and 'metric' in obj:
                return 'jsonl'
        except Exception:
            pass
        # Neu dong dau khong phai la 1 object JSON hoan chinh (vi du chi co '{' do pretty-print),
        # hoac khong chua 'type' va 'metric', thi day la file JSON summary thong thuong.
        return 'summary'
    except Exception:
        pass
    return 'unknown'




# -- Doc JSON Summary ------------------------------------------------

def parse_summary(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


# -- Trich xuat chi so -----------------------------------------------

def extract_metrics(data):
    try:
        m = data['metrics']

        throughput = m.get('iterations', {}).get('values', {}).get('rate', 0)
        error_rate = m.get('error_rate', {}).get('values', {}).get('rate', 0) * 100

        # Uu tien sub-metric cua optimize endpoint
        opt_key = 'http_req_duration{endpoint:optimize}'
        api = m[opt_key] if opt_key in m else m.get('http_req_duration', {})
        av  = api.get('values', {})

        sv = m.get('solver_time_ms', {}).get('values', {})
        sample_n = int(sv.get('count', 0)) if 'count' in sv else None

        return {
            'throughput': throughput,
            'error_rate': error_rate,
            'resp_avg':   av.get('avg', 0),
            'resp_p50':   av.get('med', 0),
            'resp_p90':   av.get('p(90)', 0),
            'resp_p95':   av.get('p(95)', 0),
            'solver_avg': sv.get('avg', 0),
            'solver_p95': sv.get('p(95)', 0),
            'sample_n':   sample_n,
        }
    except (KeyError, TypeError) as e:
        print('  [WARN] Khong trich xuat duoc metrics: ' + str(e))
        return None


# -- Helpers ---------------------------------------------------------

def get_latest_file(pattern):
    files = [f for f in glob.glob(pattern) if not f.endswith('.log')]
    return max(files, key=os.path.getctime) if files else None


def parse_file(path):
    if not path or not os.path.exists(path):
        return None
    fmt = detect_format(path)
    try:
        if fmt == 'summary':
            data = parse_summary(path)
        else:
            print('  [WARN] Khong nhan dang dinh dang: ' + path)
            return None
        return extract_metrics(data)
    except Exception as e:
        print('  [ERROR] ' + path + ': ' + str(e))
        return None


# -- Main ------------------------------------------------------------

def main():
    results_dir = os.path.join(os.path.dirname(__file__), 'results')
    scenarios   = ['small', 'medium', 'large']
    backends    = ['fastapi', 'quarkus']
    results     = defaultdict(dict)

    print('\nDang quet: ' + results_dir)
    for b in backends:
        for s in scenarios:
            latest = get_latest_file(os.path.join(results_dir, b + '_' + s + '_*.json'))
            if latest:
                print('  [' + b + '/' + s + '] ' + os.path.basename(latest))
                m = parse_file(latest)
                if m:
                    results[b][s] = m
            else:
                print('  [' + b + '/' + s + '] Khong co file ket qua.')

    W = 72
    sep = '=' * W
    print('\n' + sep)
    print('  BAO CAO KET QUA BENCHMARK'.center(W))
    print(sep)

    # Bang 5.1: Throughput & Error Rate
    print('\n--- BANG 5.1: THROUGHPUT VA ERROR RATE ---')
    hdr = '{:<12} | {:<10} | {:<10} | {:<8} | {}'.format('Kich ban', 'Backend', 'req/s', 'Error%', 'n (mau)')
    print(hdr)
    print('-' * 55)
    for s in scenarios:
        for b in backends:
            if s in results[b]:
                m = results[b][s]
                n = str(m['sample_n']) if m['sample_n'] else 'N/A'
                print('{:<12} | {:<10} | {:<10.4f} | {:<8.2f} | {}'.format(s, b, m['throughput'], m['error_rate'], n))

    # Bang 5.2: Response Time HTTP End-to-End
    print('\n--- BANG 5.2: THOI GIAN HTTP END-TO-END (ms) ---')
    print('{:<12} | {:<10} | {:<10} | {:<10} | {:<10} | {:<10}'.format('Kich ban', 'Backend', 'Avg', 'p50', 'p90', 'p95'))
    print('-' * 68)
    for s in scenarios:
        for b in backends:
            if s in results[b]:
                m = results[b][s]
                print('{:<12} | {:<10} | {:<10.1f} | {:<10.1f} | {:<10.1f} | {:<10.1f}'.format(
                    s, b, m['resp_avg'], m['resp_p50'], m['resp_p90'], m['resp_p95']))

    # Bang 5.5: Solver Time
    print('\n--- BANG 5.5: THOI GIAN THUAT TOAN VRP – Solver Time (ms) ---')
    print('{:<12} | {:<14} | {:<14} | {:<14} | {:<14}'.format(
        'Kich ban', 'FastAPI avg', 'FastAPI p95', 'Quarkus avg', 'Quarkus p95'))
    print('-' * 72)
    for s in scenarios:
        fa = results['fastapi'].get(s, {})
        qu = results['quarkus'].get(s, {})
        print('{:<12} | {:<14.1f} | {:<14.1f} | {:<14.1f} | {:<14.1f}'.format(
            s,
            fa.get('solver_avg', 0), fa.get('solver_p95', 0),
            qu.get('solver_avg', 0), qu.get('solver_p95', 0)))

    print('\n' + sep + '\n')


if __name__ == '__main__':
    main()