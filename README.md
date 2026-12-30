<div align="center">
  <img src="src/assets/logo-readme.png" alt="Zozstry Logo" width="500">

  #
  **A fast and simple USB boot utility.**

  [![Tauri](https://img.shields.io/badge/Tauri-Build-blue?logo=tauri&logoColor=white&style=for-the-badge)](#)
  [![React](https://img.shields.io/badge/React-UI-61dafb?logo=react&logoColor=black&style=for-the-badge)](#)
  [![Python](https://img.shields.io/badge/Python-Engine-3776AB?logo=python&logoColor=white&style=for-the-badge)](#)
  [![Windows and Linux](https://img.shields.io/badge/OS-Windows_10%2B_%7C_Linux-0078D6?style=for-the-badge)](#-download--install)
  [![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=for-the-badge)](LICENSE)

  *Easily create bootable USB drives without the hassle.*
</div>

---

### 📖 What is Zozstry?

**Zozstry** is an open-source tool for making bootable USB drives. It's built with Python for the backend and React/Tauri for the interface. 

It makes things easier by letting you flash large OS files (like Windows images over 4GB) without having to split them or disable Secure Boot on your computer.

*(Available for Windows 10 and 11, and for Linux.)*

---

### ✨ Features

* **Bypass FAT32 Limits:** Easily flash large Windows `.wim` files over 4GB. We use a dual-partition setup (NTFS/FAT32) so it just works.
* **Linux Flashing:** Flash Linux ISOs directly to the drive for maximum reliability.
* **Custom Settings:** Force GPT partitioning or turn on data verification.
* **Safe to Use:** Zozstry only writes to drives that are connected over USB, so your internal hard drives can't be wiped by mistake.
* **Works on Many Linux Distributions:** If a system tool is missing, Zozstry asks before installing it with your own package manager. It never touches the drive until everything is ready.
* **Debug Options:** Skip warnings if you know what you're doing, or turn on the console to see exactly what the backend is doing.
* **Format Drive:** One click to quickly wipe and format your USB drive back to normal.

---

### ⚙️ How it works

| Part | Tech | What it does |
| :--- | :--- | :--- |
| **Frontend** | React, Tailwind, Framer Motion | The user interface. |
| **Framework** | Tauri | Connects the web frontend to the desktop OS. |
| **Backend** | Python 3.x | Handles all the disk writing and hardware communication. |

---

### 🚀 Download & Install

You don't need to install Python or Node.js to use the app. Just grab a ready-to-use file from the **[Releases](https://github.com/ah-REE/zozstry/releases)** page.

#### Windows

1. Download the latest `.exe` file.
2. Run the installer to open Zozstry.

> **Note on Windows SmartScreen:** Since this is a new open-source app, Windows might show an "Unknown Publisher" warning. Click **More Info** -> **Run anyway** to open it.

#### Linux

Download the file for your system, open a terminal in that folder and run the command. The `.deb` and `.rpm` files are available from version 1.2.0 on.

| Your system | File | Command |
| :--- | :--- | :--- |
| Ubuntu, Debian, Linux Mint | `.deb` | `sudo apt install ./zozstry_*.deb` |
| Fedora | `.rpm` | `sudo dnf install ./zozstry-*.rpm` |
| openSUSE | `.rpm` | `sudo zypper install --allow-unsigned-rpm ./zozstry-*.rpm` |
| Arch and others | `.AppImage` | `chmod +x zozstry_*.AppImage && ./zozstry_*.AppImage` |

The `.deb` and `.rpm` bring the tools that Zozstry needs. The AppImage offers to install them the first time you need them, and works with `apt`, `dnf`, `zypper`, `pacman` and `xbps`. On other systems, install these yourself:

* `parted` and `dosfstools`, to restore a drive or flash Windows
* `ntfs-3g` and `mkfs.ntfs` (some distributions keep it in `ntfsprogs`), to flash Windows

Your distribution needs to be from 2022 or newer (glibc 2.35), such as Ubuntu 22.04 or Debian 12. GitHub checks every build on Ubuntu 22.04 and 24.04, Debian 12 and 13, Linux Mint 22, Fedora, openSUSE Tumbleweed, Arch Linux and Void Linux: the tools must install and the window must open.

> **Admin Rights:** Zozstry needs Administrator privileges (your password on Linux) to write to your USB drive, so it will ask for permission when you start flashing.

---

### 🛠️ Developer Setup

If you want to build or edit the app yourself, make sure you have **Node.js**, **Python 3**, and **Rust** installed.

1. **Clone the code:**
   ```bash
   git clone https://github.com/ah-REE/zozstry.git
   cd zozstry
   ```

2. **Install frontend packages:**
   ```bash
   npm install
   ```

3. **Install backend packages:**
   ```bash
   pip install pyinstaller
   ```
   If Linux says the environment is externally managed, run `python3 -m venv .venv && source .venv/bin/activate` first.

4. **Run the app:**
   You need to compile the Python backend before running the Tauri app, and again whenever you change a file in `backend/`.
   ```bash
   # 1. Build the backend and put it in the src-tauri sidecar folder
   python backend/build_engine.py

   # 2. Start the dev server
   npm run tauri dev
   ```

> **Important:** On Windows, your terminal or code editor **must be run as an Administrator**, because the app needs to format disks. On Linux, run it as a normal user. The app asks for your password when it needs it.

**Extra packages on Linux:** Tauri needs WebKitGTK and a few other libraries. [Tauri's guide](https://v2.tauri.app/start/prerequisites/#linux) lists them for each distribution.

**Test the Linux package checks:** `python3 -m unittest discover -s backend/tests`

**Make a release:** Push a tag such as `v1.2.0`. GitHub builds the Windows and Linux files and puts them in a draft release for you to publish.

---

### 📜 Links

* **Source Code:** [GitHub/ah-REE/zozstry](https://github.com/ah-REE/zozstry)
* **Found a bug?** [Open an issue](https://github.com/ah-REE/zozstry/issues)
* **License:** [GPLv3](LICENSE)

<div align="center">
  <i>Created by <b>ah-REE</b>.</i>
</div>
