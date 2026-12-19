# Parte 1

## 1

Durante a fase 1 (prepare/promise), n0 receberia promessas de uma maioria,
incluindo n2 ou n1. Essas promessas devolvem os valores já aceites/commited em
cada slot com o respetivo _ballot_ mais alto. Assim, `n0` veria _e2_ no slot 2,
com _ballot_ 2, superior ao _ballot_ 1 de _b1_. Assim, adotaria _e2_, voltando
a propor com o seu novo ballot, antes de propor qualquer coisa nova.

## 2

No Raft, `n2` recusa o voto se o log do candidato não for pelo menos tão
atualizado quanto o seu, _i.e._ tiver o mesmo último valor _commited_. Em caso
de empate no termo, o comprimento do log, ou seja o índice da última entrada.

O comprimento não chega. Se `n2` usasse apenas o comprimento, era considerado
que n0 tem um comprimento de 4, contra um comprimento de 2, e votaria no `n0`
pelo log de maior comprimento, sobreescrevendo o log com o valor _commited_ com
ballot maior.


## 3

Seguindo o B, é uma vantagem o facto de que as eleições mais leves, _i.e._ não
é necessário passar o log completo. Apenas o último índice e o último termo.

Por isso, o custo no tráfego entre servidores será o último índice e o último
termo, no log, por voto.

Antes de servir clientes, o líder não pode ser eleito, se estiver atrasado. No
entanto, se for eleito, o seu log será os valores que estão _commited_.