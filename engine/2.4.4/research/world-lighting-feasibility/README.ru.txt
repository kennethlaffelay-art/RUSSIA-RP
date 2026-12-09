Статус: исследование завершено; функции, ассеты и hooks не включены.

Проверены точные Game ARM32/ARM64 из опубликованного2.4.3. Файл
native-inventory.json содержит символы, исходные body-хеши и инструкции.
ARM32-листинги ограничены dynsym-размером, который может включать literal pool;
последние декодированные строки нельзя автоматически считать исполняемым кодом.

34 случая geometry-proof.json выполняют нативные AtomicLightingCB,
SetMaterialProperties, принудительный ReevaluateLightingFlags(true), Select,
снимок очереди и consumer с записью аргументов GL. Эта первая серия намеренно
НЕ является доказательством реального назначения шейдера при отсутствии нормалей.
В ней PRELIT/NORMALS не меняют directional uniforms первого lighting callback.

Следующие32 случая array-gate-proof.json закрывают дополнительный барьер:
нативные emu_ArraysVertexAttrib и ArrayState::SetupDrawState передают в
AssignShader bool наличия атрибута2. AssignShader — именованная граница-стаб:
его bool записывается, затем два точных нативных evaluator вызываются отдельно.
Реальная компиляция/назначение программы не выполняется.

LIGHT без массива нормалей не даёт directional-mask; LIGHT+нормали даёт
0x2000 для одного света/0x6000 для двух. PRELIT сохраняет baked RGB через
shader bit8: в контролируемой серии0x206a(один свет),0x606a(два).
Geometry NORMALS/PRELIT и shader bits относятся к разным пространствам флагов.

source-ambiguity-proof.json: глобальный primary RGB(.2,.1,.05) и отдельно
созданный point RGB(.8,.4,.2),distance10,radius20 порождают БАЙТ-ИДЕНТИЧНЫЕ
native queue packets, uniforms и flags0x206a. Для dynamic-only операции первый
нужно исключить, второй сохранить. Существующий shader input их не различает.
Нельзя универсально убрать повторное солнечное освещение только по номеру Dir1.

Следующий безопасный шаг — отдельный доказанный source tag/scene invariant,
а затем тестируемая DFF-конверсия с реальным хранением нормалей, корректными
швами, bounds и native instancing. Во время текущего ограниченного исследования
это не реализовано: нужны дополнительные lifetime/queue/geometry доказательства.
Массовое включение LIGHT либо генерация нормалей без такого шага не предлагаются.

Ограничения: только конечный ARM64 VM64MiB, synthetic identity-world/object,
пустой список atomic sectors, контролируемая память массивов и местоположения
uniforms. OS/RW-sync/allocator/GL boundaries — именованные стабы из late harness.
Нет GLES-драйвера, DFF loader, buffer upload, LOS, Game/Android/телефона,
runtime hook либо изменения cache/APK. ARM32 — read-only инструкция, не VM run.
