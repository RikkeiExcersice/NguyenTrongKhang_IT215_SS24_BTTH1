"""
Test cases tự động cho:
  - RBAC Middleware (Phần 4 - Test Phân quyền)
  - CORS Policy (Phần 4 - Test CORS)

Chạy:
    pytest tests/ -v -s
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

OFFICIAL_ORIGIN = "https://internal.megamart.com"
EVIL_ORIGIN = "https://evil-attacker.xyz"


# ---------------------------------------------------------------------------
# TEST PHÂN QUYỀN (RBAC)
# ---------------------------------------------------------------------------

def test_staff_bi_chan_o_system_settings():
    """STAFF gọi /api/v1/system/settings -> phải bị 403 Permission Denied"""
    res = client.get(
        "/api/v1/system/settings",
        headers={"X-User-Role": "STAFF"},
    )
    print(f"\n[TEST] STAFF -> /system/settings => {res.status_code} | {res.json()}")
    assert res.status_code == 403
    assert res.json() == {"error": "Permission Denied"}


def test_admin_duoc_phep_o_system_settings():
    """ADMIN gọi /api/v1/system/settings -> phải 200 OK"""
    res = client.get(
        "/api/v1/system/settings",
        headers={"X-User-Role": "ADMIN"},
    )
    print(f"[TEST] ADMIN -> /system/settings => {res.status_code} | {res.json()}")
    assert res.status_code == 200
    assert res.json()["requested_by_role"] == "ADMIN"


def test_hr_duoc_phep_o_salary_modify():
    """HR gọi /api/v1/salary/modify -> phải 200 OK"""
    res = client.get(
        "/api/v1/salary/modify",
        headers={"X-User-Role": "HR"},
    )
    print(f"[TEST] HR -> /salary/modify => {res.status_code}")
    assert res.status_code == 200


def test_staff_bi_chan_o_salary_modify():
    """STAFF gọi /api/v1/salary/modify -> phải 403"""
    res = client.get(
        "/api/v1/salary/modify",
        headers={"X-User-Role": "STAFF"},
    )
    print(f"[TEST] STAFF -> /salary/modify => {res.status_code} | {res.json()}")
    assert res.status_code == 403


def test_ca_ba_role_duoc_phep_o_profile():
    """ADMIN, HR, STAFF đều được phép gọi /api/v1/profile"""
    for role in ["ADMIN", "HR", "STAFF"]:
        res = client.get("/api/v1/profile", headers={"X-User-Role": role})
        print(f"[TEST] {role} -> /profile => {res.status_code}")
        assert res.status_code == 200


def test_thieu_header_role_bi_chan():
    """Không gửi header X-User-Role -> phải 403"""
    res = client.get("/api/v1/system/settings")
    print(f"[TEST] (no header) -> /system/settings => {res.status_code} | {res.json()}")
    assert res.status_code == 403
    assert res.json() == {"error": "Permission Denied"}


def test_role_khong_hop_le_bi_chan():
    """Gửi role không tồn tại trong hệ thống (vd HACKER) -> phải 403"""
    res = client.get(
        "/api/v1/profile",
        headers={"X-User-Role": "HACKER"},
    )
    print(f"[TEST] HACKER -> /profile => {res.status_code} | {res.json()}")
    assert res.status_code == 403


# ---------------------------------------------------------------------------
# TEST CORS
# ---------------------------------------------------------------------------

def test_cors_tu_domain_hop_le_duoc_chap_nhan():
    """Request từ domain chính thức internal.megamart.com -> có header CORS hợp lệ"""
    res = client.get(
        "/api/v1/profile",
        headers={"X-User-Role": "ADMIN", "Origin": OFFICIAL_ORIGIN},
    )
    print(
        f"\n[CORS TEST] Origin={OFFICIAL_ORIGIN} "
        f"=> status={res.status_code} "
        f"Access-Control-Allow-Origin={res.headers.get('access-control-allow-origin')}"
    )
    assert res.headers.get("access-control-allow-origin") == OFFICIAL_ORIGIN


def test_cors_tu_domain_gia_mao_bi_tu_choi():
    """Request từ domain giả mạo evil-attacker.xyz -> KHÔNG có header CORS hợp lệ"""
    res = client.get(
        "/api/v1/profile",
        headers={"X-User-Role": "ADMIN", "Origin": EVIL_ORIGIN},
    )
    print(
        f"[CORS TEST] Origin={EVIL_ORIGIN} "
        f"=> status={res.status_code} "
        f"Access-Control-Allow-Origin={res.headers.get('access-control-allow-origin')}"
    )
    # Backend vẫn xử lý request (vì đây không phải preflight), nhưng KHÔNG trả
    # header Access-Control-Allow-Origin cho origin lạ -> trình duyệt của nạn
    # nhân sẽ tự chặn, JS trên trang evil-attacker.xyz không đọc được response.
    assert res.headers.get("access-control-allow-origin") is None


def test_cors_preflight_domain_gia_mao_bi_tu_choi():
    """Preflight OPTIONS từ domain giả mạo -> bị từ chối (không có ACAO header)"""
    res = client.options(
        "/api/v1/profile",
        headers={
            "Origin": EVIL_ORIGIN,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-User-Role",
        },
    )
    print(
        f"[CORS TEST] Preflight Origin={EVIL_ORIGIN} "
        f"=> status={res.status_code} "
        f"Access-Control-Allow-Origin={res.headers.get('access-control-allow-origin')}"
    )
    assert res.headers.get("access-control-allow-origin") is None


def test_cors_preflight_domain_hop_le_duoc_chap_nhan():
    """Preflight OPTIONS từ domain chính thức -> được chấp nhận"""
    res = client.options(
        "/api/v1/profile",
        headers={
            "Origin": OFFICIAL_ORIGIN,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-User-Role",
        },
    )
    print(
        f"[CORS TEST] Preflight Origin={OFFICIAL_ORIGIN} "
        f"=> status={res.status_code} "
        f"Access-Control-Allow-Origin={res.headers.get('access-control-allow-origin')}"
    )
    assert res.status_code == 200
    assert res.headers.get("access-control-allow-origin") == OFFICIAL_ORIGIN
