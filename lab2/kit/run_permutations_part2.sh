#!/usr/bin/bash


# for q in "1 3" "2 2" "1 2"; do set -- $q
#     QR=$1 QW=$2 ./run.sh lin-kv a.py &>/dev/null
#     echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part2/no_faults_log.txt 
# done
# echo "=== No Faults ==="

for i in {0..2}; do 
    for q in "2 2"; do set -- $q
        QR=$1 QW=$2 ./run.sh lin-kv c.py --latency 10 --rate 500 &>/dev/null
        echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part2/lat_rat_versao_demencia_melhorada_log.txt 
    done
    echo "=== Latencia ==="
done


# for q in "1 3" "2 2" "1 2"; do set -- $q
#     QR=$1 QW=$2 MS_CRASH="n1@5" ./run.sh lin-kv a.py &>/dev/null
#     echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part2/crash_log.txt 
# done
# echo "=== Server Crashes ==="


# for q in "1 3" "2 2" "1 2"; do set -- $q
#     QR=$1 QW=$2 ./run.sh lin-kv a.py --nemesis partition &>/dev/null
#     echo "QR=$1 QW=$2 $(./summary.py)" 1>>logs_part2/nemesis_log.txt 
# done
# echo "=== Network Partitions ==="