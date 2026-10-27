# Parte 4

## 2

### No faults
### Latency, more load

```
 :stats {:valid? true,
         :count 961,
         :ok-count 725,
         :fail-count 236,
         :info-count 0,
         :by-f {:cas {:valid? true,
                      :count 298,
                      :ok-count 62,
                      :fail-count 236,
                      :info-count 0},
                :read {:valid? true,
                       :count 495,
                       :ok-count 495,
                       :fail-count 0,
                       :info-count 0},
                :write {:valid? true,
                        :count 168,
                        :ok-count 168,
                        :fail-count 0,
                        :info-count 0}

Veredict: Analysis invalid
```

### Primary/any server crashes

```
 :stats {:valid? true,
         :count 203,
         :ok-count 126,
         :fail-count 65,
         :info-count 12,
         :by-f {:cas {:valid? true,
                      :count 68,
                      :ok-count 9,
                      :fail-count 52,
                      :info-count 7},
                :read {:valid? true,
                       :count 100,
                       :ok-count 87,
                       :fail-count 13,
                       :info-count 0},
                :write {:valid? true,
                        :count 35,
                        :ok-count 30,
                        :fail-count 0,
                        :info-count 5}}},

Veredict: Everything looks good
```


```
 :stats {:valid? true,
         :count 204,
         :ok-count 113,
         :fail-count 78,
         :info-count 13,
         :by-f {:cas {:valid? true,
                      :count 88,
                      :ok-count 13,
                      :fail-count 65,
                      :info-count 10},
                :read {:valid? true,
                       :count 87,
                       :ok-count 74,
                       :fail-count 13,
                       :info-count 0},
                :write {:valid? true,
                        :count 29,
                        :ok-count 26,
                        :fail-count 0,
                        :info-count 3}}},

Veredict: Everything looks good
```

```
:stats {:valid? true,
         :count 193,
         :ok-count 121,
         :fail-count 60,
         :info-count 12,
         :by-f {:cas {:valid? true,
                      :count 62,
                      :ok-count 9,
                      :fail-count 44,
                      :info-count 9},
                :read {:valid? true,
                       :count 109,
                       :ok-count 93,
                       :fail-count 16,
                       :info-count 0},
                :write {:valid? true,
                        :count 22,
                        :ok-count 19,
                        :fail-count 0,
                        :info-count 3}}},

Veredict: Everything looks good
```

### Another server crashes

```
 :stats {:valid? true,
         :count 194,
         :ok-count 129,
         :fail-count 58,
         :info-count 7,
         :by-f {:cas {:valid? true,
                      :count 60,
                      :ok-count 4,
                      :fail-count 50,
                      :info-count 6},
                :read {:valid? true,
                       :count 107,
                       :ok-count 99,
                       :fail-count 8,
                       :info-count 0},
                :write {:valid? true,
                        :count 27,
                        :ok-count 26,
                        :fail-count 0,
                        :info-count 1}}},

Veredict: Everything looks good                        
```


```
:stats {:valid? true,
         :count 185,
         :ok-count 123,
         :fail-count 54,
         :info-count 8,
         :by-f {:cas {:valid? true,
                      :count 70,
                      :ok-count 14,
                      :fail-count 50,
                      :info-count 6},
                :read {:valid? true,
                       :count 80,
                       :ok-count 76,
                       :fail-count 4,
                       :info-count 0},
                :write {:valid? true,
                        :count 35,
                        :ok-count 33,
                        :fail-count 0,
                        :info-count 2}}},

Veredict: Everything looks good
```

```
 :stats {:valid? true,
         :count 204,
         :ok-count 144,
         :fail-count 52,
         :info-count 8,
         :by-f {:cas {:valid? true,
                      :count 62,
                      :ok-count 12,
                      :fail-count 42,
                      :info-count 8},
                :read {:valid? true,
                       :count 105,
                       :ok-count 95,
                       :fail-count 10,
                       :info-count 0},
                :write {:valid? true,
                        :count 37,
                        :ok-count 37,
                        :fail-count 0,
                        :info-count 0}}},

Veredict: Everything looks good
```

### Network partitions


```
 :stats {:valid? true,
         :count 204,
         :ok-count 144,
         :fail-count 60,
         :info-count 0,
         :by-f {:cas {:valid? true,
                      :count 74,
                      :ok-count 17,
                      :fail-count 57,
                      :info-count 0},
                :read {:valid? true,
                       :count 97,
                       :ok-count 94,
                       :fail-count 3,
                       :info-count 0},
                :write {:valid? true,
                        :count 33,
                        :ok-count 33,
                        :fail-count 0,
                        :info-count 0}}},

Veredict: Analysis invalid
```


## 3 

**Previsão inicial**: _Latency, more load: Mais reads com valores errados._


Atualização: As falhas nos reads aumentam simplesmente porque a latência
permite o atraso da operação de read em relação à operação de write, lendo uma
chave que não existe. Estes casos acontecem, apesar de em quantidades
despresíveis.
Já as operações de CAS apresentam mais falhas, dado que a operação de leitura
atómica do valor na chave, por vezes, é efetuada antes ou depois de uma escrita
para a mesma chave. Isto altera o valor previsto levando a um aumento do número
de falhas na operação de CAS.
