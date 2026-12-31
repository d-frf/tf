# Parte 4 — Comparação (`active.py` vs `cert.py`)

## 1. Tabela de comparação

| Programa | Configuração | *Committed* (`ok`) | *Aborted* (`fail`) | `msgs/op` | Válido? | Anomalias | Run |
|---|---|---:|---:|---:|:---:|---|---|
| `active.py` | `--rate 10` | 200 | 3 | 9.02 | Sim | — | `20261231T103419.918Z` |
| `active.py` | `--rate 50` | 955 | 18 | 2.75 | Sim | — | `20261231T103445.327Z` |
| `active.py` | `--rate 10`, `NONDET=0.1` | 182 | 27 | 8.59 | **Não** | `G1a`, `dirty-update`, `incompatible-order`, `G0`, `G-single-item`, `G-single-item-realtime`, `cycle-search-timeout` | `20261231T103511.015Z` |
| `cert.py` | `--rate 10` | 159 | 34 | 9.19 | Sim | — | `20261231T103538.017Z` |
| `cert.py` | `--rate 50` | 503 | 439 | 2.81 | Sim | — | `20261231T103603.308Z` |
| `cert.py` | `--rate 10`, `NONDET=0.1` | 157 | 41 | 9.07 | Sim | — | `20261231T103628.821Z` |

## 2. Explicação das diferenças

- **Transações *committed* vs *aborted*:**
  - Em `active.py`, os abortos são quase nulos (`3/203 ≈ 1.5%` a `--rate 10` e `18/973 ≈ 1.8%` a `--rate 50`), porque cada transação só é executada depois de já estar ordenada no log — logo não há conflitos entre transações concorrentes (os poucos `fail` são apenas falhas de envio/eleição inicial).
  - Em `cert.py`, cada delegado executa a transação sobre o seu *snapshot* local antes de entrar no log. Se outra transação já tiver feito *commit* sobre uma chave lida ou escrita no intervalo `(snapshot, index)`, a certificação aborta-a (`code=30`). Por isso a taxa de aborto sobe bastante com a carga: de `34/193 ≈ 17.6%` a `--rate 10` para `439/942 ≈ 46.6%` a `--rate 50`.

- **Mensagens por operação (`msgs/op`):**
  - Ambos os protocolos têm praticamente o mesmo custo de mensagens (`~9.0–9.2 msgs/op` a `--rate 10` e `~2.75–2.81 msgs/op` a `--rate 50`), porque ambos replicam exatamente uma entrada no log Raft por transação.
  - A queda acentuada de `~9` para `~2.8 msgs/op` a `--rate 50` acontece porque o Raft agrupa mais entradas concorrentes no mesmo `AppendEntries` (*batching*) e os *heartbeats* periódicos são amortizados por um número muito maior de operações.

- **Validade com `NONDET=0.1`:**
  - `active.py` **falha** (`valid=NO`), produzindo anomalias graves como `G1a`, `dirty-update` e `incompatible-order`. Como cada réplica reexecuta a transação por conta própria, uma réplica pode abortá-la enquanto outra a executa e aplica — divergindo o estado entre nós.
  - `cert.py` **mantém-se válido** (`valid=yes`), porque apenas um nó (o delegado) executa a transação. Se abortar localmente, responde logo `code=14` ao cliente sem entrar no log; se tiver sucesso, envia o resultado para o log e todas as réplicas decidem de forma determinística usando o mesmo teste de certificação.

## 3. Quando escolher cada abordagem

| Critério | `active.py` (Replicação Ativa) | `cert.py` (Certificação / *Deferred Update*) |
|---|---|---|
| **Duração das transações** | **Curtas** (todas as réplicas reexecutam tudo em ordem) | **Longas / pesadas** (apenas o delegado executa; as outras só certificam e instalam) |
| **Taxa de conflitos** | **Frequentes** (não há abortos por conflito otimista) | **Raros** (com muitos conflitos, a taxa de aborto dispara — `46.6%` a `--rate 50`) |
| **Motor de BD** | **Exige execução determinística** | **Tolera execução não determinística** (basta um nó executar; a certificação no log é determinística) |
