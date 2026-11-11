# Parte 2

## 1

Para concordância entre valores, deve-se utilizar o número de versão.

Quem produz a informação é o servidor, que recebe a operação do cliente. A versão inicial é definida pelo servidor como um valor 0.
Aplicando comparações de versões, cada escrita incrementa a versão, caso a versão seja a maior.

## 3

<!-- A função não foi linearizável porque houve uma mensagem de propagação que sofreu um atraso na rede,
e a operação de comparação dos valores dos quorums de leitura ainda possuia o valor com a
versão mais antiga. -->

Corremos os cenários da Parte 1 com a nova implementação. Sem falhas e com o crash de n1, as três configurações deram runs linearizáveis. Com partições de rede, a de maioria continuou linearizável, mas ROWA e a não intersectante deixaram de o ser. Com latência e carga (--latency 50 --rate 50), os três runs de maioria deram não linearizáveis, sempre na chave 0, por isso não foi preciso aumentar a taxa nem a latência.

Analisámos com ./timeline.py --history --key 0 um dos runs não linearizáveis. A violação acontece entre os 18,41 e os 18,75 segundos. Antes disso, todos os servidores guardavam o valor 4 com a versão 151.

Aos 18,439 s, o servidor n2 recebe uma escrita do valor 0 (cliente p5) e cria a versão 152, somando um à sua versão local. Aos 18,489 s, o servidor n0 recebe uma escrita do valor 3 (cliente p3). Como ainda não tinha recebido a escrita de n2, cria também a versão 152.

Ao receber o put de n2 com o valor 0 e a versão 152, o servidor n0 rejeita-o, porque essa versão não é estritamente maior do que a que já tem. Pela mesma razão, n1 e n2 rejeitam depois o put de n0 com o valor 3. Em todos os casos o servidor confirma a mensagem, e por isso as duas escritas recebem write_ok, aos 18,539 s e aos 18,589 s. No fim, n0 guarda o valor 3 com a versão 152 e n1 e n2 guardam o valor 0 com a mesma versão. A escrita de 3 foi dada como concluída, mas ficou guardada num só servidor, e não em dois como exige Qw.

A partir daí, um quórum de leitura recebe respostas com a mesma versão e valores diferentes. O leitor fica com a primeira que chega, normalmente a do próprio servidor. Assim, a leitura de p2 em n2, entre os 18,521 e os 18,640 s, devolve 0. A leitura de p0 em n0, entre os 18,650 e os 18,752 s, devolve 3.

O run não é linearizável porque, aos 18,589 s, as duas escritas já terminaram, e o valor do registo fica decidido pela ordem entre elas. A leitura de p2 devolve 0 e termina aos 18,640 s, o que obriga a ordenar a escrita de 0 depois da escrita de 3. A leitura de p0 começa depois disso e devolve 3. Nesse intervalo não há nenhuma escrita de 3 a decorrer: a única escrita em curso é de p3, começa aos 18,711 s e escreve 0. Não existe uma ordem total das operações que respeite o tempo real e explique ler 0 e, a seguir, 3.

A causa está na forma como a versão é criada. Cada servidor gera-a a partir do que tem localmente, por isso dois servidores que recebem escritas concorrentes podem dar o mesmo número de versão a valores diferentes. Quando isso acontece, nem os servidores nem o leitor conseguem decidir qual é o valor mais recente. O problema não foi pontual: no mesmo run, 34 números de versão foram criados por mais do que um servidor, quase sempre com valores diferentes.