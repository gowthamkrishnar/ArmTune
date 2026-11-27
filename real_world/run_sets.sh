#!/bin/zsh
# Run ArmTune on the reputed functions gently: one function at a time, low priority
# (taskpolicy utility clamp: mostly efficiency cores), with cooling breaks.
#
#   zsh real_world/run_sets.sh            all sets
#   zsh real_world/run_sets.sh 2          start at set 2
#   SKIP="generic_fls" zsh real_world/run_sets.sh 2
#
# The Gemini free tier allows 20 requests a day per model, so when a model fails (quota
# or overload) the function is retried with the next model in MODELS.

cd "${0:A:h}/.."
MODELS=(${=MODELS:-gemini-3.6-flash gemini-3.5-flash gemini-3.8-flash gemini-3.7-flash gemini-flash-latest})
ROUNDS=${ROUNDS:-3}
FN_BREAK=${FN_BREAK:-120}    # seconds between functions
SET_BREAK=${SET_BREAK:-300}  # seconds between sets
START=${1:-1}
SKIP=(${=SKIP:-})
REPORT=real_world/reputed/.armtune/report.md

sets=(
  "fmix32 fmix64 XXH32_round XXH32_avalanche XXH64_avalanche"   # 1: hash mixing (MurmurHash3, xxHash)
  "generic_fls generic___ffs __sw_hweight32"                     # 2: Linux kernel bit helpers
  "musl_isdigit musl_toupper sqlite3VarintLen"                   # 3: musl libc, SQLite
)

m=1  # index into MODELS; models that ran out stay skipped for the rest of the run
for i in {$START..${#sets}}; do
  echo "=== set $i: ${sets[$i]}  ($(date +%H:%M))"
  first=1
  for fn in ${=sets[$i]}; do
    (( ${SKIP[(Ie)$fn]} )) && { echo "--- $fn skipped"; continue; }
    (( first )) || { echo "--- cooling ${FN_BREAK}s"; sleep $FN_BREAK; }
    first=0
    while (( m <= ${#MODELS} )); do
      echo "--- $fn with ${MODELS[$m]}  ($(date +%H:%M))"
      taskpolicy -c utility .venv/bin/armtune optimize real_world/reputed \
        --function "$fn" --model "${MODELS[$m]}" --rounds "$ROUNDS" 2>&1 \
        | grep -v "^  checking \|^  ready \|^  skipped "
      grep -q "^| \`$fn\` | .* | error" $REPORT || break
      grep "^| \`$fn\` |" $REPORT | cut -c1-160
      echo "--- ${MODELS[$m]} failed; switching model"
      (( m++ ))
      sleep 30
    done
    (( m > ${#MODELS} )) && { echo "=== every model is out of quota; stopping"; exit 1; }
  done
  (( i < ${#sets} )) && { echo "=== set break ${SET_BREAK}s"; sleep $SET_BREAK; }
done
echo "=== all sets done ($(date +%H:%M))"
