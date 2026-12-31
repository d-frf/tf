# Parte 3

#### (a) Teste apenas nas chaves lidas por r (ignora conflitos de escrita)
Como o teste não deteta duas transações concorrentes que escrevem na mesma chave (por exemplo, dois append x sem ler x), ambas passam na certificação e uma sobrescreve o valor completo da outra (porque db.execute devolve a lista inteira nova):

- **lost-update**: um append é perdido quando a segunda transação instala a sua lista calculada sobre o estado antigo, apagando o elemento inserido pela primeira.
- **incompatible-order**: se uma leitura observar x = [1, 2] e outra observar x = [1, 3] (listas que não são prefixos uma da outra).
- Podem também aparecer ciclos G0 / G1c / G2 em consequência de escritas concorrentes sem ordem consistente.

---

#### (b) Teste apenas nas chaves escritas (Snapshot Isolation)
Como conflitos escrita–escrita (ww) são detetados e abortados, não ocorrem lost-update nem incompatible-order. No entanto, o teste ignora conflitos leitura–escrita (rw, anti-dependencies):

- **G2**: é a anomalia clássica esperada (write skew). Por exemplo, com 
T1 = [r x, append y 1] e T2 = [r y, append x 2] concorrentes, os write sets
({y} e {x}) são disjuntos, logo ambas fazem commit, criando o ciclo 

  `T1 --rw--> T2 --rw--> T1`.

- **G-single (possível)**: se existir um ciclo que combine uma aresta rw com arestas ww/wr.
