# Parte 4

# Active replication
# Certification (ensure CERT_MODE = 'both' in cert.py)
./run.sh txn-list-append active.py --rate 10 && ./txnsummary.py
./run.sh txn-list-append active.py --rate 50 && ./txnsummary.py
NONDET=0.1 ./run.sh txn-list-append active.py --rate 10 && ./txnsummary.py

./run.sh txn-list-append cert.py --rate 10 && ./txnsummary.py
./run.sh txn-list-append cert.py --rate 50 && ./txnsummary.py
NONDET=0.1 ./run.sh txn-list-append cert.py --rate 10 && ./txnsummary.py

A partir de 20261231T102853.243Z




Protocol| Rate | Committed  (ok)| Aborted  (fail)| Messages  / op (msgs/op)| Valid  with NONDET=0.1?
active.py| 10 | |  |  |  NO 
active.py| 50 | |  |  |  NO 
cert.py| 10 | |  |  |  YES 
cert.py| 50 | |  |  |  YES 