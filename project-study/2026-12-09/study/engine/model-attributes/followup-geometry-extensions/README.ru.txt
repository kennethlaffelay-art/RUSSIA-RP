Дополнение к границам core vertex attributes: geometry mesh-extension stubs.
Дата: 9 декабря 2026 года. Ранее запечатанные отчёты не менялись.

У всех 1090 geometry выбранных 94 моделей найден 0x253f2fd payload ровно из четырёх нулевых байт. После первого нулевого слова в этих payloads нет никаких данных. Значит именно эти mesh-extension payloads не скрывают дополнительные vertex/UV/RGBA массивы.

Это полезное уточнение прежнего общего ограничения «opaque extensions не интерпретированы». Primary aap/rwtools описывает отдельные vertex/UV/color/material arrays только для ненулевого mesh-extension flag; нулевой flag немедленно завершает read. Здесь данные короче любого такого массива. Reference: src/dffread.cpp, commit f00a861451371fe1435e21b0404722eff7389686, Git blob 04a04bf197b972a153a9b659612e2c0e833e37be, readMeshExtension со строки 595: https://github.com/aap/rwtools/blob/f00a861451371fe1435e21b0404722eff7389686/src/dffread.cpp#L595-L643 (проверен 2026-12-09).

Дополнительный night vertex-color chunk 0x253f2f9 в geometry extensions не найден. Это согласуется с основным core PRELIT inventory, но не превращается в универсальное утверждение о любых custom plugins, runtime-generated colors, tangent buffers или GPU bindings. Другие extension types только перечислены по ID/размеру; arbitrary opaque payloads как chunks не разбирались.

Проверка прочитала только 8342 заголовка chunks и 1090 четырёхбайтовых prefixes, всего 104 464 байта. Полные исходные DFF hashes унаследованы из sealed attributes.json и не хэшировались заново этим узким follow-up. Root length, выбранные geometry counts и границы verified при обходе; это не свежая whole-file integrity certification всей IMG.

Результат применим к этим 73 машинам и 21 скину. Он не покрывает все объекты, аксессуары, модели донора или другие поколения кэша. Реальный renderer может создавать собственные attributes; источник и fallback для них требует отдельной квалификации.

Созданы только metadata JSON/TXT и read-only auditor. Assets, клиент, сервер, cache recipes, SQL и FTP не менялись; Game/GPU/VM/эмулятор не запускались, binary assets не экспортировались. Ни skin/pass selection, ни физический результат отображения не проверялись.
