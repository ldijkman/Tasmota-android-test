# Tapo test harness (21 Dec 2026)

Tests `Tapo.java` (KLAP client) on a PC/sandbox without Android:

```
git clone --depth 1 https://github.com/stleary/JSON-java.git /tmp/jsonsrc     # org.json (Maven Central is blocked in the sandbox)
mkdir -p /tmp/tt && cp -r tools/tapo/stubs /tmp/tt/src
cp plafond-led-app/app/src/main/java/nl/dijkman/plafondled/Tapo.java /tmp/tt/src/nl/dijkman/plafondled/
javac -nowarn -d /tmp/tt/out $(find /tmp/tt/src /tmp/jsonsrc/src/main/java -name "*.java")
sudo python3 tools/tapo/fake_tapo.py &      # fake P110 on 127.0.0.1:80, KLAP v2, account luberth@example.com / "secret pw"
java -cp /tmp/tt/out nl.dijkman.plafondled.T
```
`stubs/` = tiny stand-ins for android.content.Context/SharedPreferences, android.util.Base64, Home, Ikea, plus `T.java` (the test).
The fake follows python-kasa's KlapTransportV2 (handshake1/2, lsk/iv/ldk, seq, sha256 signature) — the same description the client was written from, so a real device is still the true test.

**Older "AES" login (25 Dec 2026):** `fake_tapo_aes.py [ip] [2|1|blocked]` = old firmware (login version 2 or 1) or new firmware that refuses us. `T2.java` expects the KLAP fake on 127.0.0.1, AES v2 on .2, v1 on .3, blocked on .4, `LIFE=3` v2 on .5 (session ends after 3 messages) and any normal web server on .6 (must give null).

**UDP search (25 Dec 2026):** `fake_tapo_udp.py` answers TP-Link's search question for .1 KLAP, .2 AES, .4 TPAP, .7 TPAP without a web server, .8 camera, .9 router (must be left out); start it with the fakes above and run `T3`.
