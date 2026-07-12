from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.models.clientes import Cliente
from app.models.movimientos_puntos import MovimientoPuntos
from app.models.configuracion_recompensas import ConfiguracionRecompensas
from app.models.logs_sistema import LogSistema
from app.models.enums import TipoMovimientoPuntos
from app.core.exceptions import NotFoundError, BusinessError


async def obtener_puntos_cliente(db: AsyncSession, id_cliente: int) -> dict:
    result = await db.execute(
        select(Cliente).where(
            Cliente.id_cliente == id_cliente,
            Cliente.is_deleted == False,
        )
    )
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise NotFoundError("Cliente", id_cliente)

    movimientos_result = await db.execute(
        select(MovimientoPuntos)
        .where(MovimientoPuntos.id_cliente == id_cliente)
        .order_by(MovimientoPuntos.fecha_movimiento.desc())
    )
    movimientos = movimientos_result.scalars().all()

    nombre = f"{cliente.nombres} {cliente.apellido_paterno} {cliente.apellido_materno}".strip()

    return {
        "id_cliente": cliente.id_cliente,
        "cliente": nombre,
        "puntos_actuales": cliente.puntos_actuales,
        "movimientos": movimientos,
    }


async def canjear_puntos(
    db: AsyncSession, id_cliente: int, puntos_a_usar: int, id_usuario: int
) -> dict:
    result = await db.execute(
        select(Cliente).where(
            Cliente.id_cliente == id_cliente,
            Cliente.is_deleted == False,
        )
    )
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise NotFoundError("Cliente", id_cliente)

    config_result = await db.execute(
        select(ConfiguracionRecompensas).where(ConfiguracionRecompensas.estado == True)
    )
    config = config_result.scalar_one_or_none()
    if not config:
        raise BusinessError("Sistema de recompensas no configurado")

    if cliente.puntos_actuales <= 0:
        raise BusinessError("Cliente sin puntos disponibles")
    if puntos_a_usar > cliente.puntos_actuales:
        raise BusinessError(
            f"Puntos insuficientes. Disponibles: {cliente.puntos_actuales}"
        )

    descuento = Decimal(str(puntos_a_usar * float(config.tasa_conversion)))
    cliente.puntos_actuales -= puntos_a_usar

    mov = MovimientoPuntos(
        id_cliente=id_cliente,
        id_usuario=id_usuario,
        id_config=config.id_config,
        tipo_movimiento=TipoMovimientoPuntos.CANJE,
        cantidad=-puntos_a_usar,
        saldo_puntos_resultante=cliente.puntos_actuales,
        justificacion=f"Canje de {puntos_a_usar} puntos",
    )
    db.add(mov)
    await db.commit()

    return {
        "puntos_usados": puntos_a_usar,
        "descuento_obtenido": descuento,
        "puntos_restantes": cliente.puntos_actuales,
    }


async def obtener_config_recompensas(db: AsyncSession) -> ConfiguracionRecompensas:
    result = await db.execute(
        select(ConfiguracionRecompensas).where(ConfiguracionRecompensas.estado == True)
    )
    config = result.scalar_one_or_none()
    if not config:
        raise BusinessError("Sistema de recompensas no configurado")
    return config


async def actualizar_config_recompensas(
    db: AsyncSession,
    tasa: Decimal,
    limite: int,
    dias: int,
    id_usuario: int,
    ip_origen: str | None = None,
) -> ConfiguracionRecompensas:
    result = await db.execute(
        select(ConfiguracionRecompensas).where(ConfiguracionRecompensas.estado == True)
    )
    config = result.scalar_one_or_none()
    if not config:
        config = ConfiguracionRecompensas(
            tasa_conversion=tasa,
            limite_puntos_billetera=limite,
            dias_expiracion=dias,
        )
        db.add(config)
    else:
        config.tasa_conversion = tasa
        config.limite_puntos_billetera = limite
        config.dias_expiracion = dias

    log = LogSistema(
        id_usuario=id_usuario,
        modulo="configuracion",
        accion="CAMBIAR_CONFIGURACION",
        detalle=f"Recompensas: tasa={tasa}, limite={limite}, dias={dias}",
        ip_origen=ip_origen,
    )
    db.add(log)

    await db.commit()
    await db.refresh(config)
    return config
