# Parte 3

#### (a) Teste apenas nas chaves lidas por r (ignora conflitos de escrita)
Como o teste não deteta duas transações concorrentes que escrevem na mesma chave (por exemplo, dois append x sem ler x), ambas passam na certificação e uma sobrescreve o valor completo da outra (porque db.execute devolve a lista inteira nova):

- **lost-update**: um append é perdido quando a segunda transação instala a sua lista calculada sobre o estado antigo, apagando o elemento inserido pela primeira.
- **incompatible-order**: se uma leitura observar x = [1, 2] e outra observar x = [1, 3] (listas que não são prefixos uma da outra).
- Podem também aparecer ciclos G0 / G1c / G2 em consequência de escritas concorrentes sem ordem consistente.

---

#### (b) Teste apenas nas chaves escritas (Snapshot Isolation)
Como conflitos escrita–escrita (ww) são detetados e abortados, não ocorrem lost-update nem incompatible-order. No entanto, o teste ignora conflitos leitura–escrita (rw, anti-dependencies):

- **G2**: é a anomalia clássica esperada (write skew). Por exemplo, com 
  T1 = [r x, append y 1] e T2 = [r y, append x 2] concorrentes, os write sets
  ({y} e {x}) são disjuntos, logo ambas fazem commit, criando o ciclo 

  `T1 --rw--> T2 --rw--> T1`.

- **G-single (possível)**: se existir um ciclo que combine uma aresta rw com arestas ww/wr.



---
---

Porque é que (b) nunca perde um append?

Para perder um append numa chave k, duas transações concorrentes teriam de escrever em k (com a segunda a executar sobre um snapshot anterior ao commit da primeira) e ambas fazerem commit, sobrescrevendo a lista da primeira.

No modo (b) (Snapshot Isolation), o teste write_keys & w_j verifica todos os conflitos escrita–escrita no intervalo (snapshot, index). Assim, se duas transações concorrentes escreverem na mesma chave k, a segunda é sempre abortada. Logo, toda a escrita em k que faz commit foi calculada sobre a versão committed mais recente de k, e nenhum append se perde.


Anomaly explanation: G0-realtime #0 (under CERT_MODE=reads)In this run (:valid? false, anomalies :G-single-item-realtime and :G0-realtime), the G0-realtime #0 cycle involves three committed transactions on key 10:   T3 (history :index 96, process 5, :ok, completed at time 4302609715): [[:append 10 9]]   T1 (history :index 99, process 0, :ok, invoked at time 4474092522, completed at time 4551389283): [[:append 10 11] [:r 5 nil] [:append 7 12] [:append 10 12]]   T2 (history :index 102, process 2, :ok, completed at time 4604080953): [[:append 10 13] [:r 10 [1 2 3 4 5 6 7 8 10 11 12 13]]]   Why the cycle happensReal-time edge (T3 -> T1): T3 finished at index 96 (0.171s before T1 was invoked at index 98), so T3 must precede T1 in real time.   Write–write edge (T1 -> T2): T2 appended 13 to key 10 after T1 appended 12.   Write–write contradiction (T2 -> T3): T3's [:append 10 9] is ordered after T2's append of 13 on key 10, closing the cycle T1 -> T2 -> T3 -> T1.   Role of CERT_MODE=reads and what the traces don't showUnder CERT_MODE=reads, certify only checks reads & w_j and skips write_keys & w_j. Because T3 ([[:append 10 9]]) has an empty read set, a concurrent or stale-snapshot append on key 10 is not flagged as a write–write conflict by CERT_MODE=reads, allowing full-list db.install replacements to reorder/clobber appends on key 10. (Note: the pasted results.edn and G0-realtime.txt snippets do not include the trace('certify', ...) log lines themselves, so the exact Raft log indices i, snapshot, and per-index decision values must be pulled from your server trace output for those transactions.)   Why (b) (CERT_MODE=writes) never loses an appendIn this workload, db.execute computes full replacement values ([[k, new_list], ...]) from the delegate's snapshot, and db.install overwrites self.data[k] = v rather than merging deltas. Under CERT_MODE=writes (snapshot isolation), certify checks write_keys & w_j against every committed entry j in (snapshot, index):   Any two transactions that both append to the same key k share k in their write sets.   Whichever reaches certification second sees the write–write intersection and aborts (code=30), preventing it from installing a replacement list that would overwrite the earlier committed append.   (It still permits write skew / G2 or G-single cycles when transactions read conflicting keys without overlapping write sets.)   