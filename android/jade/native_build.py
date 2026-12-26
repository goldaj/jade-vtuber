"""Inputs to the offline Java/D8 build. Third-party binaries stay outside Git."""

from pathlib import Path
import hashlib
import json
import shutil
import sys
import urllib.request
import zipfile

from relight import android_model
from garment_physics import payload

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
CUBISM = "CubismSdkForJava-5-r.5"
PIN = "2bccf7b3a6cc6fdaeade2cf1d7a6e544cb4ad71912d0131565648baa6d515bd3"
DEPS = [
    (
        "io.github.webrtc-sdk",
        "android",
        "150.7871.10",
        "aar",
        "a7fce0bd117e52e7dcf5f89a8a706ff4b7c03fb54f496fb404a03f87b215e343",
    ),
    (
        "com.google.android.filament",
        "filament-android",
        "1.82.0",
        "aar",
        "37b95538688122a396d3130d21d968ddc28131b5082752c35304ba6e7972641a",
    ),
    (
        "com.google.android.filament",
        "gltfio-android",
        "1.82.0",
        "aar",
        "1ca92fce03f43b25def181c3718be194d2270fb495118222c21fbba01203b58f",
    ),
    (
        "org.jetbrains.kotlin",
        "kotlin-stdlib",
        "2.0.21",
        "jar",
        "f31cc53f105a7e48c093683bbd5437561d1233920513774b470805641bedbc09",
    ),
    (
        "androidx.annotation",
        "annotation-jvm",
        "1.9.1",
        "jar",
        "1e343917ebf27ba96fe4dc52b1cad7fd32b738fbc6355bb6cd5b3b305d7212d0",
    ),
    (
        "com.squareup.okhttp3",
        "okhttp",
        "4.12.0",
        "jar",
        "b1050081b14bb7a3a7e55a4d3ef01b5dcfabc453b4573a4fc019767191d5f4e0",
    ),
    (
        "com.squareup.okio",
        "okio-jvm",
        "3.6.0",
        "jar",
        "67543f0736fc422ae927ed0e504b98bc5e269fda0d3500579337cb713da28412",
    ),
]


def check(path, expected):
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != expected:
            raise SystemExit(f"Empreinte invalide pour {path.name}")


def specialize_shaders(framework: Path) -> None:
    """Compile the expensive extended blend matrix only for models using it.

    Only edits the build's temporary copy of the pinned Java Framework.
    Core, GLSL, model files, masks and legacy blends stay unchanged.
    """
    folder = framework / "java/com/live2d/sdk/cubism/framework/rendering/android"
    shader = folder / "CubismShaderAndroid.java"
    renderer = folder / "CubismRendererAndroid.java"
    contents = shader.read_text(encoding="utf-8")
    render = renderer.read_text(encoding="utf-8")
    init = "public static CubismShaderAndroid getInstance() {"
    call = "CubismShaderAndroid.getInstance();"
    loop = "j < CubismShaderIndexConstants.ALPHA_BLEND_COUNT"
    if contents.count(init) != 1 or contents.count(loop) != 3 or render.count(call) != 1:
        raise SystemExit("Vérifier la préparation des shaders avec cette version du SDK Java.")
    contents = contents.replace(
        init,
        """public static CubismShaderAndroid getInstance() {
        return getInstance(s_instance == null || s_instance.advanced);
    }
    // Jade, Dec 2026: skip unused Cubism 6 blend permutations for legacy models.
    private boolean advanced;
    static CubismShaderAndroid getInstance(boolean advanced) {
        if (advanced && s_instance != null && !s_instance.advanced) deleteInstance();""",
    )
    contents = contents.replace(
        "s_instance.generateShaders();", "s_instance.advanced = advanced; s_instance.generateShaders();"
    )
    shader.write_text(contents.replace(loop, "advanced && " + loop), encoding="utf-8")
    renderer.write_text(
        render.replace(
            call, "CubismShaderAndroid.getInstance(model.isBlendModeEnabled()); // Jade, Dec 2026"
        ),
        encoding="utf-8",
    )


def cached_file(directory, work, name, url, expected):
    path = directory / name
    if not path.is_file():
        tmp = work / name
        with urllib.request.urlopen(url, timeout=60) as source, tmp.open("wb") as target:
            shutil.copyfileobj(source, target)
        check(tmp, expected)
        shutil.copyfile(tmp, path)
    check(path, expected)
    return path


