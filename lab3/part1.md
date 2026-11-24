# Part 1

## 2 Predict, then run with MS_CRASH="n1@5" --latency 50 --rate 50, and compare with your Lab 2 lock: does a key still block?

Crashando um servidor, uma chave não bloqueia, dado que será apenas necessário que exista um ballot maior para que seja atribuido o lock para outro servidor.

## 4

Os servidores de armazenamento (replicas) são os únicos que podem parar um put obsoleto. Para isso, utilizam o ballot associado ao pedido de escrita (body.ballot) em comparação com o ballot do lock atual/prometido guardado no servidor (locks[key]).   

**Desenho da Regra (Fencing / Vedação):**

**No lock:** Se um servidor recebe um lock com um ballot superior ao detentor atual, ele atualiza o detentor (locks[key] = ballot). 

**No put:** O servidor valida obrigatoriamente se o ballot enviado no put é igual ou superior ao ballot que atualmente detém/prometeu o lock:$$\text{Aceitar } \text{put} \iff \text{body.ballot} \ge \text{locks.get}(\text{key})$$(Nota: Se o put trouxer um ballot inferior ao que está atualmente registado no servidor — porque entretanto outro nó realizou um lock_takeover —, o servidor rejeita o put com um erro de armazenamento).


**Qual o erro retornado se o put for recusado por demasiados servidores?**
Retorna o Erro 11 (temporarily-unavailable, correspondente a "key is locked" no código base)

Quando um coordenador antigo tenta enviar um put e este é recusado por uma maioria de servidores (ou seja, falha em atingir o quórum de escrita QW), o coordenador sabe com certeza que a sua transação foi ultrapassada e não foi aplicada.

**O que acontece ao ballot lembrado quando o coordenador faz unlock?**
Se o unlock limpasse o registo do ballot, um put atrasado de um coordenador antigo poderia chegar à réplica após o desbloqueio. Sem um ballot guardado para comparar, a réplica aceitaria erroneamente uma escrita obsoleta.
O sistema deve separar o estado de atualmente bloqueado (limpo no unlock) do maior ballot visto/prometido (que nunca regride e serve de guarda contra mensagens atrasadas).

**Agora que um ballot superior pode sempre roubar o lock, o unlock ainda é necessário?**
Sim, continua a ser necessário para garantir a liveness (vivacidade) e a eficiência do sistema.

**Sem unlock**: Se o unlock deixasse de existir, cada operação subsequente seria obrigada a gerar um ballot estritamente superior e a executar um takeover forçado à réplica. Embora a segurança não fosse violada (graças à regra de fencing nos put), isto criaria uma corrida contínua e desnecessária de incrementos de ballots e rejeições de mensagens (thrashing).

**Com unlock**: No caminho feliz (happy path), um coordenador termina a sua secção crítica de forma limpa e liberta o recurso (unlock / lock_release). Isto repõe o estado de forma cooperativa, permitindo que o próximo pedido adquira o lock de forma imediata, sem conflitos, sem inflacionar desnecessariamente os números de ballot e sem abortar trabalho concorrente