"""Yan gorevler - tanim + ilerleme (Faz 4, 16.12.2026).

Kural (`docs/plan-buyuk-gecis.md` Faz 4): yeni bolum yok; gorevler var olan
oda, NPC ve mekanigin uzerine kurulur. Odul altin degil - tilsim, yetenek
puani, hikaye.

## Ilerleme kayitta `flags` icinde
`SaveData.flags` zaten serbest bir sozluk ve bilinmeyen anahtari eski kayit
da tasir. Yeni alan acmak `SAVE_VERSION` gocu isterdi; bayrak istemez.
Bicim: `quest:<gorev>:<adim>` = True, odul icin `quest:<gorev>:reward`.

## Olumu atlatma
`PlayScene.restart` kaydi diskten yeniden okuyor; bolum icinde yazilan
bayrak silinirdi. Bulunan adim **bedeli odenmis** bir sey (isaret
bulundu, mum teslim edildi) - `carried_flags` / `restore_flags` ile
olumden olume tasinir, Yanki kademesi ve altin gibi.

Bu modul pygame'e dokunmaz: gunluk ekrani da testler de yalniz veriyi okur.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.systems import charms

FLAG_PREFIX = "quest:"
REWARD_STEP = "reward"


@dataclass(frozen=True)
class Step:
    """Gorevin tek adimi. `chapter` gunlukte ipucu olarak yazilir."""
    key: str
    label_key: str
    chapter: int
    # Eski kayitta bu adim baska bir bayrakla zaten yasanmis olabilir
    # (B4 kampi `ch04_rested`). O bayrak varsa adim yapilmis sayilir.
    legacy_flag: str = ""


@dataclass(frozen=True)
class Quest:
    key: str
    title_key: str
    desc_key: str
    reward_key: str
    steps: tuple[Step, ...]
    # Bu bayrak yazilinca gorev **baslar** (gunlukte gorunur), adim
    # yapilmamis olsa bile - B4'un yarim haritasi gibi.
    start_flag: str = ""


# Anahtarlar acikca yazili: f-string ile kurulan dil anahtarini
# tests/test_lang.py kaynak taramasinda goremiyor.
CEMO_MARKS = Quest(
    key="cemo_marks",
    title_key="quest.cemo_marks.title",
    desc_key="quest.cemo_marks.desc",
    reward_key="quest.cemo_marks.reward",
    steps=(
        Step("b3", "quest.cemo_marks.b3", 3),
        Step("b5", "quest.cemo_marks.b5", 5),
        Step("b7", "quest.cemo_marks.b7", 7),
        Step("b9", "quest.cemo_marks.b9", 9),
        Step("b11", "quest.cemo_marks.b11", 11),
        Step("b13", "quest.cemo_marks.b13", 13),
    ),
)

SPENT_CANDLES = Quest(
    key="spent_candles",
    title_key="quest.spent_candles.title",
    desc_key="quest.spent_candles.desc",
    reward_key="quest.spent_candles.reward",
    steps=(
        Step("b3", "quest.spent_candles.b3", 3),
        Step("b7", "quest.spent_candles.b7", 7),
        Step("b12", "quest.spent_candles.b12", 12),
        Step("b16", "quest.spent_candles.b16", 16),
    ),
)

HALF_MAP = Quest(
    key="half_map",
    title_key="quest.half_map.title",
    desc_key="quest.half_map.desc",
    reward_key="quest.half_map.reward",
    steps=(
        Step("b5", "quest.half_map.b5", 5),
        Step("b6", "quest.half_map.b6", 6),
        Step("b10", "quest.half_map.b10", 10),
        Step("b13", "quest.half_map.b13", 13),
        Step("b15", "quest.half_map.b15", 15),
        Step("stash", "quest.half_map.stash", 16),
    ),
    start_flag="ch04_half_map",
)

# Kalachev'in bizzat belirdigi duraklar (`docs/kalachev.md` 5). Plandaki
# B12 yanlisti - orada yalniz ayak izi var; B6'da ise kendisi var.
KALACHEV_STOPS: tuple[str, ...] = ("b5", "b6", "b10", "b13", "b15")

GUARD_VAULTS = Quest(
    key="guard_vaults",
    title_key="quest.guard_vaults.title",
    desc_key="quest.guard_vaults.desc",
    reward_key="quest.guard_vaults.reward",
    steps=(
        Step("b6", "quest.guard_vaults.b6", 6),
        Step("b9", "quest.guard_vaults.b9", 9),
        Step("b11", "quest.guard_vaults.b11", 11),
        Step("b15", "quest.guard_vaults.b15", 15),
    ),
)

ROADSIDE_FIRES = Quest(
    key="roadside_fires",
    title_key="quest.roadside_fires.title",
    desc_key="quest.roadside_fires.desc",
    reward_key="quest.roadside_fires.reward",
    steps=(
        Step("b4", "quest.roadside_fires.b4", 4, legacy_flag="ch04_rested"),
        Step("b8", "quest.roadside_fires.b8", 8),
        Step("b12", "quest.roadside_fires.b12", 12),
        Step("b16", "quest.roadside_fires.b16", 16),
    ),
)

# --- Oduller (Arda 16.12.2026: yedi kural tilsimi) ----------------------------
# Kasa basina bir tilsim - adim yapildigi an. Diger gorevler bitince verir.
STEP_CHARMS: dict[tuple[str, str], str] = {
    ("guard_vaults", "b6"): charms.CHAIN_LINK,
    ("guard_vaults", "b9"): charms.RETURNING_ARROW,
    ("guard_vaults", "b11"): charms.STILL_WATER,
    ("guard_vaults", "b15"): charms.BLOOD_BOND,
}
COMPLETE_CHARMS: dict[str, str] = {
    "cemo_marks": charms.RUSTED_KEY,
    "spent_candles": charms.EMBER_WRIST,
    "half_map": charms.KALACHEV_CLOAK,
}
# (gorev, gereken adim sayisi, skilltree kaynagi). Kaynak bayragi
# `skilltree.award`un kendi tek-seferlik kilidi - ikinci kez puan yok.
POINT_REWARDS: tuple[tuple[str, int, str], ...] = (
    ("spent_candles", 2, "quest_spent_candles"),
    ("roadside_fires", 4, "quest_roadside_fires"),
)

QUESTS: tuple[Quest, ...] = (
    CEMO_MARKS, SPENT_CANDLES, HALF_MAP, GUARD_VAULTS, ROADSIDE_FIRES,
)
BY_KEY: dict[str, Quest] = {quest.key: quest for quest in QUESTS}


@dataclass(frozen=True)
class JournalEntry:
    """Gunluk ekraninin okudugu tek satir - hazir hesaplanmis."""
    quest: Quest
    done: tuple[bool, ...]          # `quest.steps` ile ayni sirada
    complete: bool
    rewarded: bool

    @property
    def done_count(self) -> int:
        return sum(self.done)


# --- Bayrak okuma/yazma -------------------------------------------------------
def _flags(data: Any) -> dict:
    flags = getattr(data, "flags", None)
    return flags if isinstance(flags, dict) else {}


def step_flag(quest_key: str, step_key: str) -> str:
    # Bayrak anahtari dil anahtari degil; f-string serbest.
    return f"{FLAG_PREFIX}{quest_key}:{step_key}"


def _step(quest_key: str, step_key: str) -> Step:
    for step in BY_KEY[quest_key].steps:
        if step.key == step_key:
            return step
    raise KeyError(f"{quest_key}:{step_key}")


def is_done(data: Any, quest_key: str, step_key: str) -> bool:
    flags = _flags(data)
    if flags.get(step_flag(quest_key, step_key)):
        return True
    legacy = _step(quest_key, step_key).legacy_flag
    return bool(legacy and flags.get(legacy))


def mark(data: Any, quest_key: str, step_key: str) -> bool:
    """Adimi yapildi say. Ilk kez yapildiysa True (ses, gunluk bildirimi)."""
    _step(quest_key, step_key)          # yanlis anahtar sessiz kalmasin
    if data is None or is_done(data, quest_key, step_key):
        return False
    data.flags[step_flag(quest_key, step_key)] = True
    return True


def done_count(data: Any, quest_key: str) -> int:
    return sum(is_done(data, quest_key, step.key)
               for step in BY_KEY[quest_key].steps)


def is_complete(data: Any, quest_key: str) -> bool:
    return done_count(data, quest_key) == len(BY_KEY[quest_key].steps)


def is_started(data: Any, quest_key: str) -> bool:
    quest = BY_KEY[quest_key]
    if quest.start_flag and _flags(data).get(quest.start_flag):
        return True
    return done_count(data, quest_key) > 0


def reward_claimed(data: Any, quest_key: str) -> bool:
    return bool(_flags(data).get(step_flag(quest_key, REWARD_STEP)))


def claim_reward(data: Any, quest_key: str) -> bool:
    """Odul BIR kez. Gorev bitmemisse ya da verildiyse False."""
    if data is None or not is_complete(data, quest_key):
        return False
    if reward_claimed(data, quest_key):
        return False
    data.flags[step_flag(quest_key, REWARD_STEP)] = True
    return True


def due_charms(data: Any) -> list[str]:
    """Kazanilmis gorev tilsimlari - adim/gorev bayraklarindan TURETILIR.

    Odul ayri bir kayit alani degil: tilsim listesi olumde diskten geri
    okunuyor ama gorev bayraklari tasiniyor (`carried_flags`). Turetilince
    ikisi hic ayrisamiyor - `PlayScene._sync_quest_rewards` her giriste
    eksik olani tamamliyor.
    """
    due = [charm for (quest, step), charm in STEP_CHARMS.items()
           if is_done(data, quest, step)]
    due += [charm for quest, charm in COMPLETE_CHARMS.items()
            if is_complete(data, quest)]
    return due


def due_points(data: Any) -> list[str]:
    """Hak edilmis yetenek puani kaynaklari (verilmis olanlar dahil)."""
    return [source for quest, needed, source in POINT_REWARDS
            if done_count(data, quest) >= needed]


# --- Gunluk -------------------------------------------------------------------
def journal(data: Any) -> list[JournalEntry]:
    """Baslamis gorevler, tanim sirasiyla. Baslamamis gorev gorunmez
    (asamali aciga cikarma - CLAUDE.md §9)."""
    entries: list[JournalEntry] = []
    for quest in QUESTS:
        if not is_started(data, quest.key):
            continue
        done = tuple(is_done(data, quest.key, step.key) for step in quest.steps)
        entries.append(JournalEntry(
            quest=quest, done=done, complete=all(done),
            rewarded=reward_claimed(data, quest.key)))
    return entries


# --- Olumu atlatma ------------------------------------------------------------
def carried_flags(data: Any) -> dict[str, Any]:
    """Yalniz gorev bayraklari - olumden sonra geri yazilacak olanlar."""
    return {key: value for key, value in _flags(data).items()
            if key.startswith(FLAG_PREFIX)}


def restore_flags(data: Any, carried: dict[str, Any]) -> None:
    if data is None or not carried:
        return
    data.flags.update(carried)
