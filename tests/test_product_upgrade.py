import json
from collections import OrderedDict
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

import backend.main as main
from backend.api import chat, documents, retrieval
from backend.services import ingestion, evaluation
from backend.services.generation import build_prompt


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(main, "_request_windows", OrderedDict())
    return TestClient(main.app)


def test_body_limit_is_enforced_before_validation(client):
    response = client.post('/api/chat/stream', content=b'x' * 17000)
    assert response.status_code == 413


@pytest.mark.parametrize('k', [0, 9, -1])
def test_top_k_validation(client, k):
    assert client.post('/api/retrieval', json={'question': 'query', 'top_k': k}).status_code == 422


def test_public_retrieval_limit_and_quota(client, monkeypatch):
    monkeypatch.setattr(chat, 'DEMO_MODE', True)
    monkeypatch.setattr(chat, 'VECTOR_STORE', 'pgvector')
    store = SimpleNamespace(consume_demo_request=lambda limit: False)
    monkeypatch.setattr(chat, 'get_collection', lambda: store)
    assert client.post('/api/retrieval', json={'question': 'query', 'top_k': 6}).status_code == 422
    assert client.post('/api/retrieval', json={'question': 'query'}).status_code == 429


def test_retrieval_returns_measured_metadata_and_filter(client, monkeypatch):
    monkeypatch.setattr(chat, 'DEMO_MODE', False)
    query = Mock(return_value=[{'source': 'sample.txt', 'text': 'evidence', 'distance': 0.23, 'chunk_index': 4}])
    monkeypatch.setattr(retrieval, 'query_documents', query)
    data = client.post('/api/retrieval', json={'question': 'query', 'doc_type': 'other', 'top_k': 2}).json()
    query.assert_called_once_with('query', 'other', 2)
    assert data['sources'][0]['distance'] == .23
    assert data['sources'][0]['citation_index'] == 1
    assert data['retrieval_ms'] >= 0


def test_empty_context_stream_does_not_call_model(client, monkeypatch):
    monkeypatch.setattr(chat, 'DEMO_MODE', False)
    monkeypatch.setattr(chat, 'get_collection', lambda: SimpleNamespace(count=lambda: 1))
    monkeypatch.setattr(chat, 'query_documents', lambda *args: [])
    model = Mock()
    monkeypatch.setattr(chat, 'stream_answer', model)
    events = [json.loads(line) for line in client.post('/api/chat/stream', json={'question': 'Unknown?'}).text.splitlines()]
    assert events[0]['type'] == 'stage'
    assert events[-1] == {'type': 'done', 'grounded': False}
    assert "couldn't find enough" in events[-2]['content']
    model.assert_not_called()


def test_stream_completes_and_closes_provider(client, monkeypatch):
    closed = []
    def provider(*_args):
        try:
            yield {'type': 'sources', 'sources': []}
            yield {'type': 'token', 'content': 'Real streamed chunk'}
        finally:
            closed.append(True)
    monkeypatch.setattr(chat, 'DEMO_MODE', False)
    monkeypatch.setattr(chat, 'get_collection', lambda: SimpleNamespace(count=lambda: 1))
    monkeypatch.setattr(chat, 'query_documents', lambda *args: [{'source':'sample.txt','text':'evidence'}])
    monkeypatch.setattr(chat, 'stream_answer', provider)
    events = [json.loads(line) for line in client.post('/api/chat/stream', json={'question': 'query'}).text.splitlines()]
    assert closed == [True]
    assert events[-1]['first_token_ms'] >= 0
    assert events[-1]['total_ms'] >= events[-1]['retrieval_ms']


def test_demo_mode_cannot_enable_mutations_by_upload_flag(client, monkeypatch):
    monkeypatch.setattr(documents, 'DEMO_MODE', True)
    monkeypatch.setattr(documents, 'DEMO_UPLOADS_ENABLED', True)
    assert client.post('/api/documents/upload', files={'file': ('test.md', b'# Safe text')}).status_code == 403


def test_markdown_ingestion_validates_and_preserves_previous_file(tmp_path, monkeypatch):
    from backend.services import documents as service
    monkeypatch.setattr(service, 'DATA_DIR', tmp_path)
    monkeypatch.setattr(service, 'VECTOR_STORE', 'chroma')
    old = tmp_path / 'guide.md'
    old.write_text('old content')
    monkeypatch.setattr(service, 'index_document', Mock(side_effect=RuntimeError('model down')))
    with pytest.raises(RuntimeError):
        service.upload_and_index('guide.md', b'# new content', 'engineering')
    assert old.read_text() == 'old content'
    with pytest.raises(ValueError, match='binary'):
        service.upload_and_index('bad.md', b'\x00binary', 'engineering')


def test_duplicate_detection_avoids_embedding(monkeypatch):
    digest = ingestion.content_hash('unchanged')
    store = SimpleNamespace(get=lambda **kw: {'ids':['old'], 'metadatas':[{'document_hash':digest}]}, count=lambda: 1)
    monkeypatch.setattr(ingestion, 'get_collection', lambda: store)
    embed = Mock()
    monkeypatch.setattr(ingestion, 'embed_texts', embed)
    assert ingestion.index_document_text('test.txt','unchanged','engineering')['duplicate']
    embed.assert_not_called()


def test_evaluation_mrr_uses_chunk_rank(monkeypatch):
    monkeypatch.setattr(evaluation, 'load_cases', lambda:[{'id':'a','question':'q','expected_sources':['right.txt'],'doc_type':'engineering'}])
    monkeypatch.setattr(evaluation,'query_documents',lambda *args,**kw:[{'source':'wrong.txt'},{'source':'wrong.txt'},{'source':'right.txt'}])
    report = evaluation.run_evaluation()
    assert report['hit_at_k'] == 1
    assert report['mrr'] == pytest.approx(1/3)
    assert report['end_to_end_ms'] is None


def test_citations_group_by_real_source_and_prompt_marks_untrusted_data():
    from backend.config import SYSTEM_PROMPT
    _, sources = build_prompt('q',[{'source':'a.txt','text':'one'},{'source':'a.txt','text':'two'},{'source':'b.txt','text':'three'}])
    assert [s['citation_index'] for s in sources] == [1,1,2]
    assert 'untrusted' in SYSTEM_PROMPT


def test_invalid_chunk_config_fails_instead_of_looping():
    with pytest.raises(ValueError):
        ingestion.chunk_text('text', 10, 10)


def test_rate_limit_covers_playground(client, monkeypatch):
    monkeypatch.setattr(main,'MAX_REQUESTS_PER_MINUTE',1)
    monkeypatch.setattr(chat,'DEMO_MODE',False)
    monkeypatch.setattr(retrieval,'query_documents',lambda *args:[])
    assert client.post('/api/retrieval',json={'question':'q'}).status_code == 200
    assert client.post('/api/retrieval',json={'question':'q'}).status_code == 429
