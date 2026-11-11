# Parte 3


# 1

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