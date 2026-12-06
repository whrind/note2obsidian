#!/usr/bin/env bash
# asr_batch.sh — 批量抽音 + 本地转写（faster-whisper），不联网、无 API 费用
#
# 用法:
#   bash asr_batch.sh <课程目录> <工作目录> [语言] [领域prompt]
#   bash asr_batch.sh ./4330 ./_work en "COMP 4330 lecture. Topics: BFS, DFS, A*, CSP, Bayes."
#
# 需要事先配好两个环境变量（或改下面的默认值）:
#   ASR_ROOT  —— 含 scripts/extract_audio.py 与 scripts/transcribe.py 的目录
#   ASR_PY    —— 执行器。若是 .cmd 包装器，直接写它的完整路径；否则写 python
#   FFMPEG    —— ffmpeg 可执行文件（可选，默认取 ASR_ROOT/bin/ffmpeg.exe）
#
# 产物: <工作目录>/<TAG>/transcript_plain.txt / .srt / .json
#
# ⚠ 关键: 一定要传第 4 个参数（领域 prompt）。默认 prompt 往往是中文会议词表，
#   英文课不换 prompt 会让术语错得离谱，且首行会漏出 prompt 内容。

set -u

COURSE="${1:-}"; WORK="${2:-}"; LANG_="${3:-en}"; PROMPT="${4:-}"

if [ -z "$COURSE" ] || [ -z "$WORK" ]; then
  echo "用法: bash asr_batch.sh <课程目录> <工作目录> [语言] [领域prompt]" >&2
  exit 2
fi
if [ -z "${ASR_ROOT:-}" ]; then
  echo "[FATAL] 请先设置 ASR_ROOT（含 scripts/extract_audio.py 的目录）" >&2
  echo "        例: export ASR_ROOT=/path/to/tools/asr" >&2
  exit 2
fi

ASR_PY="${ASR_PY:-python}"
FFMPEG="${FFMPEG:-$ASR_ROOT/bin/ffmpeg.exe}"
mkdir -p "$WORK"

shopt -s nullglob nocaseglob
VIDEOS=("$COURSE"/*.mp4 "$COURSE"/**/*.mp4 "$COURSE"/*.mkv "$COURSE"/*.mov)
shopt -u nullglob nocaseglob

if [ ${#VIDEOS[@]} -eq 0 ]; then
  echo "[warn] 在 $COURSE 下没找到视频" >&2
  exit 1
fi

echo "找到 ${#VIDEOS[@]} 个视频；语言=$LANG_；prompt=${PROMPT:0:60}…"

for v in "${VIDEOS[@]}"; do
  base="$(basename "$v")"
  # 从文件名推 TAG：优先 "0922" 这类日期，其次 "Lecture 3"，否则用清理后的名字
  tag="$(echo "$base" | grep -oE '^[0-9]{4}' | head -1)"
  if [ -z "$tag" ]; then
    tag="$(echo "$base" | grep -oiE '(lecture|lec|l)[ _-]?[0-9]{1,2}' | grep -oE '[0-9]{1,2}' | head -1)"
    [ -n "$tag" ] && tag="L$(printf '%02d' "$tag")"
  fi
  [ -z "$tag" ] && tag="$(echo "${base%.*}" | tr -c 'A-Za-z0-9._-' '_' | cut -c1-40)"

  echo "########## $tag <- $base  $(date +%H:%M:%S)"
  mkdir -p "$WORK/$tag"

  if [ ! -f "$WORK/$tag/meeting_audio_16k.wav" ]; then
    "$ASR_PY" "$ASR_ROOT/scripts/extract_audio.py" \
      --src "$v" --out "$WORK/$tag" --ffmpeg "$FFMPEG" 2>&1 | tail -3
  else
    echo "[skip] 音频已存在"
  fi

  if [ ! -f "$WORK/$tag/transcript_plain.txt" ]; then
    "$ASR_PY" "$ASR_ROOT/scripts/transcribe.py" \
      --audio "$WORK/$tag/meeting_audio_16k.wav" \
      --out "$WORK/$tag" \
      --language "$LANG_" \
      ${PROMPT:+--prompt "$PROMPT"} \
      --compute-type int8_float16 2>&1 | tail -5
  else
    echo "[skip] 转写已存在"
  fi
  echo "########## $tag done $(date +%H:%M:%S)"
done

echo "ALL_DONE"
