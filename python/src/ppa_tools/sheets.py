"""Google Sheets'e satır ekleme (servis hesabı ile).

Robotaksi ekibi takibini Google Sheets'te sürdürdüğü için toplantı aksiyonları
oraya da yazılır; Dataverse ana kaynaktır, Sheets ekibin alışık olduğu görünümdür.
"""

from __future__ import annotations

from typing import Protocol, Sequence


class SatirYazici(Protocol):
    def ekle(self, sayfa: str, satirlar: Sequence[Sequence]) -> None: ...


class GoogleSheets:
    def __init__(self, servis_hesabi_json: str, tablo_id: str):
        import gspread  # opsiyonel bağımlılık

        self._tablo = gspread.service_account(filename=servis_hesabi_json).open_by_key(tablo_id)

    def ekle(self, sayfa: str, satirlar: Sequence[Sequence]) -> None:
        if not satirlar:
            return
        try:
            ws = self._tablo.worksheet(sayfa)
        except Exception:  # gspread.WorksheetNotFound
            ws = self._tablo.add_worksheet(title=sayfa, rows=1000, cols=12)
        ws.append_rows([list(s) for s in satirlar], value_input_option="USER_ENTERED")


class BellekSayfa:
    """Test ve kuru çalıştırma (dry-run) için."""

    def __init__(self) -> None:
        self.sayfalar: dict[str, list[list]] = {}

    def ekle(self, sayfa: str, satirlar: Sequence[Sequence]) -> None:
        self.sayfalar.setdefault(sayfa, []).extend(list(s) for s in satirlar)
