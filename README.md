# OpenWebRX+ LoRa APRS patch for CA2RXU packets

Two patched OpenWebRX+ files that add support for **compressed APRS positions with an overlay symbol**, as sent by CA2RXU LoRa APRS trackers and iGates.

Without the patch, OpenWebRX+ cannot decode packets like this one:

```text
SV9TNF-10>APLRG1,WIDE1-1:=L<Rk8TU&;a !GLoRa APRS Reciever 433.775 Mhz|'K!=#7|
```

With the patch, it is decoded as:

| Field | Value |
|---|---|
| Latitude | 35.5040° N |
| Longitude | 24.0460° E |
| Symbol | `a`, overlay `L` |
| Comment | `LoRa APRS Reciever 433.775 Mhz` |

## Files

| File | Installs to |
|---|---|
| `__init__.py` | `/usr/lib/python3/dist-packages/owrx/aprs/__init__.py` |
| `lora.py` | `/usr/lib/python3/dist-packages/owrx/lora.py` |

## Compatibility

Based on the OpenWebRX+ source files as of **31 December 2026**, for a Debian-style install running **version 1.2.135**. These files replace whole OpenWebRX+ files, so on another version, compare them with your installed files first.

On 1.2.135, `__init__.py` also brings in newer upstream fixes for weather reports (snowfall, wind speed and 100% humidity) and for packet timestamps.

## Install

Run these commands from the folder that contains the two files.

1. Back up the original files:

   ```bash
   D=/usr/lib/python3/dist-packages/owrx
   sudo cp $D/aprs/__init__.py ~/aprs_init.bak
   sudo cp $D/lora.py ~/lora.bak
   ```

2. Copy the patched files and restart:

   ```bash
   sudo cp __init__.py $D/aprs/__init__.py
   sudo cp lora.py $D/lora.py
   sudo systemctl restart openwebrx
   ```

3. Check that OpenWebRX+ is running without APRS or LoRa errors:

   ```bash
   systemctl is-active openwebrx
   journalctl -u openwebrx --since "2 min ago" --no-pager | grep -iE "aprs|lora"
   ```

An OpenWebRX+ package update can overwrite these files. If CA2RXU packets stop decoding after an update, check this first.

### Uninstall

```bash
D=/usr/lib/python3/dist-packages/owrx
sudo cp ~/aprs_init.bak $D/aprs/__init__.py
sudo cp ~/lora.bak $D/lora.py
sudo systemctl restart openwebrx
```

## What was wrong

CA2RXU packets use the standard APRS compressed position format. The first character is the symbol table, and it can be:

- `/` or `\` for the two standard symbol tables
- `A` to `Z` for a letter overlay
- `a` to `j` for a number overlay (0 to 9)

OpenWebRX+ only recognised `/` and `\`. A packet starting with `L` was treated as an uncompressed position, and decoding failed.

Uncompressed positions start with a digit, so the two formats cannot be confused.

## Changes

### `__init__.py`

- Accepts overlay characters in compressed positions.
- Reads altitude from compressed packets whose type byte marks a GGA source. These were shown as course and speed before.
- Subtracts 33 from the compression type byte before reading its bits, as the APRS format requires. This corrects the GPS fix, NMEA source and origin fields.
- Hides Base91 telemetry, such as `|'K!=#7|`, from the displayed comment. Other text containing `|` is kept.

### `lora.py`

- Drops packets containing invalid UTF-8, which normally means they were damaged in reception. The original also rejected them. This version logs a clear warning.
- Fixes an undefined variable in the warning for packets that cannot be parsed.
- Cuts the packet at the first NUL or line break.
- Adds debug logging.

Damaged packets are dropped on purpose. A packet can have a readable callsign followed by garbage, and forwarding it would put false data on APRS-IS under someone else's callsign.

## Sending packets to APRS-IS and aprs.fi

OpenWebRX+ 1.2.135 has a built-in APRS iGate module, which this patch does not change. To use it, open **Spotting and reporting** in the web settings, enable APRS-IS reporting, and enter your callsign, server and passcode.

A successful login looks like this in the log:

```text
Accepted by APRS-IS server euro.aprs2.net:14580 as YOURCALL
```

On aprs.fi, open the raw packets of a station you received. If the path contains `qAO,YOURCALL`, your receiver delivered the packet. If another iGate was faster, you will see its callsign instead.

The full packet is forwarded, including the telemetry hidden from the comment.

## Testing

The original and patched files were run side by side, with the rest of OpenWebRX+ simulated.

| Test | Original | Patched |
|---|---|---|
| CA2RXU compressed packet | Not decoded | Decoded |
| Standard uncompressed packet | Decoded | Decoded |
| 20,000 random overlay packets | All failed | All decoded |
| 20,000 random uncompressed packets | Reference | Identical results |
| 20,000 random `/` and `\` packets | Reference | Same position, symbol and comment |
| Damaged packets captured off the air | Not forwarded | Not forwarded |

## Known limitations

- Status messages shorter than 7 characters are not decoded. This also affects the original.
- Non-ASCII comments, such as Greek text, reach APRS-IS as `?`, because the OpenWebRX+ iGate module only sends ASCII.

## Troubleshooting

| Log message | Meaning |
|---|---|
| `Dropping corrupted LoRa APRS packet` | A damaged packet was rejected. Normal now and then. |
| `Couldn't parse LoRa APRS payload` | The packet header was unreadable. Normal now and then. |
| `exception while parsing aprs data` | A packet could not be decoded. Please open an issue with the raw packet and the log lines below it. |

## Credits and license

Patch by Manousos Grillakis, SV9TNF.

Based on [OpenWebRX+](https://github.com/luarvique/openwebrx) by Marat Fayzullin, a fork of [OpenWebRX](https://github.com/jketterl/openwebrx) by Jakob Ketterl. OpenWebRX+ is licensed under the GNU AGPL v3, and these modified files are distributed under the same license. See `LICENSE`.
