
// ---------------------------------------------------------------------------
// Improv Wi-Fi over serial (https://www.improv-wifi.com/serial/), added by the
// Scan & Control build (github.com/ldijkman/Tasmota-android-test, GPL-3.0).
// ESP Web Tools sends the Wi-Fi name + password over USB right after flashing;
// we test them, store them in the IotWebConf settings and restart.
// The AP password (needed by IotWebConf, min. 8 chars; also the "admin" login of
// the settings page): our flash page can send it inside the password field,
// after a 0x1F separator ("wifi-password\x1Fsetup-password"). Without it, an
// empty AP password becomes the Wi-Fi password (or the thing name when the
// Wi-Fi password is shorter than 8 characters).
// ---------------------------------------------------------------------------
#ifndef IMPROV_FW_VERSION
#define IMPROV_FW_VERSION "208e3e6-sc3"
#endif

#include <vector>
#include <algorithm>

static uint8_t improv_buf[256];
static size_t improv_len = 0;

static void improv_send(uint8_t type, const uint8_t *data, uint8_t len)
{
  uint8_t p[300];
  size_t n = 0;
  memcpy(p, "IMPROV", 6);
  n = 6;
  p[n++] = 1; // version
  p[n++] = type;
  p[n++] = len;
  memcpy(p + n, data, len);
  n += len;
  uint8_t sum = 0;
  for (size_t i = 0; i < n; i++)
    sum += p[i];
  p[n++] = sum;
  p[n++] = '\n';
  Serial.write(p, n);
  Serial.flush();
}

static void improv_state(uint8_t s) { improv_send(0x01, &s, 1); }
static void improv_error(uint8_t e) { improv_send(0x02, &e, 1); }

// RPC result: command, total length, then [len][string] for each string
static void improv_result(uint8_t cmd, const std::vector<String> &strs)
{
  uint8_t d[250];
  size_t n = 2;
  for (auto &s : strs)
  {
    size_t l = s.length();
    if (n + 1 + l > sizeof(d))
      break;
    d[n++] = l;
    memcpy(d + n, s.c_str(), l);
    n += l;
  }
  d[0] = cmd;
  d[1] = n - 2;
  improv_send(0x04, d, n);
}

static String improv_url()
{
  return "http://" + WiFi.localIP().toString() + "/";
}

static void improv_wifi(const char *ssid, const char *pass, const char *setup)
{
  improv_state(0x03); // provisioning
  improv_error(0x00);
  WiFi.mode(WIFI_AP_STA);
  WiFi.begin(ssid, pass);
  unsigned long t = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t < 20000)
    delay(100);
  if (WiFi.status() != WL_CONNECTED)
  {
    WiFi.disconnect();
    improv_error(0x03); // unable to connect
    improv_state(0x02); // ready again
    return;
  }
  auto ss = (iotwebconf::Parameter *)iotWebConf.getWifiSsidParameter();
  auto sp = (iotwebconf::Parameter *)iotWebConf.getWifiPasswordParameter();
  auto ap = (iotwebconf::Parameter *)iotWebConf.getApPasswordParameter();
  strlcpy(ss->valueBuffer, ssid, ss->getLength());
  strlcpy(sp->valueBuffer, pass, sp->getLength());
  if (strlen(setup) >= 8)
    strlcpy(ap->valueBuffer, setup, ap->getLength());
  else if (ap->valueBuffer[0] == '\0')
    strlcpy(ap->valueBuffer, strlen(pass) >= 8 ? pass : thingName.c_str(), ap->getLength());
  iotWebConf.saveConfig();
  improv_state(0x04); // provisioned
  improv_result(0x01, {improv_url()});
  delay(1500);
  ESP.restart();
}

static void improv_packet(uint8_t type, const uint8_t *d, uint8_t len)
{
  if (type != 0x03 || len < 2)
    return;
  uint8_t cmd = d[0];
  if (cmd == 0x01) // send Wi-Fi settings
  {
    uint8_t sl = d[2];
    if (3 + sl > len)
      return improv_error(0x01);
    uint8_t pl = d[3 + sl];
    if (4 + sl + pl > len)
      return improv_error(0x01);
    char ssid[65] = {0}, pass[200] = {0};
    memcpy(ssid, d + 3, std::min<int>(sl, 64));
    memcpy(pass, d + 4 + sl, std::min<int>(pl, 199));
    char *sep = strchr(pass, 0x1F), *setup = (char *)"";
    if (sep)
    {
      *sep = 0;
      setup = sep + 1;
    }
    improv_wifi(ssid, pass, setup);
  }
  else if (cmd == 0x02) // current state
  {
    if (WiFi.status() == WL_CONNECTED && iotWebConf.getState() == iotwebconf::NetworkState::OnLine)
    {
      improv_state(0x04);
      improv_result(0x02, {improv_url()});
    }
    else
      improv_state(0x02);
  }
  else if (cmd == 0x03) // device info
    improv_result(0x03, {"esp32cam-rtsp", IMPROV_FW_VERSION, "ESP32-S3", thingName});
  else if (cmd == 0x04) // Wi-Fi networks
  {
    int n = WiFi.scanNetworks();
    for (int i = 0; i < n; i++)
      improv_result(0x04, {WiFi.SSID(i), String(WiFi.RSSI(i)), WiFi.encryptionType(i) == WIFI_AUTH_OPEN ? "NO" : "YES"});
    improv_result(0x04, {});
    WiFi.scanDelete();
  }
  else
    improv_error(0x02); // unknown command
}

void improv_loop()
{
  while (Serial.available())
  {
    uint8_t b = Serial.read();
    if (improv_len < 6 && b != (uint8_t)"IMPROV"[improv_len])
    {
      improv_len = (b == 'I') ? 1 : 0;
      if (b == 'I')
        improv_buf[0] = b;
      continue;
    }
    improv_buf[improv_len++] = b;
    if (improv_len >= 9)
    {
      uint8_t len = improv_buf[8];
      if (improv_len == (size_t)(9 + len + 1))
      {
        uint8_t sum = 0;
        for (size_t i = 0; i < improv_len - 1; i++)
          sum += improv_buf[i];
        if (improv_buf[6] == 1 && sum == improv_buf[improv_len - 1])
          improv_packet(improv_buf[7], improv_buf + 9, len);
        improv_len = 0;
      }
    }
    if (improv_len >= sizeof(improv_buf))
      improv_len = 0;
  }
}
