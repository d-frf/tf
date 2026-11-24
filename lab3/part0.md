# Part 0

Para 3 servidores, quando s1 e s2 têm lock,

se s3 tiver um lock e s2 crashar, há um deadlock, dado que a chave continua com
Lock, e as outras chaves continuam bloqueadas