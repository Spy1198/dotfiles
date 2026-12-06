-- Hyprland config (Lua). Works on 0.56.x (Lua manager) and 0.57+ (hyprland.conf removed).
-- Reference: https://wiki.hypr.land/configuring/
-- Theme colours/gaps live in theme.lua, which scripts/theme.sh regenerates.

local terminal = "kitty"
local scripts  = "~/.config/hypr/scripts"
local mainMod  = "SUPER"

-------------------
---- MONITORS ----
-------------------

hl.monitor({ output = "eDP-1",    mode = "1920x1080@144", position = "0x0",    scale = 1 })
hl.monitor({ output = "HDMI-A-1", mode = "1920x1080@120",  position = "1920x0", scale = 1 })

-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------

hl.env("XCURSOR_THEME", "Bibata-Modern-Classic")
hl.env("XCURSOR_SIZE", "24")
hl.env("QT_QPA_PLATFORMTHEME", "kde")

-----------------------
---- LOOK AND FEEL ----
-----------------------

hl.config({
    input = {
        kb_layout    = "us",
        follow_mouse = 1,
        sensitivity  = 0,
    },

    general = {
        gaps_in          = 6,
        gaps_out         = 12,
        border_size      = 2,
        layout           = "dwindle",
        resize_on_border = true,
        col = {
            active_border   = { colors = { "rgba(00f0ffff)", "rgba(ff00aaff)" }, angle = 45 },
            inactive_border = "rgba(25253aff)",
        },
    },

    decoration = {
        rounding         = 12,
        active_opacity   = 1.0,
        inactive_opacity = 1.0,

        shadow = {
            enabled      = true,
            range        = 18,
            render_power = 3,
            color        = "rgba(00f0ff66)",
        },

        blur = {
            enabled           = true,
            size              = 8,
            passes            = 3,
            new_optimizations = true,
            vibrancy          = 0.20,
        },
    },

    animations = {
        enabled = true,
    },

    misc = {
        focus_on_activate = true,
    },

    cursor = {
        no_hardware_cursors = true,
    },
})

hl.curve("cyber", { type = "bezier", points = { {0.16, 1}, {0.3, 1} } })

hl.animation({ leaf = "windows",    enabled = true, speed = 5, bezier = "cyber", style = "slide" })
hl.animation({ leaf = "windowsIn",  enabled = true, speed = 5, bezier = "cyber", style = "slide" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 4, bezier = "cyber", style = "popin" })
hl.animation({ leaf = "border",     enabled = true, speed = 6, bezier = "default" })
hl.animation({ leaf = "fade",       enabled = true, speed = 5, bezier = "cyber" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 5, bezier = "cyber", style = "slide" })

---------------------
---- WORKSPACES  ----
---------------------
-- Desktops 1-10 live on the laptop panel, 11-20 on HDMI (vdesk.sh keeps them paired).

for i = 1, 10 do
    hl.workspace_rule({ workspace = tostring(i),      monitor = "eDP-1",    default = (i == 1)  or nil })
    hl.workspace_rule({ workspace = tostring(i + 10), monitor = "HDMI-A-1", default = (i == 1)  or nil })
end

-------------------
---- AUTOSTART ----
-------------------
-- hyprland.start fires once per compositor start (not on config reload), like exec-once.

hl.on("hyprland.start", function()
    hl.exec_cmd("awww-daemon")
    hl.exec_cmd(scripts .. "/waybar-run.sh")
    hl.exec_cmd("hyprshell run")
    hl.exec_cmd(scripts .. "/vdesk-sync.sh")
    hl.exec_cmd("env LD_PRELOAD=/usr/lib/libgtk4-layer-shell.so python3 " .. scripts .. "/fx.py")
    -- swaync is started only through its systemd unit (D-Bus activation uses the same unit), so
    -- there is never a second copy. The unit needs WAYLAND_DISPLAY, so import first, then start.
    hl.exec_cmd("dbus-update-activation-environment --systemd --all; systemctl --user start swaync.service")
    hl.exec_cmd("hypridle")
    hl.exec_cmd("hyprctl setcursor Bibata-Modern-Classic 24")
    hl.exec_cmd("sleep 2 && " .. scripts .. "/theme.sh restore")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
end)

---------------------
---- KEYBINDINGS ----
---------------------

