import base64
import json
import os
import uuid
from dataclasses import dataclass
from math import sqrt
from typing import Any, Protocol

class InfraiError(RuntimeError):
    pass


class HttpClient(Protocol):
    def request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


@dataclass(frozen=True)
class ResearchRequest:
    topic: str
    include_domains: list[str]
    max_results: int = 5


@dataclass(frozen=True)
class Citation:
    url: str
    title: str
    excerpt: str


@dataclass(frozen=True)
class CollectionResult:
    citations: list[dict[str, Any]]
    notifications: list[dict[str, str]]
    archive_key: str


def _envelope(response: Any) -> dict[str, Any]:
    payload = response.json()
    if not payload.get("ok"):
        error = payload.get("error") or "Infrai request rejected"
        raise InfraiError(str(error))
    return payload.get("data") or {}


class InfraiHttp:
    def __init__(self, key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.key = key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        import urllib.request

        request = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(body).encode("utf-8") if body else None,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
            method=method,
        )
        with urllib.request.urlopen(request) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not payload.get("ok"):
            raise InfraiError(str(payload.get("error") or "Infrai request rejected"))
        return payload.get("data") or {}


class CitationCollector:
    def __init__(self, client: HttpClient, embedding_client: Any, collection: str | None = None, ephemeral: bool = False) -> None:
        self.client = client
        self.embedding_client = embedding_client
        self.collection = None if ephemeral else (collection or f"fintech-citations-{uuid.uuid4().hex}")
        self._collection_created = False
        self._local_embeddings: list[list[float]] = []

    def prepare(self, dimension: int) -> None:
        if self.collection is None:
            return
        self.client.request(
            "POST",
            "/v1/vector/collection/create",
            {"collection": self.collection, "dimension": dimension, "metric": "cosine", "metadata": {"domain": "fintech"}},
        )
        self._collection_created = True

    def collect(self, request: ResearchRequest) -> CollectionResult:
        search = self.client.request(
            "POST", "/v1/web/search", {"query": request.topic, "max_results": request.max_results, "include_domains": request.include_domains, "exclude_domains": []}
        )
        citations: list[dict[str, Any]] = []
        notifications: list[dict[str, str]] = []
        for item in search.get("items", []):
            scraped = self.client.request("POST", "/v1/web/scrape", {"url": item["url"], "format": "markdown"})
            excerpt = str(scraped.get("content", ""))[:1200]
            citation = Citation(item["url"], str(item.get("title", item["url"])), excerpt)
            embedding = self._embedding(f"{citation.title}\n{citation.excerpt}")
            if self.collection is None:
                duplicate = any(self._similarity(embedding, previous) >= 0.92 for previous in self._local_embeddings)
                distance = None
            else:
                matches = self.client.request(
                    "POST", "/v1/vector/query", {"collection": self.collection, "embedding": embedding, "top_k": 1, "filter": {}, "include_metadata": True}
                )
                score = float(matches["items"][0].get("score", 0)) if matches.get("items") else None
                distance = 1 - score if score is not None else None
                duplicate = score is not None and score >= 0.92
            decision = "duplicate" if duplicate else "new"
            if not duplicate:
                if self.collection is None:
                    self._local_embeddings.append(embedding)
                else:
                    self.client.request(
                        "POST", "/v1/vector/upsert", {"collection": self.collection, "vectors": [{"id": str(uuid.uuid4()), "embedding": embedding, "metadata": {"url": citation.url, "title": citation.title}}]}
                    )
            citations.append({"url": citation.url, "title": citation.title, "excerpt": citation.excerpt, "distance": distance, "decision": decision})
            notifications.append({"event": "citation_review", "url": citation.url, "decision": decision})
        archive_key = f"research/{uuid.uuid4()}.json"
        archive = json.dumps({"topic": request.topic, "citations": citations}, sort_keys=True).encode("utf-8")
        self.client.request(
            "PUT", f"/v1/storage/object/put/fintech-research/{archive_key}", {"data_base64": base64.b64encode(archive).decode("ascii"), "content_type": "application/json", "idempotency_key": archive_key}
        )
        return CollectionResult(citations, notifications, archive_key)

    def cleanup(self, archive_key: str | None = None) -> None:
        # The published contract has no delete capability for collections or objects.
        self._collection_created = False
        self._local_embeddings.clear()

    @staticmethod
    def _similarity(left: list[float], right: list[float]) -> float:
        left_norm = sqrt(sum(value * value for value in left))
        right_norm = sqrt(sum(value * value for value in right))
        if not left_norm or not right_norm:
            return 0.0
        return sum(a * b for a, b in zip(left, right)) / (left_norm * right_norm)

    def _embedding(self, text: str) -> list[float]:
        result = self.embedding_client.embeddings.create(model="auto", input=text)
        return list(result.data[0].embedding)


def from_environment(client: HttpClient | None = None) -> CitationCollector:
    from openai import OpenAI

    key = os.environ["INFRAI_API_KEY"]
    embedding_client = OpenAI(api_key=key, base_url="https://api.infrai.cc/v1")
    return CitationCollector(client or InfraiHttp(key), embedding_client)
