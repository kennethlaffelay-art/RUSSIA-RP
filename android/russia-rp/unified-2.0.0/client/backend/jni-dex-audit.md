# JNI / DEX anchors, donor1.7.40

APK SHA256: `f341eb289a6086c0c4af4d8e01bc556ef4565bbee763273a8737ea1e882ceb1d`. Read-only; no APK/native code was executed.

## Lcom/nvidia/devtech/NvEventQueueActivity;
DEX: `classes3.dex`; superclass: `Landroidx/appcompat/app/AppCompatActivity;`.

Native methods: 22. Exact prototypes are in `jni-dex-audit.json`.


## Lcom/wardrumstudios/utils/WarMedia;
DEX: `classes3.dex`; superclass: `Lcom/wardrumstudios/utils/WarGamepad;`.

Native methods: 0. Exact prototypes are in `jni-dex-audit.json`.

- `GetGameBaseDirectory()Ljava/lang/String;`: `Landroid/os/Environment;->getExternalStorageState()Ljava/lang/String;`, `Lcom/wardrumstudios/utils/WarMedia;->getExternalFilesDir(Ljava/lang/String;)Ljava/io/File;`, `Ljava/io/File;->getAbsolutePath()Ljava/lang/String;`, `Landroid/os/Environment;->getExternalStorageDirectory()Ljava/io/File;`, `/RMLT/`
- `onCreate(Landroid/os/Bundle;)V`: `Lcom/wardrumstudios/utils/WarMedia;->GetGameBaseDirectory()Ljava/lang/String;`

## Lcom/wn/blackrussia/game/Game;
DEX: `classes3.dex`; superclass: `Lcom/wardrumstudios/utils/WarMedia;`.

Native methods: 2. Exact prototypes are in `jni-dex-audit.json`.

- `<clinit>()V`: `Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V`, `Game`, `Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V`, `Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V`, `multiplayer`, `Ljava/lang/System;->loadLibrary(Ljava/lang/String;)V`

## Lcom/wn/blackrussia/game/Multiplayer;
DEX: `classes3.dex`; superclass: `Lcom/wn/blackrussia/game/Game;`.

Native methods: 16. Exact prototypes are in `jni-dex-audit.json`.

- `takeScreenshot()V`: `Lcom/wn/blackrussia/game/Multiplayer;->getExternalFilesDir(Ljava/lang/String;)Ljava/io/File;`, `Landroid/view/View;->getRootView()Landroid/view/View;`
- `getParentLayout()Landroid/widget/FrameLayout;`: `Lcom/wn/blackrussia/game/Multiplayer;->getmRootFrame()Landroid/widget/FrameLayout;`
- `onCreate(Landroid/os/Bundle;)V`: `Lcom/wn/blackrussia/game/Multiplayer;->initializeClient(I)V`
