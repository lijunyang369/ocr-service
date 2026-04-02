# Project Overview

`ocr-service` is a workspace-local OCR service. It is responsible only for OCR capability and does not carry business workflow logic.

Service boundary:
- Responsible for provider wiring, image loading, validation, preprocessing, and stable output
- Not responsible for business state machines, strategy rules, button logic, or UI workflows
- Other projects integrate through HTTP instead of depending directly on OCR runtime libraries

Stability principles:
- Input boundary must be explicit
- Invalid image data and out-of-scope file paths must fail fast
- Provider failures must surface as explicit degraded behavior or errors
- Response schema must remain stable for long-term integration

Design principles:
- Isolate runtime concerns first, then expand OCR capability
- Stabilize API contracts first, then refine provider behavior
- Optimize for simple local reuse before considering more complex deployment models

