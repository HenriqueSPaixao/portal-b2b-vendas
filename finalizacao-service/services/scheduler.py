import asyncio
import logging
from datetime import datetime, timezone

from database import SessionLocal
from kafka.producer import publicar_evento
from models import LeilaoMonitorado
from services.finalizacao_service import finalizar_leilao

logger = logging.getLogger(__name__)

INTERVALO_VERIFICACAO_SEGUNDOS = 30


async def verificar_negociacoes_pendentes():
    logger.info(
        "[SCHEDULER] Iniciado | verificação a cada %ds.", INTERVALO_VERIFICACAO_SEGUNDOS
    )
    while True:
        await asyncio.sleep(INTERVALO_VERIFICACAO_SEGUNDOS)
        db = SessionLocal()
        try:
            agora = datetime.now(timezone.utc)
            pendentes = (
                db.query(LeilaoMonitorado)
                .filter(
                    LeilaoMonitorado.status == "monitorando",
                    LeilaoMonitorado.data_expiracao <= agora,
                )
                .all()
            )

            if pendentes:
                logger.info(
                    "[SCHEDULER] %d leilão(ões) prontos para finalização.", len(pendentes)
                )

            for leilao in pendentes:
                resultado = finalizar_leilao(db, leilao)
                if resultado:
                    await _publicar_resultados(resultado)

        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error(
                "[SCHEDULER] Erro ao processar finalizações: %s", exc, exc_info=True
            )
        finally:
            db.close()


async def _publicar_resultados(resultado: dict):
    neg = resultado["negociacao"]
    vencedor = resultado["vencedor"]

    payload_fechada = {
        "negociacaoId": str(neg.id),
        "processoId": str(neg.processo_id),
        "produtoId": str(neg.produto_id),
        "modo": neg.modo,
        "status": neg.status,
        "empresaVencedoraId": str(neg.empresa_vencedora_id) if neg.empresa_vencedora_id else None,
        "valorFinal": float(neg.valor_final) if neg.valor_final else None,
        "totalCandidatos": neg.total_candidatos,
    }
    await publicar_evento("negociacao_fechada", payload_fechada)
    logger.info(
        "[SCHEDULER] Evento publicado: negociacao_fechada | negociacao=%s | status=%s",
        neg.id,
        neg.status,
    )

    if vencedor and neg.status == "FECHADA":
        payload_pedido = {
            "negociacaoId": str(neg.id),
            "processoId": str(neg.processo_id),
            "produtoId": str(neg.produto_id),
            "empresaVencedoraId": str(neg.empresa_vencedora_id),
            "valorFinal": float(neg.valor_final),
            "modo": neg.modo,
            "origem": "leilao",
        }
        await publicar_evento("pedido_criado", payload_pedido)
        logger.info(
            "[SCHEDULER] Evento publicado: pedido_criado | negociacao=%s | produto=%s | empresa=%s | valor=%.4f",
            neg.id,
            neg.produto_id,
            neg.empresa_vencedora_id,
            float(neg.valor_final),
        )
