# Parte 3

## 2

### Read
    cliente envia {"type": "read", "key": k}
    Servidor responde 
    - {"type": "read_ok", "value": v} 
    - {"type": "error", "code": 20}

### Write
    
    Cliente envia 
        - {"type": "write", "key": k, "value": v}
    
    Servidor responde com 
        - {"type": "write_ok"}
    

### CAS
    Cliente envia 
    - {"type": "cas", "key": k, "from": a, "to": b}
    Servidor responde com:
    - {"type": "cas_ok"}
    - {"type": 20} (chave não existe)
    - {"type": 22} (valor não bate certo)



### Servidor-Servidor

    replicate_update: Mensagem enviada entre os servidores para sincronização

    {
        "type": "replicate_update",
        "key": "k",
        "value": "v",
        "timestamp": 1698240000.123,
        "writer_node": "n0"
    }

    - timestamp: Tempo lógico ou físico no momento do processamento no servidor     recetor inicial.

    - writer_node: ID do servidor original para desempate (ex: se os timestamps forem exatamente iguais).


### Gestão das operações

A. Operação read(k)
 + O servidor lê diretamente do seu store local.
 + Se a chave existe, responde de imediato read_ok com o 
    valor armazenado.   
 + Se não existe, responde com erro 20 (Key does not        
    exist).   
B
. Operação write(k, v)
+ **Update**: O servidor gera um timestamp atual (ex: time.time
    ()) e atualiza o seu store local com (value, timestamp, 
    node_id).
+ **Reply**: Responde de imediato ao cliente com write_ok.   
+ **Propagate**: Envia assincronamente uma mensagem 
    replicate_update para os outros nós do cluster via ms.send().

C. Operação cas(k, old, new)
O CAS exige modificação atómica condicional. Na estratégia Update, reply, propagate: 
+ **Execução Local (Update)**:O servidor verifica se a chave existe e se o seu valor atual no store local é igual a old. Se a validação falhar, responde logo ao cliente com erro 20 ou 22.   Se for igual, atualiza localmente a chave para new com um novo timestamp.   
+ **Reply**: Responde de imediato ao cliente com cas_ok. 
+ **Propagate**: Envia assincronamente a nova versão (replicate_update com a chave, o novo valor e o timestamp) para os restantes servidores.


### Estrutura dos dados no servidor
```python
store = {
    "key1": {
        "value": 42,
        "timestamp": 100.5,
        "writer": "n0"
    }
}
```


### Replicate no servidor
Quando o nó n1 recebe um pedido de replicação vindo do nó n0:

+ Compara o timestamp da mensagem recebida com o timestamp da versão que já possui na sua memória local para essa chave (regra Last-Write-Wins / LWW).

+ Se o timestamp recebido for superior ao armazenado localmente:

    - Atualiza o estado local com o novo valor e o novo timestamp.

+ Se os timestamps forem iguais:

    - Utiliza o writer_node como critério determinístico de desempate (ex: "n1" >   "n0").

+ Se o timestamp recebido for inferior ou igual (e perder o desempate):

    - Ignores a mensagem (pois representa uma atualização antiga/desatualizada).

### Limitações
Embora esta estratégia garanta que todos os nós eventualmente convergem para o mesmo estado (Eventual Consistency), não garante Linearizabilidade sob acessos concorrentes por múltiplos clientes:

Stale Reads / Concurrent Writes: Se o cliente $C_1$ faz write(x, 5) no nó $n_0$, $n_0$ responde write_ok de imediato. Se o cliente $C_2$ ler o nó $n_1$ antes da mensagem replicate_update ter chegado a $n_1$, $C_2$ lerá o valor antigo, violando a regra de Read after an acknowledged write exigida para Linearizability. 




## 3

- No faults: Pode haver faltas dado que o modelo tem limitações de linearizabilidade.

- Latency, more load: Mais reads com valores errados.

- Primary/any server crashes: Operações para o dito servidor não serão enviadas, que   
    por consequência, não seram executadas pelo mesmo, apesar de os outros estarem
    disponíveis nem as operações serão replicdas.

- Another server crashes: Operações para os ditos servidores não serão enviadas,  por 
    consequência, não seram executadas pelo mesmo, apesar de os outros estarem
    disponíveis nem as operações serão replicdas.

- Network partitions: As operações sofreriam com falta de linearibilização dos  
    servidores, dado que não existiria periodicamente replicação dos dados entre 
    servidores de grupos de rede diferentes, levando à dependência entre os
    servidores de leitura e escrita dos clientes.

