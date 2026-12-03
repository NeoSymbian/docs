# SPDX-License-Identifier: Apache-2.0
"""Map every tracked file of a NeoSymbian/kernel checkout to the Neo EPOC layout v2 and write the page's data.

usage: python3 gen.py KERNEL_CHECKOUT OUT.json [--built FILE] [--page HTML]

The docs page: python3 -I tools/kernel-layout/gen.py ../kernel /tmp/layout.json --page kernel/structure.html

Fails on a file with no rule, on two files sent to one path, and on a dropped file the kernel builds. --built names a
file with one path per line, the kernel build's translation units and headers (default: kernel-built.txt beside this
script, if present). Also writes map.tsv (path, status, target, note, built) beside OUT.json, and reports two checks
that don't fail the run: bld.inf exports (exportBreaks) and #include suffixes (includeBreaks).
"""

import json
import os
import posixpath
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rules import (
    DEPENDS,
    NEW,
    NO_CONSUMER,
    OWN,
    READ_BY_BUILD,
    RULES,
    own_qcom,
)

EKA, FLX, BSP = "kernel/eka", "kernel/eka/memmodel/epoc/flexible", "baseport/arm64"
# the kernel build's include roots (build-ekern.sh / paths.sh), for every ASSP, plus the user side's SDK roots
INCLUDE_ROOTS = [
    *(
        EKA + "/include/" + d
        for d in [
            "nkernsmp/arm64",
            "kernel/arm64",
            "memmodel/epoc/flexible/arm64",
            "nkernsmp",
            "kernel",
            "kernel/arm",
            "memmodel/epoc",
            "memmodel/epoc/flexible",
            "memmodel/epoc/flexible/arm",
            "memmodel/epoc/mmubase",
            "drivers",
        ]
    ),
    EKA + "/include",
    FLX + "/mmu/arm64",
    FLX,
    FLX + "/mmu",
    FLX + "/mmu/arm",
    EKA + "/memmodel/epoc/mmubase",
    EKA + "/memmodel/epoc",
    EKA + "/klib",
    EKA + "/common",
    EKA + "/drivers/locmedia",
    EKA + "/drivers/locmedia/traces",
    "halservices/hal/inc",
    "userlibandfileserver/fileserver/inc",
    BSP + "/common/inc",
    *(f"{BSP}/{a}_assp" for a in ("sdm670", "sdm845", "virt")),
    "kerneltest/e32test",
]
INCLUDE_RX = re.compile(r'^\s*#\s*include\s*([<"])([^>"]+)[>"]', re.MULTILINE)
C_EXT = (".cpp", ".c", ".h", ".inl", ".cia", ".s", ".inc", ".hrh")


def lines(path):
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return 0
    return 0 if b"\0" in data[:4096] else data.count(b"\n")


def qcom_pairs(root):
    """(names byte-identical in both SoC folders, names present in both)"""
    a, b = (os.path.join(root, f"{BSP}/{s}_assp") for s in ("sdm670", "sdm845"))
    same, both = set(), set()
    for name in os.listdir(b):
        pa, pb = os.path.join(a, name), os.path.join(b, name)
        if os.path.isfile(pa):
            both.add(name)
            if Path(pa).read_bytes() == Path(pb).read_bytes():
                same.add(name)
    return same, both


def map_file(path, same, both, exported=frozenset()):
    if path in OWN:
        t, note = OWN[path]
        return "own", t, note
    q = own_qcom(path, same, both)
    if q:
        return q
    for rx, repl, status, note in RULES:
        m = rx.match(path) if not rx.pattern.startswith("(^|/)") else rx.search(path)
        if not m:
            continue
        if repl is None:
            return status, None, note
        if (
            status == "move"
            and path.lower().endswith((".mmp", ".mmh", ".def"))
            and path not in READ_BY_BUILD | exported
        ):
            return "drop", None, NO_CONSUMER
        whole = m.group(0)
        target = (
            m.expand(repl) + path[m.end() :]
            if whole.endswith("/")
            else m.expand(repl) + posixpath.basename(path)
        )
        return status, target, note
    return None


def read(root, p):
    try:
        return open(os.path.join(root, p), errors="replace").read()
    except OSError:
        return ""


