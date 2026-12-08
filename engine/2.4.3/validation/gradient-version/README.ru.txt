Проверка compatibility fix GL_VERSION для эффекта градиентов

Статус: source-bound CPU тест и отдельный настоящий host-GL свидетель.
Старый выпущенный2.4.2 и production renderer этим каталогом не изменялись.
Изменение root в late/lighting/gradient-next/gradient_transform.cpp добавляет
ограниченные числовые patch-компоненты версии, например OpenGL ES3.0.0ANGLE.
Это исправляет capability gate, а не меняет формулу эффекта либо его семейство.

before.cpp включает actual старый evening C++ TU, переименовав только три
имени для исключения ODR конфликта. after.cpp включает actual новый late TU.
Общий материал header побайтово одинаков, что проверяет build_probe.py.
Оба parser вызываются из собранного ARM64 ELF через явные std::string(ptr,len):
входы с NUL не обрезаются Python/strlen перед тестом. Никакого перевода
parser на Python или подмены его алгоритма здесь нет.

parser-verification.json:63 сценария/126 actual C++ parser вызовов.
Intel/ANGLE3.0.0: false в2.4.2 →true в late. Стандартные Android3.1/3.2,
vendor-space/parentheses и ES2 exact GL_OES_standard_derivatives сохраняют
прежние решения. Partial tokens отвергаются. Проверены пустые/повреждённые
версии, trailing/embedded NUL,1024/1025bytes, extensions65536/65537bytes,
numeric patch8/9digits, более двух patch-компонент. ES3 core по прежнему
не использует ненужную строку extensions; некорректный EXT input дляES3
поэтому не является отказом. Нулевые/oversized EXT действительно отвергаются
на веткеES2. Это сохранение прежнего контракта, а не ослабление проверкиES2.

Bounded ARM64 VM:64MiB mapped,434464bytes bump heap/124allocations.
Явные границы: malloc/free,memcpy/memmove/memcmp/memchr/strlen,
__cxa_atexit. Стандартные byte memory операции и allocator заданы fixture;
free не освобождает bump адреса. Fortify *_chk, если достигнуты, проверяют
n<=X3. GL/OS/EGL/Game в этой VM не исполняются. Инструкции двух C++ parser
и libstdc++ string logic исполняются реально. Loader и все исходники связаны
точными SHA. Проверка не доказывает физический Game startup/ABI hook.

GradientProfileSource дополнительно вызывает actual новый makeGradientCandidate
на exact captured profile0x10. Четыре GLSL stage извлечены из native C++ result:
исходные до эффекта и реальные candidate после. Никакой ручной GLSL копии нет.

host-gradient-verification.json:14 проверок actual Windows ANGLE/Intel GLES3.0.0.
SHA измеренной live GL_VERSION точно совпадает с одним input CPU теста:
actual old parser false/new true. Исходные и candidate shaders успешно
скомпилированы/связаны в собственном pbuffer. На узком RGB градиенте256²
mean4×4 block RGB error относительно линейного входа:0.30868→0.01600byte.
Alpha byte-exact. Отдельный flatRGBA control byte-exact. PNG — демонстрация
компонента градиента под одинаковыми матрицами/цветами; это не кадр Game,
не sky-only эффект и не обещание измеренного FPS/качества каждого телефона.

Воспроизведение
python build_probe.py
python test_probe.py
python test_host_gradient.py

Нужны уже установленные NDKr27d, Unicorn и SDKANGLE. Downloads/AVD не нужны.
Fixture каталог меньше1MiB и лимит10MiB проверяется перед записью отчёта.
