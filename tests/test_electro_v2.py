from fastapi.testclient import TestClient
from mock_billers.server import app

def test_v2_unsigned_request_is_refused():
    with TestClient(app) as client:
        assert client.post("/electro/v2/inquiry",json={"meter_id":"123"}).status_code==401
