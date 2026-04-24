import pytest
from fastapi.testclient import TestClient


class TestViews:
    def test_create_view(self, client: TestClient):
        resp = client.post(
            "/api/v1/views",
            json={
                "name": "internal",
                "match_clients": "10.0.0.0/8",
                "recursion": True,
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "internal"
        assert data["match_clients"] == "10.0.0.0/8"
        assert data["recursion"] is True

    def test_create_duplicate_view(self, client: TestClient):
        client.post("/api/v1/views", json={"name": "dup", "match_clients": "any"})
        resp = client.post("/api/v1/views", json={"name": "dup", "match_clients": "any"})
        assert resp.status_code == 409

    def test_list_views(self, client: TestClient):
        client.post("/api/v1/views", json={"name": "v1", "match_clients": "any"})
        client.post("/api/v1/views", json={"name": "v2", "match_clients": "none"})
        resp = client.get("/api/v1/views")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        assert data[0]["name"] == "v1"

    def test_list_views_pagination(self, client: TestClient):
        for i in range(5):
            client.post("/api/v1/views", json={"name": f"pv{i}", "match_clients": "any"})
        resp = client.get("/api/v1/views?limit=2&offset=1")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2

    def test_get_view(self, client: TestClient):
        created = client.post("/api/v1/views", json={"name": "target", "match_clients": "any"}).json()
        resp = client.get(f"/api/v1/views/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "target"

    def test_get_view_404(self, client: TestClient):
        resp = client.get("/api/v1/views/nonexistent")
        assert resp.status_code == 404

    def test_update_view(self, client: TestClient):
        created = client.post("/api/v1/views", json={"name": "old", "match_clients": "any"}).json()
        resp = client.put(f"/api/v1/views/{created['id']}", json={"name": "new", "match_clients": "none"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "new"
        assert data["match_clients"] == "none"

    def test_update_view_404(self, client: TestClient):
        resp = client.put("/api/v1/views/nonexistent", json={"name": "x"})
        assert resp.status_code == 404

    def test_delete_view(self, client: TestClient):
        created = client.post("/api/v1/views", json={"name": "delme", "match_clients": "any"}).json()
        resp = client.delete(f"/api/v1/views/{created['id']}")
        assert resp.status_code == 204
        resp2 = client.get(f"/api/v1/views/{created['id']}")
        assert resp2.status_code == 404


class TestZones:
    @pytest.fixture
    def view(self, client: TestClient) -> str:
        return client.post(
            "/api/v1/views",
            json={
                "name": "zone-test-view",
                "match_clients": "any",
            },
        ).json()["id"]

    def test_create_zone(self, client: TestClient, view: str):
        resp = client.post(
            f"/api/v1/views/{view}/zones",
            json={
                "name": "example.com",
                "type": "master",
                "soa_params": {
                    "primary_ns": "ns1.example.com",
                    "admin_email": "admin@example.com",
                    "serial": 2025010101,
                },
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "example.com"
        assert data["type"] == "master"

    def test_list_zones(self, client: TestClient, view: str):
        client.post(f"/api/v1/views/{view}/zones", json={"name": "z1.com"})
        client.post(f"/api/v1/views/{view}/zones", json={"name": "z2.com"})
        resp = client.get(f"/api/v1/views/{view}/zones")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_get_zone_404(self, client: TestClient, view: str):
        resp = client.get(f"/api/v1/views/{view}/zones/nonexistent")
        assert resp.status_code == 404

    def test_update_zone(self, client: TestClient, view: str):
        created = client.post(f"/api/v1/views/{view}/zones", json={"name": "old-zone.com"}).json()
        resp = client.put(f"/api/v1/views/{view}/zones/{created['id']}", json={"name": "new-zone.com"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "new-zone.com"

    def test_delete_zone(self, client: TestClient, view: str):
        created = client.post(f"/api/v1/views/{view}/zones", json={"name": "del-zone.com"}).json()
        resp = client.delete(f"/api/v1/views/{view}/zones/{created['id']}")
        assert resp.status_code == 204


class TestSOA:
    @pytest.fixture
    def zone_id(self, client: TestClient) -> str:
        view = client.post("/api/v1/views", json={"name": "soa-view", "match_clients": "any"}).json()
        return client.post(
            f"/api/v1/views/{view['id']}/zones",
            json={
                "name": "soa-test.com",
                "soa_params": {"primary_ns": "ns1.", "admin_email": "admin@soa-test.com"},
            },
        ).json()["id"]

    def test_get_soa(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        resp = client.get(f"/api/v1/views/{view}/zones/{zone_id}/soa")
        assert resp.status_code == 200
        data = resp.json()
        assert data["primary_ns"] == "ns1."
        assert "serial" in data

    def test_update_soa(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        resp = client.put(
            f"/api/v1/views/{view}/zones/{zone_id}/soa",
            json={
                "refresh": 7200,
                "minimum_ttl": 43200,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["refresh"] == 7200
        assert data["minimum_ttl"] == 43200

    def test_get_soa_404_nonexistent_zone(self, client: TestClient):
        view = client.post("/api/v1/views", json={"name": "soa-404-test", "match_clients": "any"}).json()["id"]
        resp = client.get(f"/api/v1/views/{view}/zones/nonexistent/soa")
        assert resp.status_code == 404


class TestRecords:
    @pytest.fixture
    def zone_id(self, client: TestClient) -> str:
        view = client.post("/api/v1/views", json={"name": "record-view", "match_clients": "any"}).json()
        return client.post(
            f"/api/v1/views/{view['id']}/zones",
            json={
                "name": "rec-test.com",
            },
        ).json()["id"]

    def test_create_a_record(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        resp = client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "www",
                "type": "A",
                "ttl": 300,
                "target": "192.168.1.1",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "www"
        assert data["type"] == "A"
        assert data["target"] == "192.168.1.1"

    def test_create_cname_record(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        resp = client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "cdn",
                "type": "CNAME",
                "ttl": 3600,
                "target": "origin.example.com.",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "cdn"
        assert data["type"] == "CNAME"
        assert data["target"] == "origin.example.com."

    def test_create_record_invalid_type(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        resp = client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "x",
                "type": "INVALID",
                "target": "test",
            },
        )
        assert resp.status_code == 400

    def test_create_record_invalid_a(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        resp = client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "x",
                "type": "A",
                "target": "not-an-ip",
            },
        )
        assert resp.status_code == 400

    def test_list_records(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "r1",
                "type": "A",
                "target": "10.0.0.1",
            },
        )
        client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "r2",
                "type": "CNAME",
                "target": "c.example.com.",
            },
        )
        resp = client.get(f"/api/v1/views/{view}/zones/{zone_id}/records")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_list_records_filter_by_type(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "a1",
                "type": "A",
                "target": "10.0.0.1",
            },
        )
        client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "c1",
                "type": "CNAME",
                "target": "c.example.com.",
            },
        )
        resp = client.get(f"/api/v1/views/{view}/zones/{zone_id}/records?type=A")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["type"] == "A"

    def test_get_record(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        created = client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "getme",
                "type": "A",
                "target": "10.0.0.1",
            },
        ).json()
        resp = client.get(f"/api/v1/views/{view}/zones/{zone_id}/records/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "getme"

    def test_get_record_404(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        resp = client.get(f"/api/v1/views/{view}/zones/{zone_id}/records/nonexistent")
        assert resp.status_code == 404

    def test_update_record(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        created = client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "update-me",
                "type": "A",
                "target": "10.0.0.1",
            },
        ).json()
        resp = client.put(
            f"/api/v1/views/{view}/zones/{zone_id}/records/{created['id']}",
            json={
                "target": "10.0.0.2",
            },
        )
        assert resp.status_code == 200
        assert resp.json()["target"] == "10.0.0.2"

    def test_delete_record(self, client: TestClient, zone_id: str):
        view = client.get("/api/v1/views").json()[0]["id"]
        created = client.post(
            f"/api/v1/views/{view}/zones/{zone_id}/records",
            json={
                "name": "del-me",
                "type": "A",
                "target": "10.0.0.1",
            },
        ).json()
        resp = client.delete(f"/api/v1/views/{view}/zones/{zone_id}/records/{created['id']}")
        assert resp.status_code == 204


class TestHealth:
    def test_health_check(self, client: TestClient):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "time" in data
        assert "db" in data


class TestAuth:
    def test_no_auth_without_enforcement(self, client: TestClient):
        resp = client.post("/api/v1/views", json={"name": "public-view", "match_clients": "any"})
        assert resp.status_code == 201

    def test_admin_access(self, client_with_auth: TestClient):
        resp = client_with_auth.post(
            "/api/v1/views",
            json={"name": "admin-view", "match_clients": "any"},
            headers={"Authorization": "Bearer admin-secret-key"},
        )
        assert resp.status_code == 201

    def test_reader_access(self, client_with_auth: TestClient):
        resp = client_with_auth.get(
            "/api/v1/views",
            headers={"Authorization": "Bearer read-secret-key"},
        )
        assert resp.status_code == 200

    def test_unauthorized_no_header(self, client_with_auth: TestClient):
        resp = client_with_auth.get("/api/v1/views")
        assert resp.status_code == 401

    def test_unauthorized_invalid_key(self, client_with_auth: TestClient):
        resp = client_with_auth.get(
            "/api/v1/views",
            headers={"Authorization": "Bearer wrong-key"},
        )
        assert resp.status_code == 403
