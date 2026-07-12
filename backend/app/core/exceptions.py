class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, entity: str, identifier):
        super().__init__(
            f"{entity} con identificador '{identifier}' no encontrado", status_code=404
        )


class BusinessError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class AuthError(AppError):
    def __init__(self, message: str = "Credenciales inválidas"):
        super().__init__(message, status_code=401)


class ForbiddenError(AppError):
    def __init__(self, message: str = "No tiene permisos para realizar esta acción"):
        super().__init__(message, status_code=403)