-- Apps / session
hl.bind(mainMod .. " + Q",      hl.dsp.exec_cmd(terminal))
hl.bind(mainMod .. " + RETURN", hl.dsp.exec_cmd(terminal))
hl.bind(mainMod .. " + C",      hl.dsp.window.close())
hl.bind(mainMod .. " + M",      hl.dsp.exit())
hl.bind(mainMod .. " + R",      hl.dsp.exec_cmd("rofi -show drun"))
hl.bind(mainMod .. " + L",      hl.dsp.exec_cmd("pidof hyprlock || hyprlock"))
hl.bind(mainMod .. " + V",      hl.dsp.exec_cmd("cliphist list | rofi -dmenu -p Clipboard | cliphist decode | wl-copy"))
hl.bind("F12",                  hl.dsp.exec_cmd(scripts .. "/dropterm.sh"))
hl.bind(mainMod .. " + B",      hl.dsp.exec_cmd(scripts .. "/bt-profile.sh"))
hl.bind(mainMod .. " + I",      hl.dsp.exec_cmd(scripts .. "/toggle-idle.sh"))
hl.bind("CTRL + ALT + I",       hl.dsp.exec_cmd(scripts .. "/toggle-idle.sh"))
hl.bind("CTRL + ALT + SHIFT + U", hl.dsp.exec_cmd("sudo -n /usr/local/bin/usb-reset"))

-- Show desktop / minimise / hidden windows
hl.bind(mainMod .. " + D",         hl.dsp.exec_cmd(scripts .. "/show-desktop.sh"))
hl.bind(mainMod .. " + H",         hl.dsp.exec_cmd(scripts .. "/minimize-window.sh"))
hl.bind(mainMod .. " + SHIFT + H", hl.dsp.exec_cmd(scripts .. "/hidden-windows.sh"))

-- Game mode: only the focused monitor stays on; press again to restore
hl.bind(mainMod .. " + SHIFT + G", hl.dsp.exec_cmd(scripts .. "/gamemode-toggle.sh"))

-- Screenshots
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.exec_cmd(scripts .. "/screenshot.sh"))
hl.bind("Print",                   hl.dsp.exec_cmd("grim - | wl-copy"))

-- Autoclicker: non-consuming, so Z still types
hl.bind("Z", hl.dsp.exec_cmd(scripts .. "/autoclick.sh"), { non_consuming = true })

-- Theme switcher
hl.bind(mainMod .. " + SHIFT + 1", hl.dsp.exec_cmd(scripts .. "/theme.sh cyberpunk"))
hl.bind(mainMod .. " + SHIFT + 2", hl.dsp.exec_cmd(scripts .. "/theme.sh macos"))
hl.bind(mainMod .. " + SHIFT + 3", hl.dsp.exec_cmd(scripts .. "/theme.sh crimson"))
hl.bind(mainMod .. " + SHIFT + 4", hl.dsp.exec_cmd(scripts .. "/theme.sh matrix"))
hl.bind(mainMod .. " + SHIFT + 5", hl.dsp.exec_cmd(scripts .. "/theme.sh catppuccin"))
hl.bind(mainMod .. " + SHIFT + 6", hl.dsp.exec_cmd(scripts .. "/theme.sh synthwave"))
hl.bind(mainMod .. " + SHIFT + 7", hl.dsp.exec_cmd(scripts .. "/theme.sh nord"))
hl.bind(mainMod .. " + SHIFT + 8", hl.dsp.exec_cmd(scripts .. "/theme.sh amber"))
hl.bind(mainMod .. " + SHIFT + 9", hl.dsp.exec_cmd(scripts .. "/theme.sh ocean"))
hl.bind(mainMod .. " + SHIFT + 0", hl.dsp.exec_cmd(scripts .. "/theme.sh sakura"))

-- Window state
hl.bind(mainMod .. " + F",         hl.dsp.window.fullscreen({ mode = "fullscreen" }))
hl.bind(mainMod .. " + SHIFT + M", hl.dsp.window.fullscreen({ mode = "maximized" }))
hl.bind(mainMod .. " + SHIFT + F", hl.dsp.window.float({ action = "toggle" }))

-- Focus between tiled windows
hl.bind(mainMod .. " + left",  hl.dsp.focus({ direction = "left" }))
hl.bind(mainMod .. " + right", hl.dsp.focus({ direction = "right" }))
hl.bind(mainMod .. " + up",    hl.dsp.focus({ direction = "up" }))
hl.bind(mainMod .. " + down",  hl.dsp.focus({ direction = "down" }))

