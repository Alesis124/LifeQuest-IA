"""Publica solo datos en GitHub. Por defecto valida y genera un archivo local."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from language_pack import parse_file, MAX_BYTES  # noqa: E402

TAG = re.compile(r"ia-lenguaje-v([1-9][0-9]{0,7})")
REPO = "Alesis124/LifeQuest-IA"


def build(source):
    groups, tasks, glossary, classes, _ = parse_file(source)
    raw = json.dumps({
        "formato": 1, "acciones": groups,
        "giros": {x: [classes[x], y] for x, y in glossary.items()},
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    if len(raw) > MAX_BYTES:
        raise ValueError("El lenguaje supera el tamaño admitido por el móvil")
    return raw, len(tasks), len(glossary)


def history(repo):
    # Include drafts to avoid silently reusing a reserved release.
    raw = subprocess.check_output(["gh", "api", "--paginate", "--slurp",
                                   f"repos/{repo}/releases?per_page=100"])
    return [release for page in json.loads(raw) for release in page]


def choose(releases, digest):
    matches = {int(m[1]): r for r in releases if (m := TAG.fullmatch(r["tag_name"]))}
    if not matches:
        return 44, False
    last = max(matches)
    r = matches[last]
    if r.get("draft") or r.get("prerelease"):
        raise ValueError(f"Revisa o termina de publicar ia-lenguaje-v{last} antes de continuar")
    asset = filename(last, digest)
    if any(a["name"] == asset and a.get("state") == "uploaded"
           and a.get("digest") in (None, "sha256:" + digest) for a in r["assets"]):
        return last, True
    if last >= 99_999_999:
        raise ValueError("Revisa el formato de versiones")
    return max(44, last + 1), False


def filename(rev, digest):
    return f"LifeQuest-IA{rev}-{digest}.json"


def publish(raw, counts, repo, commit):
    digest = hashlib.sha256(raw).hexdigest()
    version, current = choose(history(repo), digest)
    tag = f"ia-lenguaje-v{version}"
    if current:
        print(f"Sin cambios. Ya existe {tag}.")
        return
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Se necesita el identificador de un commit de GitHub")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / filename(version, digest)
        path.write_bytes(raw)
        notes = (f"{counts[0]} expresiones de tareas y {counts[1]} giros de conversación. "
                 f"{len(raw):,} bytes. Para Android desde LifeQuest 1.0, con el modelo base. "
                 "Abre el asistente y elige Gestionar modelo para actualizar.")
        subprocess.run(["gh", "release", "create", tag, str(path),
                        "--repo", repo, "--target", commit,
                        "--title", f"LifeQuest IA {version} · Lenguaje",
                        "--notes", notes, "--latest=false"], check=True)


def seed_model(repo, commit):
    """Reuse the public, pinned v1 once. Never rewrite a release or expose credentials."""
    index = json.loads((ROOT / "modelo/paquete.json").read_bytes())
    tag = "ia40-datos-v1"
    name = "LifeQuest-IA40-datos.zip"
    pin = "6e26e17f50ee845e511b382109eecfe179f96200ecdd90d76b74dfca44d3628b"
    if (index["tag"], index["name"], index["sha256"]) != (tag, name, pin):
        raise ValueError("El paquete de arranque no coincide con la v1")
    for r in history(repo):
        if r["tag_name"] == tag:
            if not r["draft"] and not r["prerelease"] and any(
                a["name"] == name and a["state"] == "uploaded" and a["size"] == index["size"]
                and a.get("digest") in (None, "sha256:" + pin) for a in r["assets"]
            ):
                print("El modelo base ya está disponible.")
                return
            raise ValueError("Revisa la publicación del modelo base existente")
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Indica un commit válido para el modelo")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / name
        subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location",
                        "--proto", "=https", "--proto-redir", "=https",
                        "--retry", "3", "--max-filesize", str(index["size"]),
                        "--output", str(path),
                        f"https://github.com/Alesis124/LifeQuest/releases/download/{tag}/{name}"],
                       check=True)
        if path.stat().st_size != index["size"] or hashlib.sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError("La copia de los pesos no coincide con el original")
        subprocess.run(["gh", "release", "create", tag, str(path), "--repo", repo,
                        "--target", commit, "--title", "LifeQuest IA · Modelo base v1",
                        "--notes", "Datos del motor 41. Incluye licencias. SHA-256 " + pin,
                        "--latest=false"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publicar", action="store_true")
    parser.add_argument("--con-modelo", action="store_true")
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    raw, actions, cues = build(ROOT / "ia/lenguaje.json")
    print(actions, "expresiones,", cues, "giros,", len(raw), "bytes", hashlib.sha256(raw).hexdigest())
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_bytes(raw)
    if args.publicar:
        repo = os.environ.get("GITHUB_REPOSITORY", REPO)
        if repo.lower() != REPO.lower():
            raise SystemExit("Repositorio inesperado. Revisa el destino antes de publicar.")
        commit = os.environ.get("GITHUB_SHA") or subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        if args.con_modelo:
            seed_model(repo, commit)
        publish(raw, (actions, cues), repo, commit)


if __name__ == "__main__":
    main()
