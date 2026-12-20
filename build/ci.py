"""Build, test, package and release an SFM mod repository (kept in sync from sfm-modkit/templates/ModRepo).

    python build/ci.py gamerefs   reference-only game assemblies (public SFM-GameRefs release) -> .gamerefs/gamedir
    python build/ci.py deps       RestraintHub's API from FMF's latest release (else RestraintHub's) -> lib/RestraintHub (if the mod uses the hub)
    python build/ci.py test       run every tests/*/ project (plain console runners, exit code 1 on a failure)
    python build/ci.py build      dotnet build src/<Mod> in Release (against .gamerefs when present)
    python build/ci.py package    dist/<Mod>-<version>.zip: BepInEx/plugins/<Mod>/..., unpacked in the game folder
    python build/ci.py release    GitHub release: v<version> the first time, else pre-release v<version>-build.<run>

Runs locally too (deps / release need the gh CLI). Standard library only.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER = "FlanderDev-NSFW"
GAMEREFS_REPO = OWNER + "/SFM-GameRefs"
GAMEREFS_TAG = "v1.1.3-be.738"
HUB_REPO = OWNER + "/SFM-RestraintHub"
# Since FMF, RestraintHub's API (2.5+, same plugin id) ships inside FMF's zip (BepInEx/plugins/RestraintHub); the standalone hub
# stopped at 2.4. deps takes it from FMF's latest release and falls back to the standalone hub while FMF has none.
FMF_REPO = OWNER + "/SFM-FMF"


def mod_name():
    """The repository's mod: its one src/<Mod>/<Mod>.csproj, or - when it also has plugins it ships (FMF ships RestraintHub's API)
    - the one project that no other project in src/ references."""
    mods = [d for d in os.listdir(os.path.join(ROOT, "src")) if os.path.isfile(os.path.join(ROOT, "src", d, d + ".csproj"))]
    if len(mods) > 1:
        referenced = set()
        for m in mods:
            for inc in re.findall(r'<ProjectReference\s+Include\s*=\s*"([^"]+)"', csproj(m), re.I):
                referenced.add(os.path.splitext(os.path.basename(inc.replace("\\", "/")))[0])
        mods = [m for m in mods if m not in referenced]
    if len(mods) != 1:
        sys.exit("expected one src/<Mod>/<Mod>.csproj that no other project references, found: %s" % mods)
    return mods[0]


def csproj(mod):
    with open(os.path.join(ROOT, "src", mod, mod + ".csproj"), encoding="utf-8-sig") as f:
        return f.read()


def version(mod):
    m = re.search(r"<Version>\s*([^<\s]+)\s*</Version>", csproj(mod))
    if not m:
        sys.exit("no <Version> in src/%s/%s.csproj" % (mod, mod))
    return m.group(1)


def uses_hub(mod):
    return re.search(r"<SfmUsesRestraintHub>\s*true\s*</SfmUsesRestraintHub>", csproj(mod), re.I) is not None


def embedded_names(mod):
    return {os.path.basename(p.replace("\\", "/")) for p in re.findall(r'<EmbeddedResource\s+Include\s*=\s*"([^"]+)"', csproj(mod), re.I)}


def run(args, **kw):
    print("+ " + " ".join(args), flush=True)
    subprocess.run(args, check=True, cwd=kw.pop("cwd", ROOT), **kw)


def out(args):
    return subprocess.run(args, check=True, cwd=ROOT, capture_output=True, text=True).stdout


def extract(zip_path, prefix, dest):
    """Extract the members of zip_path under prefix/ into dest (prefix stripped)."""
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            name = info.filename.replace("\\", "/")
            if info.is_dir() or not name.startswith(prefix + "/"):
                continue
            target = os.path.join(dest, *name[len(prefix) + 1:].split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst)


def cmd_gamerefs():
    """The reference-only assemblies (method bodies stripped, no game code) the mod compiles against in CI: a public release
    of SFM-GameRefs, downloaded without a token."""
    dest = os.path.join(ROOT, ".gamerefs")
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    name = "SFM.GameRefs.%s.nupkg" % GAMEREFS_TAG.lstrip("v")
    url = "https://github.com/%s/releases/download/%s/%s" % (GAMEREFS_REPO, GAMEREFS_TAG, name)
    nupkg = os.path.join(dest, name)
    print("download " + url)
    with urllib.request.urlopen(url) as src, open(nupkg, "wb") as dst:
        shutil.copyfileobj(src, dst)
    extract(nupkg, "gamedir", os.path.join(dest, "gamedir"))
    os.remove(nupkg)
    print("game references in " + os.path.join(dest, "gamedir"))


def cmd_deps():
    mod = mod_name()
    if not uses_hub(mod):
        print(mod + " does not use RestraintHub")
        return
    tmp = os.path.join(ROOT, "lib", "RestraintHub", "download")
    shutil.rmtree(os.path.join(ROOT, "lib", "RestraintHub"), ignore_errors=True)
    # No tag: the latest (non-pre-)release, the version players install from F3M.
    try:
        run(["gh", "release", "download", "--repo", FMF_REPO, "--pattern", "FMF-*.zip", "--dir", tmp])
    except subprocess.CalledProcessError:
        print("no FMF release: the standalone RestraintHub's latest instead")
        run(["gh", "release", "download", "--repo", HUB_REPO, "--pattern", "RestraintHub-*.zip", "--dir", tmp])
    extract(glob.glob(os.path.join(tmp, "*.zip"))[0], "BepInEx/plugins/RestraintHub", os.path.join(ROOT, "lib", "RestraintHub"))
    shutil.rmtree(tmp)
    print("RestraintHub: " + ", ".join(sorted(os.listdir(os.path.join(ROOT, "lib", "RestraintHub")))))


def cmd_test():
    projects = sorted(glob.glob(os.path.join(ROOT, "tests", "*", "*.csproj")))
    if not projects:
        print("no tests")
    for p in projects:
        run(["dotnet", "run", "--project", p, "-c", "Release"])


def game_dir_args():
    refs = os.path.join(ROOT, ".gamerefs", "gamedir")
    return ["-p:GameDir=" + refs] if os.path.isdir(refs) else []


def cmd_build():
    mod = mod_name()
    run(["dotnet", "build", os.path.join("src", mod, mod + ".csproj"), "-c", "Release", "--nologo"] + game_dir_args())


def zip_name(mod, ver):
    tag = release_tag(ver) if os.environ.get("GITHUB_ACTIONS") else "v" + ver
    return "%s-%s.zip" % (mod, tag[1:])


def shipped_projects(mod):
    """Plugins the mod ships itself: its project references inside src/ (e.g. FMF ships RestraintHub's API plugin)."""
    names = []
    for inc in re.findall(r'<ProjectReference\s+Include\s*=\s*"([^"]+)"', csproj(mod), re.I):
        path = os.path.normpath(os.path.join(ROOT, "src", mod, inc.replace("\\", "/")))
        if os.path.isfile(path) and os.path.dirname(os.path.dirname(path)) == os.path.join(ROOT, "src"):
            names.append(os.path.splitext(os.path.basename(path))[0])
    return names


def plugin_files(name, readme):
    """One plugin folder's files: DLL, its XML docs, its assets (not the embedded ones), README (main mod), licences."""
    bin_dir = os.path.join(ROOT, "src", name, "bin", "Release", "net6.0")
    files = {name + ".dll": os.path.join(bin_dir, name + ".dll")}
    if os.path.isfile(os.path.join(bin_dir, name + ".xml")):
        files[name + ".xml"] = os.path.join(bin_dir, name + ".xml")  # API docs for modders (RestraintHub)
    assets = os.path.join(ROOT, "src", name, "assets")
    embedded = embedded_names(name)
    for path in glob.glob(os.path.join(assets, "**", "*"), recursive=True):
        base = os.path.basename(path)
        if os.path.isfile(path) and base != ".gitkeep" and base not in embedded:
            files[os.path.relpath(path, assets).replace("\\", "/")] = path
    if readme:
        files["README.md"] = os.path.join(ROOT, "README.md")
    files["LICENSE.txt"] = os.path.join(ROOT, "LICENSE")
    if readme and os.path.isfile(os.path.join(ROOT, "LICENSE-MODELS")):
        files["LICENSE-MODELS.txt"] = os.path.join(ROOT, "LICENSE-MODELS")
    return files


def cmd_package():
    mod = mod_name()
    ver = version(mod)
    folders = {mod: plugin_files(mod, True)}
    for name in shipped_projects(mod):
        folders[name] = plugin_files(name, False)
        print("with " + name + " (shipped with " + mod + ")")
    bad = [n for f in folders.values() for n in f if re.match(r"^(GameAssembly|UnityPlayer|Assembly-CSharp|Il2Cpp|BepInEx|0Harmony|MonoMod)", os.path.basename(n))]
    if bad:
        sys.exit("refusing to package game / loader binaries: %s" % bad)
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    zip_path = os.path.join(dist, zip_name(mod, ver))
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, files in sorted(folders.items()):
            for rel, src in sorted(files.items()):
                if not os.path.isfile(src):
                    sys.exit("missing for the package: " + src)
                z.write(src, "BepInEx/plugins/%s/%s" % (folder, rel))
    print(zip_path)
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            print("  %9d %s" % (info.file_size, info.filename))


def releases():
    return json.loads(out(["gh", "release", "list", "--limit", "200", "--json", "tagName,isPrerelease"]))


def release_tag(ver):
    """v<version> if that release does not exist yet, else the pre-release v<version>-build.<run number>."""
    tags = {r["tagName"] for r in releases()}
    if "v" + ver not in tags:
        return "v" + ver
    return "v%s-build.%s" % (ver, os.environ.get("GITHUB_RUN_NUMBER", "0"))


def cmd_release():
    mod = mod_name()
    ver = version(mod)
    tag = release_tag(ver)
    pre = tag != "v" + ver
    zips = glob.glob(os.path.join(ROOT, "dist", "*.zip"))
    if len(zips) != 1:
        sys.exit("expected one zip in dist/, found %s (run package first)" % zips)
    sha = os.environ.get("GITHUB_SHA") or out(["git", "rev-parse", "HEAD"]).strip()
    subject = out(["git", "log", "-1", "--format=%s", sha]).strip()
    needs = "FMF 1.0.0 or newer (it brings RestraintHub 2.7), " if uses_hub(mod) else ""
    notes = (("Development build of %s (not the released version)." % ver if pre else "%s %s." % (mod, ver))
             + "\n\nCommit %s: %s\n\nInstall: unpack the zip in the game folder (the one with SecretFlasherManaka.exe). "
               "Needs BepInEx 6 IL2CPP, %sSecret Flasher Manaka v1.1.3. Single-player / offline only." % (sha[:7], subject, needs))
    args = ["gh", "release", "create", tag, zips[0], "--target", sha, "--title", "%s %s" % (mod, tag[1:]), "--notes", notes]
    run(args + (["--prerelease"] if pre else ["--latest"]))
    # Only the newest development build is kept.
    for r in releases():
        if r["isPrerelease"] and r["tagName"] != tag:
            run(["gh", "release", "delete", r["tagName"], "--yes", "--cleanup-tag"])


if __name__ == "__main__":
    commands = {"gamerefs": cmd_gamerefs, "deps": cmd_deps, "test": cmd_test, "build": cmd_build, "package": cmd_package, "release": cmd_release}
    if len(sys.argv) != 2 or sys.argv[1] not in commands:
        sys.exit(__doc__)
    commands[sys.argv[1]]()
