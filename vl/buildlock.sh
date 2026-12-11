# usage: bash buildlock.sh <command...> -- one global build at a time, only with >= BUILD_MIN_MB (default 1000) MB free RAM; 2500 starved builds for 40 min 12-11, a 20 s chunk ran with <100 MB free.
# The lock dir holds an owner file; ONLY the owner's exit trap removes it (never remove it by hand: that caused a race 12-11).
L=C:/Users/liu98/AppData/Local/Temp/claude/s/465715705052/scratchpad/build.lock
until mkdir "$L" 2>/dev/null; do
  # stale lock: owner pid no longer alive -> reclaim
  o=$(cat "$L/owner" 2>/dev/null); if [ -n "$o" ] && ! kill -0 "$o" 2>/dev/null; then rm -rf "$L"; continue; fi
  sleep 20; done
echo $$ > "$L/owner"
trap '[ "$(cat "$L/owner" 2>/dev/null)" = "$$" ] && rm -rf "$L"' EXIT
until [ "$(powershell -NoProfile -c "[int]((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024)")" -ge ${BUILD_MIN_MB:-1000} ]; do sleep 20; done
"$@"
