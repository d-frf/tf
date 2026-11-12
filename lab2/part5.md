# Parte 5

## 1

Processos envolvidos:
p4 executa um CAS (0,(4,2)) e é efetuado com sucesso.
Durante o período que este cas é efetuado, temos um cas do processo p5,
que executa um CAS (0,(4,0)) mas é confirmado mais cedo do que a operação
de p4. _I.e._ o valor escrito foi 0, contudo o processo p4 escreve 2 na mesma,
sendo confirmado o sucesso. Isto traduz-se numa quebra de linearizabilidade, dado
que a operação de p4 efetuou uma alteração que não devia ter sido feita.

## 3

**O histórico é Linearizável?**
Não. A linearizabilidade exige que cada operação pareça tomar efeito num único instante de tempo real entre a sua invocação e a sua resposta. Como cas [0 [2 3]] já tinha terminado com sucesso no tempo 2936729668, o estado da chave era 3. As operações subsequentes cas [0 [4 4]] e cas [0 [4 2]] exigiam que o valor fosse 4. Terem ambas obtido sucesso logo a seguir a um valor 3 estabelecido é impossível sob uma linha temporal real sequencial estrita.
**O histórico é Sequencialmente Consistente?**
Não. A consistência sequencial exige a existência de uma ordem global total compatível com a ordem programática de cada processo. No historial, o processo p3 executa sequencialmente:cas [0 [2 3]] $\rightarrow$ Sucesso (o valor passa a ser 3).cas [0 [4 4]] $\rightarrow$ Sucesso (exigia que o valor fosse 4). Não existe nenhuma reordenação global válida das operações de todos os processos que permita a p3 ter sucesso na sua segunda operação sem que haja uma escrita intercalada de outro processo a mudar o valor de 3 para 4 (o que não ocorreu no estado global).
**As respostas mudariam se as operações fossem do mesmo cliente?**
Não. Se todas as operações pertencessem ao mesmo cliente, a violação seria ainda mais direta. A ordem programática (program order) do próprio cliente proibiria a execução com sucesso de cas [0 [4 4]] imediatamente a seguir à confirmação do seu próprio cas [0 [2 3]], uma vez que o cliente saberia que o valor do sistema tinha acabado de passar a ser 3.

## 3

Consideramos apenas a chave 0 do run analisado (`history.edn`, `:index` 243–278 para
a violação), tratada como um único registo com `read`, `write` e `cas`. As operações
`:fail` são tratadas como não tendo acontecido, como no Knossos.

### É linearizável? Não.

**Definição.** Uma história é linearizável se existir uma ordem total de todas as
operações tal que (i) cada resposta é a que um registo sequencial daria nessa ordem e
(ii) a ordem respeita o tempo real: se A termina antes de B começar, A vem antes de B.

**Justificação.**

| :index | operação |
|---|---|
| 252 → 260 | p3 `write 4` ok |
| 253 → 268 | p5 `cas(4 → 0)` ok |
| 256 → 272 | p4 `cas(4 → 2)` ok |
| 266, 273, 276, 278 | leituras de p0, p2, p1 e p0 devolvem 0 |

Os dois `cas` decorrem ao mesmo tempo e ambos exigem que o valor seja 4. Em
qualquer ordem, o primeiro a ser colocado muda o valor (para 0 ou para 2). Depois do
`write 4` (índice 260), nenhuma operação a decorrer volta a pôr o valor a 4 antes de
os dois `cas` terminarem. Por (ii), o segundo `cas` não pode ser colocado depois de
uma escrita de 4 posterior, e por isso teria de falhar. Não existe ordem que cumpra
(i) e (ii).

### É sequencialmente consistente? Não.

**Definição.** Uma história é sequencialmente consistente se existir uma ordem total
de todas as operações tal que (i) cada resposta é a de um registo sequencial nessa
ordem e (ii) as operações de cada cliente aparecem pela ordem em que esse cliente as
fez. A ordem entre clientes diferentes não tem de respeitar o tempo real.

**Justificação.** Olhando só para os dois `cas`, a consistência sequencial podia
salvar a história: como são de clientes diferentes, um deles podia ser colocado mais
tarde, depois de um `write 4` posterior de outro cliente. Mas mover uma operação de
um cliente obriga a mover também todas as operações seguintes desse cliente, e cada
leitor (p0, p1, p2) tem de ver os valores pela ordem em que os leu. Percorremos
exaustivamente todas as ordens que respeitam (ii) para a história completa da chave 0
(587 operações `:ok`), e nenhuma cumpre (i). A história não é sequencialmente
consistente.

Este resultado vem de um verificador próprio, porque o Maelstrom só verifica
linearizabilidade. A pesquisa usa uma redução segura: uma leitura cujo valor coincide
com o estado atual é aplicada de imediato.

### Mudaria se as operações fossem do mesmo cliente?

- **Linearizabilidade: não muda.** Um cliente só envia a operação seguinte depois de
  receber a resposta à anterior, por isso a ordem de cada cliente já está contida no
  tempo real. Pôr as operações no mesmo cliente não acrescenta restrições, e a
  história continua não linearizável.
- **Consistência sequencial: não muda neste caso.** Pôr as operações no mesmo cliente
  acrescenta restrições de ordem: os dois `cas` passariam a ter uma ordem fixa. Mais
  restrições só podem eliminar ordens válidas, nunca criar novas. Como já não existe
  nenhuma ordem válida, continua a não ser sequencialmente consistente. Numa história
  que fosse sequencialmente consistente, juntar as operações num cliente podia
  torná-la inconsistente: por exemplo, se o `cas(4 → 0)` e o `cas(4 → 2)` fossem
  feitos seguidos pelo mesmo cliente, sem nenhuma escrita de 4 de outro cliente
  possível entre eles.

