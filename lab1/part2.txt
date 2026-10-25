# Parte 2
## 2. 

O _checker_ irá apresentar validade. O cliente pode não saber o _outcome_ das operações
porque existe sempre a possibilidade de perda das mensagens, antes da execução ou
depois levando a que o cliente não saiba o que aconteceu durante as operações.

## 3. 

Existe correção depois do _crash_ do servidor, evidenciado pela falta de anomalias.
O servidor não fica disponível depois da falha.

A claim, que é suportada pela execução, refere que o sistema deve lidar com
falhas de comunicação. Ao registar :net-timeout e atribuir o resultado :info
(indeterminado) às escritas/CAS e :fail às leituras, o Maelstrom/Jepsen valida
que o cliente não assume erradamente que uma operação sem resposta falhou ou
teve sucesso no nó antes de terminar a janela de tempo limite.

Para a contradição, a premissa $f = 0$ foi violada: A First Claim aplica-se
estritamente e apenas quando no máximo $f = 0$ servidores falham. Como nesta
execução o servidor falhou ($f = 1$), a premissa de zero falhas deixou de se
verificar.   Perda de progresso/disponibilidade: A claim defende que o serviço
garante operações linearizáveis sob a condição de $f = 0$. Quando $f = 1$ num
único nó sem persistência ou replicação:   O nó para de responder, gerando
:net-timeout continuados e interrompendo o progresso do serviço. Se o nó
reiniciar sem estado persistido em disco, o estado em memória é apagado 
(store = {}), o que viola a garantia de linearizabilidade (pois escritas
anteriormente confirmadas deixariam de ser lidas). 


## 4.

Com mútliplos servidores, as operações de escrita devem apresentar um número
reduzido de falhas, talvez inexistente, dado que seria sempre escrito para um
dos servidores. Contrariamente, as leituras e operações CAS estariam mais
sujeitas a erros, dado que a leitura poderá ser efetuada de um servidor que não
possua a informação escrita para chave. 

A conjunção destas condições leva a que seja inevitável a quebra de
coerencia sequencial, dado que existiram operações que são executadas