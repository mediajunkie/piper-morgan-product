"""Issue 2547 (Arch's item 7): embeddings are counted against the account, not refused.

LAYER: ``counted_embedding`` and the request-keyed embedding function, with ChromaDB's
real ``OpenAIEmbeddingFunction`` and the OpenAI SDK's ``Embeddings.create`` replaced by
a stand-in, and a stand-in for the account's stored row. No vector store, no network.
DENOMINATOR: usage reported; several batches; no usage; a failed call; the limit
reached; an unreadable count; no account; the seat run cap; the price row.
"""

from types import SimpleNamespace

import pytest

from services.knowledge_graph import ingestion
from services.llm import request_key as rk
from services.llm import spend_cap as sc
from tests.unit.services.llm.test_account_spend_cap_2547 import ACCOUNT, FakeStore

TEXT = "some document text " * 10  # 190 characters


@pytest.fixture
def store(monkeypatch):
    fake = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: fake)
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield fake
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


@pytest.fixture
def openai_embeddings(monkeypatch):
    """Replace the SDK's network call. ``state['usage']`` is what each call reports."""
    from openai.resources.embeddings import Embeddings

    state = {"calls": 0, "usage": SimpleNamespace(prompt_tokens=40, total_tokens=40), "fail": False}

    def create(self, *, input, model, **kw):
        state["calls"] += 1
        if state["fail"]:
            raise RuntimeError("connection dropped")
        return SimpleNamespace(
            data=[SimpleNamespace(index=i, embedding=[0.1, 0.2]) for i in range(len(input))],
            usage=state["usage"],
        )

    monkeypatch.setattr(Embeddings, "create", create)
    return state


def bound():
    return rk.request_api_key({"openai": "sk-person-openai"}, account_id=ACCOUNT)


@pytest.mark.asyncio
async def test_an_embedding_is_counted_from_openais_own_token_count(store, openai_embeddings):
    fn = ingestion.RequestKeyedOpenAIEmbeddingFunction()
    with bound():
        async with ingestion.counted_embedding(len(TEXT)):
            assert fn([TEXT]) == [[0.1, 0.2]]
    # 40 tokens at $0.10 per million
    assert store.adds == [(ACCOUNT, "2026-12-07", 0.000004, 0.0)]


@pytest.mark.asyncio
async def test_several_batches_in_one_block_are_summed(store, openai_embeddings):
    fn = ingestion.RequestKeyedOpenAIEmbeddingFunction()
    with bound():
        async with ingestion.counted_embedding(3 * len(TEXT)):
            for _ in range(3):
                fn([TEXT])
    assert store.adds == [(ACCOUNT, "2026-12-07", 0.000012, 0.0)]


@pytest.mark.asyncio
async def test_no_usage_in_the_response_keeps_the_upper_estimate(store, openai_embeddings):
    openai_embeddings["usage"] = None
    fn = ingestion.RequestKeyedOpenAIEmbeddingFunction()
    with bound():
        async with ingestion.counted_embedding(len(TEXT)):
            fn([TEXT])
    (_, _, measured, estimated) = store.adds[0]
    assert measured == 0.0 and estimated > 0.0


@pytest.mark.asyncio
async def test_a_failed_embedding_keeps_the_upper_estimate(store, openai_embeddings):
    openai_embeddings["fail"] = True
    fn = ingestion.RequestKeyedOpenAIEmbeddingFunction()
    with bound():
        with pytest.raises(RuntimeError):
            async with ingestion.counted_embedding(len(TEXT)):
                fn([TEXT])
    assert len(store.adds) == 1 and store.adds[0][3] > 0.0
    assert sc.account_committed_in_memory(ACCOUNT) == 0.0


@pytest.mark.asyncio
async def test_at_the_limit_nothing_is_embedded(store, openai_embeddings):
    store.counted = 10.0
    with bound():
        with pytest.raises(sc.AccountSpendCapReached):
            async with ingestion.counted_embedding(len(TEXT)):
                raise AssertionError("the block ran")
    assert openai_embeddings["calls"] == 0 and store.adds == []


@pytest.mark.asyncio
async def test_an_unreadable_count_embeds_nothing(store, openai_embeddings):
    store.fail_read = True
    with bound():
        with pytest.raises(sc.AccountSpendUnreadable):
            async with ingestion.counted_embedding(len(TEXT)):
                raise AssertionError("the block ran")
    assert openai_embeddings["calls"] == 0


@pytest.mark.asyncio
async def test_with_no_account_the_embedding_runs_uncounted(store, openai_embeddings):
    fn = ingestion.RequestKeyedOpenAIEmbeddingFunction()
    with rk.request_api_key({"openai": "sk-seat-openai"}):
        async with ingestion.counted_embedding(len(TEXT)):
            assert fn([TEXT]) == [[0.1, 0.2]]
    assert store.adds == [] and openai_embeddings["calls"] == 1


def test_outside_a_block_the_function_still_embeds(openai_embeddings):
    fn = ingestion.RequestKeyedOpenAIEmbeddingFunction()
    with rk.request_api_key({"openai": "sk-person-openai"}):
        assert fn([TEXT]) == [[0.1, 0.2]]


def test_a_capped_script_run_still_refuses_an_embedding(openai_embeddings):
    fn = ingestion.RequestKeyedOpenAIEmbeddingFunction()
    with sc.spend_cap(1.00), rk.request_api_key({"openai": "sk-seat-openai"}):
        with pytest.raises(sc.SpendCapUncounted):
            fn([TEXT])
    assert openai_embeddings["calls"] == 0


def test_the_embedding_model_has_its_sourced_price():
    assert sc.price_for(ingestion.EMBEDDING_MODEL) == (0.10, 0.0)
    assert ingestion.RequestKeyedOpenAIEmbeddingFunction._MODEL_NAME == ingestion.EMBEDDING_MODEL
