# Parte 1

## 1

Quando o _quorum_ discorda, deve ser considerada a resposta que é devolvida em 
maior frequência, dentro da discordância da minoria. Em caso de empate, deve
ser considerada o maior valor do identificador dos servidores.


## 2 
Configuration(Qr , Qw )Scenario
ROWA (1, 3) No faults
Majority (2, 2) Latency, more load
Non-intersecting (1, 2) A server crashes

Network partitions


**Pressupostos:** N = 3 servidores; `n1` crasha aos 5 s; a partição isola um servidor dos outros dois. Desenho sem versões (cada servidor guarda só o valor).

### ROWA (Qr, Qw) = (1, 3)

| Cenário | Linearizável? | Completam? | Justificação |
|---|---|---|---|
| Sem falhas | Sim (com pouca concorrência) | Sim | Uma escrita só conclui quando os 3 servidores a têm, por isso qualquer leitura seguinte vê-a. |

### Maioria (Qr, Qw) = (2, 2)

| Cenário | Linearizável? | Completam? | Justificação |
|---|---|---|---|
| Latência + carga | **Não** (provável) | Sim | Mais concorrência significa mais leituras com 1 novo vs 1 antigo, e mais escritas concorrentes a divergir. |

### Não intersectante (Qr, Qw) = (1, 2)

| Cenário | Linearizável? | Completam? | Justificação |
|---|---|---|---|
| Crash | **Não** | Sim | Qw = 2 ainda é possível com 2 vivos e Qr = 1 também, mas continuam a existir leituras antigas. |
| Partição | **Não** | Leituras sim, escritas só no lado maior | O servidor isolado responde a leituras sozinho (valor antigo) e não consegue concluir escritas. |

### Resumo

- (1,2) falha sempre por não haver intersecção, apesar de com o crash de um dos
    servidores, o modelo transforma-se num ROWA, uma permutação de quorums
    linearizável
- ROWA é seguro mas perde disponibilidade de escrita.
- Maioria é o único que mantém disponibilidade e (em teoria) intersecção.
- Como o desenho não tem versões nem ordem total das escritas, só vale a pena
    prever "Sim" nos casos de pouca concorrência.


## Which choice of the design is to blame: what the servers store, or what the reader returns?

A run escolhida é sobre o cenário de alta latência e taxa de pedidos, afeta à
configuração de não interseção dos _quorums_. A nossa run não é linearizável
porque, com o aumento da taxa de pedidos, é mais evidente que o _quorum_ (com
um elemento) não apresenta os valores escritos.
No nosso caso, o problema vem do que o leitor leitor, e não do que o servidor guarda. 
Também, alterar alguma coisa do que o servidor armazena não será solução.