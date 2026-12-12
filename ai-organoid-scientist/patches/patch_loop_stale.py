#!/usr/bin/env python3
"""Fix two problems in review_fix_loop.py. Idempotent. Backup: review_fix_loop.py.before_stale
1. Delete the target PDF before compiling, so a failed LaTeX build is reported instead of re-reviewing an old PDF.
2. Figure review waits 90 s and retries (up to 3 tries) on Gemini rate limits.
"""
import pathlib, py_compile, shutil, sys
p = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "review_fix_loop.py"); t = p.read_text()
if "_STALE_PDF_PATCH" in t: print("[ok-already] review_fix_loop.py patched"); sys.exit(0)
a1 = "    try: compile_latex(LATEX, out_pdf)\n"
n1 = "    if osp.exists(out_pdf): os.remove(out_pdf)  # _STALE_PDF_PATCH\n" + a1
a2 = '    try: img = perform_imgs_cap_ref_review(c, cm, pdf)\n    except Exception as e: print("figure review failed:", e); img = {}\n'
n2 = ('    img = {}\n    for _try in range(3):\n        try: img = perform_imgs_cap_ref_review(c, cm, pdf); break\n'
      '        except Exception as e:\n            print(f"figure review failed (try {_try+1}/3):", e)\n'
      '            if _try < 2: import time; time.sleep(90)\n')
if t.count(a1) != 1 or t.count(a2) != 1: sys.exit(f"[FAIL] anchors {t.count(a1)}/{t.count(a2)} (expected 1/1); nothing changed")
t = t.replace(a1, n1).replace(a2, n2)
b = p.with_name(p.name + ".before_stale")
if not b.exists(): shutil.copy2(p, b)
p.write_text(t); py_compile.compile(str(p), doraise=True)
print("[edit] review_fix_loop.py: stale PDF removed before each build; figure review retries on rate limits")
