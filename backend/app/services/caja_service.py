from datetime import datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.models.turnos_caja import TurnoCaja
from app.models.cajas import Caja
from app.models.movimientos_caja import MovimientoCaja
from app.models.logs_sistema import LogSistema
from app.models.enums import EstadoTurno, TipoMovimientoCaja
from app.core.exceptions import NotFoundError, BusinessError
from app.schemas.caja import TurnoAbrirRequest, TurnoCerrarRequest


async def abrir_turno(
    db: AsyncSession,
    data: TurnoAbrirRequest,
    id_usuario: int,
    ip_origen: str | None = None,
) -> TurnoCaja:
    existente = await db.execute(
        select(TurnoCaja).where(
            TurnoCaja.id_usuario == id_usuario,
            TurnoCaja.estado == EstadoTurno.ABIERTO,
        )
    )
    if existente.scalar_one_or_none():
        raise BusinessError("Ya tienes un turno abierto")

    caja_ocupada = await db.execute(
        select(TurnoCaja).where(
            TurnoCaja.id_caja == data.id_caja,
            TurnoCaja.estado == EstadoTurno.ABIERTO,
        )
    )
    if caja_ocupada.scalar_one_or_none():
        raise BusinessError("La caja seleccionada ya tiene un turno abierto")

    caja_result = await db.execute(
        select(Caja).where(Caja.id_caja == data.id_caja, Caja.estado == True)
    )
    caja = caja_result.scalar_one_or_none()
    if not caja:
        raise BusinessError("La caja seleccionada no esta activa")

    turno = TurnoCaja(
        id_caja=data.id_caja,
        id_usuario=id_usuario,
        saldo_inicial=data.saldo_inicial,
        estado=EstadoTurno.ABIERTO,
    )
    db.add(turno)
    await db.flush()

    log = LogSistema(
        id_usuario=id_usuario,
        modulo="caja",
        accion="ABRIR_TURNO",
        detalle=f"Turno #{turno.id_turno} — Caja {caja.nombre} — Saldo inicial: S/ {float(data.saldo_inicial):.2f}",
        ip_origen=ip_origen,
    )
    db.add(log)

    await db.commit()
    await db.refresh(turno)
    return await obtener_turno(db, turno.id_turno)


async def cerrar_turno(
    db: AsyncSession,
    data: TurnoCerrarRequest,
    id_usuario: int,
    ip_origen: str | None = None,
    id_turno_a_cerrar: int | None = None,
) -> TurnoCaja:
    if id_turno_a_cerrar is not None:
        result = await db.execute(
            select(TurnoCaja)
            .options(selectinload(TurnoCaja.caja), selectinload(TurnoCaja.usuario))
            .where(
                TurnoCaja.id_turno == id_turno_a_cerrar,
                TurnoCaja.estado == EstadoTurno.ABIERTO,
            )
        )
    else:
        result = await db.execute(
            select(TurnoCaja)
            .options(selectinload(TurnoCaja.caja), selectinload(TurnoCaja.usuario))
            .where(
                TurnoCaja.id_usuario == id_usuario,
                TurnoCaja.estado == EstadoTurno.ABIERTO,
            )
        )
    turno = result.scalar_one_or_none()
    if not turno:
        raise BusinessError(
            "No se encontró el turno abierto indicado" if id_turno_a_cerrar is not None else "No tienes un turno abierto"
        )

    ingresos_result = await db.execute(
        select(func.coalesce(func.sum(MovimientoCaja.monto), 0)).where(
            MovimientoCaja.id_turno == turno.id_turno,
            MovimientoCaja.tipo == TipoMovimientoCaja.INGRESO,
        )
    )
    total_ingresos = Decimal(str(ingresos_result.scalar() or 0))

    egresos_result = await db.execute(
        select(func.coalesce(func.sum(MovimientoCaja.monto), 0)).where(
            MovimientoCaja.id_turno == turno.id_turno,
            MovimientoCaja.tipo == TipoMovimientoCaja.EGRESO,
        )
    )
    total_egresos = Decimal(str(egresos_result.scalar() or 0))

    saldo_inicial = turno.saldo_inicial or Decimal("0")
    saldo_esperado = saldo_inicial + total_ingresos - total_egresos
    diferencia = data.saldo_final_real - saldo_esperado

    turno.fecha_cierre = datetime.utcnow()
    turno.saldo_final_real = data.saldo_final_real
    turno.estado = EstadoTurno.CERRADO

    log = LogSistema(
        id_usuario=id_usuario,
        modulo="caja",
        accion="CERRAR_TURNO",
        detalle=f"Turno #{turno.id_turno} — Saldo esperado: S/ {float(saldo_esperado):.2f} — Real: S/ {float(data.saldo_final_real):.2f} — Diferencia: S/ {float(diferencia):.2f}",
        ip_origen=ip_origen,
    )
    db.add(log)

    await db.commit()
    await db.refresh(turno)

    return await _enriquecer_turno(db, turno)


