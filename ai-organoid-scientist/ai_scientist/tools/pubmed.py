"""PubMed literature search through NCBI E-utilities.

Drop-in replacement for tools/semantic_scholar.py: same tool interface for the
ideation step and the same search_for_papers() contract for citation gathering
(including a citationStyles.bibtex entry, which PubMed itself does not provide).
"""
import os
import re
import time
import unicodedata
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional

import backoff
import requests

from ai_scientist.tools.base_tool import BaseTool

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
_last_call = [0.0]


def on_backoff(details: Dict) -> None:
    print(
        f"Backing off {details['wait']:0.1f} seconds after {details['tries']} tries "
        f"calling function {details['target'].__name__} at {time.strftime('%X')}"
    )


def _throttle() -> None:
    """NCBI allows 3 requests/s without an API key, 10/s with one."""
    gap = 0.11 if os.getenv("NCBI_API_KEY") else 0.40
    wait = _last_call[0] + gap - time.time()
    if wait > 0:
        time.sleep(wait)
    _last_call[0] = time.time()


def _common_params() -> Dict[str, str]:
    p = {"tool": "ai_scientist_v2"}
    if os.getenv("NCBI_EMAIL"):
        p["email"] = os.getenv("NCBI_EMAIL")
    if os.getenv("NCBI_API_KEY"):
        p["api_key"] = os.getenv("NCBI_API_KEY")
    return p


@backoff.on_exception(
    backoff.expo,
    requests.exceptions.RequestException,
    max_tries=6,
    on_backoff=on_backoff,
)
def _get(endpoint: str, params: Dict[str, str]) -> requests.Response:
    _throttle()
    rsp = requests.get(f"{EUTILS}/{endpoint}", params={**_common_params(), **params}, timeout=45)
    print(f"[PubMed] {endpoint} status {rsp.status_code}")
    rsp.raise_for_status()  # 429 / 5xx -> HTTPError -> backoff retry
    return rsp


def _esearch(term: str, retmax: int) -> List[str]:
    rsp = _get(
        "esearch.fcgi",
        {"db": "pubmed", "term": term, "retmax": str(retmax), "retmode": "json", "sort": "relevance"},
    )
    return rsp.json().get("esearchresult", {}).get("idlist", [])


def _text(el) -> str:
    return "".join(el.itertext()).strip() if el is not None else ""


def _ascii(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")


def _tex(s: str) -> str:
    """Escape characters that break BibTeX/LaTeX."""
    for ch in ["&", "%", "$", "#", "_"]:
        s = s.replace(ch, "\\" + ch)
    return s.replace("{", "").replace("}", "")


def parse_pubmed_xml(xml_text: str) -> List[Dict]:
    """Parse efetch XML into dicts shaped like Semantic Scholar results."""
    papers = []
    root = ET.fromstring(xml_text)
    for art in root.findall(".//PubmedArticle"):
        pmid = _text(art.find("MedlineCitation/PMID"))
        a = art.find("MedlineCitation/Article")
        if a is None:
            continue
        title = _text(a.find("ArticleTitle")).rstrip(".")
        parts = []
        for ab in a.findall("Abstract/AbstractText"):
            label = ab.get("Label")
            body = _text(ab)
            parts.append(f"{label}: {body}" if label else body)
        abstract = " ".join(p for p in parts if p) or "No abstract available."

        authors, bib_authors = [], []
        for au in a.findall("AuthorList/Author"):
            last, fore = _text(au.find("LastName")), _text(au.find("ForeName"))
            coll = _text(au.find("CollectiveName"))
            if last:
                authors.append({"name": f"{fore} {last}".strip()})
                bib_authors.append(f"{last}, {fore}" if fore else last)
            elif coll:
                authors.append({"name": coll})
                bib_authors.append("{" + coll + "}")

        journal = _text(a.find("Journal/Title")) or _text(a.find("Journal/ISOAbbreviation")) or "Unknown Venue"
        year = _text(a.find("Journal/JournalIssue/PubDate/Year"))
        if not year:
            m = re.search(r"(19|20)\d{2}", _text(a.find("Journal/JournalIssue/PubDate/MedlineDate")))
            year = m.group(0) if m else ""
        volume = _text(a.find("Journal/JournalIssue/Volume"))
        issue = _text(a.find("Journal/JournalIssue/Issue"))
        pages = _text(a.find("Pagination/MedlinePgn"))
        doi = ""
        for aid in art.findall("PubmedData/ArticleIdList/ArticleId"):
            if aid.get("IdType") == "doi":
                doi = _text(aid)

        first = _ascii(bib_authors[0].split(",")[0]) if bib_authors else "anon"
        first = re.sub(r"[^a-zA-Z0-9]", "", first).lower() or "anon"
        word = re.sub(r"[^a-z0-9]", "", _ascii(title.split()[0]).lower()) if title.split() else "paper"
        key = f"{first}{year}{word}"
        fields = [
            ("title", _tex(title)),
            ("author", " and ".join(_tex(x) for x in bib_authors)),
            ("journal", _tex(journal)),
            ("year", year),
            ("volume", volume),
            ("number", issue),
            ("pages", pages.replace("-", "--") if pages else ""),
            ("doi", doi),
            ("pmid", pmid),
        ]
        body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields if v)
        bibtex = f"@article{{{key},\n{body}\n}}"

        papers.append(
            {
                "paperId": pmid,
                "title": title,
                "authors": authors,
                "venue": journal,
                "year": int(year) if year.isdigit() else None,
                "abstract": abstract,
                "citationCount": None,
                "citationStyles": {"bibtex": bibtex},
                "externalIds": {"PubMed": pmid, "DOI": doi},
            }
        )
    return papers


