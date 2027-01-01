# copy every full-size live frame (footage/live/big/*.jpg, 2/s, rolling 30 s) into footage/decoframes/ before it rolls off.  sh keepframes.sh SECONDS
cd "$(dirname "$0")/../footage"; end=$(( $(date +%s) + $1 ))
while [ $(date +%s) -lt $end ]; do cp -n live/big/*.jpg decoframes/ 2>/dev/null; sleep 5; done