def licenses(directory, work, inputs):
    """Include the upstream notices without vendoring any runtime libraries."""
    notices = work / "notices"
    notices.mkdir()
    with zipfile.ZipFile(directory / (CUBISM + ".zip")) as sdk:
        for folder in ("Core", "Framework"):
            (notices / f"Cubism-{folder}.md").write_bytes(sdk.read(f"{CUBISM}/{folder}/LICENSE.md"))
    for path in inputs:
        if path.name.startswith("annotation-jvm-"):
            with zipfile.ZipFile(path) as jar:
                (notices / "Apache-2.0.txt").write_bytes(
                    jar.read("META-INF/androidx/annotation/annotation/LICENSE.txt")
                )
        if path.name.startswith("okhttp-"):
            with zipfile.ZipFile(path) as jar:
                jar.extract("okhttp3/internal/publicsuffix/publicsuffixes.gz", work)
                (notices / "OkHttp-NOTICE").write_bytes(jar.read("okhttp3/internal/publicsuffix/NOTICE"))
    for name, url, sha in (
        (
            "webrtc-license.txt",
            "https://raw.githubusercontent.com/webrtc-sdk/webrtc/m150_release/LICENSE",
            "ab00a482b6a3902e40211b43c5d0441962ea99b6cc7c25c0f243fa270b78d482",
        ),
        (
            "webrtc-android-license.txt",
            "https://raw.githubusercontent.com/webrtc-sdk/android/main/LICENSE",
            "e6b282fe6c0fb353928923470457f31b44cbab203effd60c0cde4a5bb96c8aec",
        ),
    ):
        shutil.copyfile(cached_file(directory, work, name, url, sha), notices / name)
    (notices / "README.txt").write_text(
        "Apache 2.0: Filament, gltfio (Google), Kotlin (JetBrains), OkHttp, Okio (Square), AndroidX annotations.\n"
        "WebRTC: WebRTC project (BSD), webrtc-sdk Android (MIT).\n"
        "Cubism SDK for Java, Copyright (c) Live2D Inc. Core and Framework licenses attached.\n"
        "Jade modifies the temporary Java Framework shader selection during compilation.\n",
        encoding="utf-8",
    )


def prepare(directory, work):
    sdk = directory / (CUBISM + ".zip")
    if not sdk.is_file():
        raise SystemExit(f"Place {sdk.name} (SDK officiel Live2D Java) dans {directory}. Voir README.md.")
    check(sdk, PIN)
    with zipfile.ZipFile(sdk) as z:
        prefix = CUBISM + "/Framework/framework/src/main/"
        for item in z.namelist():
            if item.startswith(prefix) or item.endswith("/Core/android/Live2DCubismCore.aar"):
                z.extract(item, work)
    fw = work / prefix
    specialize_shaders(fw)
    inputs = [work / CUBISM / "Core/android/Live2DCubismCore.aar"]
    for group, name, version, ext, expected in DEPS:
        name_on_disk = f"{name}-{version}.{ext}"
        base = (
            "https://dl.google.com/dl/android/maven2"
            if group.startswith("androidx.")
            else "https://repo.maven.apache.org/maven2"
        )
        url = f"{base}/{group.replace('.', '/')}/{name}/{version}/{name_on_disk}"
        inputs.append(cached_file(directory, work, name_on_disk, url, expected))
    licenses(directory, work, inputs)
    jars, libs = [], {}
    for dep in inputs:
        if dep.suffix == ".jar":
            jars.append(dep)
            continue
        with zipfile.ZipFile(dep) as z:
            code = work / (dep.stem + ".jar")
            code.write_bytes(z.read("classes.jar"))
            jars.append(code)
            for name in z.namelist():
                if name.startswith(("jni/arm64-v8a/", "jni/x86_64/")) and name.endswith(".so"):
                    libs["lib/" + name[4:]] = Path(z.extract(name, work))
    return fw, jars, libs


def package_assets(apk, work, run):
    for notice in sorted((work / "notices").iterdir()):
        apk.write(notice, "assets/licenses/" + notice.name)
    suffixes = "okhttp3/internal/publicsuffix/publicsuffixes.gz"
    apk.write(work / suffixes, suffixes)
    # Only the artwork and model data are shared. No HTML, CSS, JS or browser runtime.
    sys.path.insert(0, str(REPO))
    from src.jade_runtime.avatar_r21 import R21_MODEL, R21_MANIFEST, inventory, read_manifest

    art = REPO / "src/jade_runtime/mobile_web"
    classic = REPO / "jade-modeling/runtime-installed/Jade_professional_r20_idle_complete"
    for label, root, filename in [
        ("next", R21_MODEL, R21_MANIFEST),
        ("classic", classic, "Jade.model3.json"),
    ]:
        files, manifest = inventory(*read_manifest(root, filename), web_root=art if label == "next" else None)
        base = f"assets/models/{label}/"
        moc = files[manifest["FileReferences"]["Moc"]][0]
        with moc.open("rb") as stream:
            if stream.read(4) != b"MOC3":
                raise SystemExit("Fichier Cubism inattendu.")
        apk.writestr(base + "Jade.model3.json", json.dumps(manifest, ensure_ascii=False))
        for name, (path, _) in files.items():
            if name != "Jade.model3.json":
                apk.write(path, base + name)
    for path, data in payload():
        apk.writestr(path, data)
    apk.writestr(
        "assets/jade.glb",
        android_model((REPO / "jade-modeling/3d/model/jade.glb").read_bytes()),
        compress_type=zipfile.ZIP_DEFLATED,
        compresslevel=2,
    )
    for name in ("bedroom", "living", "kitchen", "dressing"):
        # Android 8-11 have no AVIF codec. Preserve the same dimensions for the window masks.
        output = work / f"{name}.webp"
        run(
            "ffmpeg",
            "-loglevel",
            "error",
            "-threads",
            "1",
            "-i",
            art / f"room-{name}-portrait.avif",
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-c:v",
            "libwebp",
            "-quality",
            "96",
            output,
        )
        apk.write(output, "assets/rooms/" + output.name)
    files = sorted((art / "exterior").glob("*/*/*.webp"))
    if len(files) != 96:
        raise SystemExit("Inventaire des 96 paysages incomplet.")
    for path in files:
        apk.write(path, "assets/" + path.relative_to(art).as_posix())
    apk.write(art / "intent-visuals.json", "assets/intent-visuals.json")
    for name in ("r21-hands.png", "r21-joints.json", "r21-hair.json"):
        apk.write(art / name, "assets/" + name)
