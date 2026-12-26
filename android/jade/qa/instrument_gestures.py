"""Build disposable, paired instrumentation and target APKs outside the checkout."""

import sys
import argparse
from pathlib import Path
import tempfile
import zipfile
import os
import secrets

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402 - use the same local build as delivery
from build import run  # noqa: E402


def assemble(options, folder):
    tools = options.sdk / "build-tools/35.0.0"
    android = options.sdk / "platforms/android-35/android.jar"
    jdk = options.java_home / "bin"
    work = folder / "app"
    if not options.reuse_app:
        work.mkdir()
        build.build(options, work)
    with tempfile.TemporaryDirectory(dir=folder, prefix="instrument-") as name:
        scratch = Path(name)
        manifest = scratch / "AndroidManifest.xml"
        manifest.write_text(
            '<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
            'package="fr.goldaj.jade.gestures.qa"><uses-sdk android:minSdkVersion="26" '
            'android:targetSdkVersion="35"/><application android:hasCode="true"/>'
            '<instrumentation android:name="fr.goldaj.jade.GestureRecette" '
            f'android:targetPackage="{build.APP}"/></manifest>',
            encoding="utf-8",
        )
        instrument = scratch / "base.apk"
        run(tools / "aapt2", "link", "-o", instrument, "-I", android, "--manifest", manifest)
        classes = scratch / "classes"
        classes.mkdir()
        run(
            jdk / "javac",
            "-encoding",
            "UTF-8",
            "-source",
            "8",
            "-target",
            "8",
            "-bootclasspath",
            os.pathsep.join(map(str, (tools / "core-lambda-stubs.jar", android))),
            "-classpath",
            work / "classes",
            "-d",
            classes,
            HERE / "GestureRecette.java",
        )
        run(
            jdk / "java",
            *build.JAVA,
            "-cp",
            tools / "lib/d8.jar",
            "com.android.tools.r8.D8",
            "--thread-count",
            "1",
            "--min-api",
            "26",
            "--release",
            "--lib",
            android,
            "--classpath",
            work / "app.jar",
            "--output",
            scratch,
            *sorted(classes.rglob("*.class")),
        )
        with zipfile.ZipFile(instrument, "a") as apk:
            apk.write(scratch / "classes.dex", "classes.dex", compress_type=zipfile.ZIP_DEFLATED)
        # A temporary certificate for the empty emulator. No release key or server configuration.
        test_key = folder / "test-only.p12"
        secret = folder / "test-only.secret"
        if not test_key.exists():
            secret.write_text(secrets.token_hex(18), encoding="ascii")
            run(
                jdk / "keytool",
                "-genkeypair",
                "-keyalg",
                "RSA",
                "-keystore",
                test_key,
                "-alias",
                "test-only",
                "-storepass:file",
                secret,
                "-dname",
                "CN=Offline Test",
                "-validity",
                "3",
            )
        aligned = scratch / "aligned.apk"
        run(tools / "zipalign", "-P", "16", "-f", "4", instrument, aligned)
        for source, target in [(work / "aligned.apk", "offline.apk"), (aligned, "qa.apk")]:
            run(
                jdk / "java",
                *build.JAVA,
                "-jar",
                tools / "lib/apksigner.jar",
                "sign",
                "--ks",
                test_key,
                "--ks-pass",
                "file:" + str(secret),
                "--out",
                folder / target,
                source,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Build instrumentation for an empty disposable emulator only."
    )
    parser.add_argument(
        "--native-libs",
        type=Path,
        default=os.environ.get("JADE_ANDROID_DEPS", "D:/Codex/tools/jade-android-native"),
    )
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--java-home", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--reuse-app", action="store_true", help="Recompile only instrumentation.")
    args = parser.parse_args()
    args.keystore = args.publish = None
    args.salon = ""
    root = build.outside(args.work)
    root.mkdir(exist_ok=True, parents=True)
    assemble(args, root)
