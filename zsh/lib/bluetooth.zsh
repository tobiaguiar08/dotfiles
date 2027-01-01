# Bluetooth headset profile switching, for the first connected headset.

_bt_profile() {
  local card
  card=$(pactl list cards short | awk '$2 ~ /^bluez_card\./ { print $2; exit }')
  if [[ -z "$card" ]]; then
    print -u2 "no Bluetooth headset connected"
    return 1
  fi
  pactl set-card-profile "$card" "$1"
}

# In call mode (HFP) the headset mic works, but the headset button sends
# "hang up" instead of play/pause. Music mode (A2DP) is the reverse.
callmode() { _bt_profile headset-head-unit-msbc }
musicmode() { _bt_profile a2dp-sink }
