#!/usr/bin/bash

for q in "2 2"; do set -- $q
    QR=$1 QW=$2 ./run.sh lin-kv d_lock.py --latency 50 --rate 50 &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part4/lat_rat_lock.log
done
echo "=== Latency 50 & Rate 50 ==="

for q in "2 2"; do set -- $q
    QR=$1 QW=$2 MS_CRASH="n1@5" ./run.sh lin-kv d_lock.py --latency 50 --rate 50 &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part4/crash_lock.log
done
echo "=== Crash & Latency & Rate ==="

for q in "2 2"; do set -- $q
    QR=$1 QW=$2 ./run.sh lin-kv d_lock.py --nemesis partition &>/dev/null
    echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part4/partition_lock.log
done
echo "=== network partition ==="

# for q in "1 3" "3 3" "1 5"; do set -- $q
#     QR=$1 QW=$2 MS_CRASH="n1@5,n2@5" ./run.sh lin-kv c.py --node-count 5 &>/dev/null
#     echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part3/crash2_log.txt 
# done
# echo "=== 2 Server Crashes ==="


# for q in "1 3" "3 3" "1 5"; do set -- $q
#     QR=$1 QW=$2 ./run.sh lin-kv c.py --node-count 5 --nemesis partition &>/dev/null
#     echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part3/nemesis_log.txt 
# done
# echo "=== Network Partitions ==="