async def obtener_turno_actual(db: AsyncSession, id_usuario: int) -> TurnoCaja | None:
    result = await db.execute(
        select(TurnoCaja)
        .options(selectinload(TurnoCaja.caja), selectinload(TurnoCaja.usuario))
        .where(
            TurnoCaja.id_usuario == id_usuario,
            TurnoCaja.estado == EstadoTurno.ABIERTO,
        )
    )
    turno = result.scalar_one_or_none()
    if turno:
        turno = await _enriquecer_turno(db, turno)
    return turno


async def obtener_turno(db: AsyncSession, id_turno: int) -> TurnoCaja:
    result = await db.execute(
        select(TurnoCaja)
        .options(selectinload(TurnoCaja.caja), selectinload(TurnoCaja.usuario))
        .where(TurnoCaja.id_turno == id_turno)
    )
    turno = result.scalar_one_or_none()
    if not turno:
        raise NotFoundError("Turno", id_turno)
    return turno


async def listar_turnos(
    db: AsyncSession,
    id_usuario: int | None = None,
    estado: str | None = None,
    fecha: str | None = None,
    pagina: int = 1,
    limite: int = 20,
    current_user_id: int | None = None,
    current_user_rol: str | None = None,
) -> tuple[list[TurnoCaja], int]:
    query = select(TurnoCaja).options(
        selectinload(TurnoCaja.caja), selectinload(TurnoCaja.usuario)
    )
    count_query = select(func.count(TurnoCaja.id_turno))

    if current_user_rol != "admin":
        query = query.where(TurnoCaja.id_usuario == current_user_id)
        count_query = count_query.where(TurnoCaja.id_usuario == current_user_id)
    elif id_usuario is not None:
        query = query.where(TurnoCaja.id_usuario == id_usuario)
        count_query = count_query.where(TurnoCaja.id_usuario == id_usuario)

    if estado:
        query = query.where(TurnoCaja.estado == estado)
        count_query = count_query.where(TurnoCaja.estado == estado)

    if fecha:
        query = query.where(func.date(TurnoCaja.fecha_apertura) == fecha)
        count_query = count_query.where(func.date(TurnoCaja.fecha_apertura) == fecha)

    result_total = await db.execute(count_query)
    total = result_total.scalar()

    query = (
        query.order_by(TurnoCaja.fecha_apertura.desc())
        .offset((pagina - 1) * limite)
        .limit(limite)
    )
    result = await db.execute(query)
    turnos = list(result.scalars().all())

    if turnos:
        turno_ids = [t.id_turno for t in turnos]
        ingresos_agg = await db.execute(
            select(
                MovimientoCaja.id_turno,
                func.coalesce(func.sum(MovimientoCaja.monto), 0).label("total"),
            )
            .where(
                MovimientoCaja.id_turno.in_(turno_ids),
                MovimientoCaja.tipo == TipoMovimientoCaja.INGRESO,
            )
            .group_by(MovimientoCaja.id_turno)
        )
        ingresos_map = {
            row.id_turno: Decimal(str(row.total)) for row in ingresos_agg.all()
        }

        egresos_agg = await db.execute(
            select(
                MovimientoCaja.id_turno,
                func.coalesce(func.sum(MovimientoCaja.monto), 0).label("total"),
            )
            .where(
                MovimientoCaja.id_turno.in_(turno_ids),
                MovimientoCaja.tipo == TipoMovimientoCaja.EGRESO,
            )
            .group_by(MovimientoCaja.id_turno)
        )
        egresos_map = {
            row.id_turno: Decimal(str(row.total)) for row in egresos_agg.all()
        }

        for t in turnos:
            t.total_ingresos = ingresos_map.get(t.id_turno, Decimal("0"))
            t.total_egresos = egresos_map.get(t.id_turno, Decimal("0"))
            saldo_inicial = t.saldo_inicial or Decimal("0")
            t.saldo_esperado = saldo_inicial + t.total_ingresos - t.total_egresos
            if t.saldo_final_real is not None:
                t.diferencia = t.saldo_final_real - t.saldo_esperado

    return turnos, total


