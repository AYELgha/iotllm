import argparse
import json
import os
import random
import time
from datetime import datetime, timezone

from dotenv import load_dotenv
import paho.mqtt.client as mqtt

load_dotenv()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--site", required=True)
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--host", default=os.environ.get("MQTT_BROKER_HOST", "localhost"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MQTT_BROKER_PORT", "1883")))
    args = parser.parse_args()

    username = os.environ.get("MQTT_USERNAME")
    password = os.environ.get("MQTT_PASSWORD")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if username:
        client.username_pw_set(username, password)

    client.connect(args.host, args.port, keepalive=60)

    sensor_types = [
        ("soil_moisture", "%", 20.0, 60.0),
        ("temperature", "C", 10.0, 40.0),
        ("humidity", "%", 30.0, 90.0),
    ]

    try:
        while True:
            for sensor_type, unit, lo, hi in sensor_types:
                value = round(random.uniform(lo, hi), 2)
                payload = {
                    "site": args.site,
                    "sensor_type": sensor_type,
                    "value": value,
                    "unit": unit,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                topic = f"farm/{args.site}/sensor/{sensor_type}"
                client.publish(topic, json.dumps(payload), qos=0, retain=False)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

