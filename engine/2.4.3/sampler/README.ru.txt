Анизотропная фильтрация существующих mip-текстур — отдельный кандидат

База: выпущенная 2.4.2, code96. Исторический renderer, APK, кеш и ресурсные
байты этим модулем не изменялись. Здесь нет установки native hooks.

sampler_core.cpp — небольшой общий C++ модуль с явной таблицей семи GL/EGL
функций. Он не выделяет память, не хранит GLuint/context в кеше и не создаёт
свет, геометрию, текстуры, шейдеры или другой поток. Android ARM32/64 прошли
компиляцию; тот же исходник исполнялся как native Windows DLL без CRT.

Контракт вызова

Вызывающая native-обвязка обязана сначала доказать точный call site штатного
RQ_Command_rqTextureMipMode → glTexParameteri. Иные вызовы, reentry и
неподтверждённый код должны идти прямо в original. Этот модуль сам не
распознаёт адреса Game и не подменяет общую GL библиотеку.

1. Если original существует, он вызывается ровно один раз первым, с исходными
   аргументами. Без original модуль не должен устанавливаться вызывающей стороной.
2. Дополнительная работа только при target=GL_TEXTURE_2D,
   pname=GL_TEXTURE_MIN_FILTER и одном из четырёх mip-фильтров 0x2700..0x2703.
3. Нужен текущий EGL context и распознанная строка OpenGL ES >=2. Числовые
   patch-компоненты версии разрешены; повреждённые версии отвергаются.
4. Нужен отдельный точный token GL_EXT_texture_filter_anisotropic; substring
   не считается поддержкой. Сканирование строки ограничено 65536 байтами.
5. MAX_TEXTURE_MAX_ANISOTROPY_EXT должен быть конечным и >=2. Связанный
   GL_TEXTURE_2D должен быть ненулевым. В ES3 отдельный bound sampler !=0
   означает original-only: его параметры перекрывают параметры texture object.
   GL_SAMPLER_BINDING на ES2 никогда не запрашивается.
6. Собственный запрос ограничен min(4, hardwareMAX), как штатный native 4x
   режим. Существующее конечное значение >= цели сохраняется без setter:
   чужие/штатные 8x или16x не понижаются. Некорректное existing<1/NaN/Inf
   тоже означает original-only. В остальных случаях glTexParameterf меняет
   только GL_TEXTURE_MAX_ANISOTROPY_EXT у уже связанного texture object.

Вызовов glGetError, очистки ошибок, glBindTexture, glActiveTexture,
glUseProgram, framebuffer binds и межпоточных ожиданий внутри core нет.
Таблица API и Result принадлежат вызывающей стороне. Нельзя собирать этот
код с -ffast-math/-ffinite-math-only: отказ при NaN/Inf проверяется обычными
IEEE floating-point сравнениями. Текущие проверенные команды используют -O2.

Область эффекта и важная сохранность состояния

Это MIP-TRIGGER, а не утверждение «только world/car/skin» либо «интерфейс
всегда исключён». Shared native пути могут обслуживать и другие ресурсы.
Параметр сохраняется в texture object: последующий MIN=LINEAR/NEAREST не
сбрасывает его. Отключение обвязки прекращает новые изменения и не выполняет
undo. Принудительный reset1 без доказанного ownership здесь отсутствует.
Поздний штатный SetAniso может снова поменять параметр; native RQ cached enum
этим модулем не переписывается. Политика применяется при достижимом native
mip setter, а не ретроспективно ко всем уже загруженным текстурам.

Проверки

core-test-report.json: 66 сценариев,302 проверки actual compiled core с явными
синтетическими GL callback. Покрыты все четыре mip enum, foreign/nonmip,
missing API, отсутствие context, malformed/version/extension, cap2/2.5/4/16,
NaN/Inf, bound sampler, existing8/16, original-first и отсутствие кеширования
между контекстами. Это тест native C++ логики, а не настоящего GL драйвера.

host-gl-report-es3.json: 40 проверок в собственном Windows EGL pbuffer,
ANGLE/Intel UHD/D3D11, actual OpenGL ES3.0.0, hardwareMAX16, framebufferRGBA8.
Тот же C++ DLL меняет настоящий sampler state с1 на4. Проверены сохранность
active unit/binding/program/FBO/VBO/min/mag/wrap, отдельный bound sampler,
existing8, pending GL_INVALID_ENUM без drain, отсутствие новой GL ошибки.
На трёх наклонных projective-проекциях analytical RGB текстуры core1→4
сравнивается с тем же GL/shader/texture при разрешении1024², anisotropy1,
затем независимом box downsample16 samples/pixel до256². RGB RMSE в байтах:
25.82→5.76;22.34→4.09;30.14→8.64. Это bounded quality fixture, не сцена Game,
не физически точный универсальный эталон фильтра и не обещание такого же
выигрыша любой игровой текстуре. Alpha во всех парах byte-exact.
Один отдельный full-resolution texel-center flat control также byte-exact;
это не общая гарантия неизменности всего HUD. Финальные9 PNG имеют suffix-es3.
Неверсионированные9 PNG/host-gl-report.json — история первого запуска.

requested-es2-attempt.json: запрошенный context2 фактически сообщил ES3.0.0.
Поэтому actual ES2 driver qualification не заявляется. ES2 ветка core
проверена синтетически, а ARM ABI — compile-only. Никаких AVD, запуска Game,
физического телефона, замеров FPS/энергии либо новых production hooks здесь нет.
Host helper требует резерв >=600MiB; весь собственный каталог <20MiB.

Воспроизведение

python build_core.py
python test_core.py
python test_host_gl.py 3

Для build нужен уже установленный официальный NDK r27d, для GL — существующий
Windows SDK emulator ANGLE. Установка/скачивание SDK не выполняется.
Независимая QA и native call-site/обвязка находятся в соседних owner scopes;
их отчёты должны отдельно связывать точные source/binary hashes.

Авторитетные спецификации

EXT_texture_filter_anisotropic: per-texture параметр, default1, minimum cap2,
зависимость качества/стоимости от реализации и sampler-object override:
https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_filter_anisotropic.txt

OpenGL ES3.0.6 §3.8.2: SAMPLER_BINDING запрашивается GetIntegerv, bound sampler
перекрывает sampling state texture object:
https://registry.khronos.org/OpenGL/specs/es/3.0/es_spec_3.0.withchanges.pdf
