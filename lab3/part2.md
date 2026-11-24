# Part 2

## 1
Corremos `part1_rule.py` com `--latency 50 --rate 50` três vezes; a corrida
store/lin-kv/20261124T094839.143Z deu `lin=NO` na chave 0.

Com `grep -n "put_refuse\|stored=true" logs/part2_i1_key0.log` vemos que, nas
linhas 139–148, os três servidores recusam o put de [6,"n2"] porque já
tinham concedido o lock a [7,"n1"]. Na linha 153, o n1 (com o ballot [7,"n1"])
faz o put em si próprio e guarda o valor 2 com a versão [1,"n1"]. Mas, nas
linhas 160 e 162, o mesmo put é recusado pelo n0 e pelo n2, que entretanto
já tinham concedido o lock a ballots maiores ([8,"n0"] e [8,"n2"]).

O put foi assim recusado por uma maioria (2 de 3): o coordenador n1 respondeu
ao cliente com erro 11 (fail, linha 174), ou seja, a escrita de 2 não
aconteceu (a outra escrita de 2, do n2, também falhou, linha 157). No entanto,
o valor 2 ficou guardado no n1.

Operações envolvidas:
- A leitura da linha 166 (p0, 1.182 s) devolve 2: o n0 recebeu as respostas
  [null, [0,""]] e [2, [1,"n1"]] e escolheu a de versão mais alta. Isto não é
  linearizável porque nenhuma escrita de 2 aconteceu, mas o seu valor é
  observado.
- A seguir, as leituras alternam entre 2 (linhas 172, 196, 204) e "does not
  exist" (linhas 175, 188, 211), consoante o quórum de leitura inclua ou não
  o n1: um valor que aparece e desaparece também não é linearizável.

## 2

## 2

**2.1** Na corrida que encontrámos (com `part1_rule.py`), quem decidiu o valor guardado foi a versão. O ballot só servia para aceitar ou recusar o put (`body.ballot >= promised[key]`). Depois de o put ser aceite, era a comparação de versões que decidia se o valor ficava guardado (`stored = body.version > kv.get(...)[1]`). Foi assim que o n1 guardou o valor 2 com a versão [1,"n1"] (linha 153), apesar de esse put ter sido recusado pela maioria. Esse valor contaminou também as rondas seguintes: o put seguinte do n2, com o ballot [8,"n2"] (linhas 191–199), já leva a versão [2,"n2"], calculada a partir do 2 que leu no n1. Além disso, um put posterior com um ballot maior mas com uma versão menor ou igual, por exemplo [1,"n0"] < [1,"n1"], seria ignorado no n1, que ficaria com o 2. Quem deveria decidir é o ballot. A versão é calculada pelo coordenador a partir do que leu, e pode vir de um valor que nunca foi escolhido, como aconteceu com o 2. O ballot ordena as rondas do lock. É isto que fazemos em `cas_paxos.py`: um servidor aceita um `accept` se o seu ballot for maior ou igual ao que prometeu (`body.ballot >= acc['promised']`), e nesse caso substitui sempre o valor, guardando com ele o ballot com que o aceitou (`accepted_ballot`). Como só aceita ballots maiores ou iguais ao prometido, cada `accept` aceite pertence a uma ronda mais recente do que a do valor que o servidor já tinha. A versão continua a ser calculada (a versão adotada + 1) e é guardada junto do valor, mas já não decide nada.

**2.2** Só os servidores que concederam o lock ao coordenador lhe podem dizer qual é o valor mais recente, e fazem-no na própria resposta ao pedido de lock. Em `cas_paxos.py`, o pedido de lock é a mensagem `prepare(ballot)`. Um servidor que a concede (`granted=True`) promete não aceitar nada com um ballot menor e responde com `prepare_ok`, que leva o último valor que aceitou (`value`, `version`) e o ballot com que o aceitou (`accepted_ballot`). O coordenador espera por um quórum de promessas e continua a partir do valor com o maior `accepted_ballot` entre elas (`max(granted_replies, key=lambda r: r.accepted_ballot)`), registando-o no trace `continue`. Deixou de haver uma leitura separada com `get`. Ler de servidores que não concederam o lock corre mal porque esses servidores não prometeram nada ao coordenador, por isso podem aceitar um put de um ballot mais antigo depois de lhe terem respondido à leitura. No diagrama, o coordenador C2 obtém o lock com o ballot b2 no n0 e no n1, mas lê do n2 e do n1, e ambos lhe devolvem o valor antigo. Entretanto, o put v1 de um coordenador anterior C1, com o ballot b1 < b2, foi aceite no n0 antes de este prometer b2. Foi aceite também no n2 depois de este ter respondido à leitura de C2, porque o n2 nunca prometeu b2. O valor v1 foi assim aceite por 2 de 3 servidores, ficou escolhido, e C1 respondeu ok ao cliente. Mas C2 continua a partir do valor antigo e escreve por cima, perdendo uma escrita que o cliente viu confirmada. Com `prepare_ok`, o n0 teria enviado v1 com o ballot b1 na sua promessa, e C2 teria continuado a partir de v1. A regra funciona porque o quórum das promessas interseta sempre o quórum que aceitou qualquer valor escolhido.

