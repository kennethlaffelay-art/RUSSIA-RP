# Транспорт света для отдельного собственного прохода

Статус: рабочий изолированный C++ компонент, **в игровом клиенте выключен**.
Он не установлен как sidecar штатной RQ и не записывает alias в native cache.
Опубликованные2.4.4/2.4.5, Game/MP, APK, кэш и сервер не изменяются.

Producer и consumer используют одну ограниченную SPSC-очередь из128 команд.
Очередь владеет копией каждой команды, включая три источника света. Запись
пакета предшествует release публикации head; consumer читает head с acquire
до копирования. После копирования consumer публикует tail с release; producer
видит tail с acquire перед повторным использованием ячейки. Потоки не читают
изменяемые таблицы друг друга. Допустим ровно один producer и один consumer.

Producer знает точные SHA256 исходных candidate-пар из отдельной allowlist12
вариантов V4. Ticket содержит token объекта, generation, context epoch и slot.
Ticket не разрешает доступ к памяти объекта и не доказывает native lifetime.
Consumer отдельно проверяет фактическую успешную линковку, тот же source digest,
epoch и исключительное владение program. Для live-интеграции эти сведения должен
предоставить доверенный адаптер на потоке контекста после реального GL_LINK_STATUS.

Все Create/Rebuild/Destroy/Context/Enable/Draw упорядочены одной очередью.
При заполнении очереди хранится одна deferred control-команда; producer временно
возвращает RouteOriginal для новых draw и не разрешает другому control обогнать
отложенный Destroy/Context. Здесь нет ожидания consumer, spin или Flush. Caller
сохраняет исходную отрисовку, пропуская только новый проход, либо явно планирует
исходный fallback. Нельзя потерять исходный Game draw при отказе новой очереди.

Таблица consumer хранит tombstone generation даже после Destroy, поэтому старый
Create нельзя воспроизвести после повторного использования адреса. Повторный
Create сначала отзывает прежнее владение. Context loss отзывает все записи и
вызывает retire с флагом lost; такой callback не должен удалять старые GL-имена
уже в другом контексте. Освобождение failed/unqualified build остаётся обязанностью
самого build callback; component не удаляет program, которым он не владеет.

RAII-область задаёт World3D/entity/frame явно. Другой/HUD scope, переполнение
стека, несовпадение frame/entity, отключение эффекта и невалидные маски дают
полный нулевой пакет только для собственной программы. Для stock, failed link,
unknown/stale ticket используется отдельный original callback, который вообще
не принимает световые uniforms. Отключение эффекта не снимает callback: он остаётся
нулевым писателем, пока живы owned programs. Для снятия producer сначала ставит
Destroy всех своих записей, затем отдельный Quiesce в ту же очередь и перестаёт
принимать новую работу. canDetach требует consumer ACK этого Quiesce, пустую
очередь и отсутствие owned programs. Просто пустая consumer-таблица не доказывает
отсутствие ещё отложенного Create у producer; эта гонка покрыта отдельным тестом.
Consumer также отвергает рекурсивный pump из build/draw/retire callback: следующая
команда Destroy/Context остаётся в очереди до завершения текущего draw. Callback
не должен отдельно разрушать контекст или вмешиваться в чужой renderer.

Перед каждым owned draw формируются12 GLSL uniform-объектов,42 float-значения:
MaterialEmissive содержит три радиуса и role tag, MaterialDiffuse — tint, три пары
позиция/RGB — исходные выбранные источники, три rrpH_Spot — axis/outer и rrpH_Cone —
inner/mask. Все lanes обновляются или обнуляются. Это логические GLSL имена нашего
прохода, не native uniform IDs. Consumer callback должен загрузить весь пакет до
своего draw; отдельный GPU proof проверяет реальную загрузку и пиксели.

Канонизация отклоняет нецелые маски, NaN/Inf, неизвестные роли, несовместимые роли
point/spot и выходящие за заданные bounds поля. Невалидный отдельный источник
обнуляет все его поля. Point и spot различаются явно; directional sun не принимается.
Контракт V4 отличается от native kind1: нормализация axis, smoothstep cone и
(1-d²/r²)² намеренно не объявляются эквивалентом native linear cone/(1-d/r)².
Исходный RGB уже может содержать camera fade; второй вклад существующих native
directional lights нельзя бесконтрольно прибавлять к тому же освещению.

На Windows x64 очередь занимает44160байт, producer3296, consumer3744 — всего
51200байт фиксированного состояния без тестового sink. Snapshot176, uniform
packet168байт. Это размеры структур конкретного ABI, не FPS/пиковая память игры.
Core использует Clang lock-free uint32 atomics и фиксированные массивы без heap,
mutex, std::thread, libc/CRT вызовов. Стандартные арифметические/memory compiler-rt
helpers для ARM статически включены в тестовый fixture, а не новый allocator.

Проверки разделены: actual freestanding Windows DLL (664 детерминированные
проверки и200000 команд в двух host threads), компиляция трёх NDK ABI,664
детерминированные проверки инструкций отдельно в ARM32/ARM64 VM. TSAN не выполнялся.
VM не доказывает Android threading, GPU или native RQ. Нужны отдельно реальный
source/context/geometry ownership, порядок native queue, lifetime/reset/kill,
валидные матрицы/CCW/highp/derivatives и тест на физическом игровом клиенте.

Дополнительный end-to-end GPU fixture использует только отдельный owned EGL
контекст и те же V4 исходники. Его отчёты не превращают этот компонент в live Game
адаптер. Код, compile-failure первой попытки и все source/build receipts сохранены.

Финальный OWN-pass GPU fixture прошёл все12 source policies:30 owned draw,
1260 проверок реального glGetUniformfv и23 byte-exact сравнения с собственными
native baseline programs. Все GL callbacks работают на consumer/context thread;
отдельный producer thread только ставит команды. Выполнены настоящий failed
GL_LINK_STATUS, повторное использование того же owned GL program с новой
generation, wrong epoch/unknown/duplicate/fallback isolation и Quiesce ACK.
Проверялись широкие конусы V4(.95/.7). Узкие конусы и точность inversesqrt не
объявляются квалифицированными этим тестом; V5 является отдельной работой.

Повторная проверка создаёт новые папки run-/bridge-, не перезаписывая результаты:

```text
python build_and_test.py
python run_native_vm.py <new-build-run/report.json>
python build_gpu_bridge.py
python run_gpu_pass.py --gpu-lease granted --bridge-report <new-bridge/build-report.json>
```

prepare_sources.py нужен только при генерации отсутствующего qualified_sources.h
из ранее связанных V4/native файлов. SDK/NDK и Python packages остаются внешним
toolchain; ключи/пароли, исходный большой Game или TEXDB этому компоненту не нужны.
