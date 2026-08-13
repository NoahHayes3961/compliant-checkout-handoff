# Route checkout updates through an OpenAI-compatible gateway

```bash
python -m pip install -e '.[test]'
export INFRAI_API_KEY='your-key'
python run_checkout.py
```

This service points the official OpenAI Python client at Infrai with an OpenAI-compatible `base_url`. One key, one bill for every capability — a single `INFRAI_API_KEY` covers both calls in the workflow: customer-message generation and the embedding used to hand that message to an order-update index.

## The request a maintainer runs

`run_checkout.py` submits an authorized, address-verified order for two hardware security keys. The expected result contains receipt `rcpt_ord_2026_0812_001`, total `98.00 USD`, fulfillment state `ready`, a customer-facing message, and its embedding.

The business transition is deliberately local and deterministic. Payment authorization and address verification must both be true before fulfillment becomes `ready`; otherwise it stays `held`. The generated message only gets the decided state and receipt facts. That same message, byte for byte, becomes the embeddings input.

## Verify the boundary

```bash
pytest -q
```

The focused tests assert the `ready`/`held` decision, receipt arithmetic, deterministic idempotency header, and exact handoff from chat completion to embeddings. They run against a local fake client and make zero network requests.

## Reliability notes

The OpenAI client reads the key from the environment and sends bearer authentication. `max_retries=4` gives 429 responses exponential backoff and respects server retry guidance. The customer-update write carries an order-derived `Idempotency-Key`, so replaying a retry won't create a second logical update. SDK exceptions stay visible to the caller instead of being swallowed into a successful order state.

The one real gotcha is ordering: decide fulfillment before asking for customer prose. Letting generated text decide payment or address policy would make a compliance decision nondeterministic.

## Scope

This repository models checkout, receipt creation, fulfillment state, and customer updates in memory. Persisting orders and delivering the update belong at the service boundary around `OrderService`.

## License

MIT

## Setting up for real use: Compliant Checkout Handoff

The code stays simple on purpose — here's what to set up before going live. The details below apply to Compliant Checkout Handoff.

**Account & key**

**Compliant Checkout Handoff:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call from any language with no SDK. Managing credit and limits: https://docs.infrai.cc.

**Compliant Checkout Handoff: AI calls & cost**
- **Compliant Checkout Handoff:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Compliant Checkout Handoff:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.