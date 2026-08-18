"""
Định nghĩa hệ thống Role (RBAC) và bảng ánh xạ quyền hạn theo route.
"""

from enum import Enum


class Role(str, Enum):
    ADMIN = "ADMIN"
    HR = "HR"
    STAFF = "STAFF"


# Bảng ánh xạ: mỗi route được bảo vệ -> tập hợp các role được phép truy cập.
# Middleware sẽ dựa vào bảng này để kiểm tra request.url.path trước khi
# cho request đi tiếp vào Controller (endpoint handler).
ROUTE_PERMISSIONS: dict[str, set[Role]] = {
    "/api/v1/salary/modify": {Role.ADMIN, Role.HR},
    "/api/v1/system/settings": {Role.ADMIN},
    "/api/v1/profile": {Role.ADMIN, Role.HR, Role.STAFF},
}


def get_required_roles(path: str) -> set[Role] | None:
    """
    Trả về tập role được phép truy cập path này.
    Trả về None nếu path không nằm trong danh sách được bảo vệ
    (middleware sẽ cho qua, để FastAPI tự xử lý 404 nếu route không tồn tại).
    """
    return ROUTE_PERMISSIONS.get(path)