_STOP = set("what which that this with from into than then them they their there these those about over under "
            "between within using used does effect effects impact role based study studies analysis approach "
            "compared compare novel improve improving whether when where while have has been being are were is "
            "for and the can how why our new".split())


def _fallback_queries(query: str) -> List[str]:
    """LLM-written queries are often long; retry with progressively simpler ones
    (stop-words removed, original word order kept so the topic words stay)."""
    words, seen = [], set()
    for w in re.findall(r"[A-Za-z0-9\-]+", query):
        lw = w.lower()
        if len(w) > 2 and lw not in _STOP and lw not in seen:
            seen.add(lw)
            words.append(w)
    out = []
    if len(words) > 6:
        out.append(" ".join(words[:6]))
    if len(words) > 3:
        out.append(" ".join(words[:3]))
    return out


def search_for_papers(query, result_limit=10) -> Optional[List[Dict]]:
    """Search PubMed. Returns a list of paper dicts (or None when nothing is found)."""
    if not query:
        return None
    ids = _esearch(query, result_limit)
    for q in _fallback_queries(query) if not ids else []:
        ids = _esearch(q, result_limit)
        if ids:
            print(f"[PubMed] no hits for the full query; used simplified query: {q}")
            break
    if not ids:
        return None
    rsp = _get("efetch.fcgi", {"db": "pubmed", "id": ",".join(ids), "retmode": "xml", "rettype": "abstract"})
    papers = parse_pubmed_xml(rsp.text)
    order = {pid: i for i, pid in enumerate(ids)}
    papers.sort(key=lambda p: order.get(p["paperId"], 999))  # keep PubMed relevance order
    return papers or None


class PubMedSearchTool(BaseTool):
    def __init__(
        self,
        name: str = "SearchPubMed",
        description: str = (
            "Search PubMed (NCBI) for biomedical literature. Use it to check whether your idea is "
            "already published (novelty check) and to find related work. Provide a search query, "
            "e.g. 'liver organoid maturation hepatocyte-like cells transcriptome'."
        ),
        max_results: int = 10,
    ):
        parameters = [
            {"name": "query", "type": "str", "description": "The PubMed search query."}
        ]
        super().__init__(name, description, parameters)
        self.max_results = max_results

    def use_tool(self, query: str) -> Optional[str]:
        papers = search_for_papers(query, result_limit=self.max_results)
        return self.format_papers(papers) if papers else "No papers found."

    def format_papers(self, papers: List[Dict]) -> str:
        out = []
        for i, p in enumerate(papers):
            names = [a.get("name", "Unknown") for a in p.get("authors", [])]
            authors = ", ".join(names[:5]) + (" et al." if len(names) > 5 else "")
            abstract = p.get("abstract", "No abstract available.")
            if len(abstract) > 1200:
                abstract = abstract[:1200] + " ..."
            out.append(
                f"{i + 1}: {p.get('title', 'Unknown Title')}. {authors}. "
                f"{p.get('venue', 'Unknown Venue')}, {p.get('year', 'Unknown Year')}. PMID {p.get('paperId', '?')}\n"
                f"Abstract: {abstract}"
            )
        return "\n\n".join(out)
