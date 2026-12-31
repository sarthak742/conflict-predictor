#!/usr/bin/env python3
"""Generate the public and sealed trees and zips from base/ and pairs_src.py."""

import hashlib
import json
import random
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

import pairs_src

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SEED = 7742159
GIT = ["git", "-c", "user.name=gen", "-c", "user.email=gen@example.invalid",
       "-c", "core.autocrlf=false", "-c", "commit.gpgsign=false"]


def git(repo, *args):
    done = subprocess.run(GIT + list(args), cwd=repo, capture_output=True)
    if done.returncode != 0:
        raise RuntimeError(f"git {args}: {done.stdout.decode()}{done.stderr.decode()}")
    return done.stdout


def copy_base(dest):
    shutil.copytree(HERE / "base", dest,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".git"))


def make_patch(repo, key, edits):
    for kind, path, *rest in edits:
        target = repo / path
        if kind == "new":
            assert not target.exists(), (key, path)
            target.write_bytes(rest[0].encode())
            continue
        old, new = rest
        text = target.read_text(encoding="utf-8")
        count = text.count(old)
        if kind == "replace":
            assert count == 1, f"{key}: {path}: anchor found {count} times: {old!r}"
        else:
            assert count >= 1, f"{key}: {path}: anchor not found: {old!r}"
        target.write_bytes(text.replace(old, new).encode())
    git(repo, "add", "-A")
    patch = git(repo, "diff", "--cached", "HEAD")
    git(repo, "reset", "-q", "--hard", "HEAD")
    git(repo, "clean", "-fdq")
    assert patch.strip(), key
    return patch


def zip_tree(root, zip_path):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(p for p in root.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(str(Path(root.name) / path.relative_to(root)).replace("\\", "/"),
                                   date_time=(2026, 12, 24, 12, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, path.read_bytes())


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    public = OUT / "conflict-bench"
    sealed = OUT / "conflict-bench-sealed"
    (public / "pairs").mkdir(parents=True)
    (sealed / "oracle").mkdir(parents=True)
    copy_base(public / "base")

    scratch = Path(tempfile.mkdtemp(prefix="gen-"))
    repo = scratch / "repo"
    copy_base(repo)
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")

    rng = random.Random(SEED)
    pairs = list(pairs_src.PAIRS)
    assert len({p["key"] for p in pairs}) == len(pairs)
    rng.shuffle(pairs)
    key = {}
    for number, item in enumerate(pairs, start=1):
        pair_id = f"pair_{number:02d}"
        sides = [item["x"], item["y"]]
        if rng.random() < 0.5:
            sides.reverse()
        pair_dir = public / "pairs" / pair_id
        pair_dir.mkdir()
        for letter, side in zip("ab", sides):
            (pair_dir / f"{letter}.patch").write_bytes(make_patch(repo, item["key"], side["edits"]))
        meta = {"id": pair_id, "a": {"title": sides[0]["title"]}, "b": {"title": sides[1]["title"]}}
        (pair_dir / "meta.json").write_bytes((json.dumps(meta, indent=2) + "\n").encode())
        (sealed / "oracle" / f"{pair_id}_test.py").write_bytes(item["oracle"].encode())
        key[pair_id] = {
            "breaks": item["breaks"],
            "conflict": item["mechanism"].endswith("(textual conflict)"),
            "mechanism": item["mechanism"],
            "why": item["why"],
            "a_title": sides[0]["title"],
            "b_title": sides[1]["title"],
        }
    shutil.rmtree(scratch)

    shutil.copy(HERE / "README_public.md", public / "README.md")
    shutil.copy(HERE / "LICENSE", public / "LICENSE")
    shutil.copy(HERE / "apply_pair.py", public / "apply_pair.py")
    (public / ".gitattributes").write_bytes(b"* text=auto eol=lf\n*.patch -text\n")
    (sealed / "ANSWER_KEY.json").write_bytes((json.dumps(key, indent=2) + "\n").encode())
    shutil.copy(HERE / "verify.py", sealed / "verify.py")
    shutil.copy(HERE / "README_sealed.md", sealed / "README.md")
    (sealed / "generator").mkdir()
    for name in ("build.py", "pairs_src.py"):
        shutil.copy(HERE / name, sealed / "generator" / name)

    for tree in (public, sealed):
        zip_tree(tree, OUT / f"{tree.name}.zip")
    digest = hashlib.sha256((OUT / "conflict-bench-sealed.zip").read_bytes()).hexdigest()
    print("pairs:", len(key), "breaking:", sum(v["breaks"] for v in key.values()))
    print("sealed sha256:", digest)


if __name__ == "__main__":
    main()
