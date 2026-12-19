"""Integration registry / Factory. Adding adapters does not modify payment logic."""
from threading import Lock
from app.integrations.electroco import ElectroCo
from app.integrations.aquaco import AquaCo
from app.integrations.topupnet import TopUpNet

class Factory:
    def __init__(self, transport=None):
        self.adapters = {"electroco": ElectroCo, "aquaco": AquaCo, "topupnet": TopUpNet}
        self.transport = transport
        self.instances = {}
        self.lock = Lock()
    def register(self, key, adapter):
        with self.lock:
            self.adapters[key] = adapter
            for entry in list(self.instances):
                if entry[0] == key:
                    old = self.instances.pop(entry)
                    if hasattr(old, "close"):
                        old.close()
    def get(self, key, timeout=10):
        with self.lock:
            if key not in self.adapters:
                raise ValueError(f"No adapter registered for {key}")
            cache_key = (key, timeout)
            if cache_key not in self.instances:
                self.instances[cache_key] = self.adapters[key](transport=self.transport, timeout=timeout)
            return self.instances[cache_key]
    def close(self):
        with self.lock:
            for adapter in self.instances.values():
                if hasattr(adapter, "close"):
                    adapter.close()
            self.instances.clear()
