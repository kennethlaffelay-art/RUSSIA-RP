Пассивная связь material formats с текущими native библиотеками.
Дата: 9 декабря 2026 года. Ранее запечатанные отчёты не менялись.

Из локального APK RUSSIA-RP-2.4.3 прочитаны четыре небольших ZIP members: libGame.so и libmultiplayer.so для armeabi-v7a и arm64-v8a. Полные SHA256 каждого member заново совпали с current cache/evidence.json. Библиотеки не извлекались на диск, не загружались через dlopen и не исполнялись. ELF parser читал только headers/dynsym как данные.

Для каждого Game найдено 153 совпадения широкого material/MatFX/car-FX фильтра, из них 133 defined functions. Для каждого MP — 13 совпадений, из них 7 defined functions. Фильтр включает и car plate/dirt interfaces, поэтому это не число shader passes. Списки имён для 32- и 64-битного варианта совпадают; это одинаковая доступная символическая поверхность, а не byte-identical implementation или доказательство одинакового ABI layout.

Game содержит именованные функции MatFX и CCustomCarEnvMapPipeline: stream-read callbacks для env/specular material plugins, registration interface, material getters/setters и OpenGL render callbacks. MP содержит собственные custom car pipeline callbacks и InjectHooks/CreatePipe interfaces. Само наличие имён не доказывает, что какой-либо hook установлен или что конкретная машина проходит этот pipeline.

Отдельный bounded consumer-calls.json пассивно разобрал только три arm64 Game function bodies общей длиной 1020 байт. Использовался установленный host llvm-objdump из NDK r27d, его полный SHA256 и version string сохранены. Input — уже существующая local Game copy, чей SHA256 заново совпал с current APK member. Project .so не был загружен как код. Raw disassembly, numeric operands, адреса и байты функций не сохранялись и не выводились.

В этих существующих bodies статически видны прямые вызовы RwStreamRead; в specular material read callback также видны интерфейсы TextureDatabaseRuntime::GetDatabase/Register и RwTextureRead. В RegisterPlugin body видны вызовы RpMaterialRegisterPlugin/Stream и RpAtomicRegisterPlugin. Это доказывает наличие named consumer interfaces в конкретных pinned bytes. Ветки не исполнялись: startup invocation, actual registration arguments/plugin IDs, texture bank, lookup result и pixels не установлены.

Результат уточняет прежнюю границу: legacy env/specular material fields имеют именованные consumers в текущем Game, а custom car rendering interfaces существуют и в MP. Из этого нельзя заключить, что archived rwtools field names точно равны текущим physical units или что intensity является normalized PBR roughness/metallic. Для такой связи нужен отдельно квалифицированный dataflow и actual pass selector.

Bank search order, GetEntry replacement и duplicate texture-name lookup здесь не исследовались. Это отдельный участок study/cache/native-hook-orchestration/getentry-lookup; до его точных результатов lookup остаётся UNKNOWN. Наличие MatFX/specular texture имени в TXT и наличие RwTextureRead в функции не складываются автоматически в runtime PASS.

Артефакты: symbols-evidence.json — pinned ELF metadata и selected symbol names; consumer-calls.json — только named direct-call/body-hash witness для трёх arm64 функций; соответствующие inspect_*.py сохраняют только собственные metadata JSON. Для повторной проверки сохранять существующий seal и запускать в отдельной соседней папке той же структуры. Данные не являются новым renderer configuration.

Ни Game/GPU/VM/эмулятор, ни native/AMX/плагины, ни донорские builders не исполнялись. Только доверенный host disassembler читал ELF как данные. Кэш, материалы, клиент, сервер, SQL и FTP не менялись, binary assets не экспортировались. Физический телефон, render pass selection, VBO layout, FPS и отсутствие крашей не проверялись.
