# Govee test harness (23 Dec 2026)

Tests `Govee.java` (Govee LAN API: UDP scan 4001 → answers on 4002, commands on 4003) without Android:

```
git clone --depth 1 https://github.com/stleary/JSON-java.git /tmp/jsonsrc     # org.json (Maven Central is blocked in the sandbox)
mkdir -p /tmp/gt/src/nl/dijkman/plafondled
cp tools/tapo/stubs/nl/dijkman/plafondled/{Ikea,Home}.java tools/govee/G.java plafond-led-app/app/src/main/java/nl/dijkman/plafondled/Govee.java /tmp/gt/src/nl/dijkman/plafondled/
javac -nowarn -d /tmp/gt/out $(find /tmp/gt/src /tmp/jsonsrc/src/main/java -name "*.java")
python3 tools/govee/fake_govee.py &      # fake strip: joins 239.255.255.250:4001, listens on 4003
java -cp /tmp/gt/out nl.dijkman.plafondled.G
```
Passed 23 Dec 2026: find (multicast scan + devStatus), turn, brightness, colorwc, devStatus read back, other commands refused.
The fake follows Govee's published LAN API document; a real device is still the true test.
