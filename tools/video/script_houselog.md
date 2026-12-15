# Video: House log, explained so a child gets it (~2 min)

Film the live demo (`demo/`, ☰ › House log = `demoHist` in demo-bridge.js). Film-only bridge copy: the old phone's
house server (`houseInfo`/`houseSet` stand-ins, Android-only in the real app) and a second phone that reaches it at
`192.168.1.23:8800` (`Tasmota.get` → `demoHist`). Clock fixed to Monday 14 Dec 2026 12:15 (Europe/Berlin), so the
24 h graphs show a whole day: night setback, morning heating, the washing machine run (Mon/Thu/Sat 10:00–11:30).

| # | scene | on screen | voice (Kokoro af_heart, speed 0.9) |
|---|-------|-----------|------------------------------------|
| 1 | intro | title card "House log / your house keeps a diary" | Your house can keep a diary. Every minute, it writes down how warm it is, how much power your things use, and what is on or off. This is the house log. |
| 2 | how | picture `site/img/house-log-how.jpg`, each step lights up as it is spoken | It works in three steps. One: your switches and sensors know the temperature and the watts. Two: a helper at home, the house server, writes it all down, every minute. Three: you look at the graphs, on any phone. No Google, no cloud. It all stays in your house. |
| 3 | need | title card "What you need", lines appear with the voice | What do you need? One helper that stays on. An old Android phone on a charger, with app twenty-eight point sixty-five or newer. Or your computer, with PC version one point seventeen or newer. |
| 4 | server | ☰ › House server on this phone, PIN, switch on | On the old phone, open the menu, and tap House server on this phone. Choose a PIN, and switch it on. Leave the phone on the charger. That's it! |
| 5 | open | ☰ › House log | Want to see the diary? Open the menu, and tap House log. |
| 6 | temp | temperature graph, tap = numbers | The top graph shows the temperatures. Every room has its own colour. The dashed line is the temperature you asked for. The bar under it shows when the heating was on. Tap the graph, and you see the numbers. |
| 7 | watts | watts graph, washing machine | The bottom graph shows the power, in watts. Look at the washing machine: its line jumps up while it runs. |
| 8 | time | 7 days, 30 days, ◀, Now | At the top, choose a day, a week or a month. Tap the arrow, or swipe, to go back in time. Tap Now, to come back. |
| 9 | names | legend chips | Too many lines? Tap a name under the graphs, and its line hides. Tap it again, and it comes back. |
| 10 | kwh | kWh table with euros | This table shows how much energy each device used: today, yesterday, this week and this month. With your price per kilowatt hour, you also see what it cost. |
| 11 | phone | address + PIN + Connect on your own phone | On your own phone, open the house log. Fill in the address of the old phone, and its PIN, and tap Connect. You only do this once. Now you see the same graphs, on your own phone. |
| 12 | good | title card "Good to know", lines appear with the voice | Good to know. It only writes while the house server is on. Every minute is kept for a week. After that, it keeps ten-minute averages, for years. It reads Tasmota, Shelly, and IKEA plugs and sensors. |
| 13 | outro | website, live demo, Claude | Free, no cloud, no account. Try it in the live demo: menu, House log. Made by Loo-bairt Dike-mun. Built together with Claude, by Anthropic. |
