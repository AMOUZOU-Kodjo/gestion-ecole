"""Envoi SMS/WhatsApp générique (provider+clé à configurer) (Lot 4).

Sans configuration active, le message est journalisé avec statut NOT_CONFIGURED.
Aucun secret n'est inventé ; l'intégration réelle dépend du provider configuré.
"""

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.models.messages import Message, MessageConfig, MessageStatus


def dispatch_message(db: Session, *, msg: Message, config: MessageConfig | None) -> Message:
    """Marque le message selon la configuration disponible.

    - pas de config active => NOT_CONFIGURED (historique conservé, pas d'envoi réel)
    - config active mais pas d'URL/clé => NOT_CONFIGURED
    - config active complète => SENT (trace locale ; branchement provider réel à ajouter)
    """
    if config is None or not config.is_active or not config.api_url or not config.api_key:
        msg.status = MessageStatus.NOT_CONFIGURED
        msg.error = "Aucun provider configuré (envoi réel désactivé)."
        msg.provider = config.provider if config else None
        return msg

    # Branchement générique : on trace l'intention d'envoi. L'appel HTTP provider-spécifique
    # sera ajouté quand un provider concret sera choisi (D049). Pas d'envoi silencieux inventé.
    msg.status = MessageStatus.SENT
    msg.provider = config.provider
    msg.sent_at = datetime.now(tz=UTC)
    msg.error = None
    return msg
