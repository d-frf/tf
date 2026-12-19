# Parte 2

## 1

```sh
:results {0 {:linearizable {
    :valid? true
    {:final-paths ()},
    :timeline {:valid? true},
    :valid? true}},
    {:failures []},
    :valid? true}

    
```


```sh
    0.340  n1       leader           term=1 log_length=1
    3.937  n1       leader           term=9 log_length=24
   10.432  n0       leader           term=17 log_length=64
   19.892  n0       leader           term=28 log_length=152

```

Foram realizadas 4 eleições, onde o n1 foi eleito do termo 1 a 8, onde no termo
9 foi eleito n1, novamente, até ao termo 16. No termo 17, n0 ganha a eleição,
permanecendo o líder até ao termo 27, onde será eleito outra vez no termo
seguinte.
É notório que a execução foi linearizável, como tinhamos previsto, dado que não
seria previsível que houvesse quebra de linearizabilidade quando apenas o líder
possui capacidade de adicionar entradas ao log e todos os seguidores acatam o
log do mesmo.


## 2

```sh
{:perf {:latency-graph {:valid? true},
        :rate-graph {:valid? true},
        :valid? true},
 :timeline {:valid? true},
 :exceptions {:valid? true},
 :stats {:valid? true,
         :count 184,
         :ok-count 77,
         :fail-count 99,
         :info-count 8,
         :by-f {:cas {:valid? true,
                      :count 61,
                      :ok-count 5,
                      :fail-count 51,
                      :info-count 5},
                :read {:valid? true,
                       :count 94,
                       :ok-count 53,
                       :fail-count 41,
                       :info-count 0},
                :write {:valid? true,
                        :count 29,
                        :ok-count 19,
                        :fail-count 7,
                        :info-count 3}}},
 :availability {:valid? true, :ok-fraction 0.41847825},
 :net {:all {:send-count 1830,
             :recv-count 1503,
             :msg-count 1830,
             :msgs-per-op 9.945652},
       :clients {:send-count 367, :recv-count 367, :msg-count 367},
       :servers {:send-count 1463,
                 :recv-count 1136,
                 :msg-count 1463,
                 :msgs-per-op 7.951087},
       :valid? true},
 :workload {:valid? true,
            :results {0 {:linearizable {:valid? true,
                                        :model #knossos.model.CASRegister{:value 0},
                                        :final-paths (),
                                        :configs ()},
                         :timeline {:valid? true},
                         :valid? true}},
            :failures []},
 :valid? true}


Everything looks good! ヽ(‘ー`)ノ
```

```sh
{:perf {:latency-graph {:valid? true},
        :rate-graph {:valid? true},
        :valid? true},
 :timeline {:valid? true},
 :exceptions {:valid? true},
 :stats {:valid? true,
         :count 193,
         :ok-count 108,
         :fail-count 84,
         :info-count 1,
         :by-f {:cas {:valid? true,
                      :count 67,
                      :ok-count 11,
                      :fail-count 55,
                      :info-count 1},
                :read {:valid? true,
                       :count 100,
                       :ok-count 77,
                       :fail-count 23,
                       :info-count 0},
                :write {:valid? true,
                        :count 26,
                        :ok-count 20,
                        :fail-count 6,
                        :info-count 0}}},
 :availability {:valid? true, :ok-fraction 0.5595855},
 :net {:all {:send-count 2084,
             :recv-count 1882,
             :msg-count 2084,
             :msgs-per-op 10.797928},
       :clients {:send-count 390, :recv-count 390, :msg-count 390},
       :servers {:send-count 1694,
                 :recv-count 1492,
                 :msg-count 1694,
                 :msgs-per-op 8.777202},
       :valid? true},
 :workload {:valid? true,
            :results {0 {:linearizable {:valid? true,
                                        :configs ({:model #knossos.model.CASRegister{:value 1},
                                                   :last-op {:process 2,
                                                             :type :ok,
                                                             :f :read,
                                                             :value 1,
                                                             :index 397,
                                                             :time 19955901593},
                                                   :pending [{:process 3,
                                                              :type :invoke,
                                                              :f :cas,
                                                              :value [0
                                                                      4],
                                                              :index 365,
                                                              :time 18409090307}]}),
                                        :final-paths ()},
                         :timeline {:valid? true},
                         :valid? true}},
            :failures []},
 :valid? true}


