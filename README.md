# KEITHLEY_2401_Python — Keithley 2401 I-V sweeps (GPIB + RS-232)

> **Review status:** ⏳ Unreviewed *(default; update when reviewed)*

Python control of a **Keithley 2401 SourceMeter** for I-V sweeps, with two
transports in their own subdirectories:

| Dir | Transport | Use on |
|---|---|---|
| [`GPIB/`](GPIB/) | **GPIB** (PyVISA, `GPIB::24::INSTR`) via a Keysight 82357B / NI USB-GPIB | ✏️ original — works on **Intel Macs / Windows / Linux** only |
| [`RS232/`](RS232/) | **RS-232** (pyserial, USB-serial dongle) | ✍️ **Apple-Silicon Macs** (and anywhere) — the working path on the field minis |

**Why two:** the 2401's GPIB path needs NI-488.2 / Keysight drivers that **don't
work on Apple-Silicon macOS** (NI's GPIB kexts are x86_64-only; NI-VISA dropped
GPIB; the Keysight 82357B has no macOS driver). So on the Mac minis we drive the
2401 over **RS-232** instead — pure serial, no GPIB stack. Same SCPI commands.

`pv_plot_utils.py` (the I-V plotting helper) lives in **each** subdir so each is
self-contained; keep them in sync if you edit one.

---

## GPIB/ — original (Intel/Win/Linux)
`SweepPV.ipynb` — PyVISA notebook, opens `GPIB1::24::INSTR`. Run on a machine
with a working GPIB stack (NI-488.2 + adapter, or Keysight IO Libraries). Does
**not** work on Apple-Silicon macOS.

## RS232/ — Apple-Silicon (and general) ✅ verified
`SweepPV_RS232.ipynb` — pyserial notebook (same Head/Run/Plot structure as the
GPIB one), driving the 2401 over RS-232. Verified 2026-06-10:
`*IDN? -> KEITHLEY ... MODEL 2401` on this Mac.

**Connection** (set on the instrument: MENU ▸ COMMUNICATION ▸ RS-232):
`9600 baud, 8N1, flow control NONE, CR terminator`. Use a **null-modem
(crossover)** cable between the USB-serial dongle and the 2401's DB-9.

```sh
conda activate usrp        # pyserial + numpy + matplotlib + jupyter are here
cd RS232
jupyter notebook SweepPV_RS232.ipynb
```
In the first cell, set `PORT` to your dongle (it prints the candidate
`/dev/cu.usbserial*` ports; e.g. `/dev/cu.usbserial-FTEQIKPM`). Then run the
**Head** cells (connect + `*IDN?`) and the **Run** cell (bias sweep → CSV + plot).
- Output CSV → shared [`../data/<YYYYMMDD>/`](data/); plot via `pv_plot_utils`.
- **Two SMUs:** RS-232 is point-to-point — give each 2401 its **own** USB-serial
  dongle and open a second notebook/`smu` with that port.
- The `Keithley2401Serial` class (`write`/`query`) is a drop-in for the GPIB
  notebook's `smu1`, so the SCPI lines are identical.

**How it works / how to program it over RS-232:** see
[`RS232/RS232-programming.md`](RS232/RS232-programming.md) — serial params, the
pyserial transport + gotchas (settle delay, `read_until`, CR terminator), the
SCPI command reference, and single-point + voltage-sweep patterns.

---

## Layout
```
KEITHLEY_2401_Python/
├── README.md
├── data/                 # local CSV/PNG output, dated subfolders (gitignored — not in repo)
├── GPIB/
│   ├── SweepPV.ipynb      # ✏️ original PyVISA/GPIB notebook
│   └── pv_plot_utils.py
└── RS232/
    ├── SweepPV_RS232.ipynb    # ✍️ pyserial RS-232 voltage-sweep notebook (Apple-Silicon path)
    ├── RS232-programming.md   # ✍️ how to program the 2401 over RS-232
    └── pv_plot_utils.py
```

Authorship: ✏️ = Yi's original · ✍️ = Claude-authored.
