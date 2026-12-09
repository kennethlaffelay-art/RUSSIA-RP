Дополнение: маленькие legacy GTA material fields и границы их интерпретации.
Дата: 9 декабря 2026 года. Ранее запечатанные отчёты не менялись.

Проверены 2123 payloads 0x253f2f6 по 28 байт и 3195 payloads 0x253f2fc по 24 байта. Использован первичный архивный parser автора aap/rwtools, commit f00a861451371fe1435e21b0404722eff7389686: src/dffread.cpp Git blob 04a04bf197b972a153a9b659612e2c0e833e37be, строки 1194–1212. Numeric chunk IDs сверены с include/renderware.h того же commit, Git blob 984d6dd9cc6e855dad250c5dc8d7571d685ae234, строки 111/115. Источник: https://github.com/aap/rwtools/blob/f00a861451371fe1435e21b0404722eff7389686/src/dffread.cpp#L1194-L1212 (проверен 2026-12-09 через connected GitHub и web).

По этой reference layout первый тип читается как float specularLevel, 20-байтовое поле specularName и последние четыре пропускаемые байта. Во всех 2123 случаях имя vehiclespecdot64; level находится в диапазоне 0–1, ненулевых значений 2121. Это поле с таким именем в reference tool, не доказанный runtime texture lookup текущего mobile-клиента.

Второй тип читается как четыре float reflectionChannelAmount, затем reflectionIntensity и последние четыре пропускаемые байта. Все числа конечные. Диапазон поля intensity 0–10.100000381469727, ненулевых значений 2822, значений больше 1 — 88. Четыре остальных поля тоже не ограничены общим диапазоном 0–1. Это не готовые PBR-параметры и не доказательство ошибки. Runtime units, преобразования и трактовка текущим SA mobile pipeline этим parser reference не устанавливаются.

Практическое правило: сохранить исходные поля и не преобразовывать intensity напрямую в roughness, не подставлять в metallic и не зажимать данные в 0–1 только из-за общего названия «reflection». Для новой физической модели материалов нужна явная authored mapping с визуальной qualification. Архивный PC-era tool задаёт полезный stream reference; он не доказывает текущий Android ABI или использование конкретного поля в shader.

Эта проверка не читала заново полные 94 DFF. Пройдено 25 542 chunk headers, 306 504 байта; сами маленькие payloads заняли 136 124 байта. Всего bounded read 442 628 байт. Каждый payload SHA256 заново совпал с уже запечатанным followup-matfx inventory. Полные исходные и candidate DFF hashes унаследованы из ранее названных sealed receipts. На выходе только числовая metadata и имена, без бинарных assets и без raw payload dump.

Границы остаются явными: имена и поля не означают активный render path, texture registration/priority, отражённые pixels, новый normal mapping или PBR. Содержимое padding не трактовалось как float. Никакие native/AMX/плагины, builders, Game/GPU/эмулятор не исполнялись. Кэш, материалы, клиент, сервер, FTP и SQL не менялись.
