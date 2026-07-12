import asyncio
import logging
from app.core.database import get_async_session
from app.services.lote_service import descartar_lotes_vencidos

logger = logging.getLogger("scheduler")


async def verificar_lotes_vencidos_loop(interval_seconds: int = 3600):
    """Bucle infinito en segundo plano que corre la verificación de lotes vencidos periódicamente."""
    logger.info("Scheduler de descarte de lotes vencidos iniciado.")
    # Esperar 10 segundos al iniciar para no interferir con el arranque
    await asyncio.sleep(10)

    while True:
        try:
            logger.info("Ejecutando verificación periódica de lotes vencidos...")
            async_session = get_async_session()
            async with async_session() as db:
                count = await descartar_lotes_vencidos(db)
                if count > 0:
                    logger.info(f"Se descartaron automáticamente {count} lotes vencidos.")
                else:
                    logger.info("No se encontraron lotes vencidos para descartar.")
        except Exception as e:
            logger.error(
                f"Error en scheduler al verificar lotes vencidos: {str(e)}",
                exc_info=True,
            )

        await asyncio.sleep(interval_seconds)
