#!/usr/bin/env python3
"""Geekworm X1202 -> MQTT (Home Assistant discovery). Read-only: never shuts down, never toggles the charger.
Fuel gauge at I2C 0x36 (reg 2 = voltage, reg 4 = state of charge); GPIO6 = power-loss detect (1 = AC OK)."""
import json, os, signal, struct, subprocess, sys, time
import smbus2
import paho.mqtt.client as mqtt

def load_settings():
    """Interval from /data/options.json; MQTT login from the Supervisor (services: mqtt:want). Env vars override (testing)."""
    try:
        interval = int(json.load(open("/data/options.json")).get("interval", 30))
    except Exception:
        interval = 30
    if os.environ.get("MQTT_HOST"):
        return (os.environ["MQTT_HOST"], int(os.environ.get("MQTT_PORT", "1883")),
                os.environ.get("MQTT_USER"), os.environ.get("MQTT_PASS"), int(os.environ.get("INTERVAL", interval)))
    import urllib.request
    req = urllib.request.Request("http://supervisor/services/mqtt",
                                 headers={"Authorization": "Bearer " + os.environ["SUPERVISOR_TOKEN"]})
    d = json.load(urllib.request.urlopen(req, timeout=15))["data"]
    return d["host"], int(d["port"]), d.get("username"), d.get("password"), interval


HOST, PORT, USER, PASS, INTERVAL = load_settings()
ADDR, PLD_PIN = 0x36, "6"
BASE = "x1202"
STATE, AVAIL = f"{BASE}/state", f"{BASE}/availability"
DEVICE = {"identifiers": ["x1202_ups"], "name": "X1202 UPS", "manufacturer": "Geekworm", "model": "X1202"}


def log(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def swap16(v):
    return struct.unpack("<H", struct.pack(">H", v))[0]


def read_gauge(bus):
    voltage = swap16(bus.read_word_data(ADDR, 2)) * 1.25 / 1000 / 16
    capacity = min(100.0, swap16(bus.read_word_data(ADDR, 4)) / 256)
    return round(voltage, 3), round(capacity, 1)


def read_ac():
    """1 = AC adapter OK, 0 = power loss / adapter failure, None = could not read GPIO."""
    for cmd in (["gpioget", "--numeric", "-c", "gpiochip0", PLD_PIN], ["gpioget", "gpiochip0", PLD_PIN]):
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if out.returncode == 0 and out.stdout.strip():
                tok = out.stdout.strip().split()[-1].strip('"')
                if tok in ("0", "1"):
                    return int(tok)
                if "=" in tok:
                    return 1 if tok.split("=")[-1] == "active" else 0
        except Exception:
            pass
    return None


def discovery(client):
    common = {"state_topic": STATE, "availability_topic": AVAIL, "device": DEVICE, "expire_after": max(120, INTERVAL * 4)}
    items = {
        "sensor/x1202_ups/battery": {**common, "name": "Battery", "unique_id": "x1202_ups_battery", "device_class": "battery",
                                      "unit_of_measurement": "%", "state_class": "measurement", "value_template": "{{ value_json.battery }}"},
        "sensor/x1202_ups/voltage": {**common, "name": "Battery voltage", "unique_id": "x1202_ups_voltage", "device_class": "voltage",
                                      "unit_of_measurement": "V", "state_class": "measurement", "suggested_display_precision": 2,
                                      "value_template": "{{ value_json.voltage }}"},
        "binary_sensor/x1202_ups/ac_power": {**common, "name": "AC power", "unique_id": "x1202_ups_ac_power", "device_class": "power",
                                              "payload_on": "ON", "payload_off": "OFF", "value_template": "{{ value_json.ac_power }}"},
    }
    for topic, payload in items.items():
        client.publish(f"homeassistant/{topic}/config", json.dumps(payload), retain=True)


def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="x1202_ups")
    if USER:
        client.username_pw_set(USER, PASS)
    client.will_set(AVAIL, "offline", retain=True)
    client.on_connect = lambda c, u, f, rc, p=None: (discovery(c), c.publish(AVAIL, "online", retain=True), log(f"MQTT connected (rc={rc})"))
    client.connect_async(HOST, PORT, 60)
    client.loop_start()
    signal.signal(signal.SIGTERM, lambda *a: (client.publish(AVAIL, "offline", retain=True), time.sleep(0.5), sys.exit(0)))

    bus = smbus2.SMBus(1)
    last, last_log, errs = None, 0, 0
    while True:
        try:
            voltage, capacity = read_gauge(bus)
            ac = read_ac()
            payload = {"battery": capacity, "voltage": voltage}
            if ac is not None:
                payload["ac_power"] = "ON" if ac else "OFF"
            client.publish(STATE, json.dumps(payload))
            errs = 0
            key = (round(capacity), ac)
            if key != last or time.time() - last_log > 1800:   # quiet: only on change, plus a heartbeat every 30 min
                log(f"battery {capacity}% / {voltage} V / AC {'OK' if ac == 1 else 'LOST' if ac == 0 else 'unknown (GPIO unreadable)'}")
                last, last_log = key, time.time()
        except Exception as e:
            errs += 1
            if errs in (1, 10) or errs % 120 == 0:
                log(f"read error ({errs}): {e}")
        time.sleep(INTERVAL)


main()
