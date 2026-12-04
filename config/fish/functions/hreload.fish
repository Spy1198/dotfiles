function hreload
    hyprctl reload
    pkill -f 'hyprshell run'
    hyprshell run > /dev/null 2>&1 &
    disown
end
