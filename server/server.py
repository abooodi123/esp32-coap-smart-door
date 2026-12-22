"""CoAP server that tracks how many customers are inside and decides who may enter."""

from coapthon.resources.resource import Resource
from coapthon.server.coap import CoAP

PORT = 5683
MAX_CAPACITY = 10


class Store:
    def __init__(self, capacity):
        self.capacity = capacity
        self.inside = 0
        self.total_entrants = 0

    def enter(self):
        """Admit a customer if there is room. Returns True if admitted."""
        if self.inside >= self.capacity:
            return False
        self.inside += 1
        self.total_entrants += 1
        return True

    def leave(self):
        if self.inside > 0:
            self.inside -= 1

    def print_stats(self):
        print(f"  Total entrants: {self.total_entrants}  "
              f"Inside: {self.inside}  Free places: {self.capacity - self.inside}")


store = Store(MAX_CAPACITY)


class EntryResource(Resource):
    def __init__(self, name="EntryResource", coap_server=None):
        super().__init__(name, coap_server, visible=True, observable=False, allow_children=True)

    def render_GET(self, request):
        self.payload = "ALLOW" if store.enter() else "DENY"
        print(f"Entry request: {self.payload}")
        store.print_stats()
        return self


class ExitResource(Resource):
    def __init__(self, name="ExitResource", coap_server=None):
        super().__init__(name, coap_server, visible=True, observable=False, allow_children=True)

    def render_POST(self, request):
        store.leave()
        self.payload = "ACK"
        print("Exit recorded")
        store.print_stats()
        return self


def main():
    server = CoAP(("0.0.0.0", PORT))
    server.add_resource("entry", EntryResource())
    server.add_resource("exit", ExitResource())
    print(f"CoAP server listening on port {PORT}")
    store.print_stats()

    try:
        # A short timeout keeps replies fast; with 10 s they were visibly delayed
        server.listen(0.1)
    except KeyboardInterrupt:
        print("\nShutting down")
        server.close()


if __name__ == "__main__":
    main()
