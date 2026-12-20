# Getting started

Install with Python 3.11 or 3.12 from the checkout:

    python -m pip install -e '.[dev]'

Run offline examples:

    python -m examples.exchange.exchange --mock-only
    python -m examples.exchange.exchange --mock-only --exchange bitget
    python -m examples.app.app
    python -m examples.data.local

Public network examples (no credentials):

    python -m examples.exchange.exchange --exchange binance
    python -m examples.exchange.wss --exchange bitget

Stop streaming with Ctrl+C. The context manager releases resources.

For authorized private integrations, pass API key, secret and (Bitget)
passphrase from environment variables to Exchange. Do not store credentials
in tracked configuration. The Classic Bitget private adapter uses V2;
public market calls use V3. Validate account mode before using any order.
Financial timeouts require reconciliation before another order is submitted.
