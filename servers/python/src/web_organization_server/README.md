# web_organization_server

## Overview

Package of the server; [\_\_init\_\_.py](__init__.py) is the public API and [web_organization.py](web_organization.py)
the entry point.

## Components

| Component | Responsibility |
|-----------|----------------|
| [access_model.py](access_model.py) | Capabilities and the roles giving them in the organization, teams and projects |
| [http](http/README.md) | Routes and the shapes of requests and answers |
| [models](models/README.md) | Data the services work on |
| [organization_error.py](organization_error.py) | Error raised when a request is refused |
| [organization_error_code.py](organization_error_code.py) | Reasons a request is refused, as sent to the browser |
| [organization_policy.py](organization_policy.py) | How the organization is run: its access model, and how teams and projects are linked |
| [services](services/README.md) | What the routes do, independent of HTTP |
| [storage](storage/README.md) | Where the organization is kept |
| [web_organization.py](web_organization.py) | Entry point: the organization, added to a FastAPI application |
| [py.typed](py.typed) | Marks the package as typed |
