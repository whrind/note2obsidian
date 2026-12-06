#!/usr/bin/env bash
# frames.sh — 按时间戳从录屏里抽一帧（用于抓老师的板书/红笔标注）
#
# 用法:
#   bash frames.sh <视频> <时间戳> <输出png> [ffmpeg路径]
#   bash frames.sh "0922 Lecture.mp4" "01:46:30" out/ucs_table.png
#
# 时间戳来源：先在 transcript_plain.txt 里 grep 关键句，拿到 [HH:MM:SS] 再抽。
# ⚠ 不要均匀抽帧——均匀抽到的多是翻页过渡帧或空白页。

set -u
VID="${1:-}"; TS="${2:-}"; OUT="${3:-}"; FFMPEG="${4:-${FFMPEG:-ffmpeg}}"

if [ -z "$VID" ] || [ -z "$TS" ] || [ -z "$OUT" ]; then
  echo "用法: bash frames.sh <视频> <HH:MM:SS> <输出png> [ffmpeg]" >&2
  exit 2
fi
mkdir -p "$(dirname "$OUT")"
"$FFMPEG" -hide_banner -loglevel error -y -ss "$TS" -i "$VID" -frames:v 1 "$OUT" || {
  echo "[FATAL] 抽帧失败" >&2; exit 1; }
echo "[ok] $OUT  @ $TS"
