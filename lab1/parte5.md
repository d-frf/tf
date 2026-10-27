# Parte 5

## 3

Após uma análise profunda, deduzimos que o verificador rejeitou corretamente a
execução, dada a utilização da linearizabilidade como critério de correção da
execução.

A escrita do valor 3 terminou com sucesso no instante 1.914s, _i.e._ antes da
invocação da leitura de p1 (1.953s). Por isso, não existe sobreposição temporal
entre as duas operações. Pela regra definida na especificação de 
_real-time ordering_, é impossível justificar que a leitura de p1 devolva o
valor 1, dado que este pertence a um passado e já foi globalmente substituído
por 3. O erro revela que o sistema permitiu que n1 servisse uma leitura usando
o seu estado local desatualizado antes de receber a propagação assíncrona do
valor 3 a partir do nó n0.
