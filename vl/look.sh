# take what Claude hasn't seen: freeze new.png -> look.png, print its events, mark it seen in the video's short-term memory.  sh look.sh
cd "$(dirname "$0")/../footage/live"; cp new.png look.png; cp new.txt look.txt; d=$(cat video.txt); mkdir -p "$d/short-term"
head -1 look.txt | cut -d' ' -f2 > "$d/short-term/seen.txt"; tail -n +3 look.txt
