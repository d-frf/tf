#!/usr/bin/bash


for i in {0..3}; do
    ./run.sh lin-kv cas_paxos.py &>/dev/null
    echo "$(./summary.py)" 1>>logs_part2/no_faults_log.txt 
done
echo "=== No Faults ==="

for i in {0..3}; do
    ./run.sh lin-kv cas_paxos.py --latency 50 --rate 50 &>/dev/null
    echo "$(./summary.py)" 1>>logs_part2/latency_log.txt 
done
echo "=== Latencia ==="


for i in {0..3}; do
    MS_CRASH="n1@5" ./run.sh lin-kv cas_paxos.py &>/dev/null
    echo "$(./summary.py)" 1>>logs_part2/crash_log.txt 
done
echo "=== Server Crashes ==="


for i in {0..3}; do
    ./run.sh lin-kv cas_paxos.py --nemesis partition &>/dev/null
    echo "$(./summary.py)" 1>>logs_part2/nemesis_log.txt 
done
echo "=== Network Partitions ==="