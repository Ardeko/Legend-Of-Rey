"""Gizli alan sayaci - `src/systems/secrets.py` (11.12.2026).

Olculen dort sey:

  1. **Tekrar oynamak sayaci sisirmez.** Ayni bolumu iki kez bitiren
     oyuncu ayni sirri iki kez saymaz; ikinci oyunda bulamayan ilkini
     kaybetmez.
  2. **Bulunan asla toplami asmaz.** Arda'nin gercek kaydi menude
     "Gizli 4/2" gosteriyordu; B5-B17 toplama hic eklemiyordu.
  3. **Eski kayit tutarli okunur.** Birikmis sayac gecilen bolumlerin
     toplamina kirpilir, payda oyunun butun sirlari olur.
  4. **Diskte kalici.** Yazip yeniden okuyunca ayni sayi (DEVIR 6.26).

Calistir:
    python tests/test_secrets.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

# **Oyuncunun kaydina DOKUNMA** (`DEVIR.md` §0.6). Bu blok `src`
# import edilmeden ONCE calismali.
os.environ["LORE_SAVE_DIR"] = tempfile.mkdtemp(prefix="lore_secrets_")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.systems import secrets  # noqa: E402
from src.systems.save import SaveData, read_save, write_save  # noqa: E402

failures: list[str] = []


def check(condition: bool, label: str, detail: str = "") -> None:
    print(("OK " if condition else "!! ") + label
          + (f"  ({detail})" if detail else ""))
    if not condition:
        failures.append(label)


def test_totals_come_from_room_data() -> None:
    total = secrets.game_total()
    check(total == sum(secrets.chapter_total(n) for n in range(1, 19)),
          "oyun toplami oda sabitlerinin toplami", str(total))
    check(secrets.chapter_total(3) == 1, "B3 sabiti oda verisinde")
    check(secrets.chapter_total(12) == 0, "B12 izleri sir sayilmiyor")


def test_replay_does_not_inflate() -> None:
    data = SaveData()
    secrets.record(data, 5, 1)
    secrets.record(data, 5, 1)
    check(data.secrets_found == 1, "ayni sir iki kez sayilmiyor",
          f"{data.secrets_found}/{data.secrets_total}")
    secrets.record(data, 5, 0)
    check(data.secrets_found == 1, "ikinci oyunda bulamamak ilkini silmiyor")
    secrets.record(data, 5, 9)
    check(data.secrets_found == 1, "bolum kendi toplamini asamiyor")
    check(data.secrets_total == secrets.game_total(),
          "payda oyunun butun sirlari")


def test_legacy_save_is_clamped() -> None:
    # Arda'nin 11.12.2026'daki kaydinin sayac alanlari.
    raw = SaveData(chapter=11, secrets_found=4, secrets_total=2).to_dict()
    data = SaveData.from_dict(raw)
    check(data.secrets_found <= data.secrets_total,
          "eski kayitta bulunan toplami asmiyor",
          f"{data.secrets_found}/{data.secrets_total}")
    check(data.secrets_found == 4, "eski bulunanlar korunuyor (B1-B10'da 8 sir var)")
    raw = SaveData(chapter=3, secrets_found=4, secrets_total=2).to_dict()
    data = SaveData.from_dict(raw)
    check(data.secrets_found == 1, "gecilen bolumlerin toplamina kirpiliyor",
          str(data.secrets_found))
    # Goc sonrasi yeni bir bolum sonucu eskiyi silmiyor.
    secrets.record(data, 3, 1)
    check(data.secrets_found == 2, "goc + yeni sonuc toplaniyor",
          str(data.secrets_found))


def test_persists_on_disk() -> None:
    data = SaveData(chapter=6)
    secrets.record(data, 2, 1)
    secrets.record(data, 5, 1)
    write_save(data)
    loaded, status = read_save()
    check(status == "ok" and loaded is not None, "kayit okunuyor", status)
    if loaded is not None:
        check(loaded.secrets_found == 2, "diskten okununca ayni sayi",
              f"{loaded.secrets_found}/{loaded.secrets_total}")


def main() -> int:
    test_totals_come_from_room_data()
    test_replay_does_not_inflate()
    test_legacy_save_is_clamped()
    test_persists_on_disk()

    print("\n=== SONUC ===")
    if failures:
        print(f"{len(failures)} BASARISIZ:")
        for item in failures:
            print(f"  - {item}")
        return 1
    print("Gizli sayaci bolum basina, tekrar oynamak onu sisirmiyor.")
    return 0


raise SystemExit(main())
