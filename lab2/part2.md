# Parte 2

## 1

Para concordância entre valores, deve-se utilizar o número de versão.

Quem produz a informação é o servidor, que recebe a operação do cliente. A versão inicial é definida pelo servidor como um valor 0.
Aplicando comparações de versões, cada escrita incrementa a versão, caso a versão seja a maior.

## 3

A função não foi linearizável porque houve uma mensagem de propagação que sofreu um atraso na rede,
e a operação de comparação dos valores dos quorums de leitura ainda possuia o valor com a
versão mais antiga.