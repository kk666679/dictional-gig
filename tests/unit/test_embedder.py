from aml_engine.retrieval.embedder import DeterministicEmbedder


def test_deterministic_embedder_stable_and_normalized():
    e = DeterministicEmbedder(dim=64)
    v1 = e.embed("hello world")
    v2 = e.embed("hello world")
    v3 = e.embed("different")
    assert v1 == v2
    assert len(v1) == 64
    assert v1 != v3
    norm = sum(x*x for x in v1) ** 0.5
    assert 0.99 <= norm <= 1.01
