import json
from dataclasses import replace
import pytest
from scholartrace.store import Library
from scholartrace.retrieval import retrieve, spans, tokens
from scholartrace.writing import draft, evidence_report, markdown, validate_draft
from scholartrace import discovery

@pytest.fixture
def lib(tmp_path):
    with Library(tmp_path / 'library.sqlite') as db:
        db.add('Graph study (fictional)', ['Graph convolution aggregates neighbor features.'], locator='graph.txt')
        db.add('Language study (fictional)', ['Causal attention masks future tokens.'], locator='llm.txt')
        yield db


def test_retrieval_and_offsets(lib):
    e = retrieve(lib, 'graph neighbor')[0]
    assert e.title.startswith('Graph') and lib.verify(e)
    assert not lib.verify(replace(e, quote='fabricated'))
    assert not lib.verify(replace(e, start=-1))
    assert not lib.verify(replace(e, title='fake title'))


def test_dedup_and_version(lib):
    a = lib.add('duplicate', ['Graph convolution aggregates neighbor features.'])
    b = lib.add('new version', ['Graph convolution aggregates weighted neighbor features.'])
    assert a != b and len(lib.sources()) == 3


def test_empty_evidence(lib):
    r = draft(lib, 'unmatchedxyzz', use_llm=True, complete=lambda _: pytest.fail('must not call LLM'))
    assert r['status'] == 'INSUFFICIENT_EVIDENCE' and not r['claims']


def test_extractive(lib):
    r = evidence_report(lib, 'graph')
    assert r['claims'][0]['status'] == 'EXACT_QUOTE'
    m = markdown(r, lib)
    assert 'Evidence ID:' in m and '[1]' in m and 'not a verified IEEE bibliography' in m


def test_llm_semantics_not_claimed(lib):
    eid = retrieve(lib, 'graph')[0].id
    r = draft(lib, 'graph', use_llm=True, complete=lambda _: json.dumps({'claims':[{'text':'A graph operation combines neighbor information.', 'evidence_ids':[eid]}]}))
    assert r['status'] == 'REVIEW_REQUIRED'
    assert r['claims'][0]['status'] == 'NEEDS_SEMANTIC_REVIEW'


def test_fake_citation_rejected(lib):
    with pytest.raises(ValueError, match='Unknown'):
        draft(lib, 'graph', use_llm=True, complete=lambda _: '{"claims":[{"text":"made up","evidence_ids":["fake"]}]}')


def test_missing_evidence_rejected():
    with pytest.raises(ValueError):
        validate_draft('{"claims":[{"text":"unsupported","evidence_ids":[]}]}', {})


def test_chunks_exact():
    text = 'abc def ghi ' * 300
    ranges = list(spans(text))
    assert ranges and all(0 <= s < e <= len(text) and e-s <= 700 for s,e in ranges)
    assert tokens('图神经网络 Graph') == ['图','神','经','网','络','graph']


def test_text_import(lib):
    sid = lib.ingest_bytes('notes.md', 'notes about graph'.encode())
    assert lib.source(sid)['locator'] == 'notes.md'
    with pytest.raises(ValueError): lib.ingest_bytes('notes.exe', b'anything')
    with pytest.raises(ValueError): lib.ingest_bytes('notes.txt', b' ')


def test_crossref_mapping(monkeypatch):
    monkeypatch.setattr(discovery, '_get', lambda *a: {'message': {'items': [{'title':['Synthetic record'], 'DOI':'10.0000/example','published':{'date-parts':[[2024]]}}]}})
    rows = discovery.search_crossref('graph')
    assert rows[0]['status'] == 'METADATA_ONLY' and rows[0]['year'] == 2024
    assert len(discovery.deduplicate(rows + rows)) == 1
