Рабочая изоляция: engine-graphics-20261209. ORIGIN-COPY.json сохраняет pins
исходных копий из morning; старые квитанции остаются историческими и не
объявляются повторным запуском в новой папке. Текущая формула independent-lobes с effective-coverage (V3).

Исследовательский компонент: блики от существующих вторичного/третьего света

Статус: OFF. Ни один runtime, APK, Game/MP, hook, uniform, varying или сервер
этими файлами не изменён. Родительская интеграция возможна только после отдельной
проверки GPU и полного wrapper. Текущая версия проекта — опубликованная2.4.3.

Позиция фары: prove_position_loss.py выполняет два исходных ARM64 native пути.
Позиция/радиус(3,4,0)/10 и(6,8,0)/20 создают побайтно одинаковую очередь и uniform,
однако реальный позиционный закон в точке(1,0,0) различается. Поэтому использовать
DirLightDirection как позицию или повторно накладывать CPU falloff неверно.
Решение с новым безопасным позиционным transport/lifetime пока отсутствует.

Узкая альтернатива использует уже существующие RGB и направления Dir2/Dir3.
В текущих reflective multi семействах diffuse уже учитывает их, а specular
вычисляется только для первого света. Новый компонент намеренно добавляет
ограниченный specular BRDF для вторичных источников. Это не новый источник,
не позиционный spotlight и не заявление о побайтном сохранении модели света.

Формула: wj=clamp(N·Lj,0,1)*pow(clamp(R·Lj,0,1),10).
extra=.25*clamp(EnvMapCoefficient,0,1)*(max(C2,0)*w2/(1+w2)+max(C3,0)*w3/(1+w3)).
Для двухсветового семейства C3/w3 отсутствуют. Исходные N/R и направления
используются без новой нормализации или предположения о пространстве native L.
RGB уже содержит штатные CPU attenuation и коэффициент1.5 — повторного применения
этих множителей нет. Primary specular, diffuse, environment, alpha и fog сохранены
в исходном коде; новый блок вставляется после прежнего primary specular.

Новая добавка также умножена на clamp(effectiveAlpha,0,1). Для16 семейств с
существующим AlphaModulate effectiveAlpha=fcolor.a*AlphaModulate, иначе fcolor.a.
Исходная финальная alpha операция не меняется. При secondaryRGB=0, E<=0 или
effectiveAlpha<=0 новый блок не прибавляет RGB. Точное совпадение
пикселей необходимо отдельно подтвердить на реальном драйвере. Дополнительный
RGB ограничен C2/8 для одного secondary и max(C2,C3)/4 для двух. Это бюджет
добавки, а не физически полная энергетическая модель материала.

Gate: только76 точных пар SHA256 frozen243 baseline VS/FS после существующих
multi/skinned-multi+normal преобразований, metadata varying также совпадает.
Нужен доступный fragment highp. Unknown/matte/изменённые shader/недоступный highp/
несовпадающая metadata отклоняются без изменения output. Новых uniform/varying нет.

baseline-manifest.json:20static+56skinned, реальные результаты скомпилированного
ARM64 C++,64MiB VM. Все56 skinned baseline совпадают с прежним независимым
captured-манифестом. secondary-manifest.json:76 positive и28 negative gate cases,
vertex/varying metadata сохранены. GL/OS/allocator границы VM явно stubbed.

GPU lease принадлежит QA и сначала используется matte-компонентом. До отдельной
передачи lease наш GL fixture не запускается. Необходимы actual compile/link76,
active metadata, curved panel/light motion, zero-secondary exact, clipping/energy,
alpha/blend/fog и ограниченный temporal sequence. Ни FPS, ни запуск Game/телефона
этими CPU-квитанциями не подтверждены.
