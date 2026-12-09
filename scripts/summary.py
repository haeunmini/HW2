#!/usr/bin/env python3
"""Render the deployment monitor JSONL as the GitHub Actions job summary."""
import argparse, datetime as dt, json, shutil

def stamp(path, default):
    try: return dt.datetime.fromisoformat(open(path, encoding="utf-8-sig").read().strip())
    except (OSError, ValueError): return default

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--log", required=True); p.add_argument("--summary", required=True)
    p.add_argument("--artifact", required=True); p.add_argument("--deploy-start", required=True)
    p.add_argument("--transition", required=True)
    a = p.parse_args()
    rows = []
    try:
        with open(a.log, encoding="utf-8-sig") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    except (OSError, json.JSONDecodeError):
        rows = []
    start = stamp(a.deploy_start, dt.datetime.max.replace(tzinfo=dt.timezone.utc))
    transition = stamp(a.transition, dt.datetime.min.replace(tzinfo=dt.timezone.utc))
    def phase(row):
        t = dt.datetime.fromisoformat(row["start"])
        return "pre" if t < start else "during" if t <= transition else "post"
    def cell(value): return str(value).replace("|", "\\|").replace("\n", " ")
    versions = list(dict.fromkeys(str(r.get("version", "")) for r in rows if r.get("version")))
    gaps = []
    for before, after in zip(rows, rows[1:]):
        gaps.append((dt.datetime.fromisoformat(after["start"]) - dt.datetime.fromisoformat(before["end"])).total_seconds())
    maximum_gap = f"{max(gaps):.2f} s" if gaps else "n/a"
    lines = ["## Local deployment verification", "",
             "- Monitor: `/api/analyze` with fixed image; interval: 1 second",
             f"- Overall: **{sum(bool(r.get('success')) for r in rows)}/{len(rows)} successful**, failures: **{sum(not bool(r.get('success')) for r in rows)}**",
             f"- Version transition: {', '.join(versions) if versions else 'unobserved'}",
             f"- Maximum unobserved gap: **{maximum_gap}**", "",
             "| Phase | Requests | Successful/total | Representative request | HTTP | Response version |",
             "| --- | ---: | ---: | --- | ---: | --- |"]
    for name in ("pre", "during", "post"):
        subset = [r for r in rows if phase(r) == name]
        representative = subset[0] if subset else {}
        lines.append(f"| {name} | {len(subset)} | {sum(bool(r.get('success')) for r in subset)}/{len(subset)} | "
                     f"{cell('success' if representative.get('success') else 'failure')} | "
                     f"{cell(representative.get('status', 'n/a'))} | {cell(representative.get('version', 'unobserved'))} |")
    lines += ["", "- Summary remains available even when deployment or monitoring fails."]
    with open(a.summary, "w", encoding="utf-8") as out: out.write("\n".join(lines) + "\n")
    try: shutil.copyfile(a.log, a.artifact)
    except OSError: open(a.artifact, "w", encoding="utf-8").close()
    if not rows or not any(r.get("success") for r in rows): raise SystemExit(1)
if __name__ == "__main__": main()
