# Parte 3

## 1

Logo após replicar _y2_ para s3 (e de o considerar erradamente committed), o s1
falha novamente, sem ter conseguido replicar nenhuma entrada nova do seu
mandato atual (mandato 4).

Seguidamente, s5 volta a ser eleito com votos da maioria e, como a última 
entrada do log que tem é z3, este sobreescreve por ter um termo maior.

A restrição da eleição não previne isto quando o líder de um termo _commita_
valores de termos anteriores, porque caso seja eleito um líder posteriormente
com o último valor do log de termo maior, o commit da maioria será sobreescrito.


## 2

O problema é resolvido porque ao preencher linhas das posições anteriores ao
registo de um valor w4, permite que os registos coincidam. Isto permite que
entradas enteriores, incluindo y2, passem a estar na maioria e commitados, 
levando a que um líder tenha de ter um registo tão ou mais atualizado do que
um nodo dessa maioria.

No Paxos (Multi-Paxos), quando um líder adota um valor de uma instância anterior,
reescreve-o com o seu próprio número de proposta (ballot/proposal number). No
Raft, o mecanismo equivalente é a regra de consolidação do líder (apenas entradas
do mandato atual via contagem de réplicas, propagando a consolidação para trás)
em conjunto com a restrição de eleição (up-to-date log).

No Paxos, ao substituir o número da votação pelo do líder atual, o valor passa a 
pertencer ao mandato mais recente. Assim, uma maioria desse valor prova
automaticamente que nenhum quórum futuro pode ter um valor mais antigo que seja
descartado sem conflito de ballot.

No Raft, as entradas mantêm o mandato em que foram criadas. Portanto, ver y2
numa maioria não prova que o líder atual já impôs o seu domínio sobre o cluster
nem que o registo seja mais recente que o de um candidato com uma entrada de
mandato 3 (como z3). Só quando uma entrada do mandato atual (ou um no-op desse
mandato) é replicada para a maioria é que o mandato da última entrada dessa
maioria sobe para o mandato atual, bloqueando candidatos de mandatos inferiores
e tornando y2 imutável.


## 3

Porque, embora seja uma violação de safety, as condições que o permitem são raras
e específicas. I.e. tem de ocorrer pelo menos 3 eleições numa situação
semelhante à proposta do enunciado. Um líder propaga um valor para mais 1 nodo e
para ele próprio, morrando de seguida. É eleito um líder que propaga um valor para
a maioria, morrendo de seguida. Volta o primeiro líder a ser eleito e propaga um 
valor de termo anterior e não um nop ou valor de termo atual.

Qualquer entrada do mandato atual fecha a janela de risco: em runs normais, o novo
líder começa logo a processar pedidos de clientes (ou um no-op) no seu mandato 
atual. Assim que uma única entrada desse mandato novo é replicada para a maioria,
todas as entradas anteriores (incluindo y2) ficam seguras na mesma, anulando o
efeito do COUNT_OLD=1.

Intervenção rara do tempo/partições: como 20 segundos é uma janela curta face aos
election timeouts, há poucas trocas de líder e a probabilidade de coincidir
exatamente com o momento em que há entradas órfãs de um mandato mais alto (z3) à
espera de vencer uma eleição depois de y2 atingir maioria é muito baixa.