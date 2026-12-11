# Ideas: smart tricks for Shelly & Tasmota Scan & Control

Brainstorm with Claude, 10 Dec 2026. All local, no cloud. Not built yet; each is a good topic for a new chat.

1. **Washing machine done**: a Shelly PM sees the power drop below a few watts for some minutes → the phone beeps "Laundry ready".
2. **Cheap power**: switch the boiler, heater or charger on when the Dutch **dynamic electricity price** is lowest (free EnergyZero prices, fetched by the app).
3. **Open window**: the room temperature drops fast (e.g. 1 °C in 5 min) → the thermostat pauses heating for 15 min.
4. **Smart pre-heat**: learn how fast each room warms up, start heating early so it's at the Comfort temperature exactly at Comfort time.
5. **Holiday mode**: lamps go on and off at random in the evening, so the house looks lived-in.
6. **Doorbell flash**: a Shelly input on the doorbell makes a Hue lamp blink (handy with headphones on).
7. **Wake-up light**: a Hue lamp fades from dark to warm white in 20 min before your alarm.
8. **Freezer alarm**: a DS18B20 in the freezer warns when it goes above −12 °C.

## IR remote control (11 Dec 2026)

9. **📋 Copy URL per switch**: a button in Edit that copies a ready URL to toggle that switch, to paste into Shelly actions or the new **Shelly IR Remote Gen4** (each IR button can fire up to 5 local URL actions).
   - Tasmota: `http://<ip>/cm?cmnd=Power%20Toggle`
   - Shelly Gen2+: `http://<ip>/rpc/Switch.Toggle?id=0`
   - Not for Philips Hue: the Bridge needs a PUT, Shelly URL actions only send GET.
10. **DIY IR receiver** (about €5): Wemos D1 mini + Tasmota + IR sensor (VS1838B / TSOP38238 / KY-022). OUT → D5 (GPIO14, set as IRrecv), GND → G, VCC → 3V3 (check the pin order of your sensor). Console shows `IrReceived` codes; rule: `Rule1 ON IrReceived#Data=0x... DO Power1 TOGGLE ENDON`. For sending (airco): IR LED + transistor on another pin as IRsend, full airco codes need the **tasmota-ir** firmware. Could become a nerd item / app helper that writes the rule.
    - The **Shelly Plus Add-on cannot do IR** (only DS18B20, DHT22, digital/analog input, voltmeter).
