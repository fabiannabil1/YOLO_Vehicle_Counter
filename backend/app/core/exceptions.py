class AppError(RuntimeError):
    pass


class NotFoundError(AppError):
    pass


class ValidationError(AppError):
    pass
