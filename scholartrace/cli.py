import argparse
import json
from pathlib import Path
from .store import Library
from .retrieval import retrieve
from .discovery import search_crossref, search_openalex, deduplicate, lookup_doi
from .writing import draft, markdown


def main(argv=None):
    p = argparse.ArgumentParser(prog="scholartrace", description="Local evidence-grounded research workflow")
    p.add_argument("--db", default="scholartrace.sqlite")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("discover"); s.add_argument("query"); s.add_argument("--provider", choices=["crossref", "openalex", "both"], default="crossref"); s.add_argument("--limit", type=int, default=10)
    s = sub.add_parser("doi"); s.add_argument("doi")
    s = sub.add_parser("ingest"); s.add_argument("file"); s.add_argument("--title"); s.add_argument("--doi")
    sub.add_parser("library")
    s = sub.add_parser("retrieve"); s.add_argument("query"); s.add_argument("--top-k", type=int, default=6)
    s = sub.add_parser("draft"); s.add_argument("query"); s.add_argument("--top-k", type=int, default=6); s.add_argument("--llm", action="store_true"); s.add_argument("--output", default="research-report.md")
    args = p.parse_args(argv)
    try:
        if args.cmd == "discover":
            results = []
            if args.provider in ("crossref", "both"): results += search_crossref(args.query, args.limit)
            if args.provider in ("openalex", "both"): results += search_openalex(args.query, args.limit)
            print(json.dumps(deduplicate(results), ensure_ascii=False, indent=2)); return 0
        if args.cmd == "doi":
            print(json.dumps(lookup_doi(args.doi), ensure_ascii=False, indent=2)); return 0
        with Library(args.db) as lib:
            if args.cmd == "ingest": print(lib.ingest(args.file, args.title, args.doi))
            elif args.cmd == "library": print(json.dumps(lib.sources(), ensure_ascii=False, indent=2))
            elif args.cmd == "retrieve": print(json.dumps([e.to_dict() for e in retrieve(lib, args.query, args.top_k)], ensure_ascii=False, indent=2))
            elif args.cmd == "draft":
                report = draft(lib, args.query, args.top_k, args.llm)
                Path(args.output).write_text(markdown(report, lib), encoding="utf-8")
                print(report["status"], args.output)
        return 0
    except Exception as exc:
        # Avoid leaking a remote URL containing an API key in an exception.
        print(f"Operation failed ({type(exc).__name__}). Check input, configuration and connectivity.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
