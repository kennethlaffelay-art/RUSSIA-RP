Компонентное сравнение скина: выбор шейдеров2.4.1 →2.4.2

Это настоящий offscreen-рендер через имеющиеся Windows SDK ANGLE DLL.
Android/AVD не запускался. Контекст: OpenGL ES3.0, Intel UHD, Direct3D11;
цветRGBA8, depth24. Четыре shader stage скомпилировались, две программы
связались без ошибок. Это отдельная дополнительная проверка драйвера;
ранее выпущенные Android/GLES seals не менялись.

Использован один существующий production ресурс omykara.dff:4196 вершин,
6548 треугольников,32кости,4веса и четыре исходные diffuse-текстуры.
DFF читается по записи IMG и сверяется с production SHA. Источник IMG,
record offsets, верхние encoded bytes и decoded RGBA SHA описаны в
asset-manifest.json. Исходные DFF/текстуры не копировались и не менялись.
Материалы разделены по настоящему BINMESH и проверены против полного
множества authored triangles; не подменены единым материалом.

Shader provenance

На одном и том же точном captured profile0xe162-quality3/Bones96 исполнен
настоящий C++ порядок выбора2.4.1: multi→skin→lighting→environment.
Он отвергает weighted multi-dir семейство, поэтому before использует
неизменённый исходный native shader. Для after исполнены квалифицированный
makeSkinnedMultiDirectionalCandidate и прежний improveNormalMatrix.
Это не ручная похожая формула и не выбор удобного single-dir baseline.

Из-за отсутствия host C++ compiler отдельный маленький ARM64 probe собран
имеющимся NDK из этих точных исходников. Затем его C++ код исполняется
в Unicorn:64MiB адресной карты,11.4MB конечных allocator запросов. Только
libc memory/string/classifier/allocator/atexit границы являются stubs;
fortify *_chk проверяет четвёртый аргумент destination size. Probe не
загружается Windows/Android ОС. Extractor и ELF loader также привязаны
SHA в shader-extraction.json. После извлечения GLSL исполняется настоящим
host ANGLE, а не VM. Статические Android runtime библиотеки не менялись.

Условия изображения

Авторские frame/atomic transforms, вершины, нормали, UV, четыре веса и
все bone indices сохранены.32 delta-матрицы Bones заданы identity.
Это нейтральная управляемая component pose, не восстановленная анимация
либо реальная поза игрока. Inverse-bind matrices прочитаны/проверены,
но настоящая игровая HAnim палитра и её обновление здесь не воссоздаются.

Перед/после используют одинаковые авторские diffuse pixels, authored
RGBA/ambient/diffuse коэффициенты и явные лабораторные ambient/Dir1/2/3
uniforms. EnvMapCoefficient=0: сравнение показывает попиксельный diffuse
и world-normal adapter, а не новые отражения либо normal mapping.
Все diffuse pixels и материал alpha непрозрачны; cutout/blend пороги не
угадывались. GL_LINEAR/level0 выбран одинаково для обоих вариантов;
это не проверка production mip sampling. Неуказанный address mode0
явно использует GL default REPEAT, без заявления о native Game NA resolver.

Камера общая для пары. Authored atomic frame располагает голову/ноги
по осиX, поэтому camera up=+X, лицо видно со стороны+Y. Общий ракурс и
верхняя часть с лицом проверены визуально. Менялась только shared camera;
текстуры, свет и матрицы ресурса для презентации не разворачивались.
Ранняя неверная камера сохранена в history/camera-v1 и не предназначена
для публикации как готовое сравнение.

Три ракурса384×512 дают шесть окончательных PNG. Альфа и покрытие
побайтно совпадают в каждой паре. Видимая средняя разница примерно
0.87–1.20 байтаRGB; эффект тонкий, не драматический скачок качества.
Увеличение показывает ту же геометрию крупнее, без усиления эффекта after.
PNG — lossless-экспорт GPU readback, изображения не сгенерированы ИИ.

Публиковать только шесть файлов из publication-images.json. Список
содержит SHA и подписи с обязательным указанием component pose,
управляемого света и отсутствия кадра Game. Это не FPS benchmark,
не физический ARM/телефон и не подтверждение текущего экрана игрока.
Общий объём этой ветки ниже10MB, резерв хоста проверяется>=800MiB.

Официальная справка по host ANGLE/D3D backend:
https://github.com/google/angle/blob/main/doc/DevSetup.md
