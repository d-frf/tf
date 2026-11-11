# Part 0


## 1 / 2
### (2r,2w)
    Maioria tradicional
    
### (3r,2w)
    Leituras caras, escritas toleram 1 falha

### (1r,3w)
    ROWA: leituras rápidas, escritas não toleram falhas

### (2r,3w)
    Válido, mas W = 3 já chegava com R = 1

### (3r,3w)
    Válido, mas sem vantagem

Acontecem nos casos em que `R+W > N`, _i.e._ `R+W>3`.
Isto porque uma escrita concluída está guardada em pelo menos W servidores, o
que leva a que uma leitura, que comece depois, consulta R servidores. Se 
`R+W > N`, o _quorum_ de leitura e o de escrita partlham pelo menos um servidor.
Esse servidor tem a escrita, por isso a leitura vê-a e escolhe-a pelo primeiro número de versão ou timestamp mais alto entre as repostas, num modelo LWW.


## 3

Para N = 5, em _quorums_ de maioria, toleram-se

- Q_r = 3, tolera o crash de 2 servidores
- Q_w = 3, tolera o crash de 2 servidores

Já em _quorums_ ROWA:

- Q_r = 1, tolera o crash de 4 servidores
- Q_w = 5, não tolera o crash de nenhum servidor