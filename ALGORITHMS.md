# Mathematics and explainability

## Configurable detection

For event time t, select matching fictional events for the same device in [t-window, t]. Apply the category and optional case-insensitive literal substring to actor plus JSON attributes. If count >= threshold, create/update a rule/device alert whose last_seen lies in the same window. Link each supporting event exactly once through a composite key. The alert's hit count equals its distinct linked evidence count. Disable affects new imports only. Historical alerts remain as evidence.

## Risk

R = 100 × (0.30S + 0.25C + 0.20A + 0.15F + 0.10I).

Finite inputs must be in [0,1]. A missing/extra factor is rejected. Contributions remain visible. Low <30, Medium <60, High <80, Critical >=80. Current detector uses severity/5 for S and I, confidence .9 as a fixed rule heuristic, device criticality for A, and min(1,count/(2×threshold)) for F. The .9 is a project assumption, not measured model confidence. This score is not an industry standard or validated probability.

## Statistics and forecasting

Mean = sum(x)/n. Population variance = sum((x-mean)^2)/n. Population standard deviation is its square root. Z=(x-mean)/sd, or zero for a zero-variance series. Flag |Z| >=3. IQR uses sorted index quartiles and 1.5×IQR fences. These quartiles differ from interpolated percentile methods.

EWMA begins at the first value and updates as .3×x + .7×previous. The displayed band is EWMA ±1.96 population standard deviations, clipped to nonnegative lower bound. It is descriptive spread, not a validated forecast confidence interval. Current values are per-device aggregate counts, not held-out time-series forecasts.

## Graphs and retrieval

Undirected edges link fictional devices to their group nodes. BFS uses a FIFO deque. DFS uses a LIFO stack. Connected components repeat traversal from remaining nodes. Degree centrality divides node degree by max(1,n-1). This graph does not represent discovered communications.

Retrieval tokenizes lowercase whitespace-separated words, counts terms and ranks document chunks by cosine similarity. The assistant returns citations only from retrieved local document IDs and optional incident evidence IDs. Insufficient matching knowledge produces an explicit evidence gap. Imported text remains content and cannot become executable instructions.

## Evaluation formulas

Precision=TP/(TP+FP). Recall=TP/(TP+FN). F1=2PR/(P+R). Accuracy=(TP+TN)/N. False-positive rate=FP/(FP+TN). Zero denominators return zero. These functions are tested, but no held-out learning experiment or scientific detection accuracy result has been produced.
