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



