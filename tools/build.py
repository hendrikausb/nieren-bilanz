#!/usr/bin/env python3
"""Builds the Nieren-Bilanz APK without the Android SDK.

Needs: JDK (javac), android.jar, dalvik-dx jar, uber-apk-signer jar, Python pkg `pyaxml`.
Usage: python build.py --android-jar android.jar --dx dx.jar --signer uber.jar --keystore key.jks
"""
import argparse, os, shutil, struct, subprocess, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "app")
VERSION_CODE = 3
VERSION_NAME = "1.2"
PKG = "de.bilanz.app"

# ---------------------------------------------------------------- resources.arsc
def string_pool(strings, utf8=True):
    data = b""; offsets = []
    for s in strings:
        offsets.append(len(data))
        b = s.encode("utf-8")
        def enc_len(n):
            return bytes([n]) if n < 0x80 else bytes([0x80 | (n >> 8), n & 0xFF])
        data += enc_len(len(s)) + enc_len(len(b)) + b + b"\x00"
    while len(data) % 4: data += b"\x00"
    header_size = 28
    strings_start = header_size + 4 * len(strings)
    body = b"".join(struct.pack("<I", o) for o in offsets) + data
    size = header_size + len(body)
    hdr = struct.pack("<HHIIIIII", 0x0001, header_size, size, len(strings), 0,
                      (1 << 8) if utf8 else 0, strings_start, 0)
    return hdr + body

def res_config(density=0):
    cfg = bytearray(64)
    struct.pack_into("<I", cfg, 0, 64)
    struct.pack_into("<H", cfg, 14, density)   # imsi(4) locale(4) orientation,touchscreen(2) density(2)
    return bytes(cfg)

def type_chunk(type_id, n_entries, entries, density):
    """entries: dict index -> (key_index, global_string_index)"""
    offsets = []; body = b""
    for i in range(n_entries):
        if i in entries:
            offsets.append(len(body))
            key, val = entries[i]
            body += struct.pack("<HHI", 8, 0, key) + struct.pack("<HBBI", 8, 0, 0x03, val)
        else:
            offsets.append(0xFFFFFFFF)
    cfg = res_config(density)
    header_size = 20 + len(cfg)
    entries_start = header_size + 4 * n_entries
    size = entries_start + len(body)
    hdr = struct.pack("<HHIBBHII", 0x0201, header_size, size, type_id, 0, 0, n_entries, entries_start) + cfg
    return hdr + b"".join(struct.pack("<I", o) for o in offsets) + body

def build_arsc():
    # drawable 0x7f010000 icon_bg.png (nodpi), 0x7f010001 icon_fg.png (nodpi), 0x7f010002 ic_launcher.xml (adaptive)
    names = ["icon_bg", "icon_fg", "ic_launcher"]
    paths = ["res/drawable-nodpi-v4/icon_bg.png", "res/drawable-nodpi-v4/icon_fg.png", "res/drawable-anydpi-v26/ic_launcher.xml"]
    gpool = string_pool(paths)
    tpool = string_pool(["drawable"])
    kpool = string_pool(names)
    n = len(names)
    spec = struct.pack("<HHIBBHI", 0x0202, 16, 16 + 4 * n, 1, 0, 0, n) + b"".join(struct.pack("<I", 0) for _ in range(n))
    t_nodpi = type_chunk(1, n, {0: (0, 0), 1: (1, 1)}, 0xFFFF)
    t_any = type_chunk(1, n, {2: (2, 2)}, 0xFFFE)
    pkg_header_size = 288
    name = PKG.encode("utf-16-le").ljust(256, b"\x00")
    type_strings_off = pkg_header_size
    key_strings_off = pkg_header_size + len(tpool)
    pkg_body = tpool + kpool + spec + t_nodpi + t_any
    pkg = struct.pack("<HHII", 0x0200, pkg_header_size, pkg_header_size + len(pkg_body), 0x7f) + name + \
          struct.pack("<IIIII", type_strings_off, 1, key_strings_off, n, 0) + pkg_body
    assert len(pkg) == pkg_header_size + len(pkg_body)
    table = gpool + pkg
    return struct.pack("<HHII", 0x0002, 12, 12 + len(table), 1) + table, paths

# ---------------------------------------------------------------- binary XML
MANIFEST = f'''<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="{PKG}" android:versionCode="{VERSION_CODE}" android:versionName="{VERSION_NAME}">
<uses-sdk android:minSdkVersion="26" android:targetSdkVersion="34"/>
<application android:label="Nieren-Bilanz" android:icon="@7f010002" android:roundIcon="@7f010002" android:allowBackup="true">
<activity android:name="de.bilanz.app.MainActivity" android:exported="true" android:windowSoftInputMode="16" android:configChanges="1184">
<intent-filter><action android:name="android.intent.action.MAIN"/><category android:name="android.intent.category.LAUNCHER"/></intent-filter>
</activity>
</application>
</manifest>'''

ADAPTIVE = '''<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
<background android:drawable="@7f010000"/>
<foreground android:drawable="@7f010001"/>
</adaptive-icon>'''

def axml(xml):
    from pyaxml import AXML
    a = AXML(); a.from_xml(xml); a.compute(); return a.pack()

# ---------------------------------------------------------------- build
def run(cmd):
    print("+", " ".join(cmd)); subprocess.run(cmd, check=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--android-jar", required=True)
    ap.add_argument("--dx", required=True)
    ap.add_argument("--signer", required=True)
    ap.add_argument("--keystore", required=True)
    ap.add_argument("--alias", default="bilanz")
    ap.add_argument("--password", default=os.environ.get("KS_PASS", "bilanz-app"))
    ap.add_argument("--out", default=os.path.join(ROOT, "dist"))
    a = ap.parse_args()

    tmp = tempfile.mkdtemp()
    classes = os.path.join(tmp, "classes"); os.makedirs(classes)
    srcs = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(APP, "java")) for f in fs if f.endswith(".java")]
    run(["javac", "-nowarn", "-source", "8", "-target", "8", "-encoding", "UTF-8",
         "-bootclasspath", a.android_jar, "-d", classes] + srcs)
    dex = os.path.join(tmp, "classes.dex")
    run(["java", "-cp", a.dx, "com.android.dx.command.Main", "--dex", "--min-sdk-version=26", "--output=" + dex, classes])

    arsc, paths = build_arsc()
    unsigned = os.path.join(tmp, "app-unsigned.apk")
    with zipfile.ZipFile(unsigned, "w") as z:
        z.writestr(zipfile.ZipInfo("AndroidManifest.xml", (2024, 1, 1, 0, 0, 0)), axml(MANIFEST), zipfile.ZIP_DEFLATED)
        z.write(dex, "classes.dex", zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo("resources.arsc", (2024, 1, 1, 0, 0, 0)), arsc, zipfile.ZIP_STORED)
        z.write(os.path.join(APP, "res", "icon_bg.png"), paths[0], zipfile.ZIP_STORED)
        z.write(os.path.join(APP, "res", "icon_fg.png"), paths[1], zipfile.ZIP_STORED)
        z.writestr(zipfile.ZipInfo(paths[2], (2024, 1, 1, 0, 0, 0)), axml(ADAPTIVE), zipfile.ZIP_DEFLATED)
        for dp, _, fs in os.walk(os.path.join(APP, "assets")):
            for f in fs:
                full = os.path.join(dp, f)
                z.write(full, "assets/" + os.path.relpath(full, os.path.join(APP, "assets")), zipfile.ZIP_DEFLATED)

    signed_dir = os.path.join(tmp, "signed"); os.makedirs(signed_dir)
    run(["java", "-jar", a.signer, "-a", unsigned, "-o", signed_dir, "--ks", a.keystore, "--ksAlias", a.alias,
         "--ksPass", a.password, "--ksKeyPass", a.password, "--allowResign"])
    out_apk = [f for f in os.listdir(signed_dir) if f.endswith(".apk")][0]
    os.makedirs(a.out, exist_ok=True)
    dest = os.path.join(a.out, f"Nieren-Bilanz-{VERSION_NAME}.apk")
    shutil.copy(os.path.join(signed_dir, out_apk), dest)
    print("APK:", dest)

if __name__ == "__main__":
    main()
