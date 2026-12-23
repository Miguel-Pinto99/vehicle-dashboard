#!/bin/bash
# Run inside the container while the launch file is up: smoke_test.sh no-can|can
set -eo pipefail
source /root/catkin_ws/devel/setup.bash
LOG=/tmp/launch.log

fail() {
    echo "SMOKE TEST FAILED: $1"
    cat "$LOG"
    tail -n 15 /root/.ros/log/latest/dashboard_node*.log || true
    echo "--- dashboard run on its own ---"
    timeout -s KILL 30 python3 -X faulthandler \
        /root/catkin_ws/src/vehicle_dashboard/scripts/dashboard_node.py 2>&1 | tail -n 60
    exit 1
}

wait_for_log() {
    for _ in $(seq 90); do
        grep -q "$1" "$LOG" && return 0
        sleep 1
    done
    fail "log never showed: $1"
}

check_layout() {
    ! grep -q "too much iteration" "$LOG" || fail "the layout never settles"
}

check_nodes() {
    for node in /can_node /warning_node /dashboard_node; do
        timeout 30 rosnode ping -c1 "$node" | grep -q "xmlrpc reply" || fail "$node is not alive"
    done
    ! grep -q "Traceback" "$LOG" || fail "a node raised an exception"
}

case "$1" in
no-can)
    wait_for_log "CAN interface 'can0' unavailable"
    wait_for_log "No GPS receiver is read"
    sleep 15
    check_nodes

    # Low battery, reverse gear and an open door at speed, as typed in rqt.
    timeout 30 rostopic echo -n1 /warning_messages >/tmp/warnings.txt &
    echo_pid=$!
    sleep 3
    timeout -s KILL 30 rostopic pub -1 /can_messages vehicle_dashboard/Can_msg \
        "{mudanca: Reverse, velocidade: 40, porta_outras: true, intensidade_ac: 2, autonomia_perc: 5}"
    wait "$echo_pid" || fail "no warnings were published"
    cat /tmp/warnings.txt
    for warning in porta ac reverse autonomia; do
        grep -q "^$warning: True" /tmp/warnings.txt || fail "warning $warning is missing"
    done

    # The warnings no sensor raises yet still have to be drawn without errors.
    timeout -s KILL 30 rostopic pub -1 /warning_messages vehicle_dashboard/Warning_msg \
        "{carregar: true, limite_velocidade: true, proximidade: true}"
    sleep 5
    check_nodes
    check_layout
    ;;
can)
    wait_for_log "Reading CAN interface 'can0'"
    timeout 60 rostopic echo -n1 /can_messages/velocidade >/tmp/speed.txt &
    echo_pid=$!
    sleep 3
    python3 - <<'PY'
import time

import can

bus = can.interface.Bus(channel="can0", interface="socketcan")
for _ in range(5):
    bus.send(can.Message(arbitration_id=0x412, data=[0, 50, 0, 1, 0, 0, 0, 0],
                         is_extended_id=False))
    time.sleep(1)
PY
    wait "$echo_pid" || fail "no CAN message reached the topic"
    grep -q "^50$" /tmp/speed.txt || fail "wrong speed: $(cat /tmp/speed.txt)"
    check_nodes
    ;;
*)
    fail "unknown phase: $1"
    ;;
esac
echo "Smoke test '$1' passed"
