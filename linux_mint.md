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
