"""Publica el vocabulario del asistente en inglés. Por defecto solo lo valida.

La aplicación busca la versión `ia-idioma-en-vN` más alta y comprueba que el
archivo coincida con la huella que lleva en el nombre.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "idiomas/en.json"
TAG = re.compile(r"ia-idioma-en-v([1-9][0-9]{0,5})")
REPO = "Alesis124/LifeQuest-IA"
MAX_BYTES = 200_000
LISTS = ("prefixes", "today", "tonight", "tomorrow", "dayAfterTomorrow", "daily",
         "weekdayDays", "weekends", "weekly", "monthly", "yearly", "noon", "unsure",
         "negations", "manage", "managed", "medication", "questions")


def _require(ok, what):
    if not ok:
        raise ValueError("Vocabulario no válido: " + what)


def _words(value, what):
    _require(isinstance(value, list) and 0 < len(value) <= 200, what)
    for word in value:
        _require(isinstance(word, str) and word.strip() and len(word) <= 60, what)


def build(source=SOURCE):
    """Las mismas comprobaciones que hace la aplicación antes de usarlo."""
    data = json.loads(Path(source).read_text(encoding="utf-8"))
    _require(data.get("format") == 1 and data.get("language") == "en", "formato")
    for name in LISTS:
        _words(data.get(name), name)
    for name, size in (("weekdays", 7), ("months", 12)):
        groups = data.get(name)
        _require(isinstance(groups, list) and len(groups) == size, name)
        for group in groups:
            _words(group, name)
    for name, top in (("numbers", 100), ("ordinals", 31)):
        values = data.get(name)
        _require(isinstance(values, dict) and 0 < len(values) <= 200, name)
        for word, number in values.items():
            _require(word.strip() and len(word) <= 60 and type(number) is int
                     and 1 <= number <= top, name)
    parts = data.get("parts")
    _require(isinstance(parts, dict) and 0 < len(parts) <= 20
             and set(parts.values()) <= {"am", "pm"}, "parts")
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":")).encode("utf-8")
    _require(len(raw) <= MAX_BYTES, "tamaño")
    return raw


def filename(version, digest):
    return f"LifeQuest-IA-en-{version}-{digest}.json"


def history(repo):
    raw = subprocess.check_output(["gh", "api", "--paginate", "--slurp",
                                   f"repos/{repo}/releases?per_page=100"])
    return [release for page in json.loads(raw) for release in page]


def choose(releases, digest):
    """Número que toca y si ese contenido ya está publicado."""
    found = {int(m[1]): r for r in releases if (m := TAG.fullmatch(r["tag_name"]))}
    if not found:
        return 1, False
    last = max(found)
    release = found[last]
    if release.get("draft") or release.get("prerelease"):
        raise ValueError(f"Revisa o termina de publicar ia-idioma-en-v{last} antes de continuar")
    name = filename(last, digest)
    if any(a["name"] == name and a.get("state") == "uploaded" for a in release["assets"]):
        return last, True
    return last + 1, False


def publish(raw, repo, commit):
    digest = hashlib.sha256(raw).hexdigest()
    version, current = choose(history(repo), digest)
    tag = f"ia-idioma-en-v{version}"
    if current:
        print(f"Sin cambios. Ya existe {tag}.")
        return
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Se necesita el identificador de un commit de GitHub")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / filename(version, digest)
        path.write_bytes(raw)
        notes = (f"Vocabulario en inglés del asistente de LifeQuest, {len(raw):,} bytes. "
                 "Se descarga desde la aplicación (LifeQuest 2.0.0 o posterior).")
        subprocess.run(["gh", "release", "create", tag, str(path),
                        "--repo", repo, "--target", commit,
                        "--title", f"LifeQuest IA · English {version}",
                        "--notes", notes, "--latest=false"], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publicar", action="store_true")
    args = parser.parse_args()
    raw = build()
    print("Inglés:", len(raw), "bytes", hashlib.sha256(raw).hexdigest())
    if args.publicar:
        repo = os.environ.get("GITHUB_REPOSITORY", REPO)
        if repo.lower() != REPO.lower():
            raise SystemExit("Repositorio inesperado. Revisa el destino antes de publicar.")
        commit = os.environ.get("GITHUB_SHA") or subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        publish(raw, repo, commit)


if __name__ == "__main__":
    main()
