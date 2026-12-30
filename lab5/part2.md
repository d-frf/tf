# Parte 2

## 1

```
Se todos os servidores instalarem ambas, o resultado é serializável?
```
Não. Cada transação foi executada localmente numa cópia onde a outra ainda não tinha sido instalada, portanto:

$T_1$ leu x = [] e escreveu y = [1]. \
$T_2$ leu y = [] e escreveu x = [2].

Não existe nenhuma ordem sequencial ($T_1$ depois $T_2$, ou $T_2$ depois $T_1$) que explique estes resultados. Se $T_1$ tivesse corrido primeiro, $T_2$ teria lido y = [1]; se $T_2$ tivesse corrido primeiro, $T_1$ teria lido x = [2].

Dependências entre $T_1$ e $T_2$:
Como ambas leram um estado que não incluía a escrita da outra, existe um ciclo de dependências de anti-dependência (read-write / rw):

$T_1 \xrightarrow{rw} T_2$ (porque $T_1$ leu x antes de $T_2$ escrever em x).
$T_2 \xrightarrow{rw} T_1$ (porque $T_2$ leu y antes de $T_1$ escrever em y).

Este ciclo (G2 / write skew) viola a serializabilidade.

O que é que cada servidor tem de saber quando chega ao índice 8 para abortar $T_2$:
Quando um servidor chega ao índice 8 ($T_2$), precisa de saber duas coisas:

O conjunto de leitura (read set) de $T_2$ (que chaves $T_2$ leu — neste caso, x não, apenas y) e o estado/versão da base de dados sobre o qual $T_2$ foi executada (neste caso, antes do índice 7).
O conjunto de escrita (write set) das transações que foram confirmadas entretanto (entre o momento em que $T_2$ foi executada e o índice atual, 8) — aqui, o índice 7 ($T_1$) escreveu na chave y.

Como uma chave lida por $T_2$ (y) foi modificada por uma transação entretanto confirmada ($T_1$, no índice 7), a leitura de $T_2$ ficou desatualizada (stale) e todos os servidores sabem que têm de abortar $T_2$.

## 2.

```
What goes in the log entry? Not the transaction itself: servers do not re-execute it. Remember that each
server decides alone, and that all must decide the same.
```

Nas entradas do log vão: 

- o _read set_ e o estado/versão dos dados sobre o qual
  as operações vão ser executadas.
- Também vão o _write set_ das transações com commit. 

Assim é possível a execução de um teste que determina se é válido o
commit da informação até ao momento.

## 3. 

![](./lost_append_certification_timeline.png)

## 4.

```
Must a transaction that only reads go through the log? What breaks if the delegate answers at once? Compare with Lab 4, LOCAL_READS.
```

1. Uma transação read-only tem de passar pelo log?

Depende da garantia pretendida:

Para serializabilidade estrita, sim, tem de passar pelo log.

Para apenas serializabilidade simples (sem garantia de ordem em tempo real):
não precisaria, desde que o delegado lesse de um snapshot consistente (já
aplicado e imutável) — mas isso não garante que o cliente leia dados recentes.

2. O que falha se o delegado responder imediatamente?

Se o delegado executar a transação só de leitura no seu estado local e responder logo ao cliente:

- Leituras obsoletas (stale reads) e violação de strict serializability: o
  delegado pode estar atrasado em relação ao log (por ainda não ter recebido/aplicado uma entrada
  já committed noutro nó, ou por estar isolado numa partição de rede).

- Uma transação T_w pode fazer commit e responder ao cliente; logo a seguir,
  outro cliente envia uma transação T_r (só de leitura) para um delegado
  atrasado e recebe o estado anterior a T_w.
<!-- No Elle (como descrito na página 1 da ficha), isto aparece como anomalias com o sufixo -realtime (ex.: G-single-realtime, G2-realtime, G1c-realtime), indicando que o ciclo de dependências precisa da ordem em tempo real para existir — ou seja, a leitura foi obsoleta. -->

3. Comparação com o Lab 4 (LOCAL_READS)

É exatamente o mesmo problema do LOCAL_READS no Lab 4:

**Vantagem**: responder localmente evita o round-trip pelo Raft/log (menor latência e menos mensagens).

**Problema**: um nó pode responder com dados antigos (por atraso na replicação ou partição).

**Diferença**: no Lab 4 isso violava a linearizabilidade de uma operação individual (get), retornando um valor antigo de uma chave; no Lab 5 viola a serializabilidade estrita de transações (gerando anomalias -realtime), e exige ainda que todas as leituras da transação venham de um único snapshot consistente (não misturando estados de antes e depois de um commit concorrente).

**Em resumo**: para garantir strict serializability, uma transação só de leitura deve passar pelo log (com write set vazio, não podendo entrar em conflito/abortar por escrita, mas garantindo que lê um estado atualizado e consistente), tal como no Lab 4 não se podia confiar em LOCAL_READS para garantir linearizabilidade.



## Design do grupo

- **Log entry**: The execution snapshot index (the last Raft log index applied when the delegate ran the transaction), the transaction's reads (read set), and its writes (key–new-value pairs from db.execute).

- **Test**: At log index $i$, commit if and only if no committed entry $j$ with $\text{snapshot} < j < i$ has a write set that intersects the transaction's reads or writes; otherwise abort (do not install and do not record its writes).

- **Reply to the client**: Only the delegate replies—returning the read results if the entry commits (including read-only transactions once they pass through the log), or error code 30 (conflict) if it aborts. 