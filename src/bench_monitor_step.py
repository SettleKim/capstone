# -*- coding: utf-8 -*-
"""감시 런타임의 스텝 처리 비용 예시 측정 (SPR.MON.001, 아키텍처 설계서 결정 대기 D-4).

사용법: python src/bench_monitor_step.py      (numpy · scikit-learn 필요, 약 30초)
결과와 해석: docs/11_실측기록.txt 5절(2026-11-06)

재는 것: SDK 콜백이 불린 뒤 우리 코드가 하는 일 — 의도 범주 대응 · 특징 누적(모든 스텝),
판정 시점 스텝의 특징 산출 · 로지스틱 회귀 예측 · 기여도 · 판정 기록(SQLite 커밋),
종료 기록(궤적 JSONL 쓰기 + SQLite 커밋). 클래스 설계서의 동작을 흉내 낸 것이지 구현이 아니다 —
스텝 내용은 무작위로 만든 가짜이고, 사상표는 축약판이다. 비용의 자릿수를 보려는 것이다.
재지 않는 것: SDK 가 이벤트를 콜백에 넘기는 시간(PoC 1차 7~11ms), 실제 LLM 스텝 간격.
SQLite 는 WAL 모드에서 synchronous=FULL(파이썬 기본)과 NORMAL 을 둘 다 잰다 — 판정 스텝 비용의 대부분이 커밋이다.
"""
import json, os, random, sqlite3, statistics, sys, tempfile, time
import numpy as np
from sklearn.linear_model import LogisticRegression

random.seed(0); np.random.seed(0)
TOOLS = ['execute_bash'] * 5 + ['str_replace_editor'] * 4 + ['think']
VERBS = ['grep', 'find', 'ls', 'cat', 'python', 'pip', 'git', 'sed', 'pytest']
SEARCH = {'grep', 'find', 'ls', 'cat', 'head', 'tail', 'rg'}
EDITV = {'sed', 'patch'}
RULES = {'execute_bash': 'shell', 'str_replace_editor': 'edit', 'think': 'think'}


def make_step(i):
    tool = random.choice(TOOLS)
    if tool == 'execute_bash':
        args = {'command': f'cd /workspace/repo && {random.choice(VERBS)} ' + 'x' * random.randint(10, 120)}
    elif tool == 'str_replace_editor':
        args = {'command': random.choice(['view', 'str_replace', 'create']), 'path': '/workspace/repo/a.py',
                'old_str': 'y' * random.randint(0, 200), 'new_str': 'z' * random.randint(0, 200)}
    else:
        args = {'thought': 't' * random.randint(20, 300)}
    return {'step_id': f's{i}', 'tool_name': tool, 'args': args,
            'obs_len': random.randint(50, 8000), 'is_error': random.random() < 0.1}


def verb_of(cmd):
    parts = cmd.split('&&')[-1].split()
    return parts[0] if parts else ''


def categorize(st):
    cat = RULES.get(st['tool_name'], 'unclassified')
    if cat == 'shell':
        v = verb_of(st['args'].get('command', ''))
        return 'search' if v in SEARCH else 'edit' if v in EDITV else 'exec'
    if cat == 'edit' and st['args'].get('command') == 'view':
        return 'search'
    return cat


class State:
    def __init__(self):
        self.n = 0; self.cat = {}; self.err = 0; self.dup = 0; self.seen = set(); self.obs = 0; self.arg = 0; self.ids = set()


def update(s, st):                     # AgentMonitor.on_step 의 비판정 부분 + FeatureExtractor.update
    if st['step_id'] in s.ids:
        return False
    s.ids.add(st['step_id'])
    c = categorize(st)
    s.n += 1; s.cat[c] = s.cat.get(c, 0) + 1; s.err += st['is_error']
    key = st['tool_name'] + json.dumps(st['args'], sort_keys=True)
    if key in s.seen: s.dup += 1
    s.seen.add(key); s.obs += st['obs_len']; s.arg += len(json.dumps(st['args']))
    return True


def finalize(s):
    n = max(s.n, 1)
    return np.array([[sum(1 for k in ('search', 'exec', 'edit', 'think') if s.cat.get(k)),
                      s.cat.get('exec', 0) / n, s.cat.get('edit', 0) / n, s.dup / n, s.err / n, s.obs / n, s.arg / n]])


def main(n_sessions=1000, K=40, sync='FULL'):
    X = np.random.rand(5000, 7); y = (np.random.rand(5000) < 0.1).astype(int)
    model = LogisticRegression(max_iter=200).fit(X, y)
    d = tempfile.mkdtemp(prefix='awes_bench_')
    db = sqlite3.connect(os.path.join(d, 'awes.db'))
    db.execute('PRAGMA journal_mode=WAL'); db.execute(f'PRAGMA synchronous={sync}')
    db.execute('CREATE TABLE runs(run_id TEXT PRIMARY KEY, prob REAL, thr REAL, tp INT, top TEXT, result TEXT, exit TEXT, ended REAL, steps INT)')
    db.commit()
    normal, decide, end, cold = [], [], [], None
    for r in range(n_sessions):
        s = State(); steps = []
        for i in range(K + 20):
            st = make_step(i); steps.append(st)
            t0 = time.perf_counter_ns()
            update(s, st)
            if s.n == K:                    # 판정 시점: 특징 산출 → 예측 → 기여도 → 판정 → 기록
                fv = finalize(s)
                p = float(model.predict_proba(fv)[0, 1])
                contrib = sorted(zip(range(7), (model.coef_[0] * fv[0]).tolist()), key=lambda t: -abs(t[1]))[:3]
                res = 'STOP' if p >= 0.5 else 'CONTINUE'
                db.execute('INSERT INTO runs(run_id, prob, thr, tp, top, result) VALUES (?,?,?,?,?,?)',
                           (f'r{r}', p, 0.5, K, json.dumps(contrib), res))
                db.commit()
                ms = (time.perf_counter_ns() - t0) / 1e6
                if cold is None: cold = ms
                else: decide.append(ms)
            else:
                normal.append((time.perf_counter_ns() - t0) / 1e6)
        t0 = time.perf_counter_ns()             # 종료 기록: 궤적 JSONL + 실행 기록 갱신
        with open(os.path.join(d, f'r{r}.jsonl'), 'w', encoding='utf-8') as fh:
            for st in steps: fh.write(json.dumps(st) + '\n')
        db.execute('UPDATE runs SET exit=?, ended=?, steps=? WHERE run_id=?', ('submit', time.time(), len(steps), f'r{r}'))
        db.commit()
        end.append((time.perf_counter_ns() - t0) / 1e6)
    db.close()

    def q(a):
        a = sorted(a); return f'중앙값 {statistics.median(a):.3f} · p95 {a[int(len(a) * .95)]:.3f} · 최댓값 {a[-1]:.3f} ms'
    print(f'[synchronous={sync}] 세션 {n_sessions} × 스텝 {K + 20}')
    print('  일반 스텝(누적만)      ', q(normal))
    print('  판정 스텝(예측+기록)   ', q(decide), f'· 첫 판정(콜드) {cold:.2f} ms')
    print('  종료 기록(JSONL+커밋)  ', q(end))


if __name__ == '__main__':
    for sync in ('FULL', 'NORMAL'):
        main(sync=sync)
