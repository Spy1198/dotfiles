# MSI Bravo 15 (B5ED): xHCI controller dying

Controllers: `0000:07:00.3` and `0000:07:00.4`. The failure written up here is on `0000:07:00.4`, AMD Renoir/Cezanne USB 3.1 `[1022:1639]`, driver `xhci_hcd`.
Machine state when this was written: BIOS `E158MAMS.108` (2023-03-29), kernel
`7.2.11-zen1-1-zen`, `linux-lts 6.18.59` also installed, cmdline already has
`usbcore.autosuspend=-1`, and `xhci-power.conf` keeps the controller's `power/control` at `on`.

Symptom: the kernel logs

```
xhci_hcd 0000:07:00.4: xHCI host controller not responding, assume dead
xhci_hcd 0000:07:00.4: HC died; cleaning up
```

and everything on that controller disappears: the mouse dongle, the MediaTek Bluetooth chip
(`0e8d:0608`, on bus 3) and the USB-C mouse. `usb-reset` (unbind/bind) brings it back.

## What is automated

`usb-xhci-watchdog.service` follows `journalctl -k -f`, matches the two messages above for
`07:00.3` or `07:00.4`, waits 5 s, runs `/usr/local/bin/usb-reset`, waits 3 s, then
`systemctl restart bluetooth`. After a recovery it ignores further matches for 120 s, so a
controller that keeps dying cannot put it in a reset loop.

```
journalctl -u usb-xhci-watchdog -f        # watch it
systemctl status usb-xhci-watchdog
sudo systemctl stop usb-xhci-watchdog     # turn it off while testing
```

`Ctrl+Alt+Shift+U` (manual `usb-reset`) still works. This is a workaround, not a fix: the
suspects below are about finding the cause. Test them one at a time and keep a short log of the
date, the change, and whether the messages came back; a failure can take hours to show up.

To see how often it happens:

```
journalctl -k --no-pager | grep -E 'xhci_hcd 0000:07:00.[34]: (xHCI host controller not responding|HC died)'
journalctl -u usb-xhci-watchdog --no-pager | grep -E 'detected|ignored'
```

## Suspect 1: kernel regression (try linux-lts)

You run `linux-zen` 7.2.x. `linux-lts` (6.18.x) is already installed, with its own initramfs.

Test:
1. Reboot, pick "Advanced options" in GRUB, boot `linux-lts`. Check `uname -r` shows `6.18.x-lts`.
   (`GRUB_DEFAULT` is `0`, so after the test a normal reboot returns to zen.)
2. Use the machine normally, with the same devices and workload, for several days.
3. Check the grep above after each day.

Reading the result: no failures on lts after a few days where zen failed within hours or
days means a regression in the newer kernel. Report it with `lspci -nnk -s 07:00.4`, both
kernel versions and the dmesg lines, and stay on lts until fixed. Failures on both points to
hardware, firmware or power. If you want to narrow it further, `linux-zen` and
`linux-lts` are the only two to try before you start installing older kernels from the Arch
Linux Archive.

## Suspect 2: BIOS / firmware

BIOS `E158MAMS.108` is from March 2023.

Check the current version: `cat /sys/class/dmi/id/bios_version`.
Check what MSI offers for the B5ED / Bravo 15 on the MSI support page, under Support, then
Download, then BIOS. Read the release notes for USB, AMD AGESA or Bluetooth entries.

Test: update with MSI's own method (the BIOS flash from within the firmware setup, or MSI's
tool on Windows), not from Linux. Save your BIOS settings first, and keep the laptop on AC power. After the
update, re-check `cat /sys/class/dmi/id/bios_version`, then run for several days and grep as above.
Do not flash a BIOS that is not listed for this exact model.

Reading the result: failures stop after a newer AGESA means it was firmware. No change
means this suspect is ruled out, and you cannot easily go back, so decide that you want the update first.

## Suspect 3: cables, dongle, USB-C mouse (a device taking the bus down)

A failing device or a bad cable can crash the controller. All three devices die together, so the
trigger could be one of them.

Test by elimination, one change at a time for a few days each:
1. Unplug the USB-C mouse and use only the dongle and Bluetooth.
2. Plug the dongle into a port on the other controller. On this laptop `0000:07:00.3` serves
   buses 1 and 2 (the webcam is on it) and `0000:07:00.4` serves buses 3 and 4 (dongle, Bluetooth chip).
   Re-check with `for b in 1 2 3 4; do readlink -f /sys/bus/usb/devices/usb$b; done`. Moving the
   dongle and USB-C mouse to ports on `07:00.3` shows whether the fault is specific to `07:00.4`.
   Which physical port is on which bus: plug a device in and watch `lsusb -t`.
3. Try a different cable on the USB-C mouse, and a short cable or a different port on the dongle, away from the
   Wi-Fi antenna and USB 3 ports, because USB 3 noise at 2.4 GHz is a known cause of dongle trouble.
4. Plug a powered hub between the laptop and the devices.

Reading the result: if the failures follow one device (they stop when it is unplugged, and come
back when only it is connected), that device or its cable is the cause.

## Suspect 4: power management (cheap to try)

Already in place: `usbcore.autosuspend=-1`, controller `power/control=on`. Still untested ideas,
each a one-line GRUB change followed by `sudo update-grub` and a reboot (undo by deleting it):

- `pcie_aspm=off`: rules out PCIe link power states on the controller.
- `amd_iommu=off` or `iommu=soft`: rules out the IOMMU. Some AMD xHCI faults are DMA-related.

Check the active value of a parameter in `/proc/cmdline`. These are guesses, not known fixes, so
only keep one if the messages stop.

## When it does fail

Before the watchdog resets anything, the useful evidence is in the log. Save it:

```
journalctl -k -b --no-pager | grep -B15 -A5 'HC died' > ~/xhci-failure-$(date +%F-%H%M).txt
```

Look at what happened just before: a USB disconnect, a suspend/resume, a device being
plugged in, or a pile of `xhci_hcd ... Timeout while waiting for setup device command` lines.
