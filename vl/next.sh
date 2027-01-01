# returns the moment the live VPU reports something new (or after 100 s)
cd "$(dirname "$0")/../footage/live"; n=$(wc -l < vl.txt); for i in $(seq 330); do t=$(tail -n +$((n+1)) vl.txt); echo "$t" | grep -qE "flash|scene change|^stopped" && break; sleep .3; done; sleep 1; date +%T; tail -3 vl.txt | cut -c1-110
