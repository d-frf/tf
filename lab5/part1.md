# Parte 1

```
1. Read active.py (30 lines). Which node executes a transaction, when, and which node answers the client?
Predict, then check with one run without faults: is it strictly serializable?
```

A run é estritamente serializável, dado que a utilização da replicação ativa
garante as condições necessárias para que não exista quebra de 
linearizabilidade, isto é, a ordem dos eventos é garantida, acompanhada de um
estado inicial comum a todas as réplicas. 

Todos os nodos do grupo do Raft executam a transação, durante o commit segundo
a ordem do log, _i.e_ depois do nodo de contacto chamar `submit()` e o Raft 
fazer commit da entrada (`apply()` ou `db.install()` caso não haja entrada).
Para responder ao cliente, apenas o coordenador da transação. 


## 2. 

```
With NONDET=0.1, each replica aborts a transaction with probability 0.1, on its own (db.py says why a
real database may do so). Predict what clients will observe. Run, then pick one anomaly in results.edn:
which transaction, which node aborted it (./timeline.py --event abort), which reads observed
it, and from which node.
```

Dado que cada réplica avalia o estado da execução da transação 
independentemente, no mesmo index do Raft, o invariante do determinismo da replicação
ativa é quebrado. Ou seja, irão haver estados divergentes, onde um nodo lê um
valor abortado posteriormente, levando a que não seja mantido o mesmo estado
entre nodos. 

Aborted writer transaction: History :index 82 (process 5, :fail, [:abort "aborted"]), which attempted [[:r 10 nil] [:append 7 5]].

Which node aborted it: Not directly recorded in the pasted output. The timeline only lists abort events by Raft log index (e.g., index=5, index=11, …) and stops at index=190, so you’ll need to check your apply/submit logs for the Raft index corresponding to history :index 82 to see which node aborted it.

Reads that observed element 5:

History :index 83 (process 0, :ok): [:r 7 [2 3 4 5]].

History :index 209 (process 0, :ok): [:r 7 [2 3 4 5 6 7 8 9 10 11 12 14 15 16]].

History :index 211 (process 0, :ok): [:r 7 [2 3 4 5 6 7 8 9 10 11 12 14 15 16]].

From which node: Not present in results.edn or the timeline snippet (Elle only records client process IDs, not Raft node IDs n0/n1/n2). Check your harness/server logs for those client requests to map each process / index to its contact/reply node.


## 3.

```
On paper: name two other sources of non-determinism in a real database server. What would it have to give
up to execute deterministically?
```

Um ponto onde existe não determinismo em servidores de base de dados reais é
na utilização de pseudo-aleatoriedade, operações baseadas em wall-clock time,
e.g. NOW(), CURRENT_TIMESTAMP, etc. ou chamadas a serviços externos.

Uma segunda fonte de não determinismo são os scans desordenados, concorrência e
disposição física. Isto é, queries sem ORDER BY explícito, podem retornar
entradas ou escolher ordens diferentes entre réplicas. Outro exemplo seria a 
decisão de timout local levar à paragem de um processo que faz com que exista
resultados diferentes entre réplicas.

- Banir wall-clock, pseudo-aleatoriedade, sequencias e chamadas externas dentro
  de transações, podendo esses valores serem prć-computados ou capturados para
  os logs antes de replicar.

- Concorrência irrestrita e decisões locais de contenção: As réplicas não podem,
  de forma independente, selecionar vítimas de *deadlock*, descartar transações 
  devido a *timeouts* de bloqueios locais, nem permitir que o agendamento de 
  *threads* determine a intercalação de operações de leitura/escrita; os 
  mecanismos de bloqueio e agendamento devem ser determinísticos ou regidos por
  uma ordem de transações previamente acordada.
  
- Desempenho e paralelismo livre (concorrência): Teria de executar as transações
  de forma estritamente sequencial (uma única thread) ou usar protocolos de controlo de
  concorrência determinísticos complexos que coordenam previamente a ordem dos locks.

- Semântica das queries deve ser dependente da ordem ou sensível à disposição
  dos dados. Ou seja, como as consultas dependem de scans ou critérios de
  desempate devem impor uma ordem determínistica, e.g. com claúsulas ORDER_BY.

- Determinadas otimizações oportunistas/adaptativas: Alterações de planos
  baseadas em custos, amostragem dinâmica ou atalhos dependentes do *hardware*
  — que podem variar entre diferentes nós — devem ser fixadas ou registadas no
  *log*.

