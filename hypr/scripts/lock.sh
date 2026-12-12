#!/bin/sh
# Run hyprlock and start it again if it dies without an unlock.
# Needs misc:allow_session_lock_restore = true in hyprland.conf.
set -eu

locker=${LOCKER:-hyprlock}
max_fails=${LOCK_MAX_FAILS:-5}
# A run this long (seconds) was healthy: forget earlier failures.
healthy=${LOCK_HEALTHY_SECS:-60}

# One supervisor at a time; a second lock request is a no-op.
exec 9>"${XDG_RUNTIME_DIR:?}/lock.sh.lock"
flock -n 9 || exit 0

fails=0
while :; do
	start=$(date +%s)
	status=0
	"$locker" || status=$?
	[ "$status" -eq 0 ] && exit 0
	[ $(($(date +%s) - start)) -ge "$healthy" ] && fails=0
	fails=$((fails + 1))
	logger -t lock.sh -- "$locker died, status $status ($fails/$max_fails)"
	[ "$fails" -ge "$max_fails" ] && exit 1
	sleep 1
done
