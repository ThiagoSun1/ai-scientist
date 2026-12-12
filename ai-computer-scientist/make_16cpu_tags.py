#!/usr/bin/env python3
"""Re-point the existing *-16cpu Ollama tags at newer base models.

    python make_16cpu_tags.py            # dry run: shows what it would do
    python make_16cpu_tags.py --apply    # does it

Saves old Modelfiles to ~/modelfile_backup/, keeps rollback copies as <tag>-old.
Rollback for one tag:  ollama cp qwen3-16cpu-old qwen3-16cpu
"""
import os, re, subprocess, sys, tempfile, pathlib

APPLY = "--apply" in sys.argv
CTX = "32768"
PLAN = {
    "qwen3-coder-16cpu": "qwen3-coder-next",
    "qwen3-16cpu": "qwen3.8:27b",
    "qwen3-vl-16cpu": "qwen3.8:27b",
}
CARRY = ("num_thread", "num_gpu", "num_batch")
backup = pathlib.Path.home() / "modelfile_backup"


def sh(*cmd, check=True):
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def params(modelfile):
    out = {}
    for line in modelfile.splitlines():
        m = re.match(r"\s*PARAMETER\s+(\S+)\s+(.+?)\s*$", line)
        if m:
            out.setdefault(m.group(1), []).append(m.group(2))
    return out


bad = False
for tag, base in PLAN.items():
    for name, what in ((tag, "existing tag"), (base, "base model (ollama pull it first)")):
        r = sh("ollama", "show", name, check=False)
        if r.returncode != 0:
            print(f"[MISSING] {what}: {name}\n          {r.stderr.strip()[:150]}")
            bad = True
if bad:
    sys.exit("Fix the missing items above, then rerun.")

for tag, base in PLAN.items():
    old = sh("ollama", "show", tag, "--modelfile").stdout
    p = params(old)
    print(f"\n=== {tag}  <-  {base}")
    print("  old PARAMETER lines:", {k: v for k, v in p.items()})
    keep = {k: p[k][-1] for k in CARRY if k in p}
    new_mf = f"FROM {base}\n" + "".join(f"PARAMETER {k} {v}\n" for k, v in keep.items()) + f"PARAMETER num_ctx {CTX}\n"
    print("  new Modelfile:\n    " + new_mf.strip().replace("\n", "\n    "))
    if not APPLY:
        continue
    backup.mkdir(exist_ok=True)
    (backup / f"{tag}.Modelfile").write_text(old)
    r = sh("ollama", "cp", tag, f"{tag}-old", check=False)
    if r.returncode != 0:
        sys.exit(f"could not make rollback copy of {tag}: {r.stderr}")
    with tempfile.NamedTemporaryFile("w", suffix=".Modelfile", delete=False) as f:
        f.write(new_mf)
    r = sh("ollama", "create", tag, "-f", f.name, check=False)
    os.unlink(f.name)
    if r.returncode != 0:
        sys.exit(f"ollama create failed for {tag}: {r.stderr.strip()[:300]}\n"
                 f"(old version is intact as {tag}-old; run: ollama cp {tag}-old {tag})")
    print(f"  [ok] {tag} recreated (rollback copy: {tag}-old, Modelfile in {backup})")

if not APPLY:
    print("\nDRY RUN only. Re-run with --apply to make the changes.")
else:
    print("\nDone. Check:  ollama list ; ollama show qwen3-16cpu ; ollama show qwen3-vl-16cpu")
