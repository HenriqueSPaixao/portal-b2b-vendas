import asyncio
import logging
from datetime import datetime, timezone

from database import SessionLocal
from models import Lance, ProcessoNegociacao

logger = logging.getLogger(__name__)

INTERVALO_VERIFICACAO_SEGUNDOS = 30


async def encerrar_leiloes_expirados():
    logger.info(
        "[SCHEDULER] Iniciado | verificação a cada %ds.", INTERVALO_VERIFICACAO_SEGUNDOS
    )
    while True:
        await asyncio.sleep(INTERVALO_VERIFICACAO_SEGUNDOS)
        db = SessionLocal()
        try:
            agora = datetime.now(timezone.utc)
            expirados = (
                db.query(ProcessoNegociacao)
                .filter(
                    ProcessoNegociacao.status == "ABERTO",
                    ProcessoNegociacao.data_expiracao <= agora,
                )
                .all()
            )

            if expirados:
                logger.info(
                    "[SCHEDULER] %d processo(s) expirado(s) para encerrar.", len(expirados)
                )

            for processo in expirados:
                _encerrar(db, processo)

        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error("[SCHEDULER] Erro ao encerrar processos: %s", exc, exc_info=True)
        finally:
            db.close()


def _encerrar(db, processo: ProcessoNegociacao):
    lances = db.query(Lance).filter(Lance.processo_id == processo.id).all()

    if not lances:
        processo.status = "ENCERRADO"
        db.commit()
        logger.info(
            "[SCHEDULER] Encerrado SEM lances | id=%s | produto=%s | modo=%s",
            processo.id,
            processo.produto_id,
            processo.modo,
        )
        return

    # leilao_direto  → maior valor_unitario vence
    # leilao_reverso → menor valor_unitario vence
    vencedor = sorted(
        lances,
        key=lambda l: l.valor_unitario,
        reverse=(processo.modo == "leilao_direto"),
    )[0]

    processo.status = "ENCERRADO"
    processo.empresa_vencedora_id = vencedor.empresa_id
    processo.valor_vencedor = vencedor.valor_unitario
    db.commit()

    logger.info(
        "[SCHEDULER] Encerrado | id=%s | produto=%s | modo=%s | "
        "vencedor=%s | valor=%.4f | total_lances=%d",
        processo.id,
        processo.produto_id,
        processo.modo,
        vencedor.empresa_id,
        float(vencedor.valor_unitario),
        len(lances),
    )
