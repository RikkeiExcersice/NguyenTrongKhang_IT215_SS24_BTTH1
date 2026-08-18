"""
Custom Middleware kiểm tra phân quyền (RBAC) tập trung.

Mọi request đi qua đây TRƯỚC KHI vào tới Controller (endpoint).
Middleware sẽ:
  1. Kiểm tra path hiện tại có nằm trong danh sách route cần bảo vệ không.
  2. Nếu có, bóc tách vai trò người dùng từ Header "X-User-Role".
  3. So khớp vai trò với quyền hạn yêu cầu của endpoint đó.
  4. Hợp lệ -> cho request đi tiếp (call_next).
     Không hợp lệ / thiếu header / role không tồn tại -> chặn ngay,
     trả về 403 Forbidden kèm JSON {"error": "Permission Denied"}.
"""

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.roles import Role, get_required_roles

logger = logging.getLogger("rbac_middleware")

ROLE_HEADER = "X-User-Role"


class RBACMiddleware(BaseHTTPMiddleware):
    """
    Request-Response Pipeline:
    Client -> [RBACMiddleware] -> Router -> Endpoint -> Response -> Client

    Middleware này can thiệp ở giai đoạn Request, chặn đứng những request
    không đủ quyền hạn TRƯỚC KHI chúng chạm tới logic nghiệp vụ trong Controller.
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        required_roles = get_required_roles(path)

        # Route không nằm trong danh sách cần bảo vệ -> cho qua bình thường
        if required_roles is None:
            return await call_next(request)

        raw_role = request.headers.get(ROLE_HEADER)

        # Thiếu header vai trò
        if not raw_role:
            logger.warning(
                "RBAC BLOCK | path=%s | reason=missing_role_header", path
            )
            return JSONResponse(
                status_code=403,
                content={"error": "Permission Denied"},
            )

        # Role không hợp lệ (không nằm trong enum Role)
        try:
            user_role = Role(raw_role.upper())
        except ValueError:
            logger.warning(
                "RBAC BLOCK | path=%s | reason=invalid_role_value | value=%s",
                path,
                raw_role,
            )
            return JSONResponse(
                status_code=403,
                content={"error": "Permission Denied"},
            )

        # Role hợp lệ nhưng không đủ quyền truy cập endpoint này
        if user_role not in required_roles:
            logger.warning(
                "RBAC BLOCK | path=%s | role=%s | required=%s",
                path,
                user_role.value,
                [r.value for r in required_roles],
            )
            return JSONResponse(
                status_code=403,
                content={"error": "Permission Denied"},
            )

        # Hợp lệ -> gắn role vào request.state để endpoint có thể dùng lại
        # (tránh phải parse header thêm lần nữa trong Controller)
        request.state.user_role = user_role
        logger.info(
            "RBAC ALLOW | path=%s | role=%s", path, user_role.value
        )
        return await call_next(request)
