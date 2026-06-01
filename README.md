# shrink

A small, well-tested URL shortener with click analytics — built with **FastAPI**.

It demonstrates a clean, layered backend: a thin storage layer over SQLite, a
base62 slug codec, per-client rate limiting, and an HTTP API with automatic
OpenAPI docs.

## Features

- `POST /shorten` — shorten a URL, returns a base62 slug
- `GET /{slug}` — 307 redirect to the target, records the visit
- `GET /{slug}/stats` — click count + recent visits (referrer, user-agent)
- Token-bucket **rate limiting** per client IP
- Input validation via Pydantic (`HttpUrl`)
- Interactive API docs at `/docs`

## Design notes

| Concern       | Decision                          | Why                                                       |
| ------------- | --------------------------------- | --------------------------------------------------------- |
| Slugs         | Base62 of an autoincrement id     | Collision-free without a lookup, short and URL-safe       |
| Storage       | Thin `Storage` class over SQLite  | Easy to read and to swap; `:memory:` for tests            |
| Rate limiting | In-process token bucket           | Zero deps for a single instance; Redis would back a fleet |
| Wiring        | `create_app(storage=...)` factory | Lets tests inject an isolated in-memory DB                |

## Run it

```bash
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

```bash
# shorten
curl -X POST localhost:8000/shorten -H 'content-type: application/json' \
     -d '{"url": "https://example.com/some/long/path"}'
# -> {"slug":"1","short_url":"http://localhost:8000/1","target":"..."}

# follow (307)
curl -i localhost:8000/1

# stats
curl localhost:8000/1/stats
```

## Configuration

| Env var           | Default                 | Meaning                                     |
| ----------------- | ----------------------- | ------------------------------------------- |
| `SHRINK_DB`       | `shrink.db`             | SQLite file path (`:memory:` for ephemeral) |
| `SHRINK_BASE_URL` | `http://localhost:8000` | Base used to build short URLs               |

## Tests

```bash
pytest          # 15 tests: codec roundtrip, API, redirects, rate limiting
```

## Docker

```bash
docker build -t shrink .
docker run -p 8000:8000 shrink
```

## License

MIT
