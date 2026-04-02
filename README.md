# OCR Service

`ocr-service` is a local OCR HTTP service for other projects in the workspace.

Recommended deployment model:
- Run the service in WSL Ubuntu
- Call it from Windows projects through `http://127.0.0.1:18080`

Key docs:
- [API](D:\Codex\ocr-service\docs\api.md)
- [Overview](D:\Codex\ocr-service\docs\overview.md)
- [Project Structure](D:\Codex\ocr-service\docs\project-structure.md)
- [Coding Standards](D:\Codex\ocr-service\docs\coding-standards.md)

## Current Status

- `GET /health` is lightweight and has no provider side effects
- `GET /readiness` checks whether the configured provider is usable
- `POST /v1/ocr/read-text` and `POST /v1/ocr/read-lines` are stable integration endpoints
- In WSL, the service can accept Windows paths like `D:\...` and translate them to `/mnt/d/...`

## Install For Local Validation

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -U pip
.venv\Scripts\python.exe -m pip install -e .
```

Run tests:

```powershell
python -m unittest discover -s tests -t .
```

This environment is mainly for local validation. Real Paddle runtime is recommended in WSL.

## Recommended Runtime: WSL

First-time setup:

```powershell
wsl -d Ubuntu -- sh -lc "python3 -m venv --copies /mnt/d/Codex/ocr-service/.venv-linux"
wsl -d Ubuntu -- sh -lc "cd /mnt/d/Codex/ocr-service && ./.venv-linux/bin/python -m pip install -U pip wheel setuptools"
wsl -d Ubuntu -- sh -lc "cd /mnt/d/Codex/ocr-service && ./.venv-linux/bin/python -m pip install -e ."
wsl -d Ubuntu -- sh -lc "cd /mnt/d/Codex/ocr-service && ./.venv-linux/bin/python -m pip install pillow==11.3.0 paddlepaddle==3.2.0 paddleocr==3.3.3"
```

Start service:

```powershell
wsl -d Ubuntu -- sh /mnt/d/Codex/ocr-service/scripts/run-service.sh
```

## Minimal Call Example

```powershell
$body = @{
  image_path = 'D:\Codex\ocr-service\tests\fixtures\smoke-hello.png'
  profile = 'default'
} | ConvertTo-Json -Compress

Invoke-RestMethod `
  -Method Post `
  -Uri 'http://127.0.0.1:18080/v1/ocr/read-text' `
  -ContentType 'application/json' `
  -Body $body
```

## Stable Integration Rules

- Other projects should call this service over HTTP
- Other projects should not import PaddleOCR directly
- `profile` currently only supports `default`
- Request payload must not include unsupported parameters and expect them to be ignored
- File access is restricted by `OCR_SERVICE_ALLOWED_ROOTS`

## Main Endpoints

- `GET /health`
- `GET /readiness`
- `POST /v1/ocr/read-text`
- `POST /v1/ocr/read-lines`

Detailed request and response contracts are in [docs/api.md](D:\Codex\ocr-service\docs\api.md).

## Main Environment Variables

- `OCR_SERVICE_HOST`
- `OCR_SERVICE_PORT`
- `OCR_SERVICE_PROVIDER`
- `OCR_SERVICE_ALLOWED_ROOTS`
- `OCR_SERVICE_REQUEST_TIMEOUT_MS`
- `OCR_SERVICE_PADDLE_LANGUAGE`
- `OCR_SERVICE_PADDLE_USE_ANGLE_CLS`
- `OCR_SERVICE_MAX_IMAGE_BYTES`
- `OCR_SERVICE_MAX_IMAGE_WIDTH`
- `OCR_SERVICE_MAX_IMAGE_HEIGHT`
- `OCR_SERVICE_MAX_IMAGE_PIXELS`

Compatibility note:
- legacy `OCR_SIDECAR_*` variables are still accepted
- new configuration should use `OCR_SERVICE_*`

