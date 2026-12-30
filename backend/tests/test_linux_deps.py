"""Run with:  python3 -m unittest discover -s backend/tests"""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import linux_deps

# ID and ID_LIKE as these systems write them in /etc/os-release
SYSTEMS = {
    "apt": [("debian", ""), ("ubuntu", "debian"), ("linuxmint", "ubuntu debian"), ("pop", "ubuntu debian")],
    "dnf": [("fedora", ""), ("nobara", "rhel centos fedora"), ("rocky", "rhel centos fedora")],
    "pacman": [("arch", ""), ("manjaro", "arch"), ("endeavouros", "arch"), ("cachyos", "arch")],
    "zypper": [("opensuse-tumbleweed", "opensuse suse"), ("opensuse-leap", "suse opensuse")],
    "xbps": [("void", "")],
}


def with_tools(*installed):
    """Pretend that only these programs are on the computer."""
    return mock.patch("linux_deps.shutil.which", lambda name: f"/usr/bin/{name}" if name in installed else None)


class PackageManager(unittest.TestCase):
    def test_every_system_gets_its_own_package_manager(self):
        everything = [m["program"] for m in linux_deps.PACKAGE_MANAGERS.values()]
        with with_tools(*everything):
            for manager, systems in SYSTEMS.items():
                for name, like in systems:
                    self.assertEqual(linux_deps.find_package_manager({"ID": name, "ID_LIKE": like}), manager, name)

    def test_unknown_system_uses_what_is_installed(self):
        with with_tools("pacman"):
            self.assertEqual(linux_deps.find_package_manager({"ID": "something-new"}), "pacman")
        with with_tools():
            self.assertIsNone(linux_deps.find_package_manager({"ID": "nixos"}))

    def test_every_tool_has_a_package_everywhere(self):
        tools = {tool for job in linux_deps.TOOLS_FOR.values() for tool in job}
        for manager in [*linux_deps.PACKAGE_MANAGERS, None]:
            self.assertTrue(linux_deps.packages_for(tools, manager))


class MissingTools(unittest.TestCase):
    def setUp(self):
        for name, value in {"can_mount_ntfs": False, "system_is_read_only": False}.items():
            patch = mock.patch(f"linux_deps.{name}", return_value=value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_linux_image_needs_no_extra_tools(self):
        with with_tools(*linux_deps.CORE_TOOLS):
            self.assertEqual(linux_deps.missing_tools("linux-image"), [])
            self.assertEqual(linux_deps.missing_tools("restore"), ["parted", "mkfs.vfat"])

    def test_nothing_is_installed_without_permission(self):
        with with_tools("apt-get", *linux_deps.CORE_TOOLS), mock.patch("linux_deps.subprocess.run") as run:
            with self.assertRaisesRegex(linux_deps.MissingTools, "dosfstools, parted"):
                linux_deps.require("restore", install=False)
            run.assert_not_called()

    def test_read_only_systems_get_instructions(self):
        with with_tools("pacman", *linux_deps.CORE_TOOLS), mock.patch("linux_deps.subprocess.run") as run:
            linux_deps.system_is_read_only.return_value = True
            self.assertFalse(linux_deps.check("restore")["can_install"])
            with self.assertRaises(linux_deps.MissingTools):
                linux_deps.require("restore", install=True)
            run.assert_not_called()

    def test_red_hat_family_is_told_about_epel(self):
        rocky = {"ID": "rocky", "PLATFORM_ID": "platform:el9"}
        nobara = {"ID": "nobara", "PLATFORM_ID": "platform:f43"}
        with with_tools("dnf"):
            self.assertIn("EPEL", linux_deps.install_help(["ntfs-3g"], "dnf", rocky))
            self.assertNotIn("EPEL", linux_deps.install_help(["ntfs-3g"], "dnf", nobara))


if __name__ == "__main__":
    unittest.main()
