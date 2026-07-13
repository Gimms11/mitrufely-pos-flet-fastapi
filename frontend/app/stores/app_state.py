from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AppState:
    token: Optional[str] = None
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    user_role: Optional[str] = None
    turno_abierto: bool = False
    turno_id: Optional[int] = None
    current_section: str = "Dashboard"

    @property
    def is_authenticated(self) -> bool:
        return self.token is not None

    def clear(self):
        self.token = None
        self.user_id = None
        self.user_name = None
        self.user_role = None
        self.turno_abierto = False
        self.turno_id = None
        self.current_section = "Dashboard"


app_state = AppState()
