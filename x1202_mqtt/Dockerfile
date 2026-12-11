FROM python:3.13-alpine

RUN (apk add --no-cache libgpiod-tools || apk add --no-cache libgpiod || true) \
 && pip install --no-cache-dir smbus2 paho-mqtt

COPY x1202.py /
CMD [ "python3", "-u", "/x1202.py" ]
