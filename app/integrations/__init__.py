"""Integration registry / Factory. Adding adapters does not modify payment logic."""
from app.integrations.electroco import ElectroCo
from app.integrations.aquaco import AquaCo
from app.integrations.topupnet import TopUpNet

class Factory:
    def __init__(self, transport=None):
        self.adapters = {"electroco": ElectroCo, "aquaco": AquaCo, "topupnet": TopUpNet}
        self.transport = transport
    def register(self, key, adapter):
        self.adapters[key] = adapter
    def get(self, key, timeout=10):
        if key not in self.adapters:
            raise ValueError(f"No adapter registered for {key}")
        return self.adapters[key](transport=self.transport, timeout=timeout)
