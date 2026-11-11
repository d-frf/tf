#!/usr/bin/bash


for q in "1 3" "3 3" "1 5"; do set -- $q
    QR=$1 QW=$2 ./run.sh lin-kv c.py --node-count 5 &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part3/no_faults_log.txt 
done
echo "=== No Faults ==="

for q in "1 3" "3 3" "1 5"; do set -- $q
    QR=$1 QW=$2 MS_CRASH="n1@5" ./run.sh lin-kv c.py --node-count 5 &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part3/crash_log.txt 
done
echo "=== Server Crashes ==="

for q in "1 3" "3 3" "1 5"; do set -- $q
    QR=$1 QW=$2 MS_CRASH="n1@5,n2@5" ./run.sh lin-kv c.py --node-count 5 &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part3/crash2_log.txt 
done
echo "=== 2 Server Crashes ==="


for q in "1 3" "3 3" "1 5"; do set -- $q
    QR=$1 QW=$2 ./run.sh lin-kv c.py --node-count 5 --nemesis partition &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part3/nemesis_log.txt 
done
echo "=== Network Partitions ==="


