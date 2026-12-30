"""Find and install the system tools that Zozstry needs on Linux.

Distributions ship different tools and give their packages different names.
This module checks for the tools before a drive is touched, and can install
the missing ones with the distribution's own package manager.
"""
import os
import shlex
import shutil
import subprocess
import sys

CORE_TOOLS = ["lsblk", "wipefs", "mount", "umount"]

# "ntfs-mount" stands for any way to mount an NTFS partition.
TOOLS_FOR = {
    "linux-image": CORE_TOOLS,
    "restore": CORE_TOOLS + ["parted", "mkfs.vfat"],
    "windows-image": CORE_TOOLS + ["parted", "blockdev", "mkfs.vfat", "mkfs.ntfs", "ntfs-mount"],
}

# The same tool can have a second name.
OTHER_NAMES = {
    "mkfs.vfat": ["mkfs.fat"],
    "mkfs.ntfs": ["mkntfs"],
}

COMMON_PACKAGES = {
    "lsblk": "util-linux",
    "wipefs": "util-linux",
    "blockdev": "util-linux",
    "mount": "util-linux",
    "umount": "util-linux",
    "parted": "parted",
    "mkfs.vfat": "dosfstools",
    "mkfs.ntfs": "ntfs-3g",
    "ntfs-mount": "ntfs-3g",
}

PACKAGE_MANAGERS = {
    "apt": {
        "program": "apt-get",
        "systems": ["debian", "ubuntu"],
        "refresh": ["apt-get", "-o", "DPkg::Lock::Timeout=120", "update"],
        "install": ["apt-get", "-o", "DPkg::Lock::Timeout=120", "install", "-y", "--no-install-recommends"],
        "packages": {**COMMON_PACKAGES, "mount": "mount", "umount": "mount"},
    },
    "dnf": {
        "program": "dnf",
        "systems": ["fedora", "rhel", "centos"],
        "install": ["dnf", "install", "-y"],
        "packages": {**COMMON_PACKAGES, "mkfs.ntfs": "ntfsprogs"},
    },
    "zypper": {
        "program": "zypper",
        "systems": ["suse", "opensuse"],
        "install": ["zypper", "--non-interactive", "install", "--no-recommends"],
        "packages": {**COMMON_PACKAGES, "lsblk": "util-linux-systemd", "mkfs.ntfs": "ntfsprogs"},
    },
    "pacman": {
        "program": "pacman",
        "systems": ["arch"],
        "install": ["pacman", "-S", "--needed", "--noconfirm"],
        "packages": {**COMMON_PACKAGES, "mkfs.ntfs": "ntfsprogs"},
    },
    "xbps": {
        "program": "xbps-install",
        "systems": ["void"],
        "install": ["xbps-install", "-Sy"],
        "packages": COMMON_PACKAGES,
    },
}


class MissingTools(Exception):
    """A tool is missing. The message says how to get it."""


def prepare_environment():
    """Let system tools use the system's own libraries.

    PyInstaller points LD_LIBRARY_PATH at the libraries packed into the engine.
    Tools such as dnf, parted and mount would inherit that and could crash on
    systems with other library versions. Normal users also often lack the sbin
    folders in PATH, where Debian keeps parted and mkfs.
    """
    packed_with = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if packed_with:
        os.environ["LD_LIBRARY_PATH"] = packed_with
    elif getattr(sys, "frozen", False):
        os.environ.pop("LD_LIBRARY_PATH", None)

    folders = os.environ.get("PATH", "").split(os.pathsep)
    for folder in ["/usr/local/sbin", "/usr/local/bin", "/usr/sbin", "/usr/bin", "/sbin", "/bin"]:
        if folder not in folders:
            folders.append(folder)
    os.environ["PATH"] = os.pathsep.join(f for f in folders if f)


def find_tool(name):
    """Return the full path of a tool, or None if it isn't installed."""
    for candidate in [name] + OTHER_NAMES.get(name, []):
        path = shutil.which(candidate)
        if path:
            return path
    return None


def can_mount_ntfs():
    if shutil.which("mount.ntfs-3g") or shutil.which("ntfs-3g"):
        return True
    try:
        with open("/proc/filesystems") as f:
            if "ntfs3" in f.read().split():
                return True
    except OSError:
        pass
    modprobe = shutil.which("modprobe")
    return bool(modprobe) and subprocess.run([modprobe, "-n", "-q", "ntfs3"], capture_output=True).returncode == 0


