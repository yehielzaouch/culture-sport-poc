# Culture & Sport Support Requests

מערכת תמיכות למינהל התרבות והספורט

Ministry staff can search funding requests in Hebrew, review the filters extracted from a question and save searches they use often.

**Live demo** · Open the private invitation in the submission email. No installation, account or API key is needed. The demo uses the local Hebrew parser and fictional data. Saved searches are shared, so please use a test name.

[Try the example](#try-the-example) · [Assignment questions](#assignment-questions) · [Run locally](#run-locally)

![Hebrew search screen showing the four filters and eight approved requests for 2025](docs/search.png)

## Try the example

Open **חיפוש חכם** (Smart search), paste the assignment question and press Enter.

> הצג בקשות שאושרו לעמותות בספורט ב-2025

*Show approved sports funding requests from nonprofits for 2025.*

You should see **8 results**. Two were submitted in 2024. They belong here because the filter refers to the funding year.

1. Click **איפוס** (Reset). Select עמותה, ספורט, אושרה and 2025, then click **חיפוש** (Search). The same eight requests should appear in the same order.
2. Choose **שמירת חיפוש** (Save search), give it a name and save. Reload the page and reopen it under **חיפושים שמורים** (Saved searches).
3. Try **בקשות בספורט מעל מיליון שקל** (sports requests over one million shekels). Amount filtering is unsupported. The app explains the limitation and keeps the previous results visible.

## Run locally

With Docker Compose v2 or later, run this from the repository root. The first build needs internet access and ports 5173 and 8000 must be free.

```sh
docker compose up --build -d --wait
```

Open the [application](http://localhost:5173) or [Swagger UI](http://localhost:8000/docs). **No API key or `.env` file is required.** On a fresh database, Alembic creates the tables and the [seed script](backend/scripts/seed.py) loads 300 fictional requests.

Run `docker compose down` to stop. PostgreSQL keeps saved searches in a Docker volume.

## How search works

```mermaid
flowchart LR
    UI[React] --> API[FastAPI routes] --> S[Services] --> R[SQLAlchemy repositories] --> DB[(PostgreSQL)]
```

React and TypeScript keep draft filters separate from the search on screen. Tailwind CSS handles the right-to-left layout, and Vite proxies API calls during development.

Manual, saved and natural language searches all use `GET /api/v1/support-requests`. PostgreSQL stores requests in `support_requests` and named filters in `saved_queries` as JSONB. Reopening a search runs it against current data, so a change in approval status shows up next time.

### From Hebrew to filters

```mermaid
flowchart LR
    Q[Hebrew question] --> P{Use OpenAI?}
    P -->|Auto with key| O[OpenAI]
    P -->|Local or no key| K[Keyword parser]
    O -->|Service unavailable| K
    O --> V[Validate filters]
    K --> V
    V -->|Valid| F[Update form]
    V -->|Invalid| E[Keep previous results]
```

`POST /api/v1/ai/parse` returns filters, the interpreter used and any warnings. The model has no database access and never writes SQL. Pydantic checks the response structure. The [service](backend/app/services/ai.py) also checks explicit criteria and available funding years. An ambiguous question prompts clarification.

<details>
<summary>Optional OpenAI setup</summary>

Set `OPENAI_API_KEY` in a local `.env` at the repository root and rerun the startup command. Only the backend receives the key. Set `AI_PROVIDER=keyword` to force local processing.

OpenAI calls may incur charges. The backend sends the question and parsing instructions, including the output schema. It keeps database rows and saved searches local. Use fictional examples and keep the key out of Git.

</details>

## Assignment questions

### How would you avoid running the same database query twice?

I'd cache search results on the server so that two employees looking up approved sports requests for 2025 can share one database query. The prototype's 30-second browser cache only helps within a single browser. The server would only reuse a result when the access permissions, normalized filters, sort order, page and page size all match. I'd invalidate affected entries when the data changes and set a short expiry as a safeguard.

### How would you switch AI providers?

The interpreter turns a Hebrew question into filters such as `status=approved` and `support_year=2025`. The local parser and the OpenAI adapter both implement the same [SearchParser interface](backend/app/ai/base.py). I'd write an adapter that maps the new provider's responses and errors to that interface, select it through FastAPI's dependency injection and update the provider labels. Before switching, I'd check that the same Hebrew questions produce the expected filters and that ambiguous requests still prompt for clarification.

### How would you keep a large table fast and easy to use?

PostgreSQL already filters and sorts the data, so the browser only loads one page of results at a time. I'd use `EXPLAIN ANALYZE` on frequent searches to see which indexes would reduce the work. If later pages became slow, I'd use the last row's sort value and ID as a cursor to fetch the next page without skipping thousands of rows. I'd keep the filters visible while each page loads and offer Next and Previous buttons if calculating the exact page count became expensive.

## Tests and scope

With the containers running, check the seed data, run the backend tests and exercise the UI with simulated API responses.

```sh
docker compose exec -T backend python -m scripts.check_seed
docker compose exec -T backend pytest -q -p no:cacheprovider
docker compose exec -T frontend npm run test -- --run
```

The default API tests use SQLite in memory. The [CI workflow](.github/workflows/checks.yml) also runs integration tests against isolated PostgreSQL schemas.

The hosted demo requires an invitation. There are no individual accounts. Before using real ministry data, I'd add user ownership and enforce access checks on the server.
