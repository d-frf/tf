#!/usr/bin/bash

# for i in {0..3}; do
#     ./run.sh lin-kv cas_paxos_n0.py --latency 50 --rate 50 &>/dev/null
#     echo "$(./summary.py)" 1>>logs_part3/latency_log.txt 
# done
# echo "=== Latencia ==="

for i in {0..3}; do
    MS_CRASH="n0@5" ./run.sh lin-kv cas_paxos_n0.py &>/dev/null
    echo "$(./summary.py)" 1>>logs_part3/crash_log.txt 
done
echo "=== Crash ==="
