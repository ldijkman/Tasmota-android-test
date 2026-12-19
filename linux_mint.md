# Linux Mint tips

## 1. Hide the title bar on any window (works on the default X11 session)

Open a terminal and run:

```
xprop -format _MOTIF_WM_HINTS 32c -set _MOTIF_WM_HINTS "0x2, 0x0, 0x0, 0x0, 0x0"
```

The cursor turns into a cross. Click the window you want, and its title bar goes away.

To get the title bar back, run this and click the window again:

```
xprop -format _MOTIF_WM_HINTS 32c -set _MOTIF_WM_HINTS "0x2, 0x0, 0x1, 0x0, 0x0"
```

## 2. NPO 1 / 2 / 3 live wall (`npo-wall.sh`)

Video only: no tabs, no address bar, no title bars. Needs Chromium, `xdotool` and `xprop`.

Save the script as `npo-wall.sh`, then `chmod +x npo-wall.sh`.

- `./npo-wall.sh`: 1 big left, 2 small right (default)
- `./npo-wall.sh row`: 3 side by side
- `./npo-wall.sh col`: 3 stacked on the left
- Close a window: click it and press Alt+F4.

```bash
#!/usr/bin/env bash
# NPO 1 / 2 / 3 live wall: video only, no tabs, no address bar, no title bars.
# Usage:  ./npo-wall.sh            (1 big left, 2 small right; default)
#         ./npo-wall.sh row        (3 side by side)
#         ./npo-wall.sh col        (3 stacked on the left)
# Close a window: click it and press Alt+F4.
set -u
layout="${1:-focus}"

BROWSER=""
for b in chromium chromium-browser google-chrome; do
  command -v "$b" >/dev/null 2>&1 && { BROWSER="$b"; break; }
done
[ -z "$BROWSER" ] && { echo "Chromium not found."; exit 1; }
command -v xdotool >/dev/null 2>&1 || { echo "Install xdotool first:  sudo apt install xdotool"; exit 1; }
command -v xprop   >/dev/null 2>&1 || { echo "Install xprop first:    sudo apt install x11-utils"; exit 1; }

read -r SW SH < <(xdotool getdisplaygeometry)

# Each entry: x y width height  (all windows exactly 16:9)
case "$layout" in
  row)
    w=$((SW/3)); h=$((w*9/16))
    geo=("0 0 $w $h" "$w 0 $w $h" "$((2*w)) 0 $w $h") ;;
  col)
    h=$((SH/3)); w=$((h*16/9))
    geo=("0 0 $w $h" "0 $h $w $h" "0 $((2*h)) $w $h") ;;
  *)
    bw=$((SW*2/3)); bh=$((bw*9/16)); sw=$((SW-bw)); sh=$((bh/2))
    geo=("0 0 $bw $bh" "$bw 0 $sw $sh" "$bw $sh $sw $sh") ;;
esac

for n in 1 2 3; do
  "$BROWSER" --app="https://npo.nl/start/live/npo$n" >/dev/null 2>&1 &
done

for n in 1 2 3; do
  # wait (max 30 s) for the app window whose title is "NPO n | NPO Start"
  wid=$(timeout 30 xdotool search --sync --onlyvisible --name "^NPO $n \| NPO Start\$" | tail -n1)
  [ -z "$wid" ] && { echo "NPO $n window not found."; continue; }
  read -r x y w h <<< "${geo[$((n-1))]}"
  # remove the window manager's title bar and border
  xprop -id "$wid" -f _MOTIF_WM_HINTS 32c -set _MOTIF_WM_HINTS "2, 0, 0, 0, 0"
  xdotool windowmove "$wid" "$x" "$y" windowsize "$wid" "$w" "$h"
done
```

## Sharp text on the Sony TV (19 Dec 2026)

The Pi 400 at 1360×768 looked much sharper on the Sony TV than Mint. The TV panel is about 1360×768; Mint sends 1920×1080 and the TV shrinks it (soft text). Fix: give Mint the TV's own size.

```
xrandr                                          # find the output name (e.g. HDMI-1) and the sizes
xrandr --output HDMI-1 --mode 1360x768          # use your output name
```

If 1360x768 is not in the list, add it first:

```
xrandr --newmode "1360x768_60" $(cvt 1360 768 60 | grep Modeline | cut -d' ' -f3-)
xrandr --addmode HDMI-1 1360x768_60
xrandr --output HDMI-1 --mode 1360x768_60
```

- `xrandr` lasts until logout: pick the same size once in Menu › Display (saved), or put the line in Menu › Startup Applications.
- On the TV: picture mode "Graphics" / "PC" / "Game", screen size "Full Pixel" / "Just Scan" (no overscan, no sharpening).
