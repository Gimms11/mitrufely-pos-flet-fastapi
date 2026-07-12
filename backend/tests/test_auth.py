import pytest
from sqlalchemy import select
from app.models.usuarios import Usuario
from app.models.roles import Rol
from app.core.security import hash_password


@pytest.mark.asyncio
async def test_create_roles(db):
    from app.models.roles import Rol

    roles_data = ["admin", "cajero", "almacen"]
    for name in roles_data:
        rol = Rol(nombre=name)
        db.add(rol)
    await db.flush()

    result = await db.execute(select(Rol))
    roles = result.scalars().all()
    assert len(roles) == 3
    assert {r.nombre for r in roles} == set(roles_data)


@pytest.mark.asyncio
async def test_create_admin_user(db):
    from app.models.roles import Rol

    rol = Rol(nombre="admin")
    db.add(rol)
    await db.flush()

    admin = Usuario(
        id_rol=rol.id_rol,
        nombres="Admin",
        apellidos="Sistema",
        email="admin@mitrufely.pe",
        password_hash=hash_password("admin123"),
        estado=True,
    )
    db.add(admin)
    await db.flush()

    result = await db.execute(
        select(Usuario).where(Usuario.email == "admin@mitrufely.pe")
    )
    user = result.scalar_one_or_none()
    assert user is not None
    assert user.nombres == "Admin"
    assert user.estado is True


@pytest.mark.asyncio
async def test_login_flow(db):
    from app.models.roles import Rol
    from app.core.security import (
        verify_password,
        create_access_token,
        decode_access_token,
    )

    rol = Rol(nombre="cajero")
    db.add(rol)
    await db.flush()

    password = "test123"
    user = Usuario(
        id_rol=rol.id_rol,
        nombres="Test",
        apellidos="Cajero",
        email="test@mitrufely.pe",
        password_hash=hash_password(password),
        estado=True,
    )
    db.add(user)
    await db.flush()

    assert verify_password(password, user.password_hash) is True
    assert verify_password("wrong", user.password_hash) is False

    token = create_access_token({"sub": str(user.id_usuario), "rol": "cajero"})
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == str(user.id_usuario)
    assert payload["rol"] == "cajero"

    invalid = decode_access_token("invalid.token.here")
    assert invalid is None
