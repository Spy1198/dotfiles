# Hyprland cyberpunk rice

A Hyprland setup for Arch-based systems (built on Garuda): neon cyberpunk by default, with ten themes you can switch to on the fly. Written in Lua for Hyprland 0.55+, and tested on 0.56.2 and 0.57.2.

![screenshot](docs/screenshot.png)

## Themes

Switch with `Super+Shift+1-9` and `Super+Shift+0`. Each theme is one palette file in `config/themes/`; the Waybar, rofi, notification centre, popups, terminal and wallpaper all follow it.

| | |
| :---: | :---: |
| ![cyberpunk theme](docs/themes/cyberpunk.png)<br>**Cyberpunk** (default): neon cyan and magenta over a rainy city. | ![macos theme](docs/themes/macos.png)<br>**macOS**: a light, translucent menu bar over soft ribbons, no overlay. |
| ![crimson theme](docs/themes/crimson.png)<br>**Crimson**: crimson and orange over low-poly mountains. | ![matrix theme](docs/themes/matrix.png)<br>**Matrix**: green and lime over a night-time lakeside. |

Six more (`Super+Shift+5-9, 0`): **Catppuccin** (soft mauve and pink), **Synthwave** (outrun sun, skyline and grid), **Nord** (ice blue), **Amber** (a phosphor terminal), **Ocean** (deep water) and **Sakura** (a blossom branch under the moon). Their wallpapers are drawn by `config/hypr/scripts/backdrop.py` the first time you switch to them.

Every theme also has its own Waybar (position, arrangement, wording and look; `BAR=` in the theme file, layouts in `barcfg.py`, styles in `theme-gen.py`) and its own wallpaper overlay (`FX=`). The bar shows the current desktop number and changes only when you change theme:

| Theme | Bar | Overlay |
| --- | --- | --- |
| Cyberpunk | floating neon pills | rain |
| macOS | translucent menu bar | none |
| Crimson | slabs with a thick accent edge | rising embers |
| Matrix | square boxes, bar at the bottom | falling code |
| Catppuccin | filled pastel pills | fireflies |
| Synthwave | glowing outlines | twinkling stars and shooting stars |
| Nord | flat strip with underlines | snow |
| Amber | solid terminal status line | CRT scanlines |
| Ocean | translucent bubbles in a bottom dock | rising bubbles |
| Sakura | roomy rounded pills | drifting petals |

### Wallpapers

`Ctrl+Alt+Up` / `Ctrl+Alt+Down` step through the active theme's wallpaper and six generated backdrops (neon horizon, constellation, topographic lines, circuit traces, aurora, low-poly mosaic, all drawn in the active palette). `Ctrl+Alt+W` goes back to the theme's own wallpaper. Switching desktops never changes the wallpaper or the bar.

## Features

- Ten desktops shared across two monitors (switching one switches both)
- Floating pill Waybar with CPU/memory, audio, Bluetooth, notifications, Wi-Fi and battery
- Themed GTK4 popups for Bluetooth, Sound, Wi-Fi and Power, opened from the bar (`config/hypr/scripts/panelkit.py` holds the shared style)
- Palette-driven rofi launcher and notification centre
- Theme switcher with ten themes (`Super+Shift+1-8`)
- Cycle through generated backdrops with `Ctrl+Alt+Up/Down`, reset with `Ctrl+Alt+W`
- Rain overlay on the wallpaper, neon lock screen, clipboard history, screenshot editor, dropdown terminal, cava visualizer
- Alt+Tab switcher and overview through hyprshell
- `install.sh` with backups and a `--dry-run` mode
- Optional watchdog for one laptop's USB controller crashes (see below)

## Requirements

- An Arch-based system
- Hyprland 0.55 or newer. 0.57 dropped `hyprland.conf` entirely, so the config here is Lua only.
- hyprshell 4.10.10 or newer (4.10.8 broke Alt+Tab on 0.57)

## Install

```bash
git clone https://github.com/Spy1198/dotfiles.git
cd dotfiles
./install.sh --all --dry-run   # see what it will do
./install.sh --all
```

Existing configs are copied to `~/.dotfiles-backup/<timestamp>/` first. The package lists in `packages/` are a starting point, so read them with `--dry-run` before you install.

After `./install.sh --configs`, **log out and back in**. Don't reload Hyprland in between: a session that started before the Lua config existed can't run the new scripts.

## Before you run it

- **Monitors:** the config assumes `eDP-1` (left, 144 Hz) and `HDMI-A-1` (right, 120 Hz). Change the monitor lines in `config/hypr/hyprland.lua` and the names in the Waybar config.
- **Wallpapers:** not included. Put `cyberpunk.png`, `macos.png`, `red.png` (Crimson) and `green.png` (Matrix) in `~/Pictures/Wallpapers/`.
- **Spotify:** the installer adds a plain `spotify-launcher` desktop entry to `~/.local/share/applications`, backing up any existing one first.

## Coming from a hyprland.conf setup

Hyprland 0.56 reads `hyprland.lua`; 0.57 ignores `hyprland.conf`. Install, log out, log in, then check:

- `hyprctl version` shows the version you expect
- `hyprctl configerrors` prints nothing
- `hyprctl binds | grep -c '^bind'` prints about 62, plus hyprshell's own binds
- `~/.config/hypr/scripts/vdesk.sh next` switches desktops

If the old `.conf` is still in `~/.config/hypr` and binds are missing, move it aside and log in again.

## MSI Bravo 15 USB fix (optional)

The AMD xHCI controllers on this laptop can die and take the mouse, keyboard and Bluetooth with them. `system/apply.sh` installs a watchdog that resets both controllers and restarts Bluetooth, plus a manual reset on `Ctrl+Alt+Shift+U`. Read the script first and preview it:

```bash
sudo ./system/apply.sh --dry-run
sudo ./system/apply.sh
```

`./install.sh --msi-bravo15` asks for confirmation and runs `system/apply.sh`.

`system/msi-bravo15/NOTES.md` has the details. Skip this on other machines.

## Keybinds

| Keys | Action |
| --- | --- |
| `Super+Q` / `Super+Return` | Terminal |
| `Super+R` | App launcher |
| `Super+L` | Lock screen |
| `Alt+Tab` | Window switcher (hyprshell) |
| `Super+1..0` | Jump to desktop |
| `Ctrl+Alt+Left/Right` | Previous/next desktop |
| `Ctrl+Alt+Shift+Left/Right` | Move window to previous/next desktop |
| `Super+Shift+Left/Right` | Move window to the other monitor |
| `Super+Shift+1-9`, `Super+Shift+0` | Switch theme |
| `Super+Shift+S` | Screenshot with editor |
| `Super+Shift+G` | Game mode: turn off all but the focused monitor |
| `Super+V` | Clipboard history |
| `F12` | Dropdown terminal |
| `Ctrl+Alt+Shift+U` | Reset USB controllers (MSI Bravo 15 fix only) |

## Fish helper

`config/fish/functions/hreload.fish` adds `hreload`: it reloads Hyprland and restarts hyprshell.

## Keeping the repo updated

Run `./sync.sh` to copy your live configs back into the repo. It refuses to run until `hyprland.lua` is installed in `~/.config/hypr`, and you should check `git status` before committing.

## License

MIT
