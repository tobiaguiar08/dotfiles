# Bluetooth headset (WH202A) profile switching.

# In call mode (HFP) the headset mic works, but the headset button sends
# "hang up" instead of play/pause. Music mode (A2DP) is the reverse.
alias callmode='pactl set-card-profile bluez_card.00_00_00_00_00_00 headset-head-unit-msbc'
alias musicmode='pactl set-card-profile bluez_card.00_00_00_00_00_00 a2dp-sink'
