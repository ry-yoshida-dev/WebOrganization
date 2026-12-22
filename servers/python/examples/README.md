# examples

## Overview

Server to try the routes with made-up accounts, without a sign-in system.

## Components

| Component | Responsibility |
|-----------|----------------|
| [serve_example.py](serve_example.py) | Serve the routes on this computer only, with every made-up account a member |

## Examples

```bash
uv run python examples/serve_example.py
```

Open <http://127.0.0.1:8001/docs>, choose an account with `POST /demo/accounts/{account_id}` (`admin`, `alice`,
`bob` or `carol`), then call the routes as that account.
