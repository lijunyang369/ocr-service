# API Reference

This document is the stable integration contract for other projects.

Base URL:
- Default local URL: `http://127.0.0.1:18080`

Headers:
- The service returns `X-Request-ID` on every response
- If the caller sends `X-Request-ID`, the service preserves it

Supported content type:
- `application/json`

## Health

### `GET /health`

Purpose:
- Lightweight process health check
- Does not initialize or probe the OCR provider

Success response:

```json
{
  "status": "ok",
  "service": "ocr-service",
  "provider": "paddle",
  "version": "0.1.0",
  "detail": "service is running"
}
```

### `GET /readiness`

Purpose:
- Checks whether the configured OCR provider is ready for requests

Success response:

```json
{
  "status": "ok",
  "service": "ocr-service",
  "provider": "paddle",
  "version": "0.1.0",
  "detail": "paddle provider ready"
}
```

Possible degraded response:

```json
{
  "status": "degraded",
  "service": "ocr-service",
  "provider": "paddle",
  "version": "0.1.0",
  "detail": "provider unavailable"
}
```

## OCR Requests

Common request rules:
- Exactly one of `image_path` or `image_base64` must be provided
- `profile` currently only supports `default`
- `allowlist` is optional
- Unsupported parameters should not be sent

Common input limits:
- File path must stay under `OCR_SERVICE_ALLOWED_ROOTS`
- Base64 payload is limited by `OCR_SERVICE_MAX_IMAGE_BYTES`
- Image width, height, and total pixels are validated before provider execution
- Provider execution is limited by `OCR_SERVICE_REQUEST_TIMEOUT_MS`

### Request Body

```json
{
  "image_path": "D:\\Codex\\some-project\\sample.png",
  "profile": "default",
  "allowlist": null
}
```

Or:

```json
{
  "image_base64": "<base64>",
  "profile": "default",
  "allowlist": null
}
```

Notes:
- In WSL runtime, Windows paths like `D:\...` are accepted and translated to `/mnt/d/...`
- Callers on Windows do not need to convert paths themselves

### `POST /v1/ocr/read-text`

Purpose:
- Returns a merged text result for the whole image

Success response:

```json
{
  "text": "hello 123",
  "confidence": 0.9761,
  "provider": "paddle",
  "elapsed_ms": 19798
}
```

Field meanings:
- `text`: merged OCR text
- `confidence`: aggregated confidence value
- `provider`: actual provider used
- `elapsed_ms`: request processing time in milliseconds

### `POST /v1/ocr/read-lines`

Purpose:
- Returns line-level OCR results

Success response:

```json
{
  "lines": [
    {
      "text": "hello",
      "confidence": 0.98,
      "bounds": [10, 20, 100, 45]
    },
    {
      "text": "123",
      "confidence": 0.97,
      "bounds": [110, 20, 160, 45]
    }
  ],
  "provider": "paddle",
  "elapsed_ms": 19804
}
```

Field meanings:
- `lines[*].text`: OCR text for one line
- `lines[*].confidence`: line confidence
- `lines[*].bounds`: bounding box as `[left, top, right, bottom]`, may be `null`

## Error Contract

The service uses fixed HTTP status meanings:

- `400`: invalid request or invalid image input
- `404`: file path does not exist
- `502`: OCR provider failed or timed out
- `500`: unexpected internal error

Typical error response:

```json
{
  "detail": "unsupported profile: digits"
}
```

Examples:
- `400`: both `image_path` and `image_base64` were sent
- `400`: neither `image_path` nor `image_base64` was sent
- `400`: `profile` is not `default`
- `400`: base64 is malformed
- `400`: image exceeds size or dimension limits
- `404`: `image_path` points to a missing file
- `502`: provider crashed, hung, or timed out

## Caller Recommendations

- Treat `/health` as process liveness only
- Use `/readiness` before switching production traffic to the service
- Always send a request ID header for traceability
- Prefer `image_path` for local-file workflows
- Use `image_base64` only when files cannot be shared through local paths
- Treat `502` as a retryable provider-side failure only if your business workflow allows retry

## PowerShell Examples

Read merged text:

```powershell
$body = @{
  image_path = 'D:\Codex\ocr-service\tests\fixtures\smoke-hello.png'
  profile = 'default'
} | ConvertTo-Json -Compress

Invoke-RestMethod `
  -Method Post `
  -Uri 'http://127.0.0.1:18080/v1/ocr/read-text' `
  -Headers @{ 'X-Request-ID' = 'demo-read-text-001' } `
  -ContentType 'application/json' `
  -Body $body
```

Read lines:

```powershell
$body = @{
  image_path = 'D:\Codex\ocr-service\tests\fixtures\smoke-hello.png'
  profile = 'default'
} | ConvertTo-Json -Compress

Invoke-RestMethod `
  -Method Post `
  -Uri 'http://127.0.0.1:18080/v1/ocr/read-lines' `
  -Headers @{ 'X-Request-ID' = 'demo-read-lines-001' } `
  -ContentType 'application/json' `
  -Body $body
```

