"""Verification tests for the Kal Aana Indore (Madhya Pradesh) migration."""

from __future__ import annotations

from datetime import date

import pytest
from fastapi.testclient import TestClient

from kalaana import ask, chat, mcp_server, official, views
from kalaana.web import app

EXPECTED_IDS = {
    "rto-mp09",
    "sro-indore-dr",
    "rpo-bhopal",
    "psk-indore",
    "col-indore",
    "zp-indore",
    "imc-indore",
}


def test_official_indore_data_loads_strictly() -> None:
    data = official.load()
    assert set(data.offices) == EXPECTED_IDS
    for oid, office in data.offices.items():
        assert office.source_url.startswith("https://"), f"{oid} missing https source_url"
    # Karnataka Sakala timelines must NOT be copied into MP departments.
    for dept in ("rto", "subregistrar", "collectorate", "municipal"):
        assert data.timelines_for(dept) == [], f"{dept} should not contain unverified timelines"
    # National MEA Citizen's Charter timelines carry over for passports.
    assert len(data.timelines_for("passport")) == 5


def test_verified_official_contacts_match_indore_nic_in() -> None:
    data = official.load()
    col = data.offices["col-indore"]
    assert col.email == "dmindore@nic.in"
    assert any(p.phone.key == "+917312449111" for p in col.phones)
    assert col.pincode in ("452007", "452010")

    dr = data.offices["sro-indore-dr"]
    assert any(p.phone.key == "+917312360896" for p in dr.phones)

    zp = data.offices["zp-indore"]
    assert zp.email == "ceozpind@mp.gov.in"
    assert any(p.phone.key == "+917312363115" for p in zp.phones)

    imc = data.offices["imc-indore"]
    assert imc.email == "nn.indore@mpurban.gov.in"


def test_indore_snapshots_have_no_fabricated_serpapi_data() -> None:
    assert views.CITY == "Indore"
    assert views.office_types() == ["rto", "subregistrar", "passport", "collectorate", "municipal"]
    totals = views.totals()
    assert totals["offices"] == len(EXPECTED_IDS)
    assert totals["searches"] == 0
    assert totals["listed"] == 0
    for t in views.office_types():
        snap = views.load("Indore", t)
        assert snap["city"] == "Indore"
        assert snap["searches"] == 0


def test_indore_map_points_use_verified_bounds() -> None:
    pts = views.map_points()
    assert len(pts) == len(EXPECTED_IDS)
    by_id = {p["id"]: p for p in pts}
    # Indore offices with coordinates must lie within Indore district bounds.
    for oid in ("rto-mp09", "sro-indore-dr", "psk-indore", "col-indore"):
        lat, lng = by_id[oid]["lat"], by_id[oid]["lng"]
        assert lat is not None and 22.5 <= lat <= 23.0, f"{oid} bad lat {lat}"
        assert lng is not None and 75.6 <= lng <= 76.2, f"{oid} bad lng {lng}"
    # RPO Bhopal lies in Bhopal.
    assert 23.1 <= by_id["rpo-bhopal"]["lat"] <= 23.4
    assert 77.2 <= by_id["rpo-bhopal"]["lng"] <= 77.6
    # Offices awaiting verified coordinates stay null.
    assert by_id["zp-indore"]["lat"] is None
    assert by_id["imc-indore"]["lat"] is None


@pytest.mark.parametrize(
    "query,expected_phone",
    [
        ("Indore RTO ka phone number kya hai?", None),
        ("Collector office Indore se contact kaise karein?", "0731 244 9111"),
        ("Indore Passport Seva Kendra ka address kya hai?", None),
        ("Nagar Nigam Indore email", None),
        ("District Registrar Indore phone number", "0731 236 0896"),
        ("Zila Panchayat Indore", "0731 236 3115"),
        ("इंदौर कलेक्टर फोन नंबर", "0731 244 9111"),
    ],
)
def test_ask_indore_english_hindi_hinglish(query: str, expected_phone: str | None) -> None:
    out = ask.answer(query)
    assert out["answer"] is not None, f"No answer for {query!r}"
    phones = [p["display"] for p in out["answer"]["official"]]
    if expected_phone:
        assert expected_phone in phones, f"{expected_phone!r} missing from {phones}"
    else:
        assert phones == [], f"Expected no unverified phone for {query!r}, got {phones}"


def test_complaint_letters_english_and_hindi() -> None:
    en = views.complaint("psk-indore", "passport-reissue", "2026-09-01", "MP12345", today=date(2026, 10, 1), lang="en")
    assert en["draft"] is not None
    assert "Regional Passport Office, Bhopal" in en["draft"]["letter"]
    assert "[Official email — please confirm]" in en["draft"]["letter"]

    hi = views.complaint("psk-indore", "passport-reissue", "2026-09-01", "MP12345", today=date(2026, 10, 1), lang="hi")
    assert hi["draft"] is not None
    assert "प्रति," in hi["draft"]["letter"]
    assert "आवेदन क्रमांक: MP12345" in hi["draft"]["letter"]


def test_chat_returns_indore_cards_without_api_key() -> None:
    events = list(chat.reply([{"role": "user", "content": "Collector office Indore phone number"}]))
    assert any(e["type"] == "card" and e["card"]["kind"] == "numbers" for e in events)
    assert events[-1]["type"] == "done"


def test_api_endpoints_serve_indore_data() -> None:
    client = TestClient(app)
    r = client.get("/api/overview")
    assert r.status_code == 200
    assert r.json()["totals"]["offices"] == len(EXPECTED_IDS)
    assert len(r.json()["points"]) == len(EXPECTED_IDS)

    for oid in EXPECTED_IDS:
        assert client.get(f"/api/office/{oid}").status_code == 200
        assert client.get(f"/api/story/{oid}").status_code == 200

    for t in ("rto", "subregistrar", "passport", "collectorate", "municipal"):
        rs = client.get(f"/api/snapshot?office_type={t}")
        assert rs.status_code == 200
        assert rs.json()["city"] == "Indore"

    rc = client.get("/api/office/psk-indore/complaint?service=passport-reissue&applied=2026-09-01&lang=hi")
    assert rc.status_code == 200
    assert "प्रति," in rc.json()["draft"]["letter"]
    assert client.get("/api/method").status_code == 200


def test_mcp_tools_work_for_indore() -> None:
    assert mcp_server.CITY == "Indore"
    reach = mcp_server.how_to_reach("Collector office Indore")
    assert any(p["display"] == "0731 244 9111" for p in reach["official_contacts"]["phones"])
    assert "mpedistrict.gov.in" in reach["if_a_service_is_late"]["loksewa_portal"]
    assert "cmhelpline.mp.gov.in" in reach["if_a_service_is_late"]["state_grievance_portal"]
    assert len(mcp_server.compare_offices("collectorate")["offices"]) == 2
    assert len(mcp_server.statutory_timeline("passport")["matches"]) == 4
    assert len(mcp_server.statutory_timeline("")["matches"]) == 5
