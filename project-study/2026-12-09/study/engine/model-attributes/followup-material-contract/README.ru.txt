Создан небольшой read-only lint для будущих намерений по материалам. Он читает уже запечатанные attributes.json и MODEL-ATTRIBUTES-MANIFEST.json, не перечитывает DFF/IMG и не меняет игру.

Это исследовательская схема, которую лаунчер и native engine не потребляют. study-example.json содержит только два учебных случая из 3248 material chunks: скин с четырьмя весами и часть BMX без UV. Его нельзя устанавливать как настройки материалов.

Запуск: python lint_material_intents.py --plan study-example.json
Повтор учебных граничных проверок: python lint_material_intents.py --selfcheck
Второй вариант сохраняет только собственные metadata fixtures/result рядом со скриптом; после запечатывания повторять в новой соседней папке с той же структурой либо сохранять старые результаты.

Проверяются SHA256 исходного metadata и candidate DFF, уникальный ключ kind/targetID/geometryIndex/materialChunkIndex, наличие требуемого UV, PRELIT или явного constant color, достаточное число skin influences и palette, конечность чисел, отсутствие bool вместо ID. Для новых normal/PBR intentions требуются явный UV и tangent policy, объявленные map semantics, hash и color space; numeric material maps не принимаются как sRGB.

16 граничных случаев прошли. В частности, скин отвергает декларацию трёх влияний и palette 31 при имеющемся index 31; часть BMX отвергает требование UV0; отсутствующий PRELIT не считается доступным; NaN/огромное целое/пустой план/дубли/устаревшие pins не получают обычный статический результат.

STATIC_COMPATIBLE_INTENT означает только отсутствие этих явных противоречий в объявленном намерении. Qualification всегда NOT_QUALIFIED; runtimeOrGamePASS и activationAllowedByThisTool всегда false. Coverage учебного примера — 2 из 3248, complete false. Это не доказательство корректности всех материалов.

Наличие четырёх влияний в декларации не доказывает, что выбранный shader действительно их использует. Hash maps здесь проверяется синтаксически, содержимое изображений не читается. Даже успешная декларация normal map остаётся без проверки authored channel semantics, native upload format, tangent basis, pass selector, VBO layout, GLES limits и визуального результата.

materialChunkIndex — идентификатор chunk в исходной metadata, не установленный renderer material/pass ID. Runtime material-slot aliases и plugin handling не восстановлены этим инструментом. Alpha policy разрешено только явно заявить; любое изменение исходной alpha semantics возвращает обязательную внешнюю qualification review. Никогда не выводить alpha mode из одного RGBA и не считать этот lint разрешением на активацию.

Скрипт не загружает native/AMX/плагины, не исполняет донорские builders, не обращается к FTP/БД и не читает секреты. Только запечатанный metadata inventory и выбранный небольшой JSON-файл намерений. Файлы основного запечатанного отчёта model-attributes не менялись.