-- Move focused window to the left / right monitor
hl.bind(mainMod .. " + SHIFT + left",  hl.dsp.window.move({ monitor = "eDP-1" }))
hl.bind(mainMod .. " + SHIFT + right", hl.dsp.window.move({ monitor = "HDMI-A-1" }))

-- Virtual desktops (both monitors together, see scripts/vdesk.sh)
hl.bind("CTRL + ALT + right",        hl.dsp.exec_cmd(scripts .. "/vdesk.sh next"))
hl.bind("CTRL + ALT + left",         hl.dsp.exec_cmd(scripts .. "/vdesk.sh prev"))
hl.bind("CTRL + ALT + up",           hl.dsp.exec_cmd(scripts .. "/wallpaper.py next"))
hl.bind("CTRL + ALT + down",         hl.dsp.exec_cmd(scripts .. "/wallpaper.py prev"))
hl.bind("CTRL + ALT + W",            hl.dsp.exec_cmd(scripts .. "/wallpaper.py reset"))
hl.bind("CTRL + ALT + SHIFT + right", hl.dsp.exec_cmd(scripts .. "/vdesk.sh movenext"))
hl.bind("CTRL + ALT + SHIFT + left",  hl.dsp.exec_cmd(scripts .. "/vdesk.sh moveprev"))
hl.bind(mainMod .. " + CTRL + N",    hl.dsp.exec_cmd(scripts .. "/vdesk.sh grow"))
hl.bind(mainMod .. " + CTRL + D",    hl.dsp.exec_cmd(scripts .. "/vdesk.sh shrink"))
hl.bind(mainMod .. " + mouse_down",  hl.dsp.exec_cmd(scripts .. "/vdesk.sh next"))
hl.bind(mainMod .. " + mouse_up",    hl.dsp.exec_cmd(scripts .. "/vdesk.sh prev"))

-- SUPER+1..9,0 -> desktop N ; CTRL+ALT+1..6 move window (follow) ; CTRL+ALT+SHIFT+1..6 move silently
for i = 1, 10 do
    hl.bind(mainMod .. " + " .. (i % 10), hl.dsp.exec_cmd(scripts .. "/vdesk.sh go " .. i))
end
for i = 1, 6 do
    hl.bind("CTRL + ALT + " .. i,          hl.dsp.window.move({ workspace = i, follow = true }))
    hl.bind("CTRL + ALT + SHIFT + " .. i,  hl.dsp.window.move({ workspace = i, follow = false }))
end

--------------------------------
---- WINDOW / LAYER RULES ----
--------------------------------

-- Floating popups: { class, width, height }
local popups = {
    { "popup-audio",     800, 500 },
    { "popup-bt",        700, 450 },
    { "popup-net",       700, 450 },
    { "popup-cava",      900, 400 },
    { "dropterm",       1200, 500 },
    { "com.gabm.satty",  900, 600 },
}
for _, p in ipairs(popups) do
    hl.window_rule({
        match  = { class = p[1] },
        float  = true,
        size   = { p[2], p[3] },
        center = true,
    })
end

-- Popup panels (scripts/btpanel.py etc.): they size themselves and drop down under the bar, top right
for _, cls in ipairs({ "local.btpanel", "local.audiopanel", "local.netpanel", "local.powerpanel" }) do
    hl.window_rule({
        match = { class = cls },
        float = true,
        move  = "(monitor_w-window_w+6) 30",
        no_shadow = true,
        no_blur = true,
        border_size = 0,
        rounding = 0,
    })
end

hl.layer_rule({ match = { namespace = "rain" },   blur = false })
hl.layer_rule({ match = { namespace = "waybar" }, blur = true, ignore_alpha = 0.1 })

-------------------
---- THEME FILE ----
-------------------
-- Generated by scripts/theme.sh (replaces the old sourced theme.conf). Loaded last so it
-- overrides the defaults above; missing file is fine.

local ok, err = pcall(dofile, os.getenv("HOME") .. "/.config/hypr/theme.lua")
if not ok and not tostring(err):find("No such file", 1, true) then
    hl.notification.create({ text = "theme.lua: " .. tostring(err), timeout = 5000 })
end
