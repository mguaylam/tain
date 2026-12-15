"""Ce que le mir:ror signale de lui-même."""

from dataclasses import dataclass

from . import protocole as p


@dataclass(frozen=True)
class PucePosee:
    puce: str  # identifiant en hexadécimal

    def __str__(self) -> str:
        return f"puce posée    {self.puce}"


@dataclass(frozen=True)
class PuceRetiree:
    puce: str

    def __str__(self) -> str:
        return f"puce retirée  {self.puce}"


@dataclass(frozen=True)
class Retournement:
    a_l_endroit: bool

    def __str__(self) -> str:
        return "à l'endroit" if self.a_l_endroit else "à l'envers"


Evenement = PucePosee | PuceRetiree | Retournement


def interpreter(trame: p.Trame) -> Evenement | None:
    """Traduit une trame spontanée, ou renvoie None si ce n'est pas un événement connu."""
    match trame.commande:
        case p.PUCE_POSEE:
            return PucePosee(trame.donnees.hex())
        case p.PUCE_RETIREE:
            return PuceRetiree(trame.donnees.hex())
        case p.A_L_ENDROIT:
            return Retournement(True)
        case p.A_L_ENVERS:
            return Retournement(False)
    return None
