#include <Arduino.h>
#include <ArduinoJson.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <cmath>
#include <ctime>

#if __has_include("secrets.h")
#include "secrets.h"
#else
// Allows CI builds without credentials; setup refuses network use until filled.
#include "secrets.example.h"
#endif

namespace {
WiFiClient plaintextClient;
WiFiClientSecure tlsClient;
PubSubClient mqtt;
String telemetryTopic;
String commandsTopic;
bool configured = false;
bool virtualPump = false;
unsigned long lastPublish = 0;
unsigned long lastWifiRetry = 0;
unsigned long lastMqttRetry = 0;
unsigned long mqttRetryMs = 1000;
constexpr unsigned long publishIntervalMs = 5000;
constexpr time_t plausibleTime = 1735689600; // 2025-01-01; rejects unset clocks.

void onCommand(char *topic, byte *payload, unsigned int length) {
    if (commandsTopic != topic || length > 256) return;
    JsonDocument doc;
    if (deserializeJson(doc, payload, length)) {
        Serial.println("COMMAND_REJECTED: invalid JSON");
        return;
    }
    const char *command = doc["command"] | "";
    const char *state = doc["state"] | "";
    if (strcmp(command, "pump") != 0 || (strcmp(state, "ON") != 0 && strcmp(state, "OFF") != 0)) {
        Serial.println("COMMAND_REJECTED: expected pump ON/OFF");
        return;
    }
    // Harmless virtual actuator only. No GPIO, relay, or physical pump control.
    virtualPump = strcmp(state, "ON") == 0;
    Serial.printf("COMMAND_RECEIVED: PUMP STATE CHANGED TO %s (virtual)\n", state);
}

void publishTelemetry() {
    const time_t now = time(nullptr);
    if (now < plausibleTime) return;
    struct tm utc {};
    gmtime_r(&now, &utc);
    char timestamp[25];
    strftime(timestamp, sizeof(timestamp), "%Y-%m-%dT%H:%M:%SZ", &utc);
    // Replace these simulated sensor values with readSensors when adding hardware.
    const double wave = std::sin(static_cast<double>(millis()) / 60000.0);
    JsonDocument doc;
    doc["device_id"] = DEVICE_ID;
    doc["timestamp"] = timestamp;
    doc["temperature_c"] = 25.0 + 2.5 * wave;
    doc["humidity_pct"] = 64.0 - 5.0 * wave;
    doc["water_temperature_c"] = 23.0 + wave;
    doc["moisture_pct"] = 60.0 + 3.0 * wave;
    doc["water_level"] = "OK";
    doc["pump_state"] = virtualPump;
    char payload[512];
    const size_t length = serializeJson(doc, payload, sizeof(payload));
    if (length == 0 || length >= sizeof(payload) ||
        !mqtt.publish(telemetryTopic.c_str(), reinterpret_cast<const uint8_t *>(payload), length, false)) {
        Serial.println("PUBLISH_FAILED: reconnect or buffer check required");
    } else {
        Serial.println("TELEMETRY_SENT");
    }
}
} // namespace

void setup() {
    Serial.begin(115200);
    configured = strlen(WIFI_SSID) > 0 && strlen(DEVICE_ID) > 0;
    if (MQTT_TLS && (strlen(CA_CERT) == 0 || strlen(CLIENT_CERT) == 0 || strlen(CLIENT_KEY) == 0)) {
        configured = false;
    }
    if (!configured) {
        Serial.println("SETUP_REQUIRED: fill include/secrets.h with Wi-Fi and device certificates");
        return;
    }
    if (MQTT_TLS) {
        tlsClient.setCACert(CA_CERT);
        tlsClient.setCertificate(CLIENT_CERT);
        tlsClient.setPrivateKey(CLIENT_KEY);
        tlsClient.setHandshakeTimeout(15);
        mqtt.setClient(tlsClient); // Never call setInsecure().
    } else {
        Serial.println("WARNING: LAB ONLY plaintext MQTT; isolated private LAN only");
        mqtt.setClient(plaintextClient);
    }
    mqtt.setServer(MQTT_HOST, MQTT_PORT);
    mqtt.setCallback(onCommand);
    mqtt.setBufferSize(1024);
    mqtt.setSocketTimeout(15);
    mqtt.setKeepAlive(30);
    telemetryTopic = String("devices/") + DEVICE_ID + "/telemetry";
    commandsTopic = String("devices/") + DEVICE_ID + "/commands";
    WiFi.mode(WIFI_STA);
    WiFi.setAutoReconnect(true);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    configTime(0, 0, NTP_SERVER_1, NTP_SERVER_2);
}

void loop() {
    if (!configured) { delay(1000); return; }
    const unsigned long nowMs = millis();
    if (WiFi.status() != WL_CONNECTED) {
        if (nowMs - lastWifiRetry >= 10000) {
            lastWifiRetry = nowMs;
            Serial.println("WIFI_RECONNECTING");
            WiFi.reconnect();
        }
        delay(20);
        return;
    }
    // X.509 validity cannot be verified without a plausible synchronized clock.
    // Also require valid time in plaintext mode so every payload is timestamped.
    if (time(nullptr) < plausibleTime) {
        if (nowMs - lastMqttRetry >= 10000) {
            lastMqttRetry = nowMs;
            Serial.println("WAITING_FOR_NTP: MQTT paused until clock is valid");
        }
        delay(20);
        return;
    }
    if (!mqtt.connected()) {
        if (nowMs - lastMqttRetry < mqttRetryMs) { delay(20); return; }
        lastMqttRetry = nowMs;
        const String clientId = String(DEVICE_ID) + "-esp32";
        if (mqtt.connect(clientId.c_str())) {
            if (!mqtt.subscribe(commandsTopic.c_str(), 1)) {
                Serial.println("SUBSCRIBE_FAILED");
                mqtt.disconnect();
                return;
            }
            mqttRetryMs = 1000;
            Serial.println("MQTT_CONNECTED");
        } else {
            Serial.printf("MQTT_CONNECT_FAILED: state=%d; check time, CA, SAN, identity and ACL\n", mqtt.state());
            mqttRetryMs = min(mqttRetryMs * 2UL, 30000UL);
            return;
        }
    }
    mqtt.loop();
    if (nowMs - lastPublish >= publishIntervalMs) {
        lastPublish = nowMs;
        publishTelemetry();
    }
    delay(10);
}
