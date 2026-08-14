import json
import os
from decimal import Decimal

from openai import OpenAI

from checkout_handoff import CheckoutRequest, OrderService


def main() -> None:
    ai = OpenAI(
        api_key=os.environ["INFRAI_API_KEY"],
        base_url="https://api.infrai.cc/v1",
        max_retries=4,
    )
    request = CheckoutRequest(
        order_id="ord_2026_0812_001",
        customer_name="Rina Chen",
        email="chenhua@changba.com",
        item_name="hardware security key",
        quantity=2,
        unit_price=Decimal("49.00"),
        currency="USD",
        payment_authorized=True,
        shipping_address_verified=True,
    )
    result = OrderService(ai).process(request)
    print(json.dumps(result.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()
