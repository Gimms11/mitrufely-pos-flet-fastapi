from datetime import date
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.caja import (
    TurnoAbrirRequest,
    TurnoCerrarRequest,
    TurnoResponse,
    MovimientoCajaCreate,
    MovimientoCajaResponse,
    TurnoListResponse,
    CajaResponse,
    CajaCreate,
)
from app.services import caja_service
from app.utils.serials import enum_val

router = APIRouter()


def _to_turno_response(t) -> TurnoResponse:
    return TurnoResponse(
        id_turno=t.id_turno,
        id_caja=t.id_caja,
        caja=t.caja.nombre if t.caja else None,
        id_usuario=t.id_usuario,
        usuario=f"{t.usuario.nombres} {t.usuario.apellidos}" if t.usuario else None,
        fecha_apertura=t.fecha_apertura,
        fecha_cierre=t.fecha_cierre,
        saldo_inicial=t.saldo_inicial,
        saldo_final_real=t.saldo_final_real,
        total_ingresos=getattr(t, "total_ingresos", None),
        total_egresos=getattr(t, "total_egresos", None),
        saldo_esperado=getattr(t, "saldo_esperado", None),
        diferencia=getattr(t, "diferencia", None),
        estado=enum_val(t.estado),
    )


def _to_movimiento_response(m) -> MovimientoCajaResponse:
    return MovimientoCajaResponse(
        id_movimiento_caja=m.id_movimiento_caja,
        id_turno=m.id_turno,
        tipo=enum_val(m.tipo),
        monto=m.monto,
        descripcion=m.descripcion,
        fecha=m.fecha,
    )


@router.post("/abrir", response_model=TurnoResponse, status_code=201)
async def abrir_turno(
    data: TurnoAbrirRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    ip_origen = request.client.host if request.client else None
    t = await caja_service.abrir_turno(db, data, current_user.id_usuario, ip_origen)
    return _to_turno_response(t)


@router.put("/cerrar", response_model=TurnoResponse)
async def cerrar_turno(
    data: TurnoCerrarRequest,
    request: Request,
    id_turno: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    ip_origen = request.client.host if request.client else None
    if id_turno is not None and current_user.rol.nombre != "admin":
        from app.core.exceptions import ForbiddenError
        raise ForbiddenError("Solo administradores pueden cerrar turnos ajenos")

    t = await caja_service.cerrar_turno(
        db, data, current_user.id_usuario, ip_origen, id_turno_a_cerrar=id_turno
    )
    return _to_turno_response(t)


@router.get("/turno-actual", response_model=TurnoResponse)
async def obtener_turno_actual(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    t = await caja_service.obtener_turno_actual(db, current_user.id_usuario)
    if not t:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("Turno", "activo")
    return _to_turno_response(t)


@router.get("/turnos", response_model=TurnoListResponse)
async def listar_turnos(
    id_usuario: int | None = Query(None),
    estado: str | None = Query(None),
    fecha: str | None = Query(None),
    pagina: int = Query(1, ge=1),
    limite: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    turnos, total = await caja_service.listar_turnos(
        db,
        id_usuario,
        estado,
        fecha,
        pagina,
        limite,
        current_user_id=current_user.id_usuario,
        current_user_rol=current_user.rol.nombre,
    )
    return TurnoListResponse(
        items=[_to_turno_response(t) for t in turnos],
        total=total,
        pagina=pagina,
        limite=limite,
    )


@router.get("/movimientos", response_model=list[MovimientoCajaResponse])
async def listar_movimientos_turno(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    t = await caja_service.obtener_turno_actual(db, current_user.id_usuario)
    if not t:
        from app.core.exceptions import BusinessError

        raise BusinessError("No hay turno abierto")
    movimientos = await caja_service.listar_movimientos_turno(db, t.id_turno)
    return [_to_movimiento_response(m) for m in movimientos]


@router.post("/movimientos", response_model=MovimientoCajaResponse, status_code=201)
async def registrar_movimiento_manual(
    data: MovimientoCajaCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    m = await caja_service.registrar_movimiento_manual(
        db, current_user.id_usuario, data.tipo, data.monto, data.descripcion
    )
    return _to_movimiento_response(m)


@router.get("/", response_model=list[CajaResponse])
async def listar_cajas(
    solo_activas: bool = Query(True),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    from sqlalchemy import select
    from app.models.cajas import Caja
    stmt = select(Caja)
    if solo_activas:
        stmt = stmt.where(Caja.estado == True)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/", response_model=CajaResponse, status_code=201)
async def crear_caja(
    data: CajaCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    from app.models.cajas import Caja
    from app.core.exceptions import BusinessError
    from sqlalchemy import select

    existing = await db.execute(select(Caja).where(Caja.nombre == data.nombre))
    if existing.scalars().first():
        raise BusinessError("Ya existe una caja con ese nombre")

    caja = Caja(nombre=data.nombre, estado=True)
    db.add(caja)
    await db.commit()
    await db.refresh(caja)
    return caja


@router.put("/{id_caja}/toggle", response_model=CajaResponse)
async def toggle_caja_estado(
    id_caja: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    from app.models.cajas import Caja
    from app.core.exceptions import NotFoundError, BusinessError
    from sqlalchemy import select

    result = await db.execute(select(Caja).where(Caja.id_caja == id_caja))
    caja = result.scalars().first()
    if not caja:
        raise NotFoundError("Caja", str(id_caja))

    # Si la caja está activa y se va a inactivar, verificar que no tenga un turno abierto activo
    if caja.estado:
        from app.models.turnos_caja import TurnoCaja
        from app.models.enums import EstadoTurno
        
        turno_activo = await db.execute(
            select(TurnoCaja).where(
                TurnoCaja.id_caja == id_caja,
                TurnoCaja.estado == EstadoTurno.ABIERTO
            )
        )
        if turno_activo.scalars().first():
            raise BusinessError("No se puede desactivar una caja con un turno abierto activo")

    caja.estado = not caja.estado
    await db.commit()
    await db.refresh(caja)
    return caja