**2.3** Uma leitura pode ver um valor que foi aceite só numa minoria de servidores, por pertencer a um `accept` ainda a meio ou abandonado por um coordenador que perdeu o lock. O mesmo acontece com um cas que falha (erro 20 ou 22), porque também reporta o valor que viu. Foi o que aconteceu na corrida da 2.1: a leitura da linha 166 devolveu o 2, que só existia no n1, e as leituras seguintes alternaram entre 2 e "does not exist" (linhas 175, 188 e 211), conforme o quórum incluísse ou não o n1. É a mesma inversão do Lab 2, Parte 3. Por isso, antes de responder, o leitor tem de garantir que o valor que vai devolver está escolhido. Para isso, faz a fase 1 como qualquer outra operação: envia `prepare` com um ballot novo e adota o valor com o maior `accepted_ballot` entre as promessas. Depois envia `accept` desse mesmo valor com o seu ballot, e só responde ao cliente depois de uma maioria o ter aceitado. Se a maioria recusar, a leitura falha com o erro 11, o que é seguro porque uma leitura não altera nada. Assim, qualquer valor que um cliente observe já está numa maioria, e todas as rondas seguintes continuam a partir dele.

## 4
| Cenário | Corrida | lin | ok | fail | info | msgs/op | cas_ok | bad_keys |
|---|---|---|---|---|---|---|---|---|
| Sem falhas | 084349 | NO | 127 | 70 | 0 | 4.91 | 8 | 0 |
| | 084414 | yes | 136 | 61 | 0 | 5.12 | 11 | – |
| | 084438 | yes | 143 | 53 | 1 | 4.87 | 8 | – |
| | 084502 | NO | 140 | 53 | 0 | 4.91 | 8 | 0 |
| `MS_CRASH="n1@5"` | 084706 | yes | 133 | 59 | 8 | 3.94 | 16 | – |
| | 084730 | NO | 134 | 58 | 8 | 3.73 | 11 | 0 |
| | 084755 | NO | 128 | 63 | 6 | 3.67 | 9 | 0 |
| | 084819 | yes | 131 | 69 | 8 | 3.72 | 13 | – |
| `--nemesis partition` | 084844 | yes | 150 | 45 | 1 | 5.00 | 11 | – |
| | 084909 | yes | 125 | 60 | 7 | 3.70 | 10 | – |
| | 084933 | yes | 117 | 68 | 15 | 3.44 | 10 | – |
| | 084957 | yes | 116 | 65 | 12 | 3.69 | 10 | – |
| `--latency 50 --rate 50` | 084526 | NO | 182 | 216 | 32 | 4.73 | 0 | 0,1,2 |
| | 084551 | NO | 200 | 201 | 30 | 4.79 | 3 | 0,1 |
| | 084616 | NO | 195 | 211 | 31 | 4.72 | 1 | 0,1 |
| | 084641 | NO | 180 | 233 | 30 | 4.75 | 0 | 0,1 |

Opcional: Com o `cas_paxos.py` atual, o store não é linearizável mesmo sem falhas: 2 das 4
corridas sem falhas e 2 das 4 com crash dão `lin=NO`, sempre na chave 0, e as 4
com latência falham. Não pode, portanto, ser atribuído às falhas injetadas.
A causa provável é a leitura (e o cas que falha) responder com o valor adotado na
fase 1 sem o escrever de volta numa maioria (ver 2.3): um valor aceite só numa
minoria pode ser lido e depois deixar de ser visto. As 4 corridas com partição
dão `lin=yes`, mas isso não prova que o desenho esteja correto: o checker só
apanha uma violação se uma operação posterior a observar.
Com `--latency 50 --rate 50`, mais de metade das operações falham (fail ≈ 215
contra ok ≈ 189) e quase nenhum cas tem sucesso: os coordenadores tiram o lock
uns aos outros. É um problema de progresso, tratado na Parte 3.