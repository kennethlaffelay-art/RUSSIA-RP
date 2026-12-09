Дополнение к частично разобранному standalone peds.col.
Дата: 9 декабря 2026 года. Основной COLLISION-MANIFEST и guide не менялись.

Current-pinned peds.col содержит 30 диагностических COLL signature candidates. В трёх местах следующий candidate начинается на один байт раньше объявленного конца предыдущего. Это не просто неясность face stride: обычный declared-length обход библиотеки не совпадает с такими границами. Прямой framing check не объявляет все 30 candidates валидными records и не является алгоритмом исправления или resynchronization.

Обычная record-length интерпретация закреплена primary DragonFF col.py на commit d17450e7b694044b3c23232f3d5300f9d5e2732a, строки 310–353: https://github.com/Parik27/DragonFF/blob/d17450e7b694044b3c23232f3d5300f9d5e2732a/gtaLib/col.py#L310-L353 (проверен 2026-12-09).

Статическая несогласованность conventional COLL framing не устанавливает актуальный crash/physics bug. Файл находится в target manifest, но это отдельный вопрос от факта загрузки. Дополнительная проверка current-pinned data/default.dat показала единственный COLFILE — weapons.col. В нём нет peds.col; в уже pinned data/gta.dat, SAMP/gta.dat и двух loader configs прямого peds.col reference также не найдено. Все эти области проверки и их hashes указаны в framing-evidence.json.

Отсутствие прямых declarative references не исключает hardcoded, implicit или более позднюю native загрузку. Такой вызов не наблюдался. Поэтому этот asset нельзя связывать с текущими проблемами интерьера или объявлять обязательным runtime blocker по одному факту наличия в кэше.

Для будущего validator нужны раздельные результаты: file pin совпал; conventional format qualification неполная/несогласованная; active loader reachability UNKNOWN. Самостоятельная правка record lengths, вставка трёх байт, конвертация формата или подмена другого peds.col без native contract запрещены самим отсутствием доказанного соответствия — этот инструмент ничего подобного не делает.

Прочитаны только маленький 21-КБ source, 577-байтовый config, небольшой embedded target manifest и существующий config metadata report. Game/native/VM/GPU не исполнялись, assets и мод не менялись, binary bytes и raw payloads не экспортировались. Диагностические offsets сохраняются как file-format metadata; никакой runtime exploit/crash sequence не создавался.
