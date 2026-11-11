#!/usr/bin/bash


for q in "1 3" "2 2" "1 2"; do set -- $q
    QR=$1 QW=$2 ./run.sh lin-kv q.py &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>no_faults_log.txt 
done
echo "=== No Faults ==="

for q in "1 3" "2 2" "1 2"; do set -- $q
    QR=$1 QW=$2 ./run.sh lin-kv q.py --latency 50 --rate 50 &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>lat_rat_log.txt 
done
echo "=== Latencia ==="


for q in "1 3" "2 2" "1 2"; do set -- $q
    QR=$1 QW=$2 MS_CRASH="n1@5" ./run.sh lin-kv q.py &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>crash_log.txt 
done
echo "=== Server Crashes ==="


for q in "1 3" "2 2" "1 2"; do set -- $q
    QR=$1 QW=$2 ./run.sh lin-kv q.py --nemesis partition &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>nemesis_log.txt 
done
echo "=== Network Partitions ==="