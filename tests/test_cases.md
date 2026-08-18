# Kịch bản kiểm thử (Test Cases)

> Server chạy tại `http://127.0.0.1:8000` (uvicorn app.main:app --reload)

## 1. Test Phân quyền (RBAC)

### 1.1. STAFF gọi `/api/v1/system/settings` → phải nhận 403

```bash
curl -i -X GET http://127.0.0.1:8000/api/v1/system/settings \
  -H "X-User-Role: STAFF"
```

**Kết quả mong đợi / thực tế:**
```
HTTP/1.1 403 Forbidden
content-type: application/json

{"error":"Permission Denied"}
```

### 1.2. ADMIN gọi `/api/v1/system/settings` → phải nhận 200 OK

```bash
curl -i -X GET http://127.0.0.1:8000/api/v1/system/settings \
  -H "X-User-Role: ADMIN"
```

**Kết quả mong đợi / thực tế:**
```
HTTP/1.1 200 OK
content-type: application/json

{
  "message": "Truy cập thành công vào cấu hình hệ thống",
  "requested_by_role": "ADMIN",
  "system_config": {
    "max_login_attempts": 5,
    "session_timeout_minutes": 30,
    "maintenance_mode": false
  }
}
```

### 1.3. HR gọi `/api/v1/salary/modify` → 200 OK, STAFF gọi cùng route → 403

```bash
curl -i http://127.0.0.1:8000/api/v1/salary/modify -H "X-User-Role: HR"     # -> 200
curl -i http://127.0.0.1:8000/api/v1/salary/modify -H "X-User-Role: STAFF"  # -> 403
```

### 1.4. Cả 3 role gọi `/api/v1/profile` → đều 200 OK

```bash
curl -i http://127.0.0.1:8000/api/v1/profile -H "X-User-Role: ADMIN"  # -> 200
curl -i http://127.0.0.1:8000/api/v1/profile -H "X-User-Role: HR"     # -> 200
curl -i http://127.0.0.1:8000/api/v1/profile -H "X-User-Role: STAFF"  # -> 200
```

### 1.5. Không gửi header `X-User-Role` → 403

```bash
curl -i http://127.0.0.1:8000/api/v1/system/settings
# -> 403 {"error":"Permission Denied"}
```

### 1.6. Gửi role không tồn tại (ví dụ HACKER) → 403

```bash
curl -i http://127.0.0.1:8000/api/v1/profile -H "X-User-Role: HACKER"
# -> 403 {"error":"Permission Denied"}
```

---

## 2. Test CORS

### 2.1. Request từ domain hợp lệ `https://internal.megamart.com`

```bash
curl -i http://127.0.0.1:8000/api/v1/profile \
  -H "X-User-Role: ADMIN" \
  -H "Origin: https://internal.megamart.com"
```

**Kết quả mong đợi:** Response có header
```
access-control-allow-origin: https://internal.megamart.com
```

### 2.2. Request từ domain giả mạo `https://evil-attacker.xyz`

```bash
curl -i http://127.0.0.1:8000/api/v1/profile \
  -H "X-User-Role: ADMIN" \
  -H "Origin: https://evil-attacker.xyz"
```

**Kết quả mong đợi:** Response **KHÔNG** có header `access-control-allow-origin`.
Trình duyệt của nạn nhân sẽ tự động chặn JavaScript trên trang
`evil-attacker.xyz` đọc dữ liệu response, dù request vẫn tới được server
(đây là cơ chế bảo vệ ở phía trình duyệt, không phải server từ chối request).

### 2.3. Preflight (OPTIONS) từ domain giả mạo

```bash
curl -i -X OPTIONS http://127.0.0.1:8000/api/v1/profile \
  -H "Origin: https://evil-attacker.xyz" \
  -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: X-User-Role"
```

**Kết quả mong đợi:** `400 Bad Request` (Starlette CORSMiddleware từ chối
preflight vì Origin không nằm trong whitelist), không có header
`access-control-allow-origin`.

### 2.4. Preflight (OPTIONS) từ domain hợp lệ

```bash
curl -i -X OPTIONS http://127.0.0.1:8000/api/v1/profile \
  -H "Origin: https://internal.megamart.com" \
  -H "Access-Control-Request-Method: GET" \
  -H "Access-Control-Request-Headers: X-User-Role"
```

**Kết quả mong đợi:** `200 OK` kèm `access-control-allow-origin:
https://internal.megamart.com`.

---

## 3. Log chạy test tự động (pytest)

Toàn bộ 11 test case trên đã được viết lại thành test tự động tại
`tests/test_rbac_cors.py`. Kết quả chạy thực tế (log gốc) nằm trong file
`tests/test_run_output.log`, tóm tắt:

```
tests/test_rbac_cors.py::test_staff_bi_chan_o_system_settings PASSED
tests/test_rbac_cors.py::test_admin_duoc_phep_o_system_settings PASSED
tests/test_rbac_cors.py::test_hr_duoc_phep_o_salary_modify PASSED
tests/test_rbac_cors.py::test_staff_bi_chan_o_salary_modify PASSED
tests/test_rbac_cors.py::test_ca_ba_role_duoc_phep_o_profile PASSED
tests/test_rbac_cors.py::test_thieu_header_role_bi_chan PASSED
tests/test_rbac_cors.py::test_role_khong_hop_le_bi_chan PASSED
tests/test_rbac_cors.py::test_cors_tu_domain_hop_le_duoc_chap_nhan PASSED
tests/test_rbac_cors.py::test_cors_tu_domain_gia_mao_bi_tu_choi PASSED
tests/test_rbac_cors.py::test_cors_preflight_domain_gia_mao_bi_tu_choi PASSED
tests/test_rbac_cors.py::test_cors_preflight_domain_hop_le_duoc_chap_nhan PASSED

============================== 11 passed in 0.36s ==============================
```

Chạy lại bằng: `pytest tests/ -v -s`
