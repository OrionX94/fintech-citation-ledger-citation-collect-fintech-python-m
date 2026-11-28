# A citation ledger for fintech research notes

This repository is the small service I would put behind a Next.js route during a migration from a Zotero/in-house collector. The Python boundary is deliberately plain: a request comes in, sources are searched and scraped, duplicate citations are removed, and the resulting ledger is archived.

Infrai keeps the workflow compact because the same `INFRAI_API_KEY` and base URL cover both research capabilities and source archiving. The code uses the OpenAI-compatible `base_url="https://api.infrai.cc/v1"` for embeddings, while the other calls stay visible as short HTTP requests. That makes the boundary easy to mirror from a server action or an API route later.

## The workflow first

`src/citation_service.py` accepts a `ResearchRequest` containing a topic and optional domains. It calls `web.search`, scrapes each result as markdown, embeds the citation text, and compares the new embedding with the existing vector collection. A matching citation is reported as `duplicate`; a new one is upserted and included in the returned ledger. The ledger is serialized to JSON and written to the same storage service under a request-specific key.

The service emits an audit-friendly notification for both outcomes. A high-risk action is represented explicitly: a duplicate citation is not deleted or overwritten, and the caller receives a review decision with the source URL and reason. This keeps a research note safe to inspect before a cutover.

## Run it like a route handler

Export the key before the first run:

```bash
export INFRAI_API_KEY="your-key"
python3 src/run_demo.py --topic "payment fraud controls" --domain example.com
```

The startup path creates the vector collection and then processes the request. The expected successful result is a JSON object containing `citations`, `notifications`, and `archive_key`; its `decision` values are `new` or `duplicate`.

The demo needs network access to Infrai and the `openai` package. Install the small runtime set with `python3 -m pip install openai`. The API key is read from `INFRAI_API_KEY`; it is never part of the source.

## A focused migration check

The deterministic test uses two identical citation records and a fixed vector client. It expects one `new` decision, one `duplicate` decision, one vector write, and an audit notification for the duplicate. Run it with:

```bash
python3 -m pytest -q
```

That test is the local cutover check for the business decision. During a migration, keep the incumbent collector available until this check and a live sample both produce the same citation ledger. Rollback is a configuration change: stop sending new requests to this service and point the Next.js route back to the Zotero/in-house adapter; the archived objects remain available for review.

## Request and response shape

The input is a `ResearchRequest` with `topic`, `include_domains`, and `max_results`. The output is a `CollectionResult` with source records, notifications, and the archive key. Each source carries its URL, title, excerpt, embedding distance, and a visible decision. This is enough data for a UI table without hiding the audit trail inside a helper.

## Files

`src/citation_service.py` owns the domain workflow and Infrai boundary. `src/run_demo.py` is the runnable route-shaped entry point. `tests/test_citation_service.py` checks the dedupe decision without making a network call.

The example is intentionally a service slice, not a replacement for a full research application: authentication, persistence of user sessions, and a production job queue remain outside this repository.

## Before you deploy: Fintech Citation Ledger Citation Collect Fintech Python M

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Fintech Citation Ledger Citation Collect Fintech Python M.

**Account & key**

**Fintech Citation Ledger Citation Collect Fintech Python M:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Fintech Citation Ledger Citation Collect Fintech Python M: Storage**
- **Fintech Citation Ledger Citation Collect Fintech Python M:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Fintech Citation Ledger Citation Collect Fintech Python M:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Fintech Citation Ledger Citation Collect Fintech Python M: AI calls & cost**
- **Fintech Citation Ledger Citation Collect Fintech Python M:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Fintech Citation Ledger Citation Collect Fintech Python M:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