## 4
### **1. Pressupostos (*Assumptions*)**

* **Número de Servidores:** O cluster é composto por $N = 3$ servidores simétricos sem nó primário fixo.


* **Configuração de Quóruns:** Os parâmetros de leitura, escrita e bloqueio são definidos por maioria estrita: $Q_R = 2$, $Q_W = 2$ e $Q_L = \lfloor N/2 \rfloor + 1 = 2$.


* **Modelo de Falhas:** Os servidores operam sob o modelo *crash-stop* (podem falhar parando de responder, sem recuperações com perda de estado persistente e sem falhas Bizantinas).


* **Modelo de Rede e Temporização:** Rede assíncrona com atrasos de mensagens ilimitados, reordenação e perda de pacotes. Um *timeout* não distingue um servidor lento de um servidor que sofreu *crash*.


* **Modelo de Clientes e Protocolo:** Os servidores executam o protocolo corretamente. Os clientes não reenviam pedidos duplicados após *timeout* (operações sem resposta terminam como `info` no modelo de teste).



### **2. Quantas Avarias e de Que Tipo (*Fault Tolerance*)**

* **Tolerância a Falhas de Servidores (*Crash*):** O sistema tolera no máximo **$f = 1$ servidor em falha (*crash*)** ($f < N/2$), mantendo disponibilidade e consistência desde que o servidor em falha não detenha um bloqueio ativo no momento do *crash*.


* **Tolerância a Falhas de Rede (Latência e Partições):** O sistema tolera atrasos de rede arbitrários e **partições de rede que isolem no máximo 1 servidor** (mantendo uma partição maioritária com pelo menos 2 nós ativos).



### **3. Garantia (*Guarantee*)**

* **Linearizabilidade (`lin=yes`)** para todas as operações (`read`, `write` e `cas`), **condicionada** a que:
1. Exista sempre uma maioria acessível de servidores ($N - f \ge 2$);


2. Nenhum servidor coordenador sofra *crash* enquanto detém um bloqueio adquirido no quórum antes de emitir o respetivo desbloqueio (`release_lock`).


* Ao contrário do Lab 1 (onde a replicação assíncrona violava a leitura após escrita confirmada mesmo sem falhas, com $f=0$), a interseção obrigatória dos quóruns ($Q_R + Q_W > N$ e $Q_L > N/2$) aliada à exclusão mútua dos locks impede leituras desatualizadas e atualizações perdidas em operações concorrentes.



### **4. Provas (*Evidence*)**

A validade da garantia é sustentada pelos resultados experimentais do verificador de linearizabilidade (Knossos/Jepsen) obtidos nas execuções da Parte 4:

* **Cenário de Latência e Carga Elevada (`lat_rat_lock.log`):** Em duas execuções distintas sob alta contenção e atrasos de rede, o sistema manteve a linearizabilidade (`lin=yes`) sem qualquer chave inválida (`bad_keys=-`), registando `421 ok / 329 fail / 0 info (cas_ok=8)` e `405 ok / 366 fail / 0 info (cas_ok=6)`. As falhas registadas (`fail`) correspondem a rejeições legítimas por contenção de lock ou falha de precondição, preservando a integridade do estado.


* **Cenário de Partição de Rede (`partition_lock.log`):** Durante partições de rede injetadas pelo *nemesis*, o sistema preservou a linearizabilidade (`lin=yes`, `bad_keys=-`) nas duas execuções testadas: `133 ok / 55 fail / 6 info (cas_ok=14)` e `115 ok / 64 fail / 14 info (cas_ok=15)`. O lado minoritário da partição ficou indisponível para formar quórum, impedindo divergência de réplicas.


* **Cenário de Falha de Servidor (`crash_lock.log`):** Nas execuções com injeção de *crash* de nó, o historial permaneceu linearizável (`lin=yes`, `bad_keys=-`) em ambas as execuções (`129 ok / 55 fail / 8 info, cas_ok=15` e `311 ok / 382 fail / 18 info, cas_ok=0`). Contudo, a segunda execução (`cas_ok=0`, `382 fail`) evidencia o efeito de um bloqueio órfão após o *crash* de um coordenador: a segurança (linearizabilidade) é mantida, mas o progresso (*liveness*) das operações subsequentes sobre a chave bloqueada é degradado.



### **5. O que Não Está Abrangido (*Not Covered*)**

* **Recuperação de Bloqueios Órfãos (*Leases* / *Timeouts* de Lock):** O protocolo atual não implementa expiração temporal (*leases*) nem eleição de líder/consenso para revogar bloqueios detidos por um servidor que sofra *crash* a meio de uma escrita ou CAS, podendo causar *deadlock* indefinido sobre uma chave específica.
* **Prevenção de *Livelock* / Contenção Elevada:** Não existe mecanismo de *backoff* exponencial aleatório nem fila de espera na aquisição de bloqueios; sob alta concorrência simultânea, múltiplos coordenadores podem bloquear partes disjuntas do quórum e abortar mutuamente (`lock_denied`), reduzindo a taxa de sucesso (*throughput*).
* **Tolerância a $f \ge 2$ Falhas ou Partições Sem Maioria:** Caso 2 ou mais servidores falhem simultaneamente, ou a rede se divida em três partições isoladas, nenhum quórum pode ser formado e o sistema perde totalmente a disponibilidade.
* **Idempotência / Deduplicação de Pedidos:** Tal como no Lab 1, o sistema não armazena identificadores únicos de pedidos de clientes para filtrar reenvios em caso de *retries* reais de rede.