"""Crossref and OpenAlex metadata search. Metadata is not full-text evidence."""
import json
import os
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen


def _get(url, params=None):
    if params:
        url += "?" + urlencode(params)
    req = Request(url, headers={"User-Agent": "ScholarTrace/0.1 academic-research-client", "Accept": "application/json"})
    with urlopen(req, timeout=20) as r:
        return json.loads(r.read(5_000_001))


def _crossref_item(item):
    titles = item.get("title") or []
    date = (item.get("published") or item.get("issued") or {}).get("date-parts", [[]])
    year = date[0][0] if date and date[0] else None
    return {"title": titles[0] if titles else "(untitled)", "doi": item.get("DOI"), "year": year,
            "authors": [" ".join(filter(None, [a.get("given"), a.get("family")])) for a in item.get("author", [])],
            "venue": (item.get("container-title") or [None])[0], "url": item.get("URL"),
            "provider": "Crossref", "status": "METADATA_ONLY"}


def search_crossref(query, limit=10):
    params = {"query.bibliographic": query, "rows": min(max(int(limit), 1), 50)}
    if os.getenv("SCHOLARTRACE_CONTACT"):
        params["mailto"] = os.environ["SCHOLARTRACE_CONTACT"]
    response = _get("https://api.crossref.org/works", params)
    return [_crossref_item(item) for item in response["message"]["items"]]


def lookup_doi(doi):
    doi = doi.strip().removeprefix("https://doi.org/").removeprefix("doi:").strip()
    if not doi.startswith("10.") or "/" not in doi:
        raise ValueError("Invalid DOI syntax")
    return _crossref_item(_get("https://api.crossref.org/works/" + quote(doi, safe=""))["message"])


def search_openalex(query, limit=10):
    params = {"search": query, "per-page": min(max(int(limit), 1), 50)}
    if os.getenv("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    response = _get("https://api.openalex.org/works", params)
    result = []
    for item in response["results"]:
        loc = item.get("primary_location") or {}
        result.append({"title": item.get("display_name"), "doi": (item.get("doi") or "").removeprefix("https://doi.org/") or None,
                       "year": item.get("publication_year"), "authors": [(a.get("author") or {}).get("display_name") for a in item.get("authorships", [])],
                       "venue": (loc.get("source") or {}).get("display_name"), "url": loc.get("landing_page_url") or item.get("id"),
                       "open_access_url": (item.get("open_access") or {}).get("oa_url"), "provider": "OpenAlex", "status": "METADATA_ONLY"})
    return result


def deduplicate(results):
    seen = set(); out = []
    for r in results:
        doi = (r.get("doi") or "").strip().lower().removeprefix("https://doi.org/")
        # Title/year is a fallback only for records without a DOI.
        key = ("doi", doi) if doi else ("title", " ".join((r.get("title") or "").lower().split()), r.get("year"))
        if key not in seen:
            seen.add(key); out.append(r)
    return out
