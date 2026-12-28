# Populate from the unloaded tray and a known test mass after mounting.
# Change both values together. Counts per gram may be negative.
ZERO_COUNTS = None
COUNTS_PER_G = None
STABILITY_G = None
# Logic analyser only. Disconnect motor supplies, brake, locks and the Z driver.
ALLOW_PIN_TEST = False


# Automatic mode is armed locally only after commissioning. Never store test
# travel counts in a field build. See controller/README.md for the schema.
AUTO_ENABLED = False
PROFILE = None
DEBOUNCE_MS = 60
LEASE_MS = 1500
MAX_TICK_MS = 200
CYCLE_MS = 300000
QR_MS = 90000
DOOR_MS = 45000
BRAKE_TIMEOUT_MS = 1500
HANDOFF_MS = 15000
WEIGH_MS = 1800