async def listar_movimientos_turno(
    db: AsyncSession, id_turno: int
) -> list[MovimientoCaja]:
    await obtener_turno(db, id_turno)
    result = await db.execute(
        select(MovimientoCaja)
        .where(MovimientoCaja.id_turno == id_turno)
        .order_by(MovimientoCaja.fecha.desc())
    )
    return list(result.scalars().all())


async def registrar_movimiento_manual(
    db: AsyncSession,
    id_usuario: int,
    tipo: str,
    monto: Decimal,
    descripcion: str | None = None,
) -> MovimientoCaja:
    result = await db.execute(
        select(TurnoCaja).where(
            TurnoCaja.id_usuario == id_usuario,
            TurnoCaja.estado == EstadoTurno.ABIERTO,
        )
    )
    turno = result.scalar_one_or_none()
    if not turno:
        raise BusinessError("No hay turno abierto")

    if tipo == TipoMovimientoCaja.EGRESO.value:
        ingresos_result = await db.execute(
            select(func.coalesce(func.sum(MovimientoCaja.monto), 0)).where(
                MovimientoCaja.id_turno == turno.id_turno,
                MovimientoCaja.tipo == TipoMovimientoCaja.INGRESO,
            )
        )
        total_ingresos = Decimal(str(ingresos_result.scalar() or 0))
        egresos_result = await db.execute(
            select(func.coalesce(func.sum(MovimientoCaja.monto), 0)).where(
                MovimientoCaja.id_turno == turno.id_turno,
                MovimientoCaja.tipo == TipoMovimientoCaja.EGRESO,
            )
        )
        total_egresos = Decimal(str(egresos_result.scalar() or 0))
        saldo_inicial = turno.saldo_inicial or Decimal("0")
        disponible = saldo_inicial + total_ingresos - total_egresos
        if monto > disponible:
            raise BusinessError(
                f"El monto del egreso ({monto}) supera el saldo disponible ({disponible})"
            )

    mov = MovimientoCaja(
        id_turno=turno.id_turno,
        tipo=tipo,
        monto=monto,
        descripcion=descripcion,
    )
    db.add(mov)
    await db.commit()
    await db.refresh(mov)
    return mov


async def _enriquecer_turno(db: AsyncSession, turno: TurnoCaja) -> TurnoCaja:
    ingresos_result = await db.execute(
        select(func.coalesce(func.sum(MovimientoCaja.monto), 0)).where(
            MovimientoCaja.id_turno == turno.id_turno,
            MovimientoCaja.tipo == TipoMovimientoCaja.INGRESO,
        )
    )
    turno.total_ingresos = Decimal(str(ingresos_result.scalar() or 0))

    egresos_result = await db.execute(
        select(func.coalesce(func.sum(MovimientoCaja.monto), 0)).where(
            MovimientoCaja.id_turno == turno.id_turno,
            MovimientoCaja.tipo == TipoMovimientoCaja.EGRESO,
        )
    )
    turno.total_egresos = Decimal(str(egresos_result.scalar() or 0))

    saldo_inicial = turno.saldo_inicial or Decimal("0")
    turno.saldo_esperado = saldo_inicial + turno.total_ingresos - turno.total_egresos

    if turno.saldo_final_real is not None:
        turno.diferencia = turno.saldo_final_real - turno.saldo_esperado

    return turno