Everything looks good! ヽ(‘ー`)ノ
```


```sh
{:perf {:latency-graph {:valid? true},
        :rate-graph {:valid? true},
        :valid? true},
 :timeline {:valid? true},
 :exceptions {:valid? true},
 :stats {:valid? true,
         :count 173,
         :ok-count 84,
         :fail-count 77,
         :info-count 12,
         :by-f {:cas {:valid? true,
                      :count 63,
                      :ok-count 14,
                      :fail-count 37,
                      :info-count 12},
                :read {:valid? true,
                       :count 83,
                       :ok-count 52,
                       :fail-count 31,
                       :info-count 0},
                :write {:valid? true,
                        :count 27,
                        :ok-count 18,
                        :fail-count 9,
                        :info-count 0}}},
 :availability {:valid? true, :ok-fraction 0.48554912},
 :net {:all {:send-count 1897,
             :recv-count 1508,
             :msg-count 1897,
             :msgs-per-op 10.965318},
       :clients {:send-count 334, :recv-count 334, :msg-count 334},
       :servers {:send-count 1563,
                 :recv-count 1174,
                 :msg-count 1563,
                 :msgs-per-op 9.034682},
       :valid? true},
 :workload {:valid? true,
            :results {0 {:linearizable {:valid? true,
                                        :model #knossos.model.CASRegister{:value 4},
                                        :final-paths (),
                                        :configs ()},
                         :timeline {:valid? true},
                         :valid? true}},
            :failures []},
 :valid? true}


Everything looks good! ヽ(‘ー`)ノ
./timeline.py --event leader --event lost
    3.070  n1       leader           term=8 log_length=1
    8.431  n2       leader           term=20 log_length=1
    8.531  n0       lost             index=1 old=[8, ["read", 0, null, null]] new=[20, ["write", 0, 0, null]] commit_index=42
    8.531  n1       lost             index=1 old=[8, ["read", 0, null, null]] new=[20, ["write", 0, 0, null]] commit_index=42
   12.136  n1       leader           term=21 log_length=30
 
```

tempo
 3.070s  n1 eleito líder (term=8, log_length=1) -> escreve [8, read(0)] no slot 1; commit avança até 42
 ~part.  [partições :majorities-ring / :majority no histórico; n2 fica sem entradas do term=8]
 8.431s  n2 eleito líder (term=20, log_length=1) [NO_UPTODATE=1 aceita log atrasado]
 8.531s  n2 replica [20, write(0,0)] no slot 1 -> n0 e n1 fazem OVERWRITE/LOST (commit_index=42)
12.136s  n1 eleito líder (term=21, log_length=30) [converge para o log reescrito]


## 3 

```sh
./timeline.py --event leader --event lost
    0.341  n1       leader           term=1 log_length=1
    3.887  n1       leader           term=9 log_length=11
    9.267  n1       leader           term=16 log_length=30
   14.144  n0       leader           term=17 log_length=46
