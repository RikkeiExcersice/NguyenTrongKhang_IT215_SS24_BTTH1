"""
MegaMart ERP Backend - Demo vá lỗ hổng bảo mật:
  1. Thiếu phân quyền tập trung -> vá bằng RBACMiddleware (app/middleware.py)
  2. CORS mở toang (allow_origins=["*"]) -> vá bằng cấu hình CORS nghiêm ngặt bên dưới

Chạy server:
    uvicorn app.main:app --reload --port 8000
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.middleware import RBACMiddleware
from app.roles import Role

app = FastAPI(
    title="MegaMart ERP Backend",
    description="Demo Middleware RBAC + CORS Policy nghiêm ngặt",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# PHẦN 2: ĐĂNG KÝ MIDDLEWARE PHÂN QUYỀN (RBAC)
# ---------------------------------------------------------------------------
# Lưu ý thứ tự: Starlette chạy middleware theo kiểu chồng ngăn xếp (LIFO) -
# middleware add SAU sẽ nằm NGOÀI CÙNG và chạy TRƯỚC ở chiều request đi vào.
# Ta add RBAC TRƯỚC, CORS SAU để CORSMiddleware nằm ngoài cùng, đảm bảo:
#   - CORS preflight (OPTIONS) luôn được CORSMiddleware xử lý trước tiên,
#     không bị RBAC chặn nhầm (preflight không mang header X-User-Role).
#   - Với request thật sự (GET/POST), RBAC vẫn chạy trước khi chạm Controller.
app.add_middleware(RBACMiddleware)

# ---------------------------------------------------------------------------
# PHẦN 4: CẤU HÌNH CORS NGHIÊM NGẶT
# ---------------------------------------------------------------------------
# Lỗ hổng cũ: allow_origins=["*"]  -> BẤT KỲ domain nào (kể cả evil-attacker.xyz)
# cũng có thể gọi API và trình duyệt sẽ đọc được response.
#
# Vá lỗ hổng:
#   - Chỉ whitelist đúng 1 domain Frontend chính thức của công ty.
#   - Chỉ cho phép method GET, POST (không cho PUT/DELETE/PATCH bừa bãi).
#   - Chỉ cho phép đúng 2 header cần thiết: Content-Type, X-User-Role.
#   - Không dùng dấu "*" ở bất kỳ tham số nào.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://internal.megamart.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-User-Role"],
)


# ---------------------------------------------------------------------------
# PHẦN 1: DỮ LIỆU GIẢ LẬP (hardcode theo yêu cầu đề bài)
# ---------------------------------------------------------------------------
FAKE_DB = {
    "employees": [
        {"id": 1, "name": "Nguyen Van A", "role": Role.STAFF, "salary": 8_000_000},
        {"id": 2, "name": "Tran Thi B", "role": Role.HR, "salary": 15_000_000},
        {"id": 3, "name": "Le Van C", "role": Role.ADMIN, "salary": 30_000_000},
    ],
    "system_config": {
        "max_login_attempts": 5,
        "session_timeout_minutes": 30,
        "maintenance_mode": False,
    },
}


# ---------------------------------------------------------------------------
# PHẦN 3: CÁC API ENDPOINT THỬ NGHIỆM
# ---------------------------------------------------------------------------

@app.get("/api/v1/salary/modify")
async def salary_modify(request: Request):
    """Chỉ ADMIN và HR được truy cập."""
    role: Role = request.state.user_role
    return {
        "message": "Truy cập thành công vào module quản lý lương",
        "requested_by_role": role.value,
        "employees": FAKE_DB["employees"],
    }


@app.get("/api/v1/system/settings")
async def system_settings(request: Request):
    """Chỉ duy nhất ADMIN được truy cập."""
    role: Role = request.state.user_role
    return {
        "message": "Truy cập thành công vào cấu hình hệ thống",
        "requested_by_role": role.value,
        "system_config": FAKE_DB["system_config"],
    }


@app.get("/api/v1/profile")
async def profile(request: Request):
    """Cả ADMIN, HR, STAFF đều truy cập được."""
    role: Role = request.state.user_role
    return {
        "message": "Truy cập thành công vào thông tin cá nhân",
        "requested_by_role": role.value,
    }


@app.get("/")
async def root():
    return {
        "service": "MegaMart ERP Backend",
        "status": "running",
        "docs": "/docs",
    }
