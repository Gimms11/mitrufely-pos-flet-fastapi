"""App shell: sidebar + topbar + content host."""
from app.shell.app_shell import AppShell
from app.shell.sections import (SECTIONS, SECTION_GROUPS, sections_for_role,
                                build_section_view, DASHBOARD, POS, CAJA, PRODUCTOS,
                                CATEGORIAS, CLIENTES, INVENTARIO, PUNTOS, REPORTES,
                                USUARIOS, LOGS)
