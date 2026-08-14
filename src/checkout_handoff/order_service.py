from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from enum import StrEnum
from hashlib import sha256
import re
from typing import Protocol

class OpenAIClient(Protocol):
    chat: object
    embeddings: object


class FulfillmentState(StrEnum):
    HELD = "held"
    READY = "ready"


@dataclass
class CheckoutRequest:
    order_id: str
    customer_name: str
    email: str
    item_name: str
    quantity: int
    unit_price: Decimal
    currency: str
    payment_authorized: bool
    shipping_address_verified: bool

    def __post_init__(self) -> None:
        if not self.order_id or not self.customer_name or not self.item_name:
            raise ValueError("Order, customer, and item names must not be empty")
        if len(self.email) < 3:
            raise ValueError("Email must contain at least three characters")
        if self.quantity <= 0 or self.unit_price <= 0:
            raise ValueError("Quantity and unit price must be positive")
        if not re.fullmatch(r"[A-Z]{3}", self.currency):
            raise ValueError("Currency must be a three-letter uppercase code")


@dataclass
class Receipt:
    receipt_id: str
    order_id: str
    total: Decimal
    currency: str


@dataclass
class CustomerOrderUpdate:
    state: FulfillmentState
    message: str
    embedding: list[float]


@dataclass
class CheckoutResult:
    receipt: Receipt
    update: CustomerOrderUpdate

    def model_dump(self, *, mode: str = "python") -> dict:
        result = asdict(self)
        if mode == "json":
            result["receipt"]["total"] = str(result["receipt"]["total"])
        return result


class OrderService:
    def __init__(self, ai: OpenAIClient) -> None:
        self.ai = ai

    def process(self, request: CheckoutRequest) -> CheckoutResult:
        state = self._fulfillment_state(request)
        total = request.unit_price * request.quantity
        receipt = Receipt(
            receipt_id=f"rcpt_{request.order_id}",
            order_id=request.order_id,
            total=total,
            currency=request.currency,
        )

        prompt = (
            f"Write one calm customer update. Order {request.order_id}; "
            f"customer {request.customer_name}; item {request.quantity} x {request.item_name}; "
            f"receipt {receipt.receipt_id}; total {total} {request.currency}; "
            f"fulfillment state {state.value}. Do not add facts."
        )
        idempotency_key = sha256(
            f"{request.order_id}:{state.value}:customer-update".encode()
        ).hexdigest()
        completion = self.ai.chat.completions.create(
            model="auto",
            messages=[{"role": "user", "content": prompt}],
            extra_headers={"Idempotency-Key": idempotency_key},
        )
        message = completion.choices[0].message.content
        if not message:
            raise ValueError("Gateway returned an empty customer update")

        # The exact customer message is the handoff from generation to retrieval indexing.
        embedding_response = self.ai.embeddings.create(model="auto", input=message)
        embedding = embedding_response.data[0].embedding
        return CheckoutResult(
            receipt=receipt,
            update=CustomerOrderUpdate(state=state, message=message, embedding=embedding),
        )

    @staticmethod
    def _fulfillment_state(request: CheckoutRequest) -> FulfillmentState:
        if request.payment_authorized and request.shipping_address_verified:
            return FulfillmentState.READY
        return FulfillmentState.HELD
