from src.ingest import split_text

def test_split_text_returns_chunks():
    text = "Научная статья о рекомендательных системах. " * 100
    chunks = split_text(text, chunk_size=200, overlap=30)
    assert len(chunks) > 1
    assert all(chunks)
