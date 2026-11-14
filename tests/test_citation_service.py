from src.citation_service import CitationCollector, ResearchRequest


class FixedEmbeddings:
    class Embedding:
        embedding = [0.1, 0.2, 0.3]

    class Result:
        def __init__(self) -> None:
            self.data = [FixedEmbeddings.Embedding()]

    def __init__(self) -> None:
        self.embeddings = self

    def create(self, model: str, input: str) -> Result:
        return self.Result()


class FixedClient:
    def __init__(self) -> None:
        self.writes = 0

    def request(self, method: str, path: str, body: dict) -> dict:
        if path == "/v1/web/search":
            return {"items": [{"url": "https://example.com/report", "title": "Payment controls"}, {"url": "https://example.com/report", "title": "Payment controls"}]}
        if path == "/v1/web/scrape":
            return {"content": "A short audit note about payment controls."}
        if path == "/v1/vector/query":
            return {"items": []} if self.writes == 0 else {"items": [{"score": 0.97}]}
        if path == "/v1/vector/upsert":
            self.writes += 1
            return {}
        if path.startswith("/v1/storage/object/put/"):
            return {}
        raise AssertionError(path)


def test_duplicate_citation_is_reviewed_and_not_written_twice() -> None:
    client = FixedClient()
    service = CitationCollector(client, FixedEmbeddings())
    result = service.collect(ResearchRequest("payment controls", []))

    assert [item["decision"] for item in result.citations] == ["new", "duplicate"]
    assert client.writes == 1
    assert result.notifications[1]["event"] == "citation_review"


def test_cleanup_does_not_call_unsupported_delete_routes() -> None:
    client = FixedClient()
    service = CitationCollector(client, FixedEmbeddings())

    service.cleanup("research/archive.json")

    assert service._collection_created is False
