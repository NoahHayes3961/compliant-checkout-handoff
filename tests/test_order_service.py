from decimal import Decimal
from types import SimpleNamespace

from checkout_handoff import CheckoutRequest, OrderService


class FakeCompletions:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content="Receipt issued. Your order is ready for fulfillment.")
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeEmbeddings:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(data=[SimpleNamespace(embedding=[0.25, -0.5])])


def test_authorized_verified_order_moves_to_ready_and_indexes_exact_update() -> None:
    completions = FakeCompletions()
    embeddings = FakeEmbeddings()
    ai = SimpleNamespace(
        chat=SimpleNamespace(completions=completions), embeddings=embeddings
    )
    request = CheckoutRequest(
        order_id="ord_123",
        customer_name="Rina Chen",
        email="rina@example.com",
        item_name="security key",
        quantity=2,
        unit_price=Decimal("49.00"),
        currency="USD",
        payment_authorized=True,
        shipping_address_verified=True,
    )

    result = OrderService(ai).process(request)

    assert result.update.state == "ready"
    assert result.receipt.total == Decimal("98.00")
    assert embeddings.calls == [
        {
            "model": "auto",
            "input": "Receipt issued. Your order is ready for fulfillment.",
        }
    ]
    assert completions.calls[0]["extra_headers"]["Idempotency-Key"]


def test_unverified_address_holds_fulfillment() -> None:
    request = CheckoutRequest(
        order_id="ord_124",
        customer_name="Rina Chen",
        email="rina@example.com",
        item_name="security key",
        quantity=1,
        unit_price=Decimal("49.00"),
        currency="USD",
        payment_authorized=True,
        shipping_address_verified=False,
    )

    assert OrderService._fulfillment_state(request) == "held"
