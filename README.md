# Home Assistant add-ons

Personal Home Assistant add-ons.

## Add this repository

In Home Assistant: **Settings → Add-ons → Add-on store → ⋮ → Repositories** and add:

```
https://github.com/Manichee/ha-addons
```

## Add-ons

### X1202 UPS (MQTT)

Reads a Geekworm X1202 UPS HAT on a Raspberry Pi 5 (fuel gauge on I2C `0x36`, power-loss pin on GPIO 6) and publishes it to Home Assistant over MQTT discovery:

- Battery (%)
- Battery voltage (V)
- AC power (on/off)

It is read-only: it never shuts the host down and never switches the charger. Needs the Mosquitto broker (or any broker offered through the Supervisor's MQTT service).

Updates: bump `version` in `x1202_mqtt/config.yaml`; Home Assistant then offers the update.