```

O nodo n0 foi eleito porque n1 foi separado. Quando volta n1, este respondeu a
uma leitura com um valor _stale_, que não teria sido aceite pela maioria,
levando a uma quebra de linearização.

A execução não é linearizável porque o líder passou a responder a partir do seu
estado local sem passar pelo log. Isto viola a regra de que as leituras, ao não
serem aceites pelo log/_quórum_, não é garantida a linearizabilidade porque permite
leituras de dados não atualizados apartir de um líder deposto, que neste caso
representa um líder que tenha sido isolado pela partição de rede.

Para garantir que um líder ainda possa responder, poderia-se registar o index
do commit atual, enviar uma ronda de _append\_entries_, e esperar pela
confirmação da maioria de que ainda é líder antes de aplicar até esse indíce
localmente.


## 4

### With fixed election timout

```sh
./timeline.py --event candidate
    0.272  n2       candidate        term=1
    0.272  n1       candidate        term=1
    0.284  n3       candidate        term=1
    0.575  n1       candidate        term=2
    0.575  n2       candidate        term=2
    2.444  n2       candidate        term=3
    2.749  n2       candidate        term=4
    3.052  n2       candidate        term=5
    3.263  n1       candidate        term=6
    3.815  n3       candidate        term=7
    3.816  n4       candidate        term=7
    4.119  n3       candidate        term=8
    4.120  n4       candidate        term=8
    4.421  n3       candidate        term=9
    4.424  n4       candidate        term=9
    4.724  n3       candidate        term=10
    5.028  n3       candidate        term=11
    5.030  n4       candidate        term=11
    5.240  n1       candidate        term=12
   10.580  n4       candidate        term=13
   10.581  n0       candidate        term=13
   10.633  n1       candidate        term=14
   10.882  n4       candidate        term=14
   10.883  n0       candidate        term=14
   11.186  n4       candidate        term=15
   11.186  n0       candidate        term=15
   11.241  n1       candidate        term=16
   11.489  n0       candidate        term=16
   11.792  n0       candidate        term=17
   11.850  n1       candidate        term=18
   16.436  n0       candidate        term=19
   16.739  n0       candidate        term=20
   17.042  n0       candidate        term=21
   17.345  n0       candidate        term=22
   17.647  n0       candidate        term=23
   17.950  n0       candidate        term=24
   18.252  n0       candidate        term=25
   18.555  n0       candidate        term=26
   18.859  n0       candidate        term=27
   19.163  n0       candidate        term=28
   19.466  n0       candidate        term=29
   19.770  n0       candidate        term=30
```

### Without fixed election timout
```sh
    0.374  n3       candidate        term=1
    0.533  n2       candidate        term=1
    0.989  n2       candidate        term=2
    1.444  n2       candidate        term=3
    1.849  n2       candidate        term=4
    2.303  n2       candidate        term=5
    2.758  n2       candidate        term=6
    3.264  n2       candidate        term=7
    3.618  n2       candidate        term=8
    3.726  n3       candidate        term=9
    8.568  n1       candidate        term=10
    8.569  n2       candidate        term=10
    8.653  n3       candidate        term=11
    8.973  n1       candidate        term=11
    9.326  n2       candidate        term=12
    9.416  n3       candidate        term=13
    9.629  n2       candidate        term=13
   10.184  n1       candidate        term=14
   10.184  n2       candidate        term=14
   10.283  n3       candidate        term=15
   15.297  n1       candidate        term=16
   15.802  n1       candidate        term=17
   16.407  n1       candidate        term=18
   16.913  n1       candidate        term=19
   17.470  n1       candidate        term=20
   17.875  n1       candidate        term=21
   18.431  n1       candidate        term=22
   18.887  n1       candidate        term=23
   19.391  n1       candidate        term=24
   19.947  n1       candidate        term=25
```

Não é um problema de _safety_, já que o Raft continua a exigir uma maioria de
votos por termo e as restrições de eleição/log, pelo que não deixa de garantir
que não há dois líderes válidos a fazerem _commit_ de entradas conflituosas no
mesmo termo.

Portanto, o problema de _liveness_ deve-se ao facto da aleatoriedade dos
_timouts_ evitar _split votes_ e _livelock_, garantindo que o _cluster_
consegue progredir e eleger um líder. Quando todos os nodos usam o mesmo
_timout_, tendem a exprirar em simultâneo e a gerar mais candidaturas
concurrentes no mesmo termo.

Comparando ao Lab 3 - Part 3(a), a execução corrobora a teoria de que a
aleatoriedade do _timeout_ não é precisa para o algoritmo estar correto, mas
garante que, na prática, um líder é eleito rapidamente.