def include_check(root, m, low):
    """every root-relative #include that resolves today must still be a suffix of its file's new path"""
    breaks, checked = [], 0
    for p, (st, t, _) in m.items():
        if st == "drop" or not p.lower().endswith(C_EXT):
            continue
        for q, name in INCLUDE_RX.findall(read(root, p)):
            name = name.replace("\\", "/").strip()
            if ".." in name.split("/") or name.startswith("/"):
                continue
            if q == '"' and posixpath.join(posixpath.dirname(p), name).lower() in low:
                continue  # resolved beside the includer, not through an include root
            f = next(
                (
                    low[c]
                    for c in (f"{r}/{name}".lower() for r in INCLUDE_ROOTS)
                    if c in low
                ),
                None,
            )
            if f is None or m[f][0] == "drop":
                continue
            checked += 1
            ft = m[f][1]
            if not ("/" + ft.lower()).endswith("/" + name.lower()):
                breaks.append({"inc": name, "from": p, "file": f, "to": ft})
    return breaks, checked


def bldinf_refs(text):
    """(kind, source) for a bld.inf: #include lines and PRJ_EXPORTS lines bound for epoc32/include"""
    section = ""
    for ln in text.splitlines():
        ln = ln.split("//")[0].strip()
        mi = re.match(r'#\s*include\s*"([^"]+)"', ln)
        if mi:
            yield "include", mi.group(1)
            continue
        ms = re.match(r"PRJ_(\w+)", ln, re.IGNORECASE)
        if ms:
            section = ms.group(1).upper()
            continue
        if section != "EXPORTS" or not ln or ln.startswith(("#", ":")):
            continue
        toks = [t.strip('"') for t in re.findall(r'"[^"]*"|\S+', ln)]
        dest = toks[1].lower() if len(toks) > 1 else ""
        bound = not dest.startswith(("/", "+", "|")) and not re.match(r"[a-z]:", dest)
        if (
            bound
            or "export_path" in dest
            or "epoc32/include" in dest
            or dest.startswith("+/include")
        ):
            yield "export", toks[0]


def export_check(root, m, low):
    """a kept bld.inf (or an .inf it includes): every source it names that exists today must still exist and sit at
    the same path relative to it; 'lost' = the source leaves main, 'rewrite' = the move commit rewrites the line"""
    lost, rewrite, ok = [], [], 0
    infs = [p for p in m if p.lower().endswith(".inf") and m[p][0] != "drop"]
    for b in infs:
        bt = m[b][1]
        for kind, src in bldinf_refs(read(root, b)):
            src = src.replace("\\", "/")
            f = low.get(
                posixpath.normpath(posixpath.join(posixpath.dirname(b), src)).lower()
            )
            if f is None:
                continue
            st, t, _ = m[f]
            row = {"bld": b, "kind": kind, "src": src, "file": f, "to": t or ""}
            if st == "drop":
                lost.append(row)
            elif (
                posixpath.normpath(posixpath.join(posixpath.dirname(bt), src)).lower()
                == t.lower()
            ):
                ok += 1
            else:
                rewrite.append(row)
    return lost, rewrite, ok