def missing_tools(job):
    return [t for t in TOOLS_FOR[job] if not (can_mount_ntfs() if t == "ntfs-mount" else find_tool(t))]


def read_os_release(path="/etc/os-release"):
    info = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                key, separator, value = line.strip().partition("=")
                if separator and not key.startswith("#"):
                    info[key] = " ".join(shlex.split(value))
    except (OSError, ValueError):
        pass
    return info


def find_package_manager(info=None):
    """Pick the package manager that belongs to this distribution."""
    info = read_os_release() if info is None else info
    installed = {name: m for name, m in PACKAGE_MANAGERS.items() if shutil.which(m["program"])}
    # ID_LIKE covers relatives: Mint names Ubuntu, Manjaro names Arch, and so on.
    for system in [info.get("ID", "")] + info.get("ID_LIKE", "").split():
        for name, manager in installed.items():
            if any(system == s or system.startswith(s + "-") for s in manager["systems"]):
                return name
    return next(iter(installed), None)


def packages_for(tools, manager):
    names = PACKAGE_MANAGERS[manager]["packages"] if manager else COMMON_PACKAGES
    return sorted({names[t] for t in tools})


def system_is_read_only():
    """Fedora Silverblue, SteamOS and similar systems don't allow normal installs."""
    try:
        return bool(os.statvfs("/usr").f_flag & os.ST_RDONLY)
    except OSError:
        return False


def install_help(packages, manager, info=None):
    """Say how to install the packages by hand on this system."""
    info = read_os_release() if info is None else info
    names = " ".join(packages)
    if os.path.exists("/run/ostree-booted"):
        return f"Run this, then restart the computer: sudo rpm-ostree install {names}"
    if shutil.which("transactional-update"):
        return f"Run this, then restart the computer: sudo transactional-update pkg install {names}"
    if manager is None or system_is_read_only():
        return f"Install these with your system's package tool: {names}"
    if manager == "apt":
        return f"Run: sudo apt install {names}"
    if manager == "pacman":
        return f"Run: sudo pacman -Syu {names}"
    if manager == "zypper":
        return f"Run: sudo zypper install {names}"
    if manager == "xbps":
        return f"Run: sudo xbps-install -Su {names}"
    if info.get("PLATFORM_ID", "").startswith("platform:el"):
        return f"Turn on the EPEL repository, then run: sudo dnf install {names}"
    return f"Run: sudo dnf install {names}"


def check(job):
    """Describe what is missing, so the window can ask before installing."""
    tools = missing_tools(job)
    manager = find_package_manager()
    packages = packages_for(tools, manager)
    return {
        "missing": packages,
        "manager": manager,
        "can_install": bool(tools) and manager is not None and not system_is_read_only(),
        "help": install_help(packages, manager) if tools else "",
    }


def missing_message(tools, manager):
    packages = packages_for(tools, manager)
    return (
        f"Zozstry needs these packages: {', '.join(packages)}.\n"
        f"{install_help(packages, manager)}\n"
        "Your USB drive has not been changed."
    )


def require(job, install=False, report=lambda text: None):
    """Make sure every tool for a job is there. Call this before changing a drive."""
    tools = missing_tools(job)
    if not tools:
        return

    manager = find_package_manager()
    if not install or manager is None or system_is_read_only():
        raise MissingTools(missing_message(tools, manager))

    packages = packages_for(tools, manager)
    commands = PACKAGE_MANAGERS[manager]
    environment = {**os.environ, "DEBIAN_FRONTEND": "noninteractive", "ZYPP_LOCK_TIMEOUT": "120"}
    report(f"Installing missing tools with {manager}: {', '.join(packages)}...")

    if "refresh" in commands:
        # One broken third-party repository makes this fail, and the install can still work.
        subprocess.run(commands["refresh"], env=environment, stdin=subprocess.DEVNULL, capture_output=True)
    result = subprocess.run(
        commands["install"] + packages,
        env=environment, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
    )

    still_missing = missing_tools(job)
    if still_missing:
        said = " ".join(line.strip() for line in result.stdout.splitlines()[-3:] if line.strip())
        raise MissingTools(f"{missing_message(still_missing, manager)}\n\n{manager} said: {said or 'nothing'}")
    report("Tools installed.")
