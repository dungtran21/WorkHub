class DomainError(Exception):
    """Lỗi nghiệp vụ chung."""


class NotFoundError(DomainError):
    """Không tìm thấy đối tượng."""


class ValidationError(DomainError):
    """Dữ liệu đầu vào không hợp lệ."""

    def __init__(self, detail):
        self.detail = detail
        super().__init__(str(detail))
