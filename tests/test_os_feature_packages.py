import pathlib
import unittest

ROOT=pathlib.Path(__file__).resolve().parents[1]

class OSFeaturePackageTests(unittest.TestCase):
    def test_live_image_includes_encryption_and_network_foundations(self):
        packages=set((ROOT/"image/live/config/package-lists/el-gaze.list.chroot").read_text().split())
        expected={"debian-installer-launcher","gnupg","cryptsetup","cryptsetup-initramfs","gnome-disk-utility","network-manager-openvpn-gnome","network-manager-openconnect-gnome","network-manager-strongswan","network-manager-vpnc-gnome","network-manager-l2tp-gnome","wireguard"}
        self.assertTrue(expected.issubset(packages),expected-packages)

    def test_proxy_and_encryption_settings_are_explicit_about_scope(self):
        shell=(ROOT/"apps/shell/index.html").read_text()
        self.assertIn("not a system-wide traffic tunnel",shell)
        self.assertIn("Debian installer encrypted-LVM",shell)
        self.assertIn("apps may ignore these variables",shell)
        self.assertIn("assistantModelDownload",shell)
        self.assertIn("/api/assistant/models/pull",shell)

if __name__=="__main__": unittest.main()
