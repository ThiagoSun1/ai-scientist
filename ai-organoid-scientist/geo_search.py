#!/usr/bin/env python3
"""Find public liver-organoid datasets in NCBI GEO (and the papers they came from).

    python geo_search.py                                   # default query, human + mouse
    python geo_search.py --organism "Homo sapiens" --min-samples 6
    python geo_search.py --query 'organoid AND hepatocyte AND "expression profiling by high throughput sequencing"[DataSet Type]'
    python geo_search.py --limit 100 --csv my_candidates.csv

Searches the GEO DataSets database (db=gds) with NCBI E-utilities, the same service PubMed uses.
Optional env vars: NCBI_API_KEY (10 req/s instead of 3), NCBI_EMAIL.
"""
import argparse, csv, os, sys, time
import requests

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
DEFAULT_QUERY = '(liver[All Fields] AND organoid*[All Fields]) AND "gse"[Entry Type]'


def get(endpoint, params, tries=5):
    p = {"tool": "ai_scientist_v2", **params}
    if os.getenv("NCBI_EMAIL"):
        p["email"] = os.getenv("NCBI_EMAIL")
    key = os.getenv("NCBI_API_KEY")
    if key:
        p["api_key"] = key
    for i in range(tries):
        time.sleep(0.11 if key else 0.4)
        r = requests.get(f"{EUTILS}/{endpoint}", params=p, timeout=60)
        if r.status_code in (429, 500, 502, 503):
            wait = 2 ** i
            print(f"  NCBI returned {r.status_code}; retrying in {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError(f"NCBI request failed after {tries} tries: {endpoint}")


def search(query, limit):
    res = get("esearch.fcgi", {"db": "gds", "term": query, "retmax": str(limit), "retmode": "json"})["esearchresult"]
    return res.get("idlist", []), int(res.get("count", 0))


def summaries(ids):
    out = []
    for i in range(0, len(ids), 100):  # batches of 100
        chunk = ids[i : i + 100]
        data = get("esummary.fcgi", {"db": "gds", "id": ",".join(chunk), "retmode": "json"})["result"]
        out += [data[u] for u in data.get("uids", []) if u in data]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--query", default=DEFAULT_QUERY)
    ap.add_argument("--organism", default="", help='e.g. "Homo sapiens" (default: any)')
    ap.add_argument("--min-samples", type=int, default=4)
    ap.add_argument("--limit", type=int, default=60, help="max records to fetch")
    ap.add_argument("--csv", default="liver_organoid_geo_candidates.csv")
    a = ap.parse_args()

    q = a.query + (f' AND "{a.organism}"[Organism]' if a.organism else "")
    print(f"Query: {q}")
    ids, total = search(q, a.limit)
    print(f"{total} matching GEO records; fetching {len(ids)}")
    if not ids:
        sys.exit("No results. Try a broader --query (e.g. 'organoid AND liver').")

    rows = []
    for s in summaries(ids):
        n = int(s.get("n_samples") or 0)
        if n < a.min_samples:
            continue
        acc = s.get("accession", "")
        rows.append({
            "accession": acc,
            "samples": n,
            "organism": s.get("taxon", ""),
            "type": s.get("gdstype", ""),
            "date": s.get("pdat", ""),
            "pubmed_ids": ";".join(str(x) for x in (s.get("pubmedids") or [])),
            "title": (s.get("title") or "").strip(),
            "link": f"https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc={acc}",
        })
    rows.sort(key=lambda r: r["samples"], reverse=True)

    print(f"\n{len(rows)} records with >= {a.min_samples} samples (largest first):\n")
    for r in rows:
        print(f"{r['accession']:<10} n={r['samples']:<4} {r['organism'][:14]:<14} {r['type'][:38]:<38} PMID:{r['pubmed_ids'] or '-'}")
        print(f"           {r['title'][:110]}")
    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["accession"])
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved {len(rows)} rows to {a.csv}")


if __name__ == "__main__":
    main()
