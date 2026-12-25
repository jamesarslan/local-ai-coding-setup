#!/bin/bash
# Keeps the AMD graphics card awake while the model server runs.
# Why: the kernel puts an idle card to sleep after 5 seconds and first moves everything in its memory (the whole
# model, about 15 GB) into normal memory. Reading a sensor counts as use, so one reading every 2 seconds is enough.
# If the card sleeps already, a reading fails; opening its device wakes it.
# Needs no root. Start it beside the model server and stop it with Ctrl+C.
for d in /sys/class/drm/renderD*/device; do
  [ "$(cat "$d/vendor" 2>/dev/null)" = 0x1002 ] || continue
  v=$(cat "$d/mem_info_vram_total" 2>/dev/null || echo 0)
  [ "$v" -gt 8000000000 ] && { card=$(readlink -f "$d"); node=/dev/dri/$(basename "$(dirname "$d")"); break; }
done
[ -n "$card" ] || { echo "no AMD card with more than 8 GB found"; exit 1; }
s=$(echo "$card"/hwmon/hwmon*/power1_average); echo "keeps $node awake by reading $s"
exec 9<> <(:)                       # a pipe nobody writes to: waiting on it costs no extra process
while :; do
  if ! read -r w < "$s"; then echo "the card slept, waking it"; : <> "$node"; fi 2>/dev/null
  read -rt 2 -u 9 _
done
