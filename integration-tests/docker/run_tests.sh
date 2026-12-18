#!/bin/bash
# Runs the Robot suite once through the base image entrypoint, stops it after TESTS_TIMEOUT seconds,
# prints the result to the log and keeps the container running so the result stays readable.
# The readiness probe checks ${ROBOT_HOME}/output/result.txt for "RESULT: TESTS PASSED".

TESTS_TIMEOUT=${TESTS_TIMEOUT:-300}
RESULT_FILE="${ROBOT_HOME}/output/result.txt"

cd "${ROBOT_HOME}" || exit 1
rm -f "${RESULT_FILE}"

# Run in a new session so that the whole process tree (entrypoint, robot) can be stopped on timeout
setsid /docker-entrypoint.sh run-robot-without-ttyd &
run_pid=$!

_term() {
    kill -TERM -- -"${run_pid}" 2>/dev/null
    exit 0
}
trap _term TERM INT

timed_out=false
elapsed=0
while kill -0 "${run_pid}" 2>/dev/null; do
    if (( elapsed >= TESTS_TIMEOUT )); then
        timed_out=true
        kill -TERM -- -"${run_pid}" 2>/dev/null
        sleep 10
        kill -KILL -- -"${run_pid}" 2>/dev/null
        break
    fi
    sleep 1
    (( elapsed++ ))
done
wait "${run_pid}" 2>/dev/null

if [[ "${timed_out}" == "true" ]]; then
    echo "Integration tests did not finish within the time limit of ${TESTS_TIMEOUT} seconds" > "${RESULT_FILE}"
    echo "RESULT: TESTS FAILED" >> "${RESULT_FILE}"
elif ! grep -q "^RESULT: " "${RESULT_FILE}" 2>/dev/null; then
    # The service checker failed or Robot produced no result
    echo "Integration tests did not produce a result" >> "${RESULT_FILE}"
    echo "RESULT: TESTS FAILED" >> "${RESULT_FILE}"
fi

cat "${RESULT_FILE}"

# Keep the container alive; the result is read from the log and readiness
sleep infinity &
wait $!
