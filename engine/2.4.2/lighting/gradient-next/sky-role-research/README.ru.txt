Native SkyPolys → flags0x10 → точная пара градиентного шейдера

Положительная связь установлена в ограниченной модели стандартного
OpenGL-пути Game. Это источник доказательств, не новый runtime-код.
Существующие lighting/gradient трансформы, APK и ресурсы не менялись.

Восемь свежих Unicorn-сценариев исполнили точные инструкции Game ARM32/64:
четыре пары цветов и положения камеры на каждой ABI. Проверены обычный
синий переход, чёрный→белый, плоский цвет и отдельная ветка камеры с
матрицей. В ветке без матрицы heading равен0,+0.5,-0.8; поля камеры
взяты из точных native load-инструкций этих бинарных файлов.

Каждый сценарий действительно вызывает CClouds::RenderSkyPolys. Native
код создаёт20 вершин/30индексов через SetUpOneSkyPoly, используя заданные
байтовые цвета TimeCycle. Проверены позиции без NaN/Inf, первые два/два
цвета четверки иalpha255. Поворот и матрица изменяют реальную сформированную
геометрию в памяти; это не наблюдение камеры либо пикселей настоящей игры.

Далее исполняются native BrightLights flush, RwIm3DTransform с flags1,
индексированный triangle-list3 и реальные instance/submit node bodies.
Реальные конструкторы platform pipeline выбирают native getters
OpenGLImmInstance.csl и OpenGLSubmitNoLight.csl; диспетчер модели вызывает
именно выбранный ими body. Native submit вызывает emulator begin/color/
texcoord/vertex/end, а затем настоящий EmuShader::AssignShader вычисляет
финальные flags. Восемь раз на границе RQShader::BuildSource снято0x10.
Произвольной записи0x10 в VM нет; исходные BSS flags оставлены нулевыми.

Наблюдавшийся0x10 подан отдельно в неизменённый native ARM64 MP builder.
Полученный текст прошёл неизменённый Game rewriter для quality0/1/2/3.
Все восемь stage-текстов побайтно равны исходной паре, разрешённой новым
gradient transform. Отдельных sky uniforms/тегов в ней нет. Таким образом,
стандартный native SkyPolys входит в общее семейство vertex-color, которое
распознаётся кандидатом. Это по-прежнему не sky-only классификатор.

Явные границы модели

• RxPipeline create/lock/add/unlock и scheduler заменены конечной таблицей
  bookkeeping. Сами getters, platform constructors, instance/submit и
  расчёт shader flags исполняются из настоящего Game. Вызов RxPipelineExecute
  передаёт data выбранному node; возвращаемое nonzero используется внешними
  native Im3D-функциями как успешный результат. Весь Rx runtime не поднимается.
• RwEngineInstance синтетический. В его проверенное callback-поле установлен
  реальный _rwOpenGLSetRenderState. Обёртка RwRenderStateSet и её callback
  исполняются native. Выбор этого устройства в живом startup не наблюдался.
• ShaderClosetInitialized явно true, cache table пустая: это исключает
  загрузку default shader files и GL startup, сохраняя native flag reduction.
• Allocator, memcpy/memset/string helpers, mutex, ARM32 integer division,
  sin/cos/sqrt и запросы player/swim/vehicle/jetpack — перечисленные finite
  stubs. Камера/TimeCycle/player — синтетические данные, реальных игроков нет.
• Выполнение останавливается перед BuildSource: GL upload, native worker,
  очередь с живой конкуренцией, EGL owner и настоящий кадр не проверяются.
• MP/Game source stages сняты на ARM64. ARM32 native role→flags подтверждено,
  однако ARM32 string builder отдельно в этом исследовании не исполнялся.
• Динамическая установка MP hooks, выбор устройства и возможные startup
  патчи SkyPolys/Im3D не замкнуты. Поэтому нельзя утверждать наблюдение
  реального sky program в установленном APK либо визуальный результат неба
  на телефоне. Для этого остаётся native Game/ARM проверка с runtime stats.

Допустимое описание результата: «В проверенном стандартном native-пути
SkyPolys формирует ту же пару0x10, для которой квалифицировано сглаживание
цветовых переходов. Проверка реального кадра игры пока не выполнена».

Файлы

role-static-proof.json — ABI/инструкции и callback/pipeline inventory.
sky-role-vm.json — восемь полных ограниченных трасс и финальные flags.
observed-source-proof.json + captured/ — четыре пары quality и byte identity.
sky-role-qualification.json — итоговая привязка файлов и границ доказательства.
sky-role-vm-progress.json — сохранённая промежуточная неудача до добавления
описанных cache/stdlib моделей; её нельзя принимать за финальный результат.
