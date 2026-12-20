# Architecture

The existing flat package keeps its historical imports. Exchange creates a
Future containing Market and Trade adapters. Each adapter has access to
shared HttpsClient and WssClient objects. Encoders and decoders are
exchange-specific. Models are independent of network transport.

```mermaid
sequenceDiagram
    participant Caller
    participant Adapter
    participant HTTP
    participant Exchange
    Caller->>Adapter: operation
    Adapter->>HTTP: endpoint, parameters
    HTTP->>HTTP: prepare and sign when private
    HTTP->>Exchange: request with timeout
    Exchange-->>HTTP: response
    HTTP-->>Adapter: decoded payload
    Adapter-->>Caller: model or result
```

```mermaid
stateDiagram-v2
    [*] --> Connect
    Connect --> Receive: success
    Receive --> Backoff: disconnected
    Connect --> Backoff: failure
    Backoff --> Connect: attempts remain
    Backoff --> Stopped: exhausted or closed
    Receive --> Stopped: closed
    Stopped --> [*]
```

Subscription messages are replayed on reconnect. There are up to five
connection attempts per worker. The socket library responds to protocol ping
frames. There is no guarantee of gap-free delivery. Application.start blocks
in APScheduler; stop shuts down the scheduler and closes exchange resources.
