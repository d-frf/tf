# Parte 4


## 2

1. Identificação dos Casos nos Registos
Analisando a janela entre o tempo 2.823s e 3.177s:

Operação do Cliente c7 (Processo p3):

2.823s: O nó n0 executa a leitura preliminar de CAS (cas_read): leitor lê valor 2 (versão 16). O cliente c7 tenta executar cas [0 [2 3]] (espera 2, pretende escrever 3).

2.925s: A operação regista sucesso no cliente: p3 ok cas [0 [2 3]].

Operação do Cliente c8 (Processo p4):

2.934s: O processo p4 invoca cas [0 [4 2]] (direcionado a n1).

3.076s: O nó n1 executa cas_read e lê o valor 4 (versão 17 de n1).

3.076s: O nó n1 aplica a atualização localmente (put_compare key=0 value=2 applied=true).

3.176s: A operação conclui com sucesso: p4 ok cas [0 [4 2]].

2. Por que razão isto é impossível com um único servidor?
Um único servidor mantém uma ordem total estrita (linearizabilidade) sobre o estado da chave.

Em um único servidor, no momento de um cas(esperado, novo):

O servidor valida se valor_atual == esperado.

Se for igual, aplica o novo valor atomicamente.

Se a primeira operação cas [0 [2 3]] teve sucesso, o valor da chave passou de 2 para 3.

Uma segunda operação que esperasse o valor 4 (cas [0 [4 2]]) falharia imediatamente devido à incompatibilidade do estado atual (que passou a ser 3), ou vice-versa.

Razão da inconsistência num sistema distribuído:
Num cluster com múltiplos nós sem um protocolo de consenso forte (como Raft/Paxos para todas as leituras de estado de CAS), diferentes nós mantêm visões locais divergentes e desatualizadas do estado da chave:

n0 aprovou a transição de 2 para 3 com base na sua réplica/versão local (version=16).

n1, concomitantemente e sem sincronização síncrona prévia com n0, aprovou o CAS do cliente c8 baseado no estado 4 (version=17) que ainda persistia na sua réplica local.

Ambos os nós processaram operações de CAS concorrentes de forma independente julgando ser a única transição válida, o que resulta numa violação do isolamento e impossibilita o comportamento correto do CAS num único servidor.

## 3

- O quórum de bloqueio deve ser uma maioria dos nós do cluster, ou seja, $Q > N/2$ (onde $N$ é o número total de nós). Relacionando com a      
    Parte 0, para que duas operações nunca obtenham o bloqueio em simultâneo (garantindo exclusão mútua), dois quóruns quaisquer têm
    obrigatoriamente de ter pelo menos um nó em interseção ($Q_1 \cap Q_2 \neq \emptyset$). Se a maioria for exigida, é matematicamente
    impossível formar dois quóruns disjuntos ao mesmo tempo

- Rejeita a solicitação de bloqueio enviando uma resposta de erro/falha (por
    exemplo, LOCK_DENIED ou NACK). Ao receber uma recusa de bloqueio (ou
    timeout), deve libertar imediatamente todos os bloqueios parciais que já
    tenha conseguido adquirir nos outros nós do quórum, aguardar um intervalo
    de tempo aleatório (mecanismo de backoff) para evitar deadlocks e tentar a
    operação novamente mais tarde.

- Sim, as escritas simples também necessitam do bloqueio. Se uma escrita direta
    não adquirir o bloqueio, ela pode alterar o valor da chave no meio da
    execução de um CAS concorrente (entre a fase de leitura/verificação do
    estado atual e a escrita do novo valor). Isso causaria o problema de
    atualização perdida ou invalidação silenciosa da condição do CAS, quebrando
    a linearizabilidade do sistema.