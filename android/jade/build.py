"""Build the private Jade Android application with an installed JDK 21 and Android SDK 35."""
from __future__ import annotations

import argparse
import native_build
import getpass
import hashlib
from urllib.parse import urlsplit
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
APP = "fr.goldaj.jade.recette"
JAVA = ["-Xms12m", "-Xmx192m", "-XX:ActiveProcessorCount=1", "-XX:+UseSerialGC", "-Dfile.encoding=UTF-8"]


def outside(path):
    resolved = path.expanduser().resolve()
    if resolved.is_relative_to(REPO):
        raise SystemExit("Place les fichiers de signature et les APK hors du dépôt.")
    return resolved


def run(*command, capture=False, password=None):
    env = os.environ.copy()
    env.pop("JADE_ANDROID_STOREPASS", None)
    if password is not None:
        env["JADE_ANDROID_STOREPASS"] = password
    result = subprocess.run([str(x) for x in command], check=True, env=env,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout.decode("utf-8", errors="replace") if capture else ""


def dressing_icons(resources):
    """Compile the salon's path-only icons into normal Android vector drawables."""
    sprite = ET.parse(REPO / "src/jade_runtime/mobile_web/dressing.svg")
    ns = "{http://schemas.android.com/apk/res/android}"
    names = {"d": "pathData", "fill": "fillColor", "stroke": "strokeColor",
             "stroke-width": "strokeWidth", "stroke-linecap": "strokeLineCap",
             "stroke-linejoin": "strokeLineJoin"}
    for symbol in sprite.getroot():
        name = symbol.attrib["id"]
        if not re.fullmatch(r"[a-z_]+", name) or symbol.attrib["viewBox"] != "0 0 48 48":
            raise ValueError(f"Icône du dressing inattendue {name}")
        vector = ET.Element("vector", {ns + "width": "40dp", ns + "height": "40dp",
                                       ns + "viewportWidth": "48", ns + "viewportHeight": "48"})
        for path in symbol:
            ET.SubElement(vector, "path", {ns + names[k]: v for k, v in path.items() if v != "none"})
        ET.ElementTree(vector).write(resources / "drawable" / f"fit_{name}.xml", encoding="utf-8")


def build(args, work):
    sdk = args.sdk.resolve()
    tools = sdk / "build-tools/35.0.0"
    android = sdk / "platforms/android-35/android.jar"
    jdk = args.java_home.resolve() / "bin"
    fw, jars, libs = native_build.prepare(outside(args.native_libs), work)
    manifest = HERE / "AndroidManifest.xml"
    app = ET.parse(manifest).getroot()
    prefix = "{http://schemas.android.com/apk/res/android}"
    version = app.get(prefix + "versionName")
    code = int(app.get(prefix + "versionCode"))
    if app.get("package") != APP or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) or code < 1:
        raise SystemExit("Vérifie l’identité et la version de recette.")
    resources = work / "res"
    classes = work / "classes"
    generated = work / "generated"
    dex = work / "dex"
    checks = work / "tests"
    for folder in (classes, generated, dex, checks):
        folder.mkdir()
    shutil.copytree(HERE / "res", resources)
    dressing_icons(resources)
    # Only the private build knows the salon address. Neither a login nor a provider
    # credential is part of the application. An unconfigured build asks once.
    origin = (args.salon or "").rstrip("/")
    if origin and (not re.fullmatch(r"https://[a-z0-9-]+(?:\.[a-z0-9-]+)+\.ts\.net(?::[0-9]{1,5})?", origin)
                   or (urlsplit(origin).port or 0) > 65535):
        raise SystemExit("Adresse HTTPS du salon Tailscale attendue.")
    (generated / "Installation.java").write_text(
        'package fr.goldaj.jade; final class Installation { static final String SALON="'
        + origin + '"; static final String VERSION="' + version + '"; }', encoding="utf-8")
    icon = REPO / "src/jade_runtime/mobile_web/icon-source-96.png"
    shutil.copyfile(icon, resources / "drawable/jade.png")
    run(tools / "aapt2", "compile", "--dir", resources, "-o", work / "res.zip")
    base = work / "base.apk"
    run(tools / "aapt2", "link", "-o", base, "-I", android, "--manifest", manifest,
        "--java", generated, "-A", HERE / "assets", work / "res.zip")
    javac = [jdk / "javac", *["-J" + option for option in JAVA], "-encoding", "UTF-8"]
    sources = [*sorted(generated.rglob("*.java")), *sorted((HERE / "src").rglob("*.java")),
               *sorted((fw / "java").rglob("*.java"))]
    sources_file = work / "sources.txt"
    sources_file.write_text("\n".join(f'"{p.as_posix()}"' for p in sources), encoding="utf-8")
    run(*javac, "-source", "8", "-target", "8", "-bootclasspath",
        os.pathsep.join(map(str, (tools / "core-lambda-stubs.jar", android))),
        "-classpath", os.pathsep.join(map(str, jars)), "-d", classes, "@" + str(sources_file))
    tests = sorted((HERE / "test").glob("*Test.java"))
    run(*javac, "-cp", classes, "-d", checks, *tests)
    for test in tests:
        run(jdk / "java", *JAVA, "-cp", os.pathsep.join(map(str, (checks, classes))), f"fr.goldaj.jade.{test.stem}")
    with zipfile.ZipFile(work / "app.jar", "w") as app_jar:
        for path in sorted(classes.rglob("*.class")):
            app_jar.write(path, path.relative_to(classes).as_posix())
    run(jdk / "java", *JAVA, "-Xmx600m", "-cp", tools / "lib/d8.jar", "com.android.tools.r8.D8",
        "--thread-count", "1",
        "--min-api", "26", "--release", "--lib", android, "--output", dex,
        work / "app.jar", *jars)
    with zipfile.ZipFile(base, "a") as apk:
        for path in dex.glob("*.dex"):
            apk.write(path, path.name, compress_type=zipfile.ZIP_DEFLATED, compresslevel=2)
        for name, lib in libs.items():
            apk.write(lib, name, compress_type=zipfile.ZIP_DEFLATED, compresslevel=2)
        for path in (fw / "assets").rglob("*"):
            if path.is_file():
                apk.write(path, path.relative_to(fw).as_posix())
        native_build.package_assets(apk, work, run)
    aligned = work / "aligned.apk"
    run(tools / "zipalign", "-P", "16", "-f", "4", base, aligned)
    run(tools / "zipalign", "-c", "-P", "16", "4", aligned)
    details = run(tools / "aapt2", "dump", "badging", aligned, capture=True)
    for expected in (f"name='{APP}'", f"versionCode='{code}'", f"versionName='{version}'",
                     "targetSdkVersion:'35'", "launchable-activity: name='fr.goldaj.jade.JadeActivity'"):
        if expected not in details:
            raise SystemExit("Manifeste Android inattendu : " + expected)
    permissions = set(re.findall(r"uses-permission: name='android.permission.([A-Z_]+)'", details))
    required = {"INTERNET", "ACCESS_NETWORK_STATE", "RECORD_AUDIO", "MODIFY_AUDIO_SETTINGS", "CAMERA",
                "ACCESS_COARSE_LOCATION", "ACCESS_FINE_LOCATION", "POST_NOTIFICATIONS", "RECEIVE_BOOT_COMPLETED",
                "REQUEST_INSTALL_PACKAGES", "UPDATE_PACKAGES_WITHOUT_USER_ACTION"}
    if permissions != required:
        raise SystemExit("Permissions Android inattendues : " + str(permissions ^ required))
    with zipfile.ZipFile(aligned) as apk:
        if (apk.testzip() or not apk.read("assets/models/next/Jade.model3.json")
                or any(n.endswith((".html", ".js", ".css")) for n in apk.namelist())
                or any(b"Landroid/webkit/WebView;" in apk.read(n) for n in apk.namelist() if n.endswith(".dex"))):
            raise SystemExit("Application incomplète.")
    if not args.keystore:
        print(f"Jade {version} · code {code} · compilation et manifeste validés sans signature.")
        return
    store = outside(args.keystore)
    if args.create_key == store.exists():
        raise SystemExit("Vérifie le magasin de signature. La création ne remplace jamais une clé existante.")
    password = os.environ.get("JADE_ANDROID_STOREPASS") or getpass.getpass("Mot de passe de signature : ")
    if len(password) < 12:
        raise SystemExit("Utilise un mot de passe de signature dédié.")
    if args.create_key:
        store.parent.mkdir(parents=True, exist_ok=True)
        run(jdk / "keytool", *["-J" + option for option in JAVA], "-genkeypair",
            "-keystore", store, "-storetype", "PKCS12", "-alias", "jade-recette",
            "-keyalg", "RSA", "-keysize", "3072", "-validity", "10000", "-dname", "CN=Jade Recette",
            "-storepass:env", "JADE_ANDROID_STOREPASS", password=password)
    signer = [jdk / "java", *JAVA, "-jar", tools / "lib/apksigner.jar"]
    signed = work / "Jade.apk"
    run(*signer, "sign", "--ks", store, "--ks-key-alias", "jade-recette",
        "--ks-pass", "env:JADE_ANDROID_STOREPASS", "--v4-signing-enabled", "false",
        "--out", signed, aligned, password=password)
    verify = run(*signer, "verify", "--verbose", "--print-certs", signed, capture=True)
    identity = re.search(r"certificate SHA-256 digest: ([0-9a-f]{64})", verify)
    if not identity or "Verified using v2 scheme (APK Signature Scheme v2): true" not in verify:
        raise SystemExit("Signature V2 absente ou certificat non identifié.")
    run(tools / "zipalign", "-c", "-P", "16", "4", signed)
    output = outside(args.publish)
    output.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(signed.read_bytes()).hexdigest()
    info = {"version": version, "code": code, "size": signed.stat().st_size,
            "sha256": digest, "certificate": identity.group(1)}
    pointer = output / "jade-android.json"
    if pointer.exists():
        previous = json.loads(pointer.read_text(encoding="utf-8"))
        if previous["certificate"] != identity.group(1) or previous["code"] >= code:
            raise SystemExit("Conserve la même signature et incrémente le numéro de version.")
    package = output / f"Jade-{digest}.apk"
    shutil.copyfile(signed, package)
    if hashlib.sha256(package.read_bytes()).hexdigest() != digest:
        raise SystemExit("Échec du contrôle de la copie de publication.")
    temporary = output / "jade-android.tmp"
    temporary.write_text(json.dumps(info, sort_keys=True), encoding="utf-8")
    temporary.replace(pointer)
    print(f"Jade {version} · code {code} · {info['size']} octets · vérifiée et signée")
    print(package)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-libs", type=Path, default=os.environ.get("JADE_ANDROID_DEPS", "D:/Codex/tools/jade-android-native"))
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--salon", default="", help="Optional private HTTPS address, no path or credentials.")
    parser.add_argument("--keystore", type=Path)
    parser.add_argument("--create-key", action="store_true")
    parser.add_argument("--publish", type=Path, help="Private android directory served by Jade.")
    args = parser.parse_args()
    if bool(args.publish) != bool(args.keystore) or (args.create_key and not args.keystore):
        parser.error("--keystore et --publish sont indissociables")
    workspace = outside(args.work)
    workspace.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=workspace) as temp:
        build(args, Path(temp))


if __name__ == "__main__":
    main()
