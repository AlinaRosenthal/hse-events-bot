import pandas as pd
import requests
from io import StringIO
from typing import List
from models import Event
from datetime import datetime, timedelta

class GoogleSheetsClient:
    def __init__(self, sheet_url: str):
        self.url = sheet_url

    def get_events(self) -> List[Event]:
        try:
            res = requests.get(self.url, timeout=30);
            res.encoding = 'utf-8'
            df = pd.read_csv(StringIO(res.text));
            df.columns = [str(c).strip() for c in df.columns]
            events = []
            for idx, row in df.iterrows():
                if pd.isna(row.get("Название")): continue

                ints = str(row.get("Интересы", "")).lower().replace(';', ',').split(',')

                # Улучшенная очистка ссылок
                def get_clean_link(val):
                    if pd.isna(val): return ""
                    v = str(val).strip()
                    # Если в ячейке прочерк, "nan", "нет" или просто текст без http — считаем пустой
                    if v.lower() in ['nan', '-', '—', 'нет', 'none', 'tba'] or not v.startswith('http'):
                        return ""
                    return v

                events.append(Event(
                    id=str(idx),
                    title=str(row.get("Название", "")).strip(),
                    date=str(row.get("Дата", "")).strip(),
                    time=str(row.get("Время_начала", "")).strip(),
                    campus=str(row.get("Кампус", "")).strip(),
                    location=str(row.get("Адрес", "")).strip(),
                    interests=[i.strip() for i in ints if i.strip()],
                    format=str(row.get("Формат_мероприятия", "")).strip(),
                    description=str(row.get("Описание", "")).strip(),
                    registration_required="регистрац" in str(row.get("Доступность", "")).lower(),
                    link=get_clean_link(row.get("Ссылка")),
                    reg_link=get_clean_link(row.get("Ссылка_регистрации"))
                ))
            return events
        except Exception:
            return []

    def filter_events(self, events: List[Event], f: dict) -> List[Event]:
        res = events
        # Фильтр по интересам (частичное вхождение слова "Бизнес" в "Бизнес и предпринимательство")
        if sel_i := f.get('interests'):
            res = [e for e in res if any(si.lower() in " ".join(e.interests).lower() for si in sel_i)]
        if (v := f.get('campus')) and v != "Любой": res = [e for e in res if v.lower() in e.campus.lower()]
        if (v := f.get('format')) and v != "Любой": res = [e for e in res if v.lower() in e.format.lower()]
        if (v := f.get('access')) and v != "Любая":
            if "открытые" in v.lower(): res = [e for e in res if not e.registration_required]
        if (v := f.get('date')) and v != "Любая":
            now = datetime.now(); t = ""
            if v == "сегодня": t = now.strftime("%d.%m.%Y")
            elif v == "завтра": t = (now + timedelta(days=1)).strftime("%d.%m.%Y")
            if t: res = [e for e in res if t in e.date]
        return res