#pragma once

// Copy to secrets.h (gitignored). Never share the populated file or firmware.
constexpr char WIFI_SSID[] = "";
constexpr char WIFI_PASSWORD[] = "";
// Use a DNS name/IP on your private lab LAN that appears in the broker SAN.
// Docker's service name is normally not resolvable by a physical ESP32.
constexpr char MQTT_HOST[] = "iot-lab.local";
constexpr unsigned short MQTT_PORT = 8883;
constexpr bool MQTT_TLS = true;
constexpr char DEVICE_ID[] = "device01";

// PEM CA certificate and this device's unique leaf identity, never the CA key.
// Example syntax: R"PEM(-----BEGIN CERTIFICATE-----
// ...
// -----END CERTIFICATE-----)PEM";
constexpr char CA_CERT[] = "";
constexpr char CLIENT_CERT[] = "";
constexpr char CLIENT_KEY[] = "";

// NTP is needed before verifying X.509 validity periods. A private NTP server
// can replace these hostnames when running a fully isolated lab.
constexpr char NTP_SERVER_1[] = "pool.ntp.org";
constexpr char NTP_SERVER_2[] = "time.cloudflare.com";
