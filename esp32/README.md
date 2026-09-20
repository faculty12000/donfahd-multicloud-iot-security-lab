# Optional ESP32 client

This PlatformIO example uses a classic `esp32dev` board and publishes changing **simulated** readings. No sensor or pump is required. The Python simulator is the default way to run the complete lab without hardware.

## Build and configure

1. Install PlatformIO Core or the PlatformIO IDE extension.
2. Copy `include/secrets.example.h` to `include/secrets.h` (ignored by Git).
3. Add Wi-Fi credentials. Choose one unique device identity, e.g. `device01`; stop any simulator using that identity during the hardware demo. Copy its leaf certificate/private key and the CA certificate into the PEM strings. **Never copy the CA private key to a device.**
4. Set `MQTT_HOST` to a private-LAN DNS hostname reachable from the ESP32 that is also a subject alternative name in the broker certificate. The generator supports additional names with `--broker-dns`; adding a new name does not overwrite an existing broker identity. Docker service names are generally not reachable from hardware. Keep `MQTT_TLS = true` and port `8883`.
5. Run from this directory:

```sh
pio run
pio run --target upload
pio device monitor
```

The public example compiles without secrets but refuses to connect until configured. TLS validates both CA trust and server identity; there is no `setInsecure()` fallback. The client waits for NTP before connection so certificate validity periods can be checked. Replace public NTP hostnames with a trusted private NTP server for an isolated network. Standard SNTP is not authenticated; protecting time and boot state is a future hardware hardening exercise.

The repository binds broker ports to loopback by default. Physical hardware needs an explicit private-LAN bind, a host firewall restricted to that lab subnet/device, and a matching broker SAN. Do not expose port 1883 or any admin UI to the Internet. Follow the certificate generator's LAN-host option in [hardening](../docs/hardening.md), and regenerate the broker identity when changing its name/address. Do not weaken certificate verification to bypass a hostname mismatch.

The firmware reconnects Wi-Fi and MQTT with bounded backoff, validates incoming virtual commands, and reports failures without printing credentials. PubSubClient publishes QoS 0; network interruptions can lose samples. The virtual pump changes only an in-memory boolean, never a GPIO or relay. Private keys stored in an ordinary firmware image can be extracted; production protection requires secure boot, flash encryption and appropriate provisioning.

## Add real sensors

Replace the four simulated numeric assignments in `publishTelemetry()` with readings captured by a small `readSensors()` helper. Preserve JSON field names, percentages and Celsius units. Validate ranges and discard failed/NaN readings instead of serializing bogus values.

| Sensor | Suggested adaptation |
| --- | --- |
| DHT22 | Add the maintained DHT driver, wire data to a suitable GPIO with the required pull-up, and read at intervals of at least two seconds. Use `temperature_c` and `humidity_pct`. Do not repeatedly retry in a tight loop. |
| BME280 | Add a BME280 driver, wire I²C SDA/SCL and confirm its 0x76/0x77 address. Convert pressure separately if you later extend the schema. |
| DS18B20 | Add OneWire and DallasTemperature drivers, wire the required data pull-up, and read non-blockingly. Reject disconnected and power-up sentinel values; publish Celsius as `water_temperature_c`. |
| Capacitive moisture | Use an ADC1 input suitable for your exact board while Wi-Fi is active. Never exceed the board's ADC voltage. Calibrate dry/wet readings locally and clamp mapped values to 0–100 for `moisture_pct`. |

Sensor supply voltages, pull-up values and pin capabilities vary; use your board and sensor data sheets. Hardware actuation is intentionally outside this starter example.

Pins verified against official releases on 2026-09-19: [Espressif32 platform 7.1.3](https://github.com/platformio/platform-espressif32/releases/tag/v7.1.3), [ArduinoJson 7.4.3](https://github.com/bblanchon/ArduinoJson/releases/tag/v7.4.3), [PubSubClient 2.8](https://github.com/knolleary/pubsubclient/releases/tag/v2.8). PubSubClient 2.8 remains the latest tagged upstream release at verification time. This PlatformIO platform selects its maintained Arduino 2.0.17 package; do not assume it is Arduino core 3.x.

## Build evidence

`python -m platformio run -d esp32 -j 2` completed successfully on 2026-09-19 with the public secrets template. RAM use was 39,492/327,680 bytes and flash use 639,441/1,310,720 bytes. On this Windows host the toolchain required a short `PLATFORMIO_CORE_DIR` (`work/pio` under the repository); the first longer path failed before compilation. No firmware upload, real Wi-Fi connection, physical sensor reading or hardware TLS exchange was executed.
