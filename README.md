# SONOFF iHost: recovery after a failed update

🇮🇹 [Versione italiana](README.it.md)

How I brought a SONOFF iHost back to life after a firmware update left it stuck on a **blinking red light**, without a factory reset and without reflashing. Devices, scenes and the Zigbee network survived.

The official guide has no recovery procedure for this case. This one uses the debug serial port and U-Boot to reach the internal memory from a computer.

> **Read this first.** It worked on **one** unit: iHost AIBridge-26, "AI-Bridge Base Board V1.2 2023-01-03", eWeLink CUBE 2.16.0, December 2026. Your fault may be different. You have to open the case, and steps 5 and 6 write to the internal memory: do not skip the backup in step 4. You do this at your own risk. This project is not affiliated with SONOFF or eWeLink.

## What had gone wrong

Three separate problems, one hiding the next:

| # | Problem | What you see | Fix |
|---|---|---|---|
| 1 | Boot source left on **microSD**, with no bootable card | Red light blinking forever, Ethernet port dead | Mute button at power on (step 2) |
| 2 | Data partition **100% full**: 27 log archives of about 78 MB created in 6 minutes | It boots and answers ping, but the web page does not open or gives error 502 | `free_space.sh` (step 5) |
| 3 | `meta.json` left **empty** when the space ran out: CUBE crashes at every start | Same as above, even with free space | `fix_empty_meta.sh` (step 6) |

The trouble started on the day of the update. What exactly set the boot source to microSD and created the archives is not known.

## Do not

- **Do not hold Reset for 10 seconds.** It is a factory reset: it can erase settings and Zigbee pairings.
- **Do not reflash in MaskROM mode** before trying this: it overwrites everything.
- **Do not click "Initialize"** if macOS says the disk is not readable (step 3). Click *Ignore*.

## What you need

- A 3.3 V USB-serial adapter that can do **1,500,000 baud** (I used an FT232RL).
- 3 jumper wires. I did not solder: header pins held in the holes by a rubber band were enough.
- A Mac with Python 3 and e2fsprogs: `brew install e2fsprogs`. The two `.py` scripts are macOS only. On Linux use any serial terminal instead of them; the `.sh` scripts only need e2fsprogs, but I tested them on macOS only.
- About 8 GB of free disk space for the backup.

## Where things are

![iHost base board with the points used in this guide](docs/base-board.jpg)

| | Part | Used in |
|---|---|---|
| **A** | Debug serial port, 3 holes | Steps 1 to 6 |
| **B** | USB-C port | Power in steps 2 and 7, computer in steps 3 to 6 |
| **C** | microSD slot | Keep it empty until step 7 |
| **D** | The 4 top buttons, Mute is one of them | Step 2 |

## 1. Wire the serial port

![FT232 adapter wired to the iHost debug serial port](docs/step1-serial.jpg)

Use the **rear row of 3 holes** (A). The front row of 5 (`BL_TX`, `BL_RX`...) belongs to another chip.

| Adapter | iHost |
|---|---|
| GND | GND |
| RXD | UTX2 |
| TXD | URX2 |
| VCC | **not connected** |

Set the adapter to **3.3 V**: 5 V can damage the processor. On mine, the jumper must join `3V3` and `VCC`, as in the picture. Your adapter may have the pins in another order: go by the printed names.

This is how it looked for real, with a rubber band holding the pins:

<img src="docs/uart-wiring.jpg" alt="The three wires held by a rubber band" width="420">

## 2. Read the boot messages

**Connected now:** FT232 on the serial port, iHost on its own power adapter.

Remove the microSD, start the recording, **then** power the iHost:

```bash
python3 scripts/serial_log.py /dev/cu.usbserial-XXXX boot.log 1500000 300
```

No data at all: swap TX and RX. Garbage: wrong speed.

If the log says this, you have problem 1:

```
read boot type from vendor storage: sd
last boot_type is sd, ... so boot from sd
```

Unplug the power, plug it back and **press the Mute button (♪, third from the left) repeatedly for about 5 seconds**. With the case open, rest the cover on the board to see which of the 4 buttons (D) sits under the ♪ symbol. The log should now say `KEY press ok!` and `write boot type to emmc and boot from emmc`. Wait 5 minutes: if the light turns steady blue and the web page opens, you are done.

## 3. Show the internal memory as a USB disk

**Connected now:** FT232 as before, and the iHost USB-C port to the computer **instead of** its power adapter.

![USB-C to the computer, FT232 still connected, no microSD](docs/step3-usb.jpg)

1. Unplug the iHost and stop any recording on the serial port.
2. Start the script:

```bash
python3 scripts/uboot.py /dev/cu.usbserial-XXXX ums.log scripts/uboot-ums.txt
```

3. Connect the iHost **USB-C port to the computer** (it gets its power from there too).
4. The script stops U-Boot at the `=>` prompt and runs `ums 0 mmc 0`. The memory appears as a disk of about 7.8 GB:

```bash
diskutil list external
```

Below, `diskX` is that disk. **Check the number every time**: it can change.

To look around without changing anything, use `scripts/uboot-read.txt` instead.

## 4. Full backup

Steps 4, 5 and 6 use the same connections as step 3: do not touch the cables.

Do not swap `if` and `of`: you would write over the iHost memory.

```bash
sudo dd if=/dev/rdiskX of=ihost_emmc.img bs=4m status=progress
```

It must end at about 7.8 GB. **Keep the file private**: it contains access tokens, keys and your whole configuration.

## 5. Free the space

The data partition is number 7, labelled `oem`. The script stops if the label is different, repairs the filesystem and deletes only the archives `/download/logs/<13 digits>.tar.gz`.

```bash
sudo bash scripts/free_space.sh /dev/diskXs7
```

In my case free space went from 4 MB to 1.8 GB.

## 6. Remove the empty file

It deletes `/.aibridge-cube/meta/meta.json` only if it is exactly 0 bytes. CUBE creates a new one at the next start. The Zigbee network is in another file, which is not touched.

```bash
sudo bash scripts/fix_empty_meta.sh /dev/diskXs7
```

## 7. Restart

1. Unplug the USB-C cable from the computer. You can remove the FT232 wires too.
2. Power the iHost with its own adapter (5 V, 2 A), **without microSD**.
3. After about 5 minutes open `http://ihost.local` or its IP address.
4. Make a backup from *Settings → Backup & Restore*.
5. Switch it off, put the microSD back and switch it on.

## Duplicate devices after the update

The update to CUBE v2 also created 20 **duplicate Zigbee devices**: same physical device, new ID starting with `0x`, generic name, offline. Scenes still pointed to the old IDs. What worked for me, one device at a time: delete **both** entries, pair the device again, then restore its name, room and scenes. Write the scenes down first.

## Before the next update

Make a backup, check the free space and stay at home while it runs.

## License

[MIT](LICENSE). No SONOFF or eWeLink firmware is included here.
