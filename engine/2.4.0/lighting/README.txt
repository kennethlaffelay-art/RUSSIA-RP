RUSSIA RP — направленное освещение материалов, 8 декабря2026

Готовый модуль: lighting_transform.cpp/.h, makeLightingCandidate в
namespace rrp::materials. Использует существующий Candidate из
../materials/material_transform.h. Включается перед прежним makeCandidate
в уже защищённом linkWithMaterialCandidate; отдельные native offsets/hooks
этот модуль не устанавливает. Источники предыдущей2.3.0 не изменялись.

Что действительно меняется

У поддерживаемого семейства directional+specular+envmap освещение и блик
раньше считались в вершинах. На больших треугольниках максимум блика внутри
треугольника мог пропадать. Теперь нормаль и направление взгляда передаются
в fragment shader, нормализуются там, и прежние diffuse/specular/envmap
формулы вычисляются на каждый пиксель. Это относится к захваченному
семейству материалов; автомобиль или тип модели по имени не угадывается.

Коэффициенты.94/.31/.69/10/2/.72 и EnvMapCoefficient сохранены. Существующие
rrWrap/rrShoulder/rrDiffuse ветки качества сохранены с их коэффициентами.
Ambient, MaterialEmissive, прозрачность, texture alpha и fog сохраняют
свои формулы и порядок. Новых источников света, теней, PBR/HDR, roughness,
normal maps, моделей или headlight bridge модуль не добавляет; скелеты и
анимации не заменяются.

Безопасный профиль

Точное целое сочетание vertex+fragment сопоставляется токенами с9 парами,
полученными из bounded MP builder capture и финального Game rewriter для
flags0x2042/0x2062/0x2462 и всех4 контролируемых quality значений.
Комментарии/форматирование не меняют токены; незнакомые формулы, объявления,
preprocessor, embeddedNUL, oversizedsource или повторная обработка отклоняются.
Неизвестный материал остаётся на прежнем пути.

Отдельное расширение skin_transform.cpp/.h: makeSkinLightingCandidate.
28 точных skinned профилей сохраняют весь исходный Btl/BoneWeight/indices
код3/4весов и DirBackLightDirection. Только числовая длина Bones[N] допускает
параметризацию: N от3 до768, кратное3, без выражений/знаков/leadingzero.
120 финальных пар захвачены с реальным exported RQMaxBones16/32/64; исходные
MP инструкции умножают его на3. Исходная компиляция остаётся gate для бюджета
конкретного устройства. Прежняя skin rrWrap=.30/1.30 сохранена отдельно от
static rrWrap=.12/1.12. Порядок интеграции Skin→Lighting→старый Envmap.

Число varying vectors не увеличивается: используются бывшие vE/Out_Spec
слоты для highp normal/view. Сохраняются существующие guards fragment highp,
compiler/varying budget, GL context, shader ownership, rollback и original
link fallback из material_link.cpp. Новые uniform значения не требуются:
существующие именованные uniform перемещены из vertex в fragment stage.

Проверки

Официальный AndroidNDKr27d, armv7/arm64/x86_64, -Wall -Wextra -Werror.
build-report.json фиксирует входы и артефакты. Своё исполнение fixture:
lighting-fixture --gles 2 --out PREFIX; либо --gles 3 --out PREFIX.
skin-fixture использует те же аргументы; его сборка описана в skin-build-report.

Actual Android GLES2 и GLES3: по350/350 проверок,9/9 профилей. Проверены
компиляция/линковка, CPU reference освещения в5 точках каждого профиля,
постоянная нормаль, отсутствие envmap/specular, emissive/alpha/fog,
восстановленный блик в середине крупного треугольника и строгий fallback.
Skin actual GLES2/GLES3: по5494/5494 проверок,28профилей с Bones48/96/192 и
двумя позами, все3/4веса ненулевые. Проверены CPU reference backlight/normal,
diffuse/specular/envmap/fog/alpha, сохранность geometry/coverage в тех же
позах и фактическое движение от weighted rotated/transformed bone matrices.

До добавления root normal_math: integrated wrapper по848/848 наAPI2/3.82valid профиля
(45прежнихEnvmap+9directional+28skin) и5прежних invalid originals. Проверены
production link wrapper, rollback, прежние shader objects/sources/attachments,
current/deleted/shared ресурсы и строгий fallback. Независимый seal:
../validation/lighting-material-independent-qualification.json. Это точная
историческая версия wrapper2cb535…; новый root wrapper с inverse-transpose
normal_math проверяется отдельно. lighting-qualification.json удостоверяет
только неизменённые standalone directional/skin функции, не новый wrapper.
Это лабораторная геометрия, не кадры игрового мира/телефона.

Первый fixturev1 выявил ошибку распознавания rrWrap/rrShoulder веток; его
failed receipt сохранён. Итоговый v2 исправляет именно распознавание/перенос,
порог допустимой ошибки не ослаблялся.

Исследование фар, НЕ активная функция

headlights/native-interface-proof.json: точные AddLight/PreRender/RQdraw
symbols, GOT/PLT/callers обеихABI опубликованной2.3.0, без установленных hooks.
headlights/actual-native-abi-verification.json: официальный NDK typed CVector
forwarder + настоящий Game::AddLight исполнены в bounded Unicorn на
синтетической памяти,5 случаев наABI. Доказаны параметры, native cull/fade,
capacity32 и размер записи56/48байт. Это не Android/телефонный игровой кадр.

Перед включением реального local-light bridge ещё нужны согласование
producer/RenderQueue frame, lifetime/context ownership и проверка уже
существующего ambient вклада. CPointLights::Init не является frame reset.
Дополнительное локальное освещение без карты глубины было бы unshadowed;
никакой новой окклюзии или теней для фар здесь не заявлено.

Первичные документы

https://registry.khronos.org/OpenGL/specs/es/2.0/GLSL_ES_Specification_1.00.pdf
https://raw.githubusercontent.com/ARM-software/abi-aa/main/aapcs64/aapcs64.rst
https://raw.githubusercontent.com/ARM-software/abi-aa/main/aapcs32/aapcs32.rst
https://github.com/gta-reversed/gta-reversed/blob/master/source/game_sa/PointLights.h
https://github.com/gta-reversed/gta-reversed/blob/master/source/game_sa/PointLights.cpp
