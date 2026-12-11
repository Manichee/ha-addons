# X1202 UPS (MQTT)

Publishes battery %, battery voltage and AC power state of a Geekworm X1202 UPS HAT (Raspberry Pi 5) to Home Assistant through MQTT discovery.

## Options

| Option | Default | Meaning |
|---|---|---|
| `interval` | `30` | Seconds between readings (10-3600) |

## Requirements

- I2C enabled on the host (fuel gauge at address `0x36`, bus 1).
- An MQTT broker available through the Supervisor (for example the Mosquitto broker add-on).

## Notes

- Read-only. It never shuts the system down and never toggles the charger pin.
- If the power-loss pin (GPIO 6 on `gpiochip0`) cannot be read, the AC power sensor still exists but shows "unknown" (it is not updated) and the log says so.
- The log only prints when the battery % or AC state changes, plus a heartbeat every 30 minutes.
