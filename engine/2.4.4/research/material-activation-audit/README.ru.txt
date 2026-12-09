Статус: native caller/range proof PASS, production activation НЕ заявлена.

probe_activation.py исполняет точный packaged Game2.4.3 в Unicorn:
Build entry -> штатный source processor -> trampoline -> original Build ->
2glShaderSource -> glLinkProgram.32случая:2ABI x4native-source families x4Game
quality(0..3). Семейства: matte,reflective multi static,reflective multi skinned,
car Out_Refl clear-bit6(0x1002022). MP builder quality здесь заново не варьируется: используются
пиннутые raw captures; Game quality selector контролируется явно.

ARM64:
 Build[0x261c60,0x262178),1304B
 bodySHA a11662afef2a28a30e5683320f3743855c81f6e21a45ac221216f3c8424a986a
 source processor0x8114a8,trampoline0x8114a0
 actual glLinkProgram LR0x261fd8
 unique JUMP_SLOT0x8496e0,type1026

ARM32:
 Thumb Build symbol0x1ccb85,masked range[0x1ccb84,0x1ccfdc),1112B
 bodySHA a5e99ce2ec1324b957c494f0b8791415a597bd552ac57278bfb3b72565aafe01
 source processor0x65c99c,Thumb trampoline0x65c994
 actual glLinkProgram LR0x1cce29,masked caller0x1cce28
 unique JUMP_SLOT0x675a64,type22

Все32возвратных адреса проходят текущую проверку materials/material_bridge.cpp.
Исходный Build body, включая старую входную ветку, byte-exact после ELF load
и не изменён на границе link. DT_JMPREL/DT_PLTRELSZ/DT_PLTREL совпадают с
проверенной единственной PLT relocation. Source processor и trampoline лежат
в file-backed executable PT_LOAD; это расширенный сегмент, не утверждение о
создании нового отдельного PT_LOAD.

Ограничения:
 - ELF loader/import resolution синтетические. Стандартные undefined symbols
   направлены на именованные стабы; glCreate*/compile status заданы успешными.
 - glShaderSource учитывает signed explicit length при ненулевом указателе:
   length>=0 читает ровно length bytes, length<0/NULL использует NUL. Фиксируются
   длина/режим и CString отдельно. Хеши эффективных API-строк совпадают с
   записанными после source processor. glLinkProgram записывает LR и останавливает
   VM до драйвера. Нет actual compiler/linker/GPU/context или готовой программы.
 - malloc/free/strlen/memory ops ограничены; quality selector возвращает0..3.
   Каждая VM64MiB, последовательная, heap<=10MiB,<=2million instructions/case.
 - findLinkSlot contract сверяется по динамической таблице ELF, но C++installer
   с Android dl_iterate_phdr/dlsym/mprotect/atomicCAS не исполняется.
 - В проверенных MP нет символа или строки glLinkProgram. Это полезный узкий
   факт, НЕ доказательство отсутствия всех произвольных runtime writes/patches.
 - Живой installer всё ещё должен увидеть точные Game/MP SHA, неизменённый Build,
   GOT==dlsym(glLinkProgram), допустимые protection и успешный CAS/restore.
 - Момент установки относительно native shader-cache warmup, фактическое
   прохождение live wrapper, EGLthread/driver/phone/Game frame здесь не проверены.
   Эти исходники не устанавливают hook и не включают runtime feature.

Исторический v1-cstring-car-hybrid сохранён в history: игнорировал explicit
length и использовал hybrid0x1000062. Его LR-доказательство осталось валидным,
но оно не является текущим доказательством effective source/нового Car family.
