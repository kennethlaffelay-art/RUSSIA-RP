Следующий графический шаг: анизотропная фильтрация и точность материалов

Статус: исследование. Ничего не включено в движке, APK или настройках.
Проверены точные Game/MP из выпущенного 2.4.1, ARM32 и ARM64. Native код
исполнялся только ограниченно в Unicorn над синтетической памятью; GL,
выделение памяти и OS mutex на границах теста были явными заглушками.

Что уже существует в настоящем Game

RQTexture::SetAniso(RQAnisoMode) существует на обеих ABI. Это виртуальный
метод RQTexture и ES2Texture. Реальный конструктор RenderQueue связывает
opcode23 с RQ_Command_rqTextureAniso(char*&). Producer записывает
texture pointer и enum в обычную очередь. Consumer читает тот же пакет,
выбирает unit 5, привязывает texture handle и для enum 0 передаёт
glTexParameterf(GL_TEXTURE_2D,GL_TEXTURE_MAX_ANISOTROPY_EXT,2.0), а для
enum 1 — 4.0. Для enum 2 и 0xffffffff вызова TexParameter нет. Это не метод
выбора произвольного 16x и не подтверждение фактического семплирования GPU.

Native producer сначала сравнивает и обновляет свой cached enum. Только
затем проверяет RQCaps byte 7. При false команда не создаётся. После
последующего перехода cap false→true повтор того же режима также ничего
не создаёт, потому что cache уже обновлён. Поэтому простое включение
флага после загрузки не доказывает применение фильтра к существующим
текстурам и потребовало бы отдельной политики безопасной инвалидации.

Native CheckAniso() на обеих ABI безусловно записывает false в
AnisoAvailable. Точный direct-call найден из DoGameState. В теле функции
нет обращения к GL extension query. Связь со всеми возможными startup
записями RQCaps и динамическими патчами здесь не замкнута; эти два поля
нельзя объявлять одной и той же переменной или живым runtime значением.
Безусловное изменение capability на true не является безопасной реализацией.

Проверки

sampler-consumer-vm.json: 14 контрольных случаев / 2 ABI. Реальные инструкции
CheckAniso и consumer; GL import записывает вызовы и возвращается. Это
доказывает decoded payload, GL аргументы, 2x/4x/unknown enum, но не GL driver.

sampler-producer-vm.json: 12 контрольных случаев / 2 ABI. Реальные конструктор
очереди и producer; synthetic threaded mode 1, свободный ring, mutex/heap
stubs. Проверены cached same/different, cap 0/1, opcode 23 → точный consumer,
размеры packet и cap transition. ARM64 out-of-line чтение cap проверено
как точные две native инструкции, а не заменено stub. Worker, конкуренция,
внутренний Flush и жизненный цикл текстур в этих 12 случаях не проверяются.

sampler-direct-callers.json — только точные immediate branch цели. Отсутствие
прямого вызова SetAniso не означает отсутствие виртуальных вызовов.
texture-vtables.json показывает соответствующие слоты обеих ABI. Реальные
receiver instances, непрямые callers и полная closure записей пока не доказаны.

Безопасный план будущего внедрения

1. На настоящем native GPU owner проверить точное extension имя и получить
   MAX_TEXTURE_MAX_ANISOTROPY_EXT. Ограничить запрос доступным значением,
   учитывать поддержку 2x/4x; при отсутствии extension оставить исходный путь.
2. Использовать registry текстур с доказанным происхождением из конкретного
   world/car/skin resource entry. GLSL профиль, unit, GLuint или одно имя
   текстуры не доказывают её назначение: интерфейс использует общие пути.
3. Привязать registry к native object lifetime, context generation и deletion.
   Учитывать повторное использование адресов/GLuint и общие экземпляры
   текстур между world/UI. Не менять UI, atlas, render targets, depth,
   маски и неподтверждённые ресурсы.
4. Сохранить native queue transport и state cache. Не вызывать GL на producer
   потоке. Сначала доказать GPU owner и синхронизацию, затем управляемый
   consumer boundary с fallback; не добавлять слепой глобальный GL hook.
5. Проверить реальные min filters/mips/compressed fallback, GL errors,
   повторную загрузку и контекст. Сравнить сцены под углом и framecost на
   телефоне. Сейчас нельзя обещать визуальный эффект или FPS.

Точность цветов и нормалей

Снятые материалы намеренно используют lowp RGB для uniform цветов и части
итоговых значений. Новые lighting transforms сохраняют эту декларацию и
авторские clamp/shoulder/alpha. highp нормаль/вектор взгляда и highp сумма
света улучшают попиксельный расчёт, но не восстанавливают точность, уже
потерянную при lowp хранении исходного uniform цвета либо итогового fcolor.
Нельзя по desktop/emulator GPU утверждать точность lowp на реальном телефоне.

Спецификация задаёт только нижнюю границу precision; реализация может дать
больше. lowp имеет гарантии диапазона (-2,2) и абсолютной точности 2^-8;
actual precision доступна через glGetShaderPrecisionFormat. Повышать цветовые
uniforms следует согласованно в обоих шейдерных этапах, с проверкой metadata,
GL link, изображения и стоимости на устройствах. Это отдельный кандидат,
не включённый в текущий transform из 56 профилей.

Сейчас highp нормаль интерполируется после исходного skin Btl и нормализуется
в fragment с защитой нулевого/малого вектора. Нынешний normaladapter делает
inverse-transpose ObjMatrix; авторская нормаль костей Normal*mat3(Btl)
сохраняется. Это не физическиполныйinverse-transpose смешанной boneматрицы
при произвольном nonuniform bone scale, не tangent normal map и не новые
данные поверхности. Исправление bone space потребует отдельной вендорной
семантики и тестов, чтобы не сломать готовые анимации и нормали кеша.

Источники

Khronos EXT_texture_filter_anisotropic: per-texture параметр, значения,
cap query и implementation-dependent качество/стоимость:
https://registry.khronos.org/OpenGL/extensions/EXT/EXT_texture_filter_anisotropic.txt

Khronos GLSL ES1.00 §4.5.2: минимальная точность, необязательный fragment
highp в ES2 и implementation-dependent больший precision:
https://registry.khronos.org/OpenGL/specs/es/2.0/GLSL_ES_Specification_1.00.pdf
