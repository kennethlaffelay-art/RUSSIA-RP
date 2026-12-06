package com.russiarp.unified;
import android.Manifest;
import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.Drawable;
import android.graphics.drawable.BitmapDrawable;
import android.net.Uri;
import android.os.*;
import android.provider.*;
import android.text.*;
import android.text.style.ForegroundColorSpan;
import android.util.TypedValue;
import android.view.*;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.inputmethod.*;
import android.widget.*;
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

/** Android phone landscape overlay, following the source MOBILE Figma composition. */
public final class LauncherActivity extends Activity {
    private static final int PICK_WAKE=901,STORAGE_PERMISSION=902;
    private static final int ACCENT=0xffbc5d33,WHITE=Color.WHITE,MUTED=0xffb5b5b5,SUCCESS=0xff9fcea6;
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private final List<TextView> badges=new ArrayList<>(),statuses=new ArrayList<>(),percentages=new ArrayList<>();
    private final List<ProgressBar> progressBars=new ArrayList<>();
    private final List<EditText> nickFields=new ArrayList<>();
    private final List<Scene> pages=new ArrayList<>();
    private TextView folder,error,profileNotice,playHint,qualityDetails;
    private Button select,prepare,play,access,save;
    private volatile boolean busy;
    private boolean syncingNick,indeterminate,downloadPhase;
    private int selectedPage,progressValue;
    private String draftNickname="",stage="Проверь игровые файлы перед первым входом.",badgeText="ПОДГОТОВКА ИГРЫ";
    private File readyRoot;
    private Uri sourceTree;
    private Bitmap logo,art,newsOne,newsTwo,serversArt,prepareArt,downloadArt,settingsArt,topupArt,shownFilesArt;
    private ImageView filesBackdrop;
    private Typeface regular,medium,bold,extra;
    @Override public void onCreate(Bundle state){
        setTheme(android.R.style.Theme_Material_NoActionBar);super.onCreate(state);
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
        Window w=getWindow();w.addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);w.setNavigationBarColor(Color.BLACK);
        w.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_PAN);immersive();
        SharedPreferences p=prefs();String source=p.getString("wake_tree","");if(!source.isEmpty())sourceTree=Uri.parse(source);
        draftNickname=state==null?p.getString("nickname",""):state.getString("nickname","");
        regular=font("Inter-Regular.otf",Typeface.DEFAULT);medium=font("Inter-Medium.otf",Typeface.DEFAULT);bold=font("Inter-Bold.otf",Typeface.DEFAULT_BOLD);extra=font("Inter-ExtraBold.otf",Typeface.DEFAULT_BOLD);
        logo=bitmap("unified/ui/logo.png",4);art=first("unified/ui/home.png","unified/ui/hero.png");
        newsOne=first("unified/ui/news-1.png","unified/ui/news1.png");newsTwo=first("unified/ui/news-2.png","unified/ui/news2.png");
        serversArt=first("unified/ui/servers.png");prepareArt=first("unified/ui/prepare.png");downloadArt=first("unified/ui/download.png");
        settingsArt=first("unified/ui/settings.png");topupArt=first("unified/ui/topup.png");
        Scene root=new Scene(1920,1080);root.setBackgroundColor(Color.BLACK);
        pages.add(home());pages.add(servers());pages.add(files());pages.add(settings(0));pages.add(settings(1));pages.add(settings(2));pages.add(topup());
        for(Scene page:pages)put(root,page,0,0,1920,1080);
        error=txt("",30,WHITE,false);error.setGravity(Gravity.CENTER);error.setBackground(new Surface(0xe63c1d16,18,0x88ffffff));
        error.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);error.setOnClickListener(v->error.setVisibility(View.GONE));
        put(root,error,180,975,1560,78,30,18);error.setVisibility(View.GONE);setContentView(root);
        showPage(state==null?0:Math.max(0,Math.min(6,state.getInt("page",0))));syncState();refreshAccess();
    }
    private Scene base(boolean dark){
        return base(dark,art);
    }
    private Bitmap backdrop(Bitmap original){return original!=null?original:art;}
    private Scene base(boolean dark,Bitmap original){
        Scene p=new Scene(1920,1080);p.setBackgroundColor(0xff171717);p.backdrop=image(p,backdrop(original),0,0,1920,1080);
        if(dark)box(p,0,0,1920,1080,0xd0000000,0,0);
        ImageView mark=new ImageView(this);mark.setImageBitmap(logo);mark.setScaleType(ImageView.ScaleType.FIT_CENTER);put(p,mark,60,54,59,83);
        put(p,txt("RUSSIA RP",46,WHITE,true),140,55,330,80,46,0);return p;
    }
    private void back(Scene p){
        icon(p,android.R.drawable.ic_media_previous,"Вернуться на главную",120,166,42,()->showPage(0),false);
        TextView t=txt("Вернуться на главную",36,0xffababab,false);put(p,t,180,166,670,62,36,0);t.setOnClickListener(v->showPage(0));
    }
    private Scene home(){
        Scene p=base(false);put(p,txt("Новости проекта:",34,WHITE,true),60,198,600,60,34,0);news(p,newsOne,255);news(p,newsTwo,575);
        icon(p,android.R.drawable.ic_menu_share,"Сообщество",170,950,58,()->unavailable("Сообщество"),false);
        icon(p,android.R.drawable.ic_menu_send,"Канал проекта",315,950,58,()->unavailable("Канал проекта"),false);
        icon(p,android.R.drawable.ic_menu_help,"Помощь",460,950,58,()->showPage(2),false);
        assetIcon(p,"wallet","Пополнение счёта",1268,52,86,()->showPage(6));
        assetIcon(p,"gear","Настройки",1397,52,86,()->showPage(3));
        assetIcon(p,"comments","Форум",1525,52,86,()->unavailable("Форум"));
        assetIcon(p,"globe","Сайт",1655,52,86,()->unavailable("Сайт"));
        assetIcon(p,"xmark","Закрыть лаунчер",1783,52,86,this::finish);
        View summary=box(p,1517,244,354,165,0x66ffffff,20,0x55ffffff);summary.setContentDescription("Выбор сервера");summary.setOnClickListener(v->showPage(1));
        put(p,txt("Сервер",23,0xffdedede,false),1535,251,300,35,23,0);
        put(p,txt("RUSSIA RP",44,ACCENT,true),1535,282,325,62,44,0);
        put(p,txt("Онлайн: —",20,WHITE,false),1535,343,240,32,20,0);
        put(p,txt("Основной сервер",20,WHITE,false),1535,373,265,32,20,0);
        icon(p,android.R.drawable.ic_menu_myplaces,"Выбор сервера",1780,335,48,()->showPage(1),false);
        button(p,"ДОНАТ",1570,432,138,41,22,ACCENT,()->showPage(6));button(p,"СЕРВЕР",1720,432,151,41,22,0xaa666666,()->showPage(1));
        play=new PlayButton();play.setText("ИГРАТЬ");play.setContentDescription("ИГРАТЬ");play.setBackground(new Surface(ACCENT,28,0));
        play.setMinWidth(0);play.setMinimumWidth(0);play.setMinHeight(0);play.setMinimumHeight(0);play.setElevation(0);
        play.setOnClickListener(v->{if(readyRoot==null||busy)showPage(2);else play();});put(p,play,1415,873,455,158);
        return p;
    }
    private void news(Scene p,Bitmap bitmap,int y){
        Scene c=new Scene(550,300);c.clipRadius=28;c.setBackground(new Surface(0x88757575,28,0x44ffffff));image(c,bitmap==null?art:bitmap,0,0,550,300);
        Button detail=button(c,"Подробнее в посте!",265,238,275,62,22,ACCENT,()->unavailable("Новости проекта"));detail.setTypeface(medium);detail.setBackground(new Surface(ACCENT,29,0));put(p,c,60,y,550,300);
    }
    private Scene servers(){
        Scene p=base(true,serversArt);back(p);heading(p,"ВЫБЕРИТЕ СЕРВЕР","СЕРВЕР",540,245,1280,100,88);
        server(p,350,"RUSSIA RP","01 / Основной",true);server(p,780,"СКОРО","Новый мир",false);server(p,1210,"СКОРО","Новый мир",false);return p;
    }
    private void server(Scene p,int x,String title,String sub,boolean selected){
        box(p,x,405,355,520,0x443f3f3f,20,selected?0x99bc5d33:0x33ffffff);
        put(p,txt("Сервер",23,MUTED,false),x+24,437,310,35,23,0);put(p,txt(title,55,selected?ACCENT:MUTED,true),x+24,473,310,80,55,0);
        put(p,txt(sub,24,WHITE,false),x+24,581,300,42,24,0);put(p,txt(selected?"5.182.4.101:3529":"Скоро в RUSSIA RP",22,MUTED,false),x+24,632,310,45,22,0);
        button(p,selected?"ВЫ ВЫБРАЛИ":"СКОРО",x+55,800,245,64,26,selected?ACCENT:0x555c5c5c,()->showPage(0)).setEnabled(selected);
    }
    private Scene files(){
        Scene p=base(true,prepareArt);filesBackdrop=p.backdrop;shownFilesArt=backdrop(prepareArt);back(p);TextView label=txt(badgeText,62,WHITE,true);label.setGravity(Gravity.CENTER);put(p,label,380,280,1160,100,62,0);badges.add(label);
        access=button(p,"РАЗРЕШИТЬ ДОСТУП",660,440,600,82,32,0x66ffffff,this::requestStorage);
        select=button(p,"ВЫБРАТЬ ПАПКУ WAKE",660,545,600,82,32,0x66ffffff,this::selectSource);
        folder=txt(sourceTree==null?"Можно использовать уже скачанные файлы игры.":"Папка Wake выбрана.",26,MUTED,false);folder.setGravity(Gravity.CENTER);put(p,folder,430,652,1060,65,26,0);
        TextView status=txt(stage,30,WHITE,false);status.setGravity(Gravity.CENTER);status.setMaxLines(2);status.setEllipsize(TextUtils.TruncateAt.END);put(p,status,500,770,920,80,30,0);statuses.add(status);
        ProgressBar bar=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);bar.setMax(1000);bar.setProgressTintList(ColorStateList.valueOf(ACCENT));bar.setProgressBackgroundTintList(ColorStateList.valueOf(0x66ffffff));put(p,bar,500,900,920,12);progressBars.add(bar);
        TextView amount=txt("—",28,WHITE,false);put(p,amount,1450,875,160,62,28,0);percentages.add(amount);
        prepare=button(p,"ПРОВЕРИТЬ И ПОДГОТОВИТЬ",660,935,600,83,31,ACCENT,()->{if(readyRoot==null)prepareCache();else showPage(0);});return p;
    }
    private Scene settings(int section){
        Scene p=base(true,settingsArt);back(p);heading(p,"НАСТРОЙКИ ИГРЫ","ИГРЫ",980,145,900,110,82);
        box(p,80,290,480,650,0x99bc5d33,25,0x99ffffff);box(p,590,290,1250,650,0x28ffffff,25,0x99ffffff);
        String[] names={"ИГРА","ГРАФИКА","ЗВУК"};for(int i=0;i<3;i++){final int index=i;Button b=button(p,names[i],105,315+95*i,430,80,34,i==section?0x88ffffff:0x33ffffff,()->showPage(3+index));b.setSelected(i==section);}
        if(section==0){
            EditText nick=nicknameField();put(p,nick,615,315,1200,80,34,22);((Spot)nick.getLayoutParams()).rightPad=90;
            save=button(p,"",1735,325,60,60,0,0x00ffffff,this::saveNickname);save.setContentDescription("СОХРАНИТЬ НИК");
            Drawable edit=getDrawable(android.R.drawable.ic_menu_edit);edit.setTint(0xffbbbbbb);edit.setBounds(0,0,48,48);save.setCompoundDrawables(edit,null,null,null);
            toggle(p,"Показывать FPS и пинг",410,"show_fps_ping",false);toggle(p,"Показывать координаты",505,"show_coordinates",true);
            profileNotice=txt("",25,0xffc7e6cc,false);put(p,profileNotice,640,625,1120,100,25,0);
        }else if(section==1){
            settingRow(p,"Целевой FPS",315);TextView n=txt("60",30,WHITE,false);n.setGravity(Gravity.CENTER);put(p,n,1530,315,210,80,30,0);
            quality(p,410);
            qualityDetails=txt(qualityDescription(graphicsQuality()),26,WHITE,false);put(p,qualityDetails,640,525,1120,105,26,0);
            TextView nextLaunch=txt("Цель игрового ядра — 60 FPS. Качество применится при следующем запуске.",26,MUTED,false);put(p,nextLaunch,640,665,1120,105,26,0);
        }else{slider(p,"Громкость игры",315,"game_volume");slider(p,"Громкость музыки",410,"music_volume");slider(p,"Громкость голосового чата",505,"voice_volume");toggle(p,"Голосовой чат",600,"voice_chat",true);}
        return p;
    }
    private void settingRow(Scene p,String label,int y){box(p,615,y,1200,80,0x20ffffff,18,0);put(p,txt(label,30,WHITE,false),640,y,820,80,30,0);}
    private void toggle(Scene p,String label,int y,String key,boolean def){
        settingRow(p,label,y);ToggleControl s=new ToggleControl(key,prefs().getBoolean(key,def));s.setContentDescription(label);put(p,s,1700,y,110,80);
    }
    private void quality(Scene p,int y){
        settingRow(p,"Графика",y);String[] choices={"Низкие","Средние","Высокие","Максимум"};TextView n=txt(choices[graphicsQuality()],30,WHITE,false);n.setGravity(Gravity.CENTER);put(p,n,1515,y,245,80,30,0);
        icon(p,android.R.drawable.ic_media_previous,"Уменьшить качество графики",1450,y+20,40,()->{int i=(graphicsQuality()+3)%4;prefs().edit().putInt("graphics_quality",i).apply();n.setText(choices[i]);qualityDetails.setText(qualityDescription(i));},false);
        icon(p,android.R.drawable.ic_media_next,"Увеличить качество графики",1755,y+20,40,()->{int i=(graphicsQuality()+1)%4;prefs().edit().putInt("graphics_quality",i).apply();n.setText(choices[i]);qualityDetails.setText(qualityDescription(i));},false);
    }
    private int graphicsQuality(){return Math.max(0,Math.min(3,prefs().getInt("graphics_quality",3)));}
    private String qualityDescription(int quality){String[] details={"Уменьшенная дальность прорисовки, упрощённые вода и отражения.","Средняя дальность прорисовки и качество воды и отражений.","Повышенная дальность прорисовки, высокое качество воды и отражений.","Полная дальность прорисовки, максимальное качество воды и отражений."};return details[quality];}
    private void slider(Scene p,String label,int y,String key){
        settingRow(p,label,y);int value=prefs().getInt(key,40);TextView n=txt(String.valueOf(value),30,WHITE,false);put(p,n,1755,y,70,80,30,0);
        SliderControl s=new SliderControl(key,value,n);s.setContentDescription(label);put(p,s,1410,y,330,80);
    }
    private Scene topup(){
        Scene p=base(true,topupArt);back(p);heading(p,"ПОПОЛНЕНИЕ СЧЁТА","СЧЁТА",190,305,1450,115,88);
        put(p,nicknameField(),190,490,500,60,28,20);put(p,entry("Введите сумму пополнения",InputType.TYPE_CLASS_NUMBER),190,566,500,60,25,20);
        put(p,entry("Введите электронную почту",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_EMAIL_ADDRESS),190,642,500,60,25,20);
        CheckBox terms=new CheckBox(this);terms.setText("Я принимаю условия оферты");terms.setTextColor(MUTED);terms.setButtonTintList(ColorStateList.valueOf(WHITE));put(p,terms,190,720,620,60,24,0);
        Button payment=button(p,"ПЕРЕЙТИ К ОПЛАТЕ",190,800,500,70,28,ACCENT,()->{});payment.setEnabled(false);payment.setAlpha(.55f);
        put(p,txt("RUSSIA RP",66,WHITE,true),1040,480,750,100,66,0);put(p,txt("Больше возможностей для твоего персонажа",31,MUTED,false),1040,610,720,120,31,0);return p;
    }
    private void unavailable(String section){Toast.makeText(this,section+" пока недоступен",Toast.LENGTH_SHORT).show();}
    private SharedPreferences prefs(){return getSharedPreferences("rrp_unified",MODE_PRIVATE);}
    private EditText nicknameField(){
        EditText input=entry("Имя_Фамилия",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);input.setText(draftNickname);input.setContentDescription("Ник персонажа");input.setImeOptions(EditorInfo.IME_FLAG_NO_EXTRACT_UI|EditorInfo.IME_ACTION_DONE);nickFields.add(input);
        input.addTextChangedListener(new TextWatcher(){public void beforeTextChanged(CharSequence s,int start,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){if(syncingNick)return;draftNickname=s.toString();syncingNick=true;for(EditText field:nickFields)if(field!=input)field.setText(draftNickname);syncingNick=false;if(profileNotice!=null)profileNotice.setText("");}public void afterTextChanged(Editable s){}});
        input.setOnEditorActionListener((v,action,event)->{if(action==EditorInfo.IME_ACTION_DONE){saveNickname();return true;}return false;});return input;
    }
    private EditText entry(String hint,int type){EditText e=new EditText(this);e.setSingleLine(true);e.setTextColor(WHITE);e.setHintTextColor(MUTED);e.setHint(hint);e.setInputType(type);e.setTypeface(regular);e.setIncludeFontPadding(false);e.setBackground(new Surface(0x30ffffff,16,0));return e;}
    private void showPage(int page){selectedPage=page;for(int i=0;i<pages.size();i++)pages.get(i).setVisibility(i==page?View.VISIBLE:View.GONE);View focus=getCurrentFocus();View host=focus!=null?focus:getWindow().getDecorView();if(host.getWindowToken()!=null)((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(host.getWindowToken(),0);if(focus!=null)focus.clearFocus();if(error!=null)error.setVisibility(View.GONE);immersive();}


    private boolean hasStorage() {
        return Build.VERSION.SDK_INT >= 30 ? Environment.isExternalStorageManager()
                : checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) == PackageManager.PERMISSION_GRANTED;
    }
    private void refreshAccess() { if (access != null) access.setVisibility(hasStorage() ? View.GONE : View.VISIBLE); }
    private void requestStorage() {
        if (busy) return;
        if (Build.VERSION.SDK_INT >= 30) {
            try { startActivity(new Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:" + getPackageName()))); }
            catch (RuntimeException e) { startActivity(new Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION)); }
        } else requestPermissions(new String[]{Manifest.permission.READ_EXTERNAL_STORAGE, Manifest.permission.WRITE_EXTERNAL_STORAGE}, STORAGE_PERMISSION);
    }
    private void selectSource() {
        if (busy) return;
        Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);
        pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION | Intent.FLAG_GRANT_PREFIX_URI_PERMISSION);
        pick.putExtra(DocumentsContract.EXTRA_INITIAL_URI, DocumentsContract.buildDocumentUri("com.android.externalstorage.documents", "primary:Wake"));
        startActivityForResult(pick, PICK_WAKE);
    }
    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request != PICK_WAKE || result != RESULT_OK || data == null || data.getData() == null) return;
        Uri uri = data.getData();
        try {
            getContentResolver().takePersistableUriPermission(uri, data.getFlags() & Intent.FLAG_GRANT_READ_URI_PERMISSION);
            sourceTree = uri; readyRoot = null;
            getSharedPreferences("rrp_unified", MODE_PRIVATE).edit().putString("wake_tree", uri.toString()).apply();
            folder.setText("Папка Wake выбрана. Подготовка читает её без изменения исходных файлов.");
            badgeText = "ПРОВЕРЬ ВЫБРАННЫЙ КЕШ"; progressValue = 0; error.setVisibility(View.GONE); syncState();
        } catch (RuntimeException e) { showError("Не удалось сохранить доступ к папке. Выбери её ещё раз.", e); }
    }
    @Override protected void onResume() { super.onResume(); refreshAccess(); }
    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] grants) {
        super.onRequestPermissionsResult(code, permissions, grants); refreshAccess();
    }
    @Override protected void onSaveInstanceState(Bundle out) {
        out.putString("nickname", draftNickname); out.putInt("page", selectedPage); super.onSaveInstanceState(out);
    }
    @Override public void onBackPressed() { if (selectedPage != 0) showPage(0); else super.onBackPressed(); }

    private void setBusy(boolean value) {
        busy = value; syncState();
        if (value) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }
    private void syncState() {
        for (Button b : new Button[]{select, prepare, access, save}) if (b != null) { b.setEnabled(!busy); b.setAlpha(busy ? .45f : 1f); }
        for (EditText field : nickFields) field.setEnabled(!busy);
        if (play != null) { play.setEnabled(!busy); play.setAlpha(busy ? .6f : 1f); }
        if (prepare != null) { prepare.setVisibility(busy ? View.GONE : View.VISIBLE); prepare.setText(readyRoot == null ? "ПРОВЕРИТЬ И ПОДГОТОВИТЬ" : "ПЕРЕЙТИ К ИГРЕ"); }
        if (select != null) select.setVisibility(busy ? View.GONE : View.VISIBLE);
        if (folder != null) folder.setVisibility(busy ? View.GONE : View.VISIBLE);
        if (access != null) access.setVisibility(busy || hasStorage() ? View.GONE : View.VISIBLE);
        for (TextView label : badges) { label.setText(badgeText); label.setVisibility(busy ? View.GONE : View.VISIBLE); }
        Bitmap desiredBackdrop=busy&&downloadPhase?backdrop(downloadArt!=null?downloadArt:prepareArt):backdrop(prepareArt);
        if(filesBackdrop!=null&&desiredBackdrop!=shownFilesArt){filesBackdrop.setImageBitmap(desiredBackdrop);shownFilesArt=desiredBackdrop;}
        for (TextView message : statuses) message.setText(stage);
        for (ProgressBar bar : progressBars) { bar.setIndeterminate(indeterminate); bar.setProgress(progressValue); }
        for (TextView amount : percentages) amount.setText(indeterminate ? "…" : progressValue > 0 ? (progressValue / 10) + "%" : "—");
    }
    private void prepareCache() {
        if (busy) return;
        if (!hasStorage()) { showError("Разреши доступ к файлам игры, затем повтори проверку.", null); requestStorage(); return; }
        error.setVisibility(View.GONE); readyRoot = null; indeterminate = true; progressValue = 0; downloadPhase=false;
        badgeText = "ПОДГОТОВКА ИГРЫ"; stage = "Проверяем файлы на телефоне…"; setBusy(true);
        worker.execute(() -> {
            try {
                File root = CacheGate.prepare(this, sourceTree, this::report);
                runOnUiThread(() -> { if (!alive()) return; readyRoot = root; indeterminate = false; progressValue = 1000;
                    badgeText = "КЕШ ПРОВЕРЕН И ГОТОВ"; stage = "Можно входить в игру."; setBusy(false); });
            } catch (Exception e) { runOnUiThread(() -> { if (alive()) { indeterminate = false; badgeText = "НУЖНО ПОВТОРИТЬ ПРОВЕРКУ"; setBusy(false); showError(message(e), e); } }); }
        });
    }
    private boolean validNickname() {
        if (draftNickname.trim().matches("[A-Za-z][A-Za-z0-9_]{2,23}")) return true;
        showPage(3); showError("Укажи ник латиницей: от 3 до 24 символов, например Ivan_Petrov.", null); return false;
    }
    private void saveNickname() {
        if (busy || !validNickname()) return;
        getSharedPreferences("rrp_unified", MODE_PRIVATE).edit().putString("nickname", draftNickname.trim()).apply();
        error.setVisibility(View.GONE); profileNotice.setText("Ник сохранён. Он будет использован при входе в игру."); profileNotice.setTextColor(SUCCESS);
    }
    private void play() {
        if (busy || readyRoot == null || !validNickname()) return;
        String nick = draftNickname.trim(); getSharedPreferences("rrp_unified", MODE_PRIVATE).edit().putString("nickname", nick).apply();
        error.setVisibility(View.GONE); stage = "Запускаем игру…"; indeterminate = true; setBusy(true);
        File root = readyRoot;
        worker.execute(() -> {
            try { BackendBridge.launchGame(this, root, nick); runOnUiThread(() -> { if (alive()) { indeterminate = false; setBusy(false); } }); }
            catch (Exception e) { runOnUiThread(() -> { if (alive()) { indeterminate = false; stage = "Запуск не завершён. Файлы готовы — можно повторить попытку."; setBusy(false); showError(message(e), e); } }); }
        });
    }
    private void report(String phase, long done, long total) {
        runOnUiThread(() -> { if (!alive()) return; stage = phase; downloadPhase=phase.startsWith("Догрузка:"); indeterminate = total <= 0;
            if (total > 0) progressValue = (int)Math.min(1000, Math.max(0, done * 1000.0 / total)); syncState(); });
    }
    private boolean alive() { return !isFinishing() && !isDestroyed(); }
    private String message(Exception e) { return e.getMessage() == null ? "Не удалось подготовить игру. Повтори попытку." : e.getMessage(); }
    private void showError(String message, Throwable failure) {
        error.setText(message); error.setVisibility(View.VISIBLE);
        if (failure != null) try (PrintWriter output = new PrintWriter(new FileOutputStream(new File(getFilesDir(), "unified-last-error.txt")))) { failure.printStackTrace(output); }
        catch (Exception ignored) { }
    }
    @Override protected void onDestroy() { worker.shutdownNow(); super.onDestroy(); }



    @Override public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(focus)immersive();}
    private void immersive(){
        Window window=getWindow();View decor=window.getDecorView();
        decor.setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
        // Before decor attachment there is no controller. Window focus reapplies this after attachment.
        if(Build.VERSION.SDK_INT>=30){window.setDecorFitsSystemWindows(false);WindowInsetsController controller=decor.getWindowInsetsController();if(controller!=null){controller.hide(WindowInsets.Type.systemBars());controller.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);}}
    }
    private Typeface font(String name,Typeface fallback){try{return Typeface.createFromAsset(getAssets(),"unified/ui/fonts/"+name);}catch(RuntimeException e){return fallback;}}
    private Bitmap first(String... names){for(String name:names){Bitmap b=bitmap(name,1);if(b!=null)return b;}return null;}
    private Bitmap bitmap(String name,int sample){try(InputStream input=getAssets().open(name)){BitmapFactory.Options o=new BitmapFactory.Options();o.inSampleSize=sample;return BitmapFactory.decodeStream(input,null,o);}catch(Exception e){return null;}}
    private TextView txt(String value,float size,int color,boolean heavy){TextView t=new TextView(this);t.setText(value);t.setTextColor(color);t.setTypeface(heavy?bold:regular);t.setGravity(Gravity.CENTER_VERTICAL);t.setIncludeFontPadding(false);t.setTextSize(TypedValue.COMPLEX_UNIT_PX,size);return t;}
    private void heading(Scene p,String value,String accent,float x,float y,float w,float h,float size){TextView t=txt(value,size,WHITE,true);t.setTypeface(extra);SpannableString s=new SpannableString(value);int start=value.indexOf(accent);if(start>=0)s.setSpan(new ForegroundColorSpan(ACCENT),start,start+accent.length(),0);t.setText(s);put(p,t,x,y,w,h,size,0);}
    private ImageView image(Scene p,Bitmap bitmap,float x,float y,float w,float h){if(bitmap==null)return null;ImageView v=new ImageView(this);v.setImageBitmap(bitmap);v.setScaleType(ImageView.ScaleType.CENTER_CROP);v.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);put(p,v,x,y,w,h);return v;}
    private View box(Scene p,float x,float y,float w,float h,int color,float radius,int border){View v=new View(this);v.setBackground(new Surface(color,radius,border));put(p,v,x,y,w,h);return v;}
    private Button button(Scene p,String value,float x,float y,float w,float h,float size,int color,Runnable click){Button b=new Button(this);b.setText(value);b.setTextColor(WHITE);b.setTypeface(bold);b.setAllCaps(false);b.setLetterSpacing(0);b.setIncludeFontPadding(false);b.setGravity(Gravity.CENTER);b.setMinWidth(0);b.setMinimumWidth(0);b.setMinHeight(0);b.setMinimumHeight(0);b.setElevation(0);b.setStateListAnimator(null);b.setBackground(new Surface(color,16,0));b.setContentDescription(value);b.setOnClickListener(v->click.run());put(p,b,x,y,w,h,size,6);return b;}
    private void icon(Scene p,int resource,String label,float x,float y,float size,Runnable click,boolean box){ImageButton b=new ImageButton(this);b.setImageResource(resource);b.setColorFilter(WHITE);b.setScaleType(ImageView.ScaleType.FIT_CENTER);b.setBackground(box?new Surface(0xaa3b3b3b,18,0x55ffffff):null);b.setContentDescription(label);b.setOnClickListener(v->click.run());put(p,b,x,y,size,size,0,box?17:0);}
    private Drawable vector(String name){Bitmap pixels=bitmap("unified/ui/icons/"+name+".png",1);if(pixels==null)return null;BitmapDrawable drawable=new BitmapDrawable(getResources(),pixels);drawable.getPaint().setFilterBitmap(true);drawable.getPaint().setAntiAlias(true);return drawable;}
    private void assetIcon(Scene p,String asset,String label,float x,float y,float size,Runnable click){ImageButton b=new ImageButton(this);b.setImageDrawable(vector(asset));b.setScaleType(ImageView.ScaleType.FIT_CENTER);b.setBackground(new Surface(0xaa3b3b3b,18,0x55ffffff));b.setContentDescription(label);b.setOnClickListener(v->click.run());put(p,b,x,y,size,size,0,20);}
    private final class PlayButton extends Button {
        private final Paint label=new Paint(Paint.ANTI_ALIAS_FLAG);private final Drawable triangle=vector("play");
        PlayButton(){super(LauncherActivity.this);setPadding(0,0,0,0);setAllCaps(false);setStateListAnimator(null);}
        @Override protected void onDraw(Canvas canvas){float s=Math.min(getWidth()/455f,getHeight()/158f);label.setTypeface(extra);label.setTextSize(64*s);label.setColor(WHITE);String value="ИГРАТЬ";float textWidth=label.measureText(value),groupWidth=40*s+24*s+textWidth,x=(getWidth()-groupWidth)/2,cy=getHeight()/2f;
            if(triangle!=null){float fit=Math.min(40*s/triangle.getIntrinsicWidth(),45*s/triangle.getIntrinsicHeight()),iw=triangle.getIntrinsicWidth()*fit,ih=triangle.getIntrinsicHeight()*fit,ix=x+(40*s-iw)/2;triangle.setBounds(Math.round(ix),Math.round(cy-ih/2),Math.round(ix+iw),Math.round(cy+ih/2));triangle.draw(canvas);}Paint.FontMetrics fm=label.getFontMetrics();canvas.drawText(value,x+64*s,cy-(fm.ascent+fm.descent)/2,label);}
    }
    private final class ToggleControl extends View implements Checkable {
        private final String key;private boolean checked;private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        ToggleControl(String key,boolean initial){super(LauncherActivity.this);this.key=key;checked=initial;setFocusable(true);setOnClickListener(v->{toggle();prefs().edit().putBoolean(key,checked).apply();});}
        public boolean isChecked(){return checked;}public void setChecked(boolean value){checked=value;invalidate();}public void toggle(){setChecked(!checked);}
        @Override protected void onDraw(Canvas canvas){float s=Math.min(getWidth()/110f,getHeight()/80f);float ox=(getWidth()-110*s)/2,oy=(getHeight()-80*s)/2;paint.setColor(checked?ACCENT:0xff858585);canvas.drawRoundRect(new RectF(ox+20*s,oy+20*s,ox+90*s,oy+60*s),20*s,20*s,paint);paint.setColor(WHITE);canvas.drawCircle(ox+(checked?70:40)*s,oy+40*s,16*s,paint);}
        @Override public void onInitializeAccessibilityNodeInfo(AccessibilityNodeInfo info){super.onInitializeAccessibilityNodeInfo(info);info.setClassName("android.widget.Switch");info.setCheckable(true);info.setChecked(checked);}
    }
    private final class SliderControl extends View {
        private final String key;private int value;private final TextView label;private final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        SliderControl(String key,int initial,TextView label){super(LauncherActivity.this);this.key=key;this.label=label;value=Math.max(0,Math.min(100,initial));setFocusable(true);setClickable(true);}
        private void update(int next){value=Math.max(0,Math.min(100,next));prefs().edit().putInt(key,value).apply();label.setText(String.valueOf(value));invalidate();}
        @Override protected void onDraw(Canvas canvas){float s=Math.min(getWidth()/330f,getHeight()/80f),ox=(getWidth()-330*s)/2,oy=(getHeight()-80*s)/2,cx=14+302*value/100f;paint.setColor(0xff747474);canvas.drawRoundRect(new RectF(ox+14*s,oy+36*s,ox+316*s,oy+44*s),4*s,4*s,paint);paint.setColor(ACCENT);canvas.drawRoundRect(new RectF(ox+14*s,oy+36*s,ox+cx*s,oy+44*s),4*s,4*s,paint);paint.setColor(WHITE);canvas.drawCircle(ox+cx*s,oy+40*s,14*s,paint);}
        @Override public boolean onTouchEvent(MotionEvent event){if(!isEnabled())return false;int action=event.getActionMasked();if(action==MotionEvent.ACTION_DOWN||action==MotionEvent.ACTION_MOVE||action==MotionEvent.ACTION_UP){float s=Math.min(getWidth()/330f,getHeight()/80f),ox=(getWidth()-330*s)/2;update(Math.round((((event.getX()-ox)/s)-14)/302*100));if(action==MotionEvent.ACTION_UP)performClick();return true;}return action==MotionEvent.ACTION_CANCEL;}
        @Override public boolean performClick(){super.performClick();return true;}
        @Override public void onInitializeAccessibilityNodeInfo(AccessibilityNodeInfo info){super.onInitializeAccessibilityNodeInfo(info);info.setClassName("android.widget.SeekBar");info.setScrollable(true);info.setRangeInfo(AccessibilityNodeInfo.RangeInfo.obtain(AccessibilityNodeInfo.RangeInfo.RANGE_TYPE_INT,0,100,value));info.addAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_SCROLL_FORWARD);info.addAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_SCROLL_BACKWARD);info.addAction(AccessibilityNodeInfo.AccessibilityAction.ACTION_SET_PROGRESS);}
        @Override public boolean performAccessibilityAction(int action,Bundle args){if(action==AccessibilityNodeInfo.ACTION_SCROLL_FORWARD){update(value+5);return true;}if(action==AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD){update(value-5);return true;}if(action==android.R.id.accessibilityActionSetProgress&&args!=null){update(Math.round(args.getFloat(AccessibilityNodeInfo.ACTION_ARGUMENT_PROGRESS_VALUE)));return true;}return super.performAccessibilityAction(action,args);}
    }
    private void put(Scene p,View v,float x,float y,float w,float h){put(p,v,x,y,w,h,0,0);}
    private void put(Scene p,View v,float x,float y,float w,float h,float font,float pad){p.addView(v,new Spot(x,y,w,h,font,pad));}
    private static final class Spot extends ViewGroup.LayoutParams {
        final float x,y,w,h,font,pad;float rightPad;
        Spot(float x,float y,float w,float h,float font,float pad){super(0,0);this.x=x;this.y=y;this.w=w;this.h=h;this.font=font;this.pad=pad;rightPad=pad;}
    }
    private final class Scene extends ViewGroup {
        final float dw,dh;float scale=1,ox,oy,clipRadius;ImageView backdrop;
        Scene(float w,float h){super(LauncherActivity.this);dw=w;dh=h;setClipChildren(true);}
        @Override protected void onMeasure(int ws,int hs){int w=MeasureSpec.getSize(ws),h=MeasureSpec.getSize(hs);setMeasuredDimension(w,h);scale=Math.min(w/dw,h/dh);ox=(w-dw*scale)/2;oy=(h-dh*scale)/2;
            for(int i=0;i<getChildCount();i++){View v=getChildAt(i);Spot p=(Spot)v.getLayoutParams();if(v instanceof TextView&&p.font>0)((TextView)v).setTextSize(TypedValue.COMPLEX_UNIT_PX,p.font*scale);v.setPadding(Math.round(p.pad*scale),0,Math.round(p.rightPad*scale),0);if(v.getBackground() instanceof Surface)((Surface)v.getBackground()).scale=scale;
                if(v==save){Drawable d=save.getCompoundDrawables()[0];if(d!=null)d.setBounds(0,0,Math.round(48*scale),Math.round(48*scale));}
                v.measure(MeasureSpec.makeMeasureSpec(Math.max(1,Math.round(p.w*scale)),MeasureSpec.EXACTLY),MeasureSpec.makeMeasureSpec(Math.max(1,Math.round(p.h*scale)),MeasureSpec.EXACTLY));}}
        @Override protected void onLayout(boolean changed,int left,int top,int right,int bottom){for(int i=0;i<getChildCount();i++){View v=getChildAt(i);Spot p=(Spot)v.getLayoutParams();int x=Math.round(ox+p.x*scale),y=Math.round(oy+p.y*scale);v.layout(x,y,x+v.getMeasuredWidth(),y+v.getMeasuredHeight());}}
        @Override protected void dispatchDraw(Canvas canvas){if(clipRadius<=0){super.dispatchDraw(canvas);return;}int saved=canvas.save();Path clip=new Path();clip.addRoundRect(new RectF(0,0,getWidth(),getHeight()),clipRadius*scale,clipRadius*scale,Path.Direction.CW);canvas.clipPath(clip);super.dispatchDraw(canvas);canvas.restoreToCount(saved);}
    }
    private static final class Surface extends Drawable {
        final int fill,border;final float radius;float scale=1;final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        Surface(int color,float radius,int border){fill=color;this.radius=radius;this.border=border;}
        @Override public void draw(Canvas canvas){RectF r=new RectF(getBounds());paint.setStyle(Paint.Style.FILL);paint.setColor(fill);canvas.drawRoundRect(r,radius*scale,radius*scale,paint);if(border!=0){float inset=Math.max(1,scale)/2;r.inset(inset,inset);paint.setStyle(Paint.Style.STROKE);paint.setStrokeWidth(Math.max(1,scale));paint.setColor(border);canvas.drawRoundRect(r,radius*scale,radius*scale,paint);}}
        @Override public void setAlpha(int alpha){}@Override public void setColorFilter(ColorFilter filter){}@Override public int getOpacity(){return PixelFormat.TRANSLUCENT;}
    }
}

