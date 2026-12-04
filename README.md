# Hyprland cyberpunk rice

A Hyprland setup for Arch-based systems (built on Garuda): neon cyberpunk by default, with macOS, red and green themes you can switch to on the fly.

![screenshot](docs/screenshot.png)

## Features

- Desktops shared across two monitors (switching one switches both)
- Floating pill Waybar with audio, Bluetooth, battery/brightness panel and cava visualizer
- Theme switcher: cyberpunk, macOS, red, green (`Super+Shift+1-4`)
- Rain overlay on the wallpaper, neon lock screen, clipboard history, screenshot editor, dropdown terminal
- `install.sh` with backups and a `--dry-run` mode

## Install

```bash
git clone https://github.com/Spy1198/dotfiles.git
cd dotfiles
./install.sh --all --dry-run   # see what it will do
./install.sh --all
```

Existing configs are copied to `~/.dotfiles-backup/<timestamp>/` first.

## Before you run it

- **Monitor names:** the config assumes `eDP-1` (left) and `HDMI-A-1` (right). Change them in `config/hypr/hyprland.lua` and the Waybar config.
- **Wallpapers:** not included. Put `cyberpunk.png`, `macos.png`, `red.png` and `green.png` in `~/Pictures/Wallpapers/`.
- **Hardware fixes:** `./install.sh --msi-bravo15` installs a USB controller workaround for one specific laptop. Skip it on other machines.

## Switching over (hyprland.conf to hyprland.lua)

Hyprland 0.56 reads `hyprland.lua`; 0.57 drops `hyprland.conf` entirely. A session that
started on the old hyprlang manager keeps it until you log out, and until then the new
scripts' Lua dispatch strings fail. Do it in this order:

1. **Install** (from a terminal, in the running session): `./install.sh --configs`.
   This backs up `~/.config/hypr` first. Do not run `hyprctl reload` afterwards.
   It also installs `data/applications/spotify-launcher.desktop` to `~/.local/share/applications`
   (the old override ran `spicetify watch`, which killed Spotify ~10 s after launch); the existing file is backed up first.
2. **Log out** of Hyprland.
3. **Log in** again. Hyprland now finds `hyprland.lua` and uses the Lua manager.
4. **Verify**:
   - `hyprctl configerrors` prints nothing
   - `hyprctl repl 'hl.version()'` answers (it errors on the old manager)
   - `hyprctl binds | grep -c '^bind'` prints 62
   - `~/.config/hypr/scripts/vdesk.sh next`, then `prev`, switches both monitors
   - `~/.config/hypr/scripts/dpms.sh on` prints nothing and exits 0

`scripts/dpms.sh` (used by `hypridle.conf`) tries the Lua form first and falls back to the
legacy one, so idle lock and wake keep working on either side of the switch.
`theme.lua` is a tracked default (cyberpunk); `theme.sh` regenerates it, and `sync.sh`
skips it so your live theme never overwrites the default.

## Keybinds

| Keys | Action |
| --- | --- |
| `Super+Q` / `Super+Return` | Terminal |
| `Super+R` | App launcher |
| `Super+L` | Lock screen |
| `Super+1..0` | Jump to desktop |
| `Ctrl+Alt+Left/Right` | Previous/next desktop |
| `Ctrl+Alt+Shift+Left/Right` | Move window to previous/next desktop |
| `Super+Shift+Left/Right` | Move window to the other monitor |
| `Super+Shift+1-4` | Switch theme |
| `Super+Shift+S` | Screenshot with editor |
| `Super+Shift+G` | Game mode: turn off all but the focused monitor |
| `Super+V` | Clipboard history |
| `F12` | Dropdown terminal |

## Keeping the repo updated

Run `./sync.sh` to copy your live configs back into the repo.

## License

MIT
