# Parte 3


## 1

Devido à latência da rede e ao envio de mensagens a réplicas distintas, os
servidores receberam e processaram as gravações em ordens diferentes:

**Servidor n0**: Armazenou a versão 35 com o valor 4. Como recebeu diretamente a
gravação de p3 primeiro, atribuiu-lhe o identificador/versão 35 e aplicou-o
localmente.

**Servidor n2**: Armazenou a versão 36 com o valor 1. Como recebeu a gravação de p5
logo a seguir, atribuiu a versão 36 (com base no seu relógio/contador lógico 
local mais avançado) e persistiu o valor 1.

**Servidor n1**: Acabou por armazenar a versão 36 com o valor 1, pois recebeu a
atualização propagada pelo n2 cuja versão (36) se sobrepôs à versão 35 recebida
anteriormente ou concorrentemente de n0.


Para garantir que todos os nós convirjam autonomamente para a mesma versão sem
trocar mensagens extras, aplica-se a regra LWW (Last-Write-Wins) com desempate
determinístico (Total Ordering).
A regra funciona da seguinte forma:
1. **Ordenação por Timestamp / Versão**: Quando duas gravações concorrentes chegam a um nó, a 
réplica aceita sempre o valor com a versão/timestamp superior
($\text{Versão} = 36 > 35$).
2. **Critério de Desempate (Tie-breaker)**: Se duas
operações tiverem a mesma versão/timestamp, utiliza-se um identificador único e
totalmente ordenado para desempatar deterministicamente (por exemplo, comparar 
o ID do nó de origem ou o hash do valor: $\text{ID}_{n2} > \text{ID}_{n0}$).

Com essa regra aplicada uniformemente em cada réplica ao receber qualquer mensagem,
a versão 36 (valor 1) seria assumida deterministicamente por todos os 
servidores (n0, n1 e n2), eliminando a divergência e mantendo a consistência 
do quórum.


## 3
### No Faults
QR=1 QW=3 lin=YES ok=138 fail=79 info=0 msgs/op=5.124424
QR=3 QW=3 lin=YES ok=112 fail=69 info=0 msgs/op=5.2596684
QR=1 QW=5 lin=YES ok=122 fail=69 info=0 msgs/op=5.1937175

### Crash
QR=1 QW=3 lin=YES ok=127 fail=69 info=6 msgs/op=4.6039605
QR=3 QW=3 lin=YES ok=120 fail=64 info=6 msgs/op=4.7473683
QR=1 QW=5 lin=YES ok=106 fail=67 info=30 msgs/op=4.9261084

### Crash 2
QR=1 QW=3 lin=YES ok=115 fail=87 info=15 msgs/op=3.686636
QR=3 QW=3 lin=YES ok=112 fail=87 info=14 msgs/op=3.5492957
QR=1 QW=5 lin=YES ok=77 fail=65 info=35 msgs/op=3.661017

### Nemesis
QR=1 QW=3 lin=NO ok=117 fail=74 info=3 msgs/op=4.2010307
QR=3 QW=3 lin=YES ok=94 fail=96 info=9 msgs/op=3.9798994
QR=1 QW=5 lin=YES ok=114 fail=81 info=3 msgs/op=4.6666665

- O número de mensagens por operação ser semelhante em todas as execuções porque
o número de clusters é reduzido, _i.e._ o número de nodos contactados é
limitado a 5.
- Composição fixa da carga de trabalho: A carga de trabalho lin-kv gera uma proporção consistente entre leituras e gravações. Quer uma leitura envolva 1 nó ($R=1$) ou 3 nós ($R=3$), e uma gravação envolva 3 nós ($W=3$) ou 5 nós ($W=5$), o número de pedidos RPC e respostas por operação varia linearmente dentro de pequenas constantes inteiras.
- **Mitigação de falhas**: Quando os nós falham ou ocorrem partições, o número total de operações bem-sucedidas diminui, mas o padrão fundamental de troca de mensagens por operação ativa permanece estruturalmente semelhante.


Comparando com a parte 3, previmos que as operações ROWA não suportariam o
crash de servidores, dado que todos os 5 deveriam estar disponíveis para
escrita. No entanto, o crashar de um ou dois servidores não torna a execução
não linearizável, já que não existe servidores com dados desatualizados.

Para um _quorum_ de maioria (3,3), previmos que com N = 5 seria tolerável o
crash de até 2 servidores dado que 3 nodos se manteriam operacionais, o que
satisfaz o requisito de sobreposição dos _quorums_. Os resultados não
evidenciam o contrário, pois seria necessário testar com _quorums_ (4,4)
para a prova de que é verdade.


## 4
Sim, é possível
Como o quórum de escrita não foi concluído ($W=2$ não foi satisfeito), a atualização não foi propagada atomicamente para uma maioria. Leituras subsequentes que consultem diferentes combinações de quóruns de leitura ($R=2$) podem pegar conjuntos disjuntos de servidores — um incluindo o nó isolado que recebeu a escrita e outro não —, resultando em uma inversão temporal em que uma leitura vê o dado novo e uma leitura posterior vê o dado antigo.


## 5


```sh
    7.051  p3       invoke           write [0 1] -> n0
    7.054  n0       write            key=0 value=1 version=[11, "n0"]
    7.054  n0       slow_put         key=0 to="n1" delay=0.5
    7.054  n0       slow_put         key=0 to="n2" delay=0.5
    7.168  p2       invoke           read [0 nil] -> n2
    7.170  n2       read             key=0 replies=[[3, [10, "n0"]], [1, [11, "n0"]]]
    7.170  p2       ok               read [0 1]
```


No cenário de partições de rede, a configuração ROWA demonstrou uma execução
não linearizável.
Os motivos devem-se ao que foi representado anteriormente:
- A leitura de apenas 1 réplica implica a possibilidade de consumo de um nodo
    que detenha informação desatualizada.
- A escrita para todos os nodos implica que, a partição de rede isole o nodo de
    leitura, ou que as mensagens se atrasem na rede, sejam fatores que
    introduzam informação desatualizada no sistema.

Isto resulta na possibilidade de uma leitura atingir um nodo que foi atualizado
e outra leitura atingir um nodo desatualizado.