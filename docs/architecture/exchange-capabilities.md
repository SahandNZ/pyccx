# Exchange capabilities and migration

Status is based on the local implementation and mocked tests. Live account
compatibility remains unverified.

| Operation | Binance USD-M | Bitget USDT futures |
|---|---|---|
| Server time, symbols, recent/historical candles | Implemented | V3 implemented, candle mock tested |
| Public candle streaming | Implemented, transport shutdown tested | V3 public candle subscriptions mock tested |
| Balance | Implemented, model tested | Classic V2 mock tested |
| Leverage change | Implemented | Classic V2 mock tested |
| Leverage query, positions | Mock tested | Classic V2 account/position queries mock tested |
| Position mode | Mock tested | Classic V2 mock tested |
| Market/limit orders | Mock tested | Classic V2 mocked (explicit margin mode) |
| Ordinary order query/cancel/list | Mock tested | Classic V2 query/list/cancel mocked |
| Stop market | Algo API mock tested | Classic V2 normal-plan trigger mock tested |
| Algo query/cancel | Mock tested | Plan cancellation and paged query mocked |
| Other conditional orders, history | Algo STOP, TAKE_PROFIT, TAKE_PROFIT_MARKET, TRAILING_STOP_MARKET and list/history mocked | Unsupported |
| Private streaming | Raw account/order events and key renewal mocked | Classic raw orders/positions and login mocked |
| Spot, wallet | Unsupported | Unsupported |

## Bitget migration

| Legacy V1 operation | Replacement | Status |
|---|---|---|
| market/contracts | GET /api/v3/market/instruments | category, new precision fields |
| market/candles, history-candles | GET /api/v3/market/history-candles | category, interval, unsuffixed symbol, 100/page |
| account/accounts | GET /api/v2/mix/account/accounts | productType USDT-FUTURES, accountEquity |
| account/setLeverage | POST /api/v2/mix/account/set-leverage | symbol, productType, marginCoin, leverage |
| account/setPositionMode | POST /api/v2/mix/account/set-position-mode | posMode replaces holdMode |
| order/placeOrder | V3 trade/place-order or Classic V2 | Classic V2 place-order, explicit margin mode, one-way only, mocked |
| order/detail, marginCoinCurrent | V3 trade/order-info, unfilled-orders | Classic V2 detail and orders-pending, mocked |
| order/cancel-order, cancel-all-orders | V3 trade/cancel-order, cancel-all | Classic V2 cancel-order and product-wide cancel-all mocked |
| position/singlePosition-v2 | V2 position endpoint or UTA position API | Classic V2 single-position and all-position; multiple positions require list API |

Classic private requests use HMAC SHA256 Base64 with timestamp, method, path,
query or body. Classic and UTA are different account types. V2 account
read and leverage endpoints have documented limits of 10 and 5 requests/s/UID.
No global throttling is implemented.

Sources: [Bitget market](https://www.bitget.com/docs/catalog/market/market-data),
[Classic accounts](https://www.bitget.com/docs/catalog/classic-contract-account/classic-contract-account),
[UTA orders](https://www.bitget.com/docs/catalog/trading/order-management),
[Binance trade](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/trade).

Binance stop-market creation uses POST /fapi/v1/algoOrder, triggerPrice and
algoId. Query and cancel use GET and DELETE on that endpoint. Algo IDs
must be passed to the separate algo methods. Additional trigger types and list/history are mocked; close-position mocked; full history pagination remains unavailable.

Binance candle streaming uses the routed market endpoint per the [WebSocket migration notice](https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/websocket-market-streams/Important-WebSocket-Change-Notice). Bitget normal-plan trigger creation and cancellation follow [Classic trigger orders](https://www.bitget.com/docs/catalog/classic-contract-plan/classic-contract-plan); one-way mode only.

Bitget Classic historical order retrieval and asynchronous limit modification are mock tested. Public V3 candles use text ping/pong heartbeat. Private WebSocket subscriptions now support raw Binance account/order events and Classic Bitget order/position events with mocked login and renewal. Callback payloads retain exchange-specific schemas. Private streams are not live-verified.

Margin mode changes and Binance hedge mode and bulk algo cancellation are mock tested. Binance user stream listens on the routed private path and renews the listen key every 30 minutes; closing stops local renewal, allowing the server key to expire. Classic Bitget login uses the documented millisecond timestamp (the legacy page also contains a conflicting seconds example; live confirmation remains necessary).
