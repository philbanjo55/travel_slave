#!/bin/bash
# Replay the self-heal decision over real frames (read only).
# usage: tools/webcam_heal/replay.sh <q.sh> <export from> <replay from> <replay to>
# e.g.   tools/webcam_heal/replay.sh ../speed/q.sh 2026-12-01 2026-12-01T00:00:00Z 2026-12-16T00:00:00Z
set -e
Q=$1; OUT=$(mktemp)
bash "$Q" "select f.camera_code, f.captured_at, f.sun_altitude, f.stale, f.stale_reason, f.label, f.luma_mean, f.image_sha256 from webcam_frames f join webcam_cameras c on c.code = f.camera_code and c.active where f.captured_at >= '$2' and f.captured_at < '${4:-2026-12-16}' order by 1, 2" > "$OUT"
deno run -A --no-lock --no-config "$(dirname "$0")/replay.ts" "$OUT" "$3" "$4"
