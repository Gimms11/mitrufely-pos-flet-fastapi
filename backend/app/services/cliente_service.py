import unicodedata
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from app.models.clientes import Cliente
from app.core.exceptions import NotFoundError, BusinessError
from app.schemas.clientes import ClienteCreate, ClienteUpdate


def _sin_tildes(s: str) -> str:
    """Quita tildes/diacriticos de un string (normalizacion Unicode)."""
    if not s:
        return ""
    nf = unicodedata.normalize("NFD", s)
    return "".join(c for c in nf if unicodedata.category(c) != "Mn")


async def listar_clientes(
    db: AsyncSession,
    pagina: int = 1,
    limite: int = 20,
    q: str | None = None,
) -> tuple[list[Cliente], int]:
    query = select(Cliente).where(Cliente.is_deleted == False)
    count_query = select(Cliente).where(Cliente.is_deleted == False)

    if q:
        # Normalizar quitando tildes para que 'Publico' encuentre 'Público'.
        # Aplicamos TRANSLATE en SQL a las columnas y normalizamos el parametro.
        acentos = "áéíóúÁÉÍÓÚñÑ"
        sin_acentos = "aeiouAEIOUnN"
        col_nombres = func.translate(
            func.coalesce(Cliente.nombres, ""), acentos, sin_acentos
        )
        col_ap_pat = func.translate(
            func.coalesce(Cliente.apellido_paterno, ""), acentos, sin_acentos
        )
        col_ap_mat = func.translate(
            func.coalesce(Cliente.apellido_materno, ""), acentos, sin_acentos
        )
        patron = f"%{_sin_tildes(q)}%"
        filtro = or_(
            col_nombres.ilike(patron),
            col_ap_pat.ilike(patron),
            col_ap_mat.ilike(patron),
            Cliente.numero_documento.ilike(f"%{q}%"),
        )
        query = query.where(filtro)
        count_query = count_query.where(filtro)

    result_count = await db.execute(count_query)
    total = len(result_count.scalars().all())

    query = query.offset((pagina - 1) * limite).limit(limite)
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def obtener_cliente(db: AsyncSession, id: int) -> Cliente:
    result = await db.execute(select(Cliente).where(Cliente.id_cliente == id))
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise NotFoundError("Cliente", id)
    return cliente


async def buscar_cliente_por_documento(db: AsyncSession, documento: str) -> Cliente:
    result = await db.execute(
        select(Cliente).where(
            Cliente.numero_documento == documento,
            Cliente.is_deleted == False,
        )
    )
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise NotFoundError("Cliente", documento)
    return cliente


async def crear_cliente(db: AsyncSession, data: ClienteCreate) -> Cliente:
    existing = await db.execute(
        select(Cliente).where(
            Cliente.numero_documento == data.numero_documento,
            Cliente.is_deleted == False,
        )
    )
    if existing.scalar_one_or_none():
        raise BusinessError(
            f"Ya existe un cliente con el documento '{data.numero_documento}'"
        )

    cliente = Cliente(**data.model_dump())
    db.add(cliente)
    await db.commit()
    await db.refresh(cliente)
    return cliente


async def actualizar_cliente(db: AsyncSession, id: int, data: ClienteUpdate) -> Cliente:
    cliente = await obtener_cliente(db, id)

    update_data = data.model_dump(exclude_unset=True)

    if "numero_documento" in update_data:
        existing = await db.execute(
            select(Cliente).where(
                Cliente.numero_documento == update_data["numero_documento"],
                Cliente.id_cliente != id,
                Cliente.is_deleted == False,
            )
        )
        if existing.scalar_one_or_none():
            raise BusinessError(
                f"Ya existe un cliente con el documento '{update_data['numero_documento']}'"
            )

    for field, value in update_data.items():
        setattr(cliente, field, value)

    await db.commit()
    await db.refresh(cliente)
    return cliente


async def soft_delete_cliente(db: AsyncSession, id: int) -> None:
    cliente = await obtener_cliente(db, id)
    cliente.is_deleted = True
    await db.commit()
