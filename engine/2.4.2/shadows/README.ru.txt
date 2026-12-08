Кандидат пакетной отрисовки фильтра теней, база RUSSIA RP 2.4.1.

Изменение реальное, но узкое: исходные пять взвешенных выборок каждого
горизонтального/вертикального прохода отправляются одним native RW draw
вместо пяти. На одну карту это 2 вызова вместо 10. Число выборок, фрагментов,
размер 1024², веса 16/64/95/64/16 (сумма255), целочисленные смещения,
LINEAR/CLAMP, две промежуточные карты, предел2 исходных карт и бюджет2ms
сохранены. Геометрия развёрнута из strip в точно те же два треугольника
(0,1,2), (2,1,3) для каждой выборки с прежним порядком смешивания.

Цена: 30 вершин вместо20 на проход, 840B вместо560B. Полноэкранная
фрагментная работа не уменьшилась; ускорение FPS телефона не заявляется.
Меньше native submission/draw overhead — проверяемое улучшение, качество
сравнивается с прежним фильтром побайтно на фактическом GLES2 и GLES3.

Изменены shadow_filter.cpp и shadow_v2.cpp, добавлен draw_callback_guard.h.
Остальные platform/API/hook файлы являются точными копиями прежней базы.
Новых world/HUD hooks, GL-команд на CPU producer, собственных Flush/waits,
изменений original shadow pixels, APK/cache/release здесь нет.

Защита адаптера: до выделения scratch/state changes проверяется известный
native Im2D device callback, его ABI-поле и полный ограниченный machine-code
блок из pinned libGame. Неизвестный указатель отвергается до чтения чужого
кода. Это условие стабильного известного драйвера, а не lifetime lock:
произвольная конкурентная/реентрантная замена после проверки не закрыта.
Pinned Im2DOpen/SetSubmit writers устанавливают один и тот же target;
именованный direct writer в Game вызывается из _rwOpenGLSystem, в MP не
обнаружены соответствующие imports/имена. Неизвестные hardcoded/indirect
foreign writers не объявляются невозможными. Перезапуск engine посреди
manager epoch не входит в прежний owner-thread/lifecycle контракт.

native-batch-probe.json: реальные ARM32/64 инструкции публичного RW wrapper,
native submission, ArrayState и очереди; memcpy/GL/OS/shader boundaries —
ограниченные явные stubs. Проверяет count30/stride28/840B, самостоятельное
копирование payload до возврата (исходник затем затирается), mode0 copy и
отдельный native RQ producer/consumer до glDrawArrays(TRIANGLES,0,30).
Это не запуск реального Game или проверка телефона.

precision-geometry-oracle.json: более агрессивное объединение пяти выборок
в три bilinear taps отвергнуто и не включено. При допустимой binary16
точности mediump исходного native shader найдено отклонение до32/255.
Новый batch сохраняет исходные целочисленные UV и не имеет этой проблемы.

GPU fixture:
python build_batch_fixture.py
shadow_batch_fixture --gles 2 --out <owned-prefix>
shadow_batch_fixture --gles 3 --out <owned-prefix>
Исходный фильтр с единственной QA-заменой namespace компилируется рядом с
кандидатом; оба используют одну queued-RW модель и byte-exact native GLSL.
Дополнительно тестируются прежние state/failure/resource/owner/budget пути
и фактическая shared helper проверка чужого/модифицированного callback.

Окончательная интеграция и ARM-сборка принадлежат root. Предварительный GPU
fixture515ff234 заменён fixture10fb7bc0, включающим проверки callback guard.
Текущие точные hashes/границы находятся в fixture-build.json и handoff.json.
