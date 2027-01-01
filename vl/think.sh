# post a thought and log how old the picture it came from is:  sh think.sh "HH:MM:SS" "thought"
cd "$(dirname "$0")/../footage/live"; printf '%s' "$2" > thought.txt; echo "lag $(( $(date +%s) - $(date -d "$1" +%s) ))s" | tee -a lag.txt; tail -2 vl.txt | cut -c1-90
