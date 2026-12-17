"""Altin harcama - Mum Bekcisi ticareti icin.

GOREVLER.md Gorev 4'un atladigi bir gorevdi (`src/systems/economy.py`
Bolum 2'de listelenmisti ama hic yazilmadi; altin akisi o zaman
`chapter02.py` icine elle gomulmustu). Mum Bekcisi B7/B12/B16'da tekrar
cikacagi icin (docs/bolum-03.md) burada gercek, kucuk bir modul olarak
yaziyoruz - dorduncu kullanimda tekrar kopyalanmasin.

Asiri muhendislik yok: tek ihtiyac "yeterli altin var mi, harcarsak ne
olur" sorusu. Bir magaza arayuzu, envanter sistemi falan degil.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.systems.save import SaveData


@dataclass(frozen=True)
class TradeOffer:
    """Sabit fiyatli, tekil bir teklif (Mum Bekcisi'nin tabagindaki)."""

    key: str            # save.flags icinde tekil satin alma bayragi
    cost: int
    label_key: str       # dil anahtari
    # **Tekrar alinabilir mi?** Tılsım bir kez alınır (tekil),
    # ok ve bomba sarf malzemesi, bitince tekrar alinir.
    #
    # Bir donem butun teklifler tekildi ve `already_bought` her seyi
    # engelliyordu - sarf malzemesi eklenince o varsayim kirildi.
    repeatable: bool = False
    # Tekrarlanabilir tekliflerde: hangi malzemeden kac adet
    # (`src/systems/consumables.py`).
    item: str = ""
    amount: int = 1
    # Esya degil ETKI satan teklifler (Yanki onarimi). Bos = esya.
    # Etkinin kurali `merchant.buy` icinde; tabak yalnizca adini tasir.
    effect: str = ""
    # Tekil tılsım, sandık ödülleriyle aynı kalıcı kimliği kullanır.
    charm: str = ""


def can_afford(save_data, cost: int) -> bool:
    return save_data is not None and save_data.gold >= cost


def spend(save_data, cost: int) -> bool:
    """Altini dusur. Yetersizse hicbir sey yapmaz, `False` doner."""
    if not can_afford(save_data, cost):
        return False
    save_data.gold -= cost
    return True


def already_bought(save_data: SaveData | None, offer: TradeOffer) -> bool:
    """Ödül olarak edinilmiş bir tılsımın alışveriş bayrağı olmayabilir."""
    if offer.repeatable or save_data is None:
        return False
    return bool(save_data.flags.get(offer.key)
                or (offer.charm and offer.charm in save_data.charms))


def mark_bought(save_data: SaveData | None, offer: TradeOffer) -> None:
    if save_data is not None and not offer.repeatable:
        save_data.flags[offer.key] = True
        if offer.charm and offer.charm not in save_data.charms:
            save_data.charms.append(offer.charm)
