"""Canonical ticket reasons and the spelling variants found in the raw export."""
import re
import unicodedata

CANONICAL_REASONS = [
    "Atraso na entrega",
    "Produto danificado",
    "Dúvida técnica",
    "Cobrança indevida",
    "Troca ou devolução",
    "Falha no equipamento",
]

# Variants as people actually type them (already normalized: lowercase, no accents).
VARIANTS = {
    "Atraso na entrega": ["atraso na entrega", "atraso entrega", "entrega atrasada", "atrasou a entrega"],
    "Produto danificado": ["produto danificado", "produto avariado", "avaria no produto", "chegou quebrado"],
    "Dúvida técnica": ["duvida tecnica", "duvida tec", "duvida de uso", "como aplicar"],
    "Cobrança indevida": ["cobranca indevida", "cobrado errado", "valor cobrado errado", "cobranca duplicada"],
    "Troca ou devolução": ["troca ou devolucao", "troca/devolucao", "devolucao", "quero trocar"],
    "Falha no equipamento": ["falha no equipamento", "equipamento com defeito", "maquina parou", "defeito no equipamento"],
}


def normalize_text(value: str) -> str:
    """Lowercase, strip accents, collapse whitespace."""
    text = unicodedata.normalize("NFKD", value)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip().lower()


REASON_LOOKUP = {v: canon for canon, variants in VARIANTS.items() for v in variants}
REASON_LOOKUP.update({normalize_text(c): c for c in CANONICAL_REASONS})
