<h1 align="center">🦉 OMac</h1>

<p align="center"><b>MAC Address Management Suite</b> — <i>Spectre</i><br/>
inspect · validate · spoof · randomise · vendor-lock · ghost · rotate · restore · profiles · history</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000" alt="Platform Linux"/>
  <img src="https://img.shields.io/badge/Category-ONet-0a0a0a?style=flat-square&labelColor=b30000" alt="Category ONet"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000" alt="License GPL-3.0-only"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000" alt="Python 3.8+"/>
  <img src="https://img.shields.io/badge/Version-1.0-0a0a0a?style=flat-square&labelColor=b30000" alt="Version 1.0"/>
</p>

<p align="center"><a href="https://owlsec.org"><b>owlsec.org</b></a></p>

---

> ⚠️ **AUTHORISED USE ONLY.** Change MAC addresses only on interfaces you own or
> are permitted to manage. Spoofing a MAC on a network you do not control may
> violate policy or law. Changing a MAC requires root.

## 📌 Overview

> 🔓 Fully open source (GNU GPL-3.0) · pure Python standard library · no runtime dependencies.

OMac inspects, validates, spoofs, randomises, rotates and restores
network-interface **MAC addresses** on Linux. A stdlib **network engine** reads
interfaces via `ip` / `ifconfig`, resolves vendors against a built-in **OUI
database**, and the **changer** applies random, vendor-locked, custom or
**ghost** MACs with automatic **rollback**, saved **profiles** and a change
**history**. It ships both an interactive menu TUI and a full non-interactive
CLI, with dry-run, permanent-vs-session modes and a MAC **analyzer**.

## 💭 Why I built this

Changing a MAC is a one-liner until it isn't — the interface has to come down,
the address has to be valid and locally-administered, the driver has to accept
it, and you want the real one back when you're done. I wanted a single tool that
knows the OUI space, generates believable vendor-locked addresses, keeps a
history so a restore is always one step away, and does all of it through either
a menu or scriptable flags — on the standard library alone.

## ✨ Features

- **Inspect** — list interfaces, current vs permanent MAC, vendor lookup, interface analysis
- **Spoof** — random, vendor-locked, custom or ghost MACs; session or permanent
- **Rotate** — periodic re-randomisation; **burn** through a sequence; **restore** the original
- **Safety** — validation, locally-administered bit handling, automatic rollback on failure
- **Profiles & history** — save/reuse MAC profiles, full change log, export
- Interactive menu TUI and a full non-interactive CLI (`--no-color`, `--dry-run`, `--verbose`)

## 📥 Install

```bash
git clone https://github.com/owlsecx/OMac.git
cd OMac
pip install .          # installs the `OMac` command
# or: python3 -m omac
```

## 🚀 Usage

```bash
sudo OMac                                  # interactive menu
sudo OMac --list                           # list interfaces + MACs (read-only)
sudo OMac --check                          # current vs permanent MAC
sudo OMac --interface wlan0 --mac random   # random MAC on wlan0
sudo OMac --interface wlan0 --mac 00:11:22:33:44:55
sudo OMac --interface wlan0 --ghost        # vendor-locked believable MAC
sudo OMac --interface wlan0 --rotate 60    # re-randomise every 60s
sudo OMac --interface wlan0 --restore      # restore the original MAC
OMac --analyze | --scan | --history | --version
```

Changing a MAC needs root; `--list`, `--check`, `--analyze` and `--scan` are read-only.

## 🗂️ Project layout

A Python package (`omac/`): `colours`, `constants`, `oui`, `logging_setup`,
`ui_primitives`, `sysrun`, `banner`, `config`, `vendors`, `iface_info`,
`network_engine`, `analyzer`, `changer`, `interactive`, `cli` and
`entry_point`.

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/OMac/issues).

See [TRUST.md](https://github.com/owlsecx/owl-os/blob/main/TRUST.md) for release verification and licensing information.

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC — [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