def main():
    args = sys.argv[1:]
    built_file = os.path.join(HERE, "kernel-built.txt")
    page = None
    if "--page" in args:
        i = args.index("--page")
        page = args[i + 1]
        del args[i : i + 2]
    if "--built" in args:
        i = args.index("--built")
        built_file = args[i + 1]
        del args[i : i + 2]
    root, out = args
    built = (
        set(Path(built_file).read_text().split())
        if os.path.exists(built_file)
        else set()
    )
    commit = subprocess.check_output(
        ["git", "-C", root, "rev-parse", "--short=8", "HEAD"], text=True
    ).strip()
    files = subprocess.check_output(
        ["git", "-C", root, "ls-files"], text=True
    ).splitlines()
    same, both = qcom_pairs(root)
    low = {p.lower(): p for p in files}
    # what kept bld.infs export to epoc32/include has a consumer: the 2010 user side builds against it
    exported = set()
    for b in files:
        if (
            b.lower().endswith(".inf")
            and (map_file(b, same, both) or ("drop",))[0] != "drop"
        ):
            for kind, src in bldinf_refs(read(root, b)):
                rel = posixpath.join(posixpath.dirname(b), src.replace("\\", "/"))
                exported.add(low.get(posixpath.normpath(rel).lower()))
    m, missing = {}, []
    for p in files:
        r = map_file(p, same, both, exported)
        if r is None:
            missing.append(p)
        else:
            m[p] = r
    if missing:
        sys.exit(f"no rule for {len(missing)} files, e.g. {missing[:10]}")
    by_target = defaultdict(list)
    for p, (st, t, _) in m.items():
        if t is not None and st != "merge":
            by_target[t.lower()].append(p)
    clash = {t: ps for t, ps in by_target.items() if len(ps) > 1}
    if clash:
        sys.exit(
            f"{len(clash)} targets receive more than one file, e.g. {list(clash.items())[:5]}"
        )
    built_dropped = sorted(p for p in built if p in m and m[p][0] == "drop")
    if built_dropped:
        sys.exit(
            f"{len(built_dropped)} dropped files are built by the kernel: {built_dropped[:20]}"
        )
    unknown_built = sorted(p for p in built if p not in m)

    include_breaks, includes_checked = include_check(root, m, low)
    export_lost, export_rewrite, export_ok = export_check(root, m, low)

    rows = [(p, *m[p], lines(os.path.join(root, p))) for p in files]
    # current tree: a node per directory, plus every NeoSymbian file
    cur = defaultdict(
        lambda: {
            "f": 0,
            "l": 0,
            "st": defaultdict(int),
            "t": set(),
            "n": defaultdict(set),
        }
    )
    tgt = defaultdict(
        lambda: {
            "f": 0,
            "l": 0,
            "st": defaultdict(int),
            "s": set(),
            "n": defaultdict(set),
        }
    )
    leaves_tgt = {}
    totals = defaultdict(lambda: [0, 0])
    for p, st, t, note, n in rows:
        totals[st][0] += 1
        totals[st][1] += n
        d = posixpath.dirname(p)
        parts = d.split("/") if d else []
        for i in range(len(parts) + 1):
            node = cur["/".join(parts[:i])]
            node["f"] += 1
            node["l"] += n
            node["st"][st] += 1
            if t is not None:  # destinations of everything below, drops excluded
                node["t"].add(posixpath.dirname(t))
        if note:
            cur[d]["n"][st].add(note)
        if t is None:
            continue
        td = posixpath.dirname(t)
        tparts = td.split("/") if td else []
        for i in range(len(tparts) + 1):
            tn = tgt["/".join(tparts[:i])]
            if st != "merge":
                tn["f"] += 1
                tn["l"] += n
            tn["st"][st] += 1
            tn["s"].add(d)
        if note:
            tgt[td]["n"][st].add(note)
        if st in ("own", "merge", "unify"):
            leaf = leaves_tgt.setdefault(t, {"st": st, "s": [], "l": n, "n": note})
            leaf["s"].append(p)
            if st == "own":
                leaf["st"], leaf["n"] = "own", note or leaf["n"]

    def dominant(st):
        live = {k: c for k, c in st.items() if k != "drop"}
        return max(live, key=live.get) if live else "drop"

    # current leaves: NeoSymbian files, and any file whose status differs from its folder's dominant one
    leaves_cur = {}
    for p, st, t, note, n in rows:
        if st in ("own", "merge", "unify") or st != dominant(
            cur[posixpath.dirname(p)]["st"]
        ):
            leaves_cur[p] = {
                "st": st,
                "t": t or "",
                "l": n,
                "n": note,
                "b": int(p in built),
            }

    def common(paths):
        # one path, or the shared prefix of several as "prefix/…", or ""
        if len(paths) == 1:
            return paths[0]
        pre = posixpath.commonpath(paths) if paths else ""
        return f"{pre}/…" if pre else ""

    def notes(v):
        # only the notes of the dominant status (drop notes only for an all-drop folder)
        return " · ".join(sorted(v["n"].get(dominant(v["st"]), ())))[:240]

    def pack_cur(path, v):
        ts = sorted(v["t"])
        return {
            "p": path,
            "f": v["f"],
            "l": v["l"],
            "st": dict(v["st"]),
            "t": common(ts),
            "nt": len(ts),
            "n": notes(v),
        }

    def pack_tgt(path, v):
        ss = sorted(v["s"])
        return {
            "p": path,
            "f": v["f"],
            "l": v["l"],
            "st": dict(v["st"]),
            "s": [common(ss)] if common(ss) else ss[:4],
            "ns": len(ss),
            "n": notes(v),
        }

    def new_path(old):
        if not old.endswith("/"):
            st, t, _ = m[old]
            return t or "(dropped)", st
        under = [p for p in files if p.startswith(old)]
        ts = sorted({posixpath.dirname(m[p][1]) for p in under if m[p][1]})
        st = dominant(Counter(m[p][0] for p in under))
        if not ts:
            return "(dropped)", st
        pre = posixpath.commonpath(ts)
        if pre:
            return pre + "/", st
        homes = Counter("/".join(m[p][1].split("/")[:2]) for p in under if m[p][1])
        top = [h for h, _ in homes.most_common(5)]
        return ", ".join(top) + (
            f" … ({len(homes)} homes)" if len(homes) > 5 else ""
        ), st

    depends = []
    for old, who in DEPENDS:
        t, st = new_path(old)
        depends.append({"old": old, "new": t, "st": st, "who": who})

    drv = Counter(
        dominant(v["st"])
        for k, v in cur.items()
        if k.startswith(EKA + "/drivers/") and k.count("/") == 3
    )
    eka_arm = Counter(
        t.split("/")[3]
        for _, (st, t, _) in m.items()
        if t and t.startswith("arch/arm64/eka-arm/")
    )
    kept = [p for p in files if m[p][0] != "drop"]
    facts = {
        "built": len(built & set(files)),
        "keptNotBuilt": sum(1 for p in kept if p not in built),
        "unifyPairs": sum(1 for p in m if m[p][0] == "unify") // 2,
        "identical": len(same),
        "identicalH": sum(1 for s in same if s.endswith(".h")),
        "drvDirs": dict(drv),
        "ekaArm": dict(eka_arm),
        "includesChecked": includes_checked,
        "exportOk": export_ok,
        "exportRewrite": len(export_rewrite),
        "exportLost": len(export_lost),
        "unknownBuilt": unknown_built,
    }
    data = {
        "commit": commit,
        "files": len(files),
        "totals": {k: v for k, v in totals.items()},
        "facts": facts,
        "cur": [pack_cur(k, v) for k, v in sorted(cur.items()) if k],
        "curLeaves": [{"p": k, **v} for k, v in sorted(leaves_cur.items())],
        "tgt": [pack_tgt(k, v) for k, v in sorted(tgt.items()) if k],
        "tgtLeaves": [{"p": k, **v} for k, v in sorted(leaves_tgt.items())],
        "newDirs": [{"p": k, "n": v} for k, v in NEW.items()],
        "identical": sorted(same),
        "depends": depends,
        "exportBreaks": export_lost,
        "exportRewrites": export_rewrite,
        "includeBreaks": include_breaks,
    }
    with open(out, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), "map.tsv"), "w") as f:
        f.write("path\tstatus\ttarget\tnote\tbuilt\n")
        for p, st, t, note, _ in rows:
            f.write(f"{p}\t{st}\t{t or ''}\t{note}\t{int(p in built)}\n")
    if page:
        js = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
        tpl = Path(HERE, "template.html").read_text()
        Path(page).write_text(tpl.replace("__DATA__", js))

    for k, (nf, nl) in sorted(totals.items()):
        print(f"{k:6} {nf:5} files {nl:8} lines")
    print(
        f"files {len(files)}, built by the kernel {facts['built']}, kept but not built {facts['keptNotBuilt']}"
    )
    print(
        f"qcom: {len(same)} identical files, {facts['unifyPairs']} differing pairs to unify"
    )
    if unknown_built:
        print(
            f"warning: {len(unknown_built)} built paths are not tracked: {unknown_built[:5]}"
        )
    print(
        f"bld.inf references: {export_ok} resolve unchanged, {len(export_rewrite)} need a rewrite, "
        f"{len(export_lost)} lose their source"
    )
    for r in export_lost:
        print(f"  export lost: {r['bld']}: {r['kind']} {r['src']}")
    print(
        f"#include suffixes: {includes_checked} checked, {len(include_breaks)} broken"
    )
    for r in include_breaks:
        print(f"  include broken: {r['from']}: <{r['inc']}> -> {r['to']}")


if __name__ == "__main__":
    main()
