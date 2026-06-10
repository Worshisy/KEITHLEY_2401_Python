# Programming the Keithley 2401 over RS-232 (macOS / Python)

> **Review status:** ⏳ Unreviewed *(default; update when reviewed)*
>
> ✍️ *Claude-authored.* How to control a Keithley 2400-series SourceMeter (here a
> **2401**) from Python over **RS-232** — the working path on Apple-Silicon Macs,
> where the GPIB stack (NI-488.2 / Keysight 82357B) is unavailable. Everything
> below was verified on a Mac mini (2026-06-10) against a real 2401.

---

## 1. Why RS-232 (not GPIB) on a Mac

NI-488.2's GPIB kernel drivers are x86_64-only (won't load on Apple Silicon),
NI-VISA ≥2022Q4 dropped GPIB entirely, and the Keysight 82357B USB-GPIB has no
macOS driver. The 2400-series also exposes a **plain RS-232 port** that needs no
special driver — just a USB-serial adapter and `pyserial`. That's what this uses.

## 2. Hardware setup

- **USB-serial adapter** (FTDI/PL2303/CP210x) → shows up on macOS as
  `/dev/cu.usbserial-XXXX`.
- **Null-modem (crossover) cable** between the adapter's DB-9 and the 2401's
  RS-232 DB-9. The instrument and a PC/adapter are both **DTE**, so TX↔RX must
  cross — a straight-through cable will *not* work (you'll get no response).
- **On the 2401 front panel:** `MENU ▸ COMMUNICATION ▸ RS-232`, then set:
  - **BAUD = 9600**  ·  **BITS = 8**  ·  **PARITY = NONE**  ·  **FLOW = NONE**
  - **TERMINATOR = `<CR>`**
  Selecting RS-232 disables the GPIB interface. (If left in GPIB mode the serial
  port is dead.)

## 3. Serial parameters (what the code must match)

| Setting | Value |
|---|---|
| Baud | **9600** |
| Frame | **8 data, no parity, 1 stop (8N1)** |
| Flow control | **none** |
| Command/response terminator | **CR (`\r`, 0x0D)** |
| macOS device | `/dev/cu.usbserial-*` (use `cu.`, not `tty.`) |

## 4. The transport layer (pyserial) — and the three gotchas

A naive "write command, read response" loop **fails** on the 2400 over RS-232.
Three things must be handled:

1. **Inter-command settle delay.** At 9600 baud with no flow control, firing SCPI
   commands back-to-back overruns the 2401's small input buffer — later commands
   (incl. `:READ?`) get dropped. Add ~**0.1 s** after each write.
2. **Read the whole CR-terminated reply.** Don't `read(n)` a fixed count with a
   short timeout — use **`read_until(b'\r')`** so you get the full line whenever
   the instrument answers (a measurement can take >100 ms).
3. **Terminator is CR.** Append `\r` to every command; strip it off replies.

```python
import serial, time

class Keithley2401Serial:
    """Minimal SCPI-over-RS232 transport for a Keithley 2400-series SMU."""
    def __init__(self, port, baud=9600, timeout=3.0):
        self.s = serial.Serial(port, baud, bytesize=8, parity="N",
                               stopbits=1, timeout=timeout)
        time.sleep(0.3); self.s.reset_input_buffer()

    def write(self, cmd, settle=0.12):          # settle: avoid buffer overrun
        self.s.write(cmd.encode() + b"\r")
        time.sleep(settle)

    def query(self, cmd, wait=0.0):
        self.s.reset_input_buffer()
        self.s.write(cmd.encode() + b"\r")
        time.sleep(wait)
        return self.s.read_until(b"\r").decode(errors="replace").strip()

    def close(self):
        try: self.s.close()
        except Exception: pass

smu = Keithley2401Serial("/dev/cu.usbserial-FTEQIKPM", 9600)
print(smu.query("*IDN?"))   # -> KEITHLEY INSTRUMENTS INC.,MODEL 2401,...
```

This `write`/`query` pair is a **drop-in for PyVISA's** `inst.write()` /
`inst.query()`, so GPIB notebooks port over with no other changes.

## 5. Core SCPI commands (2400-series)

| Command | Meaning |
|---|---|
| `*IDN?` | identify (sanity check the link) |
| `*RST` / `*CLS` | reset / clear status |
| `:SOUR:FUNC VOLT` | source voltage (vs `CURR`) |
| `:SOUR:VOLT:MODE FIXED` | fixed source level (host steps it) |
| `:SOUR:VOLT:RANG 20` | source range (V) |
| `:SOUR:VOLT <v>` | set source level to `<v>` volts |
| `:SENS:FUNC 'CURR'` | measure current |
| `:SENS:CURR:PROT <a>` | current compliance / limit (A) |
| `:FORM:ELEM CURR` | make `:READ?` return **only** current |
| `:OUTP ON` / `:OUTP OFF` | output relay on/off |
| `:READ?` | trigger + return a measurement |
| `:INIT` | arm/trigger (then `:READ?` or `:FETC?`) |
| `:SYST:ERR?` | read error queue (`0,"No error"` = good) |

**Reading format:** by default `:READ?` returns 5 comma-separated values
(`V, I, R, time, status`) — current is index **1**. After `:FORM:ELEM CURR` it
returns **one** value (current). Parse robustly:
```python
parts = smu.query(":READ?").split(",")
current = float(parts[1]) if len(parts) > 1 else float(parts[0])
```

## 6. Measurement patterns

### (a) Single point
```python
smu.write("*RST")
smu.write(":SOUR:FUNC VOLT"); smu.write(":SOUR:VOLT:MODE FIXED")
smu.write(":SENS:FUNC 'CURR'"); smu.write(":FORM:ELEM CURR")
smu.write(":SENS:CURR:PROT 1e-3")          # 1 mA compliance
smu.write(":SOUR:VOLT 0.1")
smu.write(":OUTP ON"); time.sleep(0.4)
print(smu.query(":READ?"))                  # -> e.g. '+6.91E-12'
smu.write(":SOUR:VOLT 0"); smu.write(":OUTP OFF")
```

### (b) Voltage sweep → current (host-stepped I-V curve)
This is the robust approach over RS-232: set each voltage, dwell, read current.
```python
import numpy as np
start, stop, step = -0.1, 0.6, 0.005
smu.write("*RST"); smu.write("*CLS")
smu.write(":SOUR:FUNC VOLT"); smu.write(":SOUR:VOLT:MODE FIXED")
smu.write(":SENS:FUNC 'CURR'"); smu.write(":FORM:ELEM CURR")
smu.write(":SENS:CURR:PROT 100e-3")
V = np.arange(start, stop + step/2, step); I = []
smu.write(":OUTP ON")
for v in V:
    smu.write(f":SOUR:VOLT {v:.6f}")
    time.sleep(0.05)                        # dwell/settle per point
    r = smu.query(":READ?").split(",")
    I.append(float(r[1]) if len(r) > 1 else float(r[0]))
smu.write(":SOUR:VOLT 0"); smu.write(":OUTP OFF")
```
> The instrument also has a hardware sweep (`:SOUR:VOLT:MODE SWEEP`,
> `:SOUR:SWE:...`, trigger count + buffer read-back). It's faster but reading a
> large buffer over 9600-baud serial is fiddly; **host-stepped is simpler and
> reliable** for these point counts.

## 7. Gotchas & troubleshooting

| Symptom | Cause / fix |
|---|---|
| `*IDN?` returns nothing | instrument still in **GPIB** mode (set RS-232 in COMM menu); wrong baud; **null-modem** cable missing |
| `:READ?` returns `''` | output not `ON`; no settle/`read_until`; reading too soon |
| Random dropped commands | **buffer overrun** — add the inter-command settle delay |
| `ValueError: could not convert '' to float` | empty `:READ?` (see above) |
| `Resource busy` opening the port | another program/kernel owns it — only one at a time |
| Garbage / wrong values | baud or frame mismatch, or straight-through (not null-modem) cable |
| Two SMUs | RS-232 is point-to-point — **one USB-serial adapter per instrument** |

Check the error queue any time: `smu.query(":SYST:ERR?")` → `0,"No error"`.

## 8. Verified configuration (this setup)

```
Instrument : KEITHLEY INSTRUMENTS INC.,MODEL 2401,...
Port       : /dev/cu.usbserial-FTEQIKPM   (FTDI FT232, 0x0403:0x6001)
Serial     : 9600 8N1, flow none, CR terminator
Env        : conda activate usrp   (pyserial, numpy, matplotlib)
```
Verified `*IDN?`, single-point `:READ?`, and a host-stepped voltage sweep all
return clean values with `:SYST:ERR? -> 0,"No error"`.

See `SweepPV_RS232.ipynb` for the full working notebook.
