<div align="center">
  <img src="src/assets/logo-readme.png" alt="Zozstry Logo" width="500">

  #
  **A fast and simple USB boot utility.**

  [![Tauri](https://img.shields.io/badge/Tauri-Build-blue?logo=tauri&logoColor=white&style=for-the-badge)](#)
  [![React](https://img.shields.io/badge/React-UI-61dafb?logo=react&logoColor=black&style=for-the-badge)](#)
  [![Python](https://img.shields.io/badge/Python-Engine-3776AB?logo=python&logoColor=white&style=for-the-badge)](#)
  [![Windows Only](https://img.shields.io/badge/OS-Windows_10%2B-0078D6?logo=windows&logoColor=white&style=for-the-badge)](#)
  [![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg?style=for-the-badge)](https://www.gnu.org/licenses/gpl-3.0)

  *Easily create bootable USB drives without the hassle.*
</div>

---

### 📖 What is Zozstry?

**Zozstry** is an open-source tool for making bootable USB drives. It's built with Python for the backend and React/Tauri for the interface. 

It makes things easier by letting you flash large OS files (like Windows images over 4GB) without having to split them or disable Secure Boot on your computer.

*(Currently available for Windows 10 and 11).*

---

### ✨ Features

* **Bypass FAT32 Limits:** Easily flash large Windows `.wim` files over 4GB. We use a dual-partition setup (NTFS/FAT32) so it just works.
* **Linux Flashing:** Flash Linux ISOs directly to the drive for maximum reliability.
* **Custom Settings:** Force GPT partitioning, add persistent storage for live Linux setups, or turn on data verification.
* **Safe to Use:** Zozstry checks to make sure you are only flashing removable USB drives, protecting your internal hard drives from being wiped by mistake.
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

You don't need to install Python or Node.js to use the app. Just grab the ready-to-use executable:

1. Go to the **[Releases](https://github.com/ah-REE/zozstry/releases)** page.
2. Download the latest `.exe` file.
3. Run the installer to open Zozstry. 

> **Note on Windows SmartScreen:** Since this is a new open-source app, Windows might show an "Unknown Publisher" warning. Click **More Info** -> **Run anyway** to open it.
> 
> **Admin Rights:** Zozstry needs Administrator privileges to write to your USB drive, so it will ask for permission when you start flashing.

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
   pip install pyinstaller pillow
   ```

4. **Run the app:**
   You need to compile the Python backend before running the Tauri app.
   ```bash
   # 1. Build the backend
   pyinstaller --onefile backend/engine.py

   # 2. Put the generated executable in the src-tauri sidecar folder
   # (Make sure to rename it based on your system architecture, e.g., zozstry-core-x86_64-pc-windows-msvc.exe)

   # 3. Start the dev server
   npm run tauri dev
   ```

> **Important:** Because the app needs to format disks, your terminal or code editor **must be run as an Administrator**. Otherwise, the dev server won't work correctly.

---

### 📜 Links

* **Source Code:** [GitHub/ah-REE/zozstry](https://github.com/ah-REE/zozstry)
* **Found a bug?** [Open an issue](https://github.com/ah-REE/zozstry/issues)
* **License:** GPLv3

<div align="center">
  <i>Created by <b>ah-REE</b>.</i>
</div>