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
