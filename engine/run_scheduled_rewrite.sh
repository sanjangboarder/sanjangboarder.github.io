#!/bin/bash
# ==============================================================================
# Hourly Web Journal Rewrite Scheduler (cron-safe)
# - Runs 10 Korean posts per hour in priority cascade:
#   en-paired -> 2025-2026 -> 2022-2024 (sets noindex: false + R2 WebP, skips <700 chars)
# - Uses flock to prevent overlap, pause file kill-switch, validate_posts.py gate,
#   and safe post-only commit/push.
# ==============================================================================
set -uo pipefail

export TZ="Asia/Seoul"
export HOME="/home/ubuntu"
export PATH="/home/ubuntu/.local/bin:/usr/local/bin:/usr/bin:/bin:${PATH:-}"

REPO_DIR="/home/ubuntu/github_blog"
LOG_FILE="${REPO_DIR}/engine/data/rewrite_cron.log"
PAUSE_FILE="${REPO_DIR}/engine/data/PAUSE_REWRITE"
LOCK_FILE="/tmp/github_blog_rewrite.lock"
BATCH_LIMIT="${REWRITE_BATCH_LIMIT:-10}"
MODEL="${REWRITE_MODEL:-gemini-helium-medium}"
SKIP_DATES="${REWRITE_SKIP_DATES:-2027-01-01}"
MIN_WEEKLY_QUOTA="${REWRITE_MIN_WEEKLY_QUOTA:-50}"
MIN_5H_QUOTA="${REWRITE_MIN_5H_QUOTA:-20}"
DRY_RUN=0

if [ "${1:-}" = "--dry-run" ]; then
    DRY_RUN=1
fi

mkdir -p "${REPO_DIR}/engine/data"
cd "${REPO_DIR}" || exit 1

# Rotate log if > 2MB (keep last 2000 lines)
if [ -f "${LOG_FILE}" ] && [ "$(wc -c < "${LOG_FILE}")" -gt 2097152 ]; then
    tail -n 2000 "${LOG_FILE}" > "${LOG_FILE}.tmp" && mv "${LOG_FILE}.tmp" "${LOG_FILE}"
fi

# Non-blocking flock to prevent overlapping runs
exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [SKIP] Another rewrite batch is already running." >> "${LOG_FILE}"
    exit 0
fi

# Pause kill-switch
if [ -f "${PAUSE_FILE}" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [PAUSED] PAUSE_REWRITE present; skipping batch." >> "${LOG_FILE}"
    exit 0
fi

# Holiday / explicit skip-date guard (KST)
TODAY_KST="$(date '+%Y-%m-%d')"
for d in ${SKIP_DATES}; do
    if [ "${TODAY_KST}" = "${d}" ]; then
        if [ "${DRY_RUN}" -eq 1 ]; then
            echo "[DRY-RUN] [SKIP_DATE] ${TODAY_KST} is in REWRITE_SKIP_DATES (${SKIP_DATES}); batch paused."
        else
            echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [SKIP_DATE] ${TODAY_KST} is in REWRITE_SKIP_DATES (${SKIP_DATES}); skipping batch." >> "${LOG_FILE}"
        fi
        exit 0
    fi
done

if [ "${DRY_RUN}" -eq 1 ]; then
    .venv/bin/python engine/rewrite_ko_journal.py \
        --wave auto \
        --limit "${BATCH_LIMIT}" \
        --model "${MODEL}" \
        --index-rewritten \
        --min-chars 700 \
        --dry-run
    exit $?
fi

TIMESTAMP="$(date '+%Y-%m-%d %H:%M:%S KST')"
echo "" >> "${LOG_FILE}"
echo "[${TIMESTAMP}] [START] Hourly batch limit=${BATCH_LIMIT} model=${MODEL}" >> "${LOG_FILE}"

.venv/bin/python engine/rewrite_ko_journal.py \
    --wave auto \
    --limit "${BATCH_LIMIT}" \
    --model "${MODEL}" \
    --index-rewritten \
    --min-chars 700 \
    --min-weekly-quota "${MIN_WEEKLY_QUOTA}" \
    --min-5h-quota "${MIN_5H_QUOTA}" \
    --timeout 180 \
    --retries 2 >> "${LOG_FILE}" 2>&1
PY_RC=$?
echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [BATCH_EXIT] rc=${PY_RC}" >> "${LOG_FILE}"

CHANGED_POSTS="$(git diff --name-only src/content/posts/ || true)"
if [ -n "${CHANGED_POSTS}" ]; then
    if .venv/bin/python engine/validate_posts.py >> "${LOG_FILE}" 2>&1; then
        COUNT="$(printf '%s\n' "${CHANGED_POSTS}" | grep -c '.' || echo 0)"
        git add -u src/content/posts/
        git commit -m "chore(content): rewrite ${COUNT} Korean posts to Web Journal Edition" >> "${LOG_FILE}" 2>&1 || true
        echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [COMMIT] Committed ${COUNT} rewritten post(s)." >> "${LOG_FILE}"
    else
        echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [ERROR] validate_posts.py failed; skipping commit/push." >> "${LOG_FILE}"
        exit 1
    fi
else
    echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [INFO] No modified posts to commit." >> "${LOG_FILE}"
fi

UNPUSHED="$(git log origin/main..HEAD --oneline 2>/dev/null || true)"
if [ -n "${UNPUSHED}" ]; then
    if git push origin main >> "${LOG_FILE}" 2>&1; then
        echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [PUSH] Pushed successfully to origin/main." >> "${LOG_FILE}"
    else
        echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [WARN] git push failed; commit kept locally." >> "${LOG_FILE}"
    fi
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S KST')] [END] Batch cycle complete." >> "${LOG_FILE}"
exit 0
