"""Deterministic educational mathematics. No external systems are accessed."""
import math
import statistics
from collections import Counter, deque

WEIGHTS = dict(severity=.30, confidence=.25, asset=.20, frequency=.15, impact=.10)


def risk_score(**factors):
    if set(factors) != set(WEIGHTS):
        raise ValueError('Exactly severity, confidence, asset, frequency and impact are required')
    if any(isinstance(v, bool) or not isinstance(v, (float, int)) or not math.isfinite(v) or not 0 <= v <= 1 for v in factors.values()):
        raise ValueError('Risk factors must be finite numbers between zero and one')
    parts = {k: round(100 * WEIGHTS[k] * factors[k], 4) for k in WEIGHTS}
    score = round(sum(parts.values()), 2)
    return dict(score=score, classification='Critical' if score >= 80 else 'High' if score >= 60 else 'Medium' if score >= 30 else 'Low', contributions=parts, factors=factors, limitation='Project-defined heuristic; not a calibrated probability')


def metrics(actual, predicted):
    if len(actual) != len(predicted) or any(x not in (0, 1) for x in list(actual) + list(predicted)):
        raise ValueError('Equal-length binary labels required')
    tp = sum(a == p == 1 for a, p in zip(actual, predicted))
    tn = sum(a == p == 0 for a, p in zip(actual, predicted))
    fp = sum(a == 0 and p == 1 for a, p in zip(actual, predicted))
    fn = sum(a == 1 and p == 0 for a, p in zip(actual, predicted))
    div = lambda a, b: a / b if b else 0.0
    precision, recall = div(tp, tp + fp), div(tp, tp + fn)
    return dict(tp=tp, tn=tn, fp=fp, fn=fn, precision=precision, recall=recall, f1=div(2*precision*recall, precision+recall), accuracy=div(tp+tn, len(actual)), false_positive_rate=div(fp, fp+tn))


def analyze(values):
    values = list(values)
    if not values or any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in values):
        raise ValueError('A nonempty sequence of finite numbers is required')
    mean, std = statistics.mean(values), statistics.pstdev(values)
    ordered = sorted(values)
    q1, q3 = ordered[(len(ordered)-1)//4], ordered[3*(len(ordered)-1)//4]
    z = [(x-mean)/std if std else 0 for x in values]
    ewma = values[0]
    for x in values[1:]:
        ewma = .3*x + .7*ewma
    return dict(mean=mean, median=statistics.median(values), variance=std*std, standard_deviation=std, minimum=min(values), maximum=max(values), z_scores=z, anomalies=[i for i, v in enumerate(z) if abs(v) >= 3], iqr_outliers=[i for i, v in enumerate(values) if v < q1-1.5*(q3-q1) or v > q3+1.5*(q3-q1)], ewma=ewma, forecast=dict(estimate=ewma, lower=max(0, ewma-1.96*std), upper=ewma+1.96*std, limitation='Educational EWMA with descriptive spread, not a validated prediction interval'))


def graph_analysis(edges, start=None):
    graph = {}
    for a, b in edges:
        graph.setdefault(a, set()).add(b)
        graph.setdefault(b, set()).add(a)
    def walk(root, depth=False):
        seen, todo = [], deque([root])
        while todo:
            n = todo.pop() if depth else todo.popleft()
            if n in seen:
                continue
            seen.append(n)
            todo.extend(sorted(graph.get(n, [])))
        return seen
    components, remaining = [], set(graph)
    while remaining:
        comp = walk(min(remaining))
        components.append(comp)
        remaining -= set(comp)
    return dict(nodes=sorted(graph), edges=[list(e) for e in edges], components=components, bfs=walk(start) if start in graph else [], dfs=walk(start, True) if start in graph else [], degree_centrality={k: len(v)/max(1, len(graph)-1) for k, v in graph.items()})


def retrieve(query, documents, limit=4):
    def tokens(s):
        return Counter(s.lower().split())
    q = tokens(query)
    scored = []
    for doc in documents:
        v = tokens(doc['title']+' '+doc['body'])
        denominator = math.sqrt(sum(x*x for x in q.values()) * sum(x*x for x in v.values()))
        score = sum(x*v[t] for t, x in q.items()) / denominator if denominator else 0
        if score > 0:
            scored.append(dict(id=doc['id'], title=doc['title'], score=round(score, 4), excerpt=doc['body'][:900]))
    return sorted(scored, key=lambda x: -x['score'])[:limit]
