"""
Json round trip

Reads an order from a JSON text, adds an item through POOP messages and
writes it back, then reads a broken text and reports it rather than crash.

Smalltalk (Pharo, NeoJSON):
    | order |
    order := NeoJSONReader fromString: '{"customer": "ana", "items": []}'.
    (order at: 'items') add: (Dictionary new at: 'sku' put: 'P-1'; yourself).
    Transcript showCr: (NeoJSONWriter toString: order).

    [NeoJSONReader fromString: '{']
        on: NeoJSONParseError
        do: [:e | Transcript showCr: 'broken order'].
"""


class Orders:
    def read(self, text):
        return Json.loads(text)

    def run(self):
        order = self.read('{"customer": "ana", "items": []}')
        order.at("items").append({"sku": "P-1", "qty": 2})
        Json.dumps(order, sort_keys=True).print()

        total = order.at("items").map(lambda item: item.at("qty")).sum()
        ("Units: " + str(total)).print()

        Try(lambda: self.read("{")).except_(
            Json.JSONDecodeError, lambda e: "broken order".print()
        ).run()


Orders().run()
