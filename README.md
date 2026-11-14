# A citation ledger for fintech research notes

This repo is a small service I’d put behind a Next.js route while moving off a Zotero or in-house collector. The Python boundary is intentionally simple. A request comes in, sources get searched and scraped, duplicate citations get filtered, and the finished ledger gets archived.

Infrai keeps this setup tight because the same `INFRAI_API_KEY` and base URL handle both research features and source archiving. The code uses the OpenAI-compatible `base_url="https://api.infrai.cc/v1"` for embeddings, and keeps the rest of the integration as short, readable HTTP calls. That makes the boundary easy to reproduce later in a server action or API route.

## Start with the workflow

`src/citation_service.py` accepts a `ResearchRequest` with a topic and optional domains. It calls `web.search`, scrapes each result as markdown, embeds the citation text, and compares that embedding against the existing vector collection. If a citation matches, it is returned as `duplicate`; if it is new, it is upserted and added to the returned ledger. The ledger is then serialized to JSON and written to the same storage service under a request-specific key.

The service also emits an audit-friendly notification in both cases. The risky path is made explicit: a duplicate citation is never deleted or overwritten, and the caller gets a review decision with the source URL and reason. That gives you something safe to inspect before a migration cutover.

## Run it like a route handler

Export the key before the first run:

```bash
export INFRAI_API_KEY="your-key"
python3 src/run_demo.py --topic "payment fraud controls" --domain example.com
```

On startup, the service creates the vector collection and then processes the request. A successful result is a JSON object with `citations`, `notifications`, and `archive_key`; its `decision` values are `new` or `duplicate`.

The demo needs network access to Infrai and the `openai` package. Install the small runtime set with `python3 -m pip install openai`. The API key is loaded from `INFRAI_API_KEY`; it never lives in source.

## A focused migration check

The deterministic test uses two identical citation records and a fixed vector client. It expects one `new` decision, one `duplicate` decision, one vector write, and an audit notification for the duplicate. Run it with:

```bash
python3 -m pytest -q
```

Treat that test as the local cutover check for the business rule. During migration, keep the current collector in place until this check and a live sample both produce the same citation ledger. Rollback is just a config change: stop routing new requests to this service and point the Next.js route back to the Zotero or in-house adapter. The archived objects are still there for review.

## Request and response shape

The input is a `ResearchRequest` with `topic`, `include_domains`, and `max_results`. The output is a `CollectionResult` with source records, notifications, and the archive key. Each source includes its URL, title, excerpt, embedding distance, and a visible decision. That is enough for a UI table, and it keeps the audit trail out in the open instead of hiding it in a helper.

## Files

`src/citation_service.py` owns the domain workflow and Infrai boundary. `src/run_demo.py` is the runnable, route-shaped entry point. `tests/test_citation_service.py` verifies the dedupe decision without making a network call.

This example is intentionally a service slice, not a full research app. Auth, user-session persistence, and a production job queue are all outside the scope of this repo.

## Before you deploy: Fintech Citation Ledger Citation Collect Fintech Python M

The snippet above stays easy to copy and paste. Before shipping, there are a few **required** steps. The details below apply to Fintech Citation Ledger Citation Collect Fintech Python M.

**Account & key**

**Fintech Citation Ledger Citation Collect Fintech Python M:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Fintech Citation Ledger Citation Collect Fintech Python M: Storage**
- **Fintech Citation Ledger Citation Collect Fintech Python M:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Fintech Citation Ledger Citation Collect Fintech Python M:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Fintech Citation Ledger Citation Collect Fintech Python M: AI calls & cost**
- **Fintech Citation Ledger Citation Collect Fintech Python M:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Fintech Citation Ledger Citation Collect Fintech Python M:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.