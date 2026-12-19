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