package com.russiarp.unified;

import android.app.Activity;
import android.content.ContentResolver;
import android.database.Cursor;
import android.net.Uri;
import android.os.Environment;
import android.os.Looper;
import android.os.StatFs;
import android.provider.DocumentsContract;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

/** Hash-pinned cache gate. SAF is read-only; native RMLT access is handled by the launcher. */
public final class CacheGate {
    public interface Progress { void onProgress(String stage, long done, long total); }
    private static final String PIN = "9a88fe5a5e0cf2b7e7d9bfe466b789a2f0265cbf7d671a86317e373cd6d9c784";
    private static final String[] SIGNATURE = {"data/gta.dat", "SAMP/gta.dat", "texdb/gta3.img", "texdb/gta_int.img", "texdb/samp.img", "texdb/SAMPCOL.img"};
    private static final Set<String> LOCAL = new HashSet<String>(Arrays.asList("Adjustable.cfg", "SAMP/settings.ini", "data/settings.ini", "gta_sa.set", "gtasatelem.set", "stream.ini", "wn_graphics.cfg", "SAMP/svlog.txt", "SAMP/wn/goodbye you.txt", "api.json", "reBRClientLog.txt"));
    private static final class Entry {
        String path, hash; long size, scratch; boolean graphics;
        Entry(JSONObject j) throws Exception { path=j.getString("path"); hash=j.getString("sha256"); size=j.getLong("size"); }
        Entry(String p,String h,long n) {path=p;hash=h;size=n;}
    }
    private static final class Doc {
        String id, name; boolean directory; long size;
        Doc(String i,String n,boolean d,long s) { id=i;name=n;directory=d;size=s; }
    }
    private static void require(boolean ok,String message) throws IOException { if(!ok) throw new IOException(message); }
    private static void interrupted() throws InterruptedIOException {if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("Подготовка кеша остановлена");}
    private static void progress(Progress p,String phase,long done,long total) { if(p!=null)p.onProgress(phase,done,total); }
    private static boolean validPath(String p) {
        if(p==null||p.isEmpty()||p.length()>320||p.indexOf('\\')>=0||p.indexOf(':')>=0) return false;
        for(int i=0;i<p.length();i++)if(p.charAt(i)<32||p.charAt(i)==127)return false;
        for(String c:p.split("/",-1)) if(c.isEmpty()||c.equals(".")||c.equals("..")||c.endsWith(".")||c.endsWith(" "))return false;
        return true;
    }
    private static File at(File base,String path) throws IOException {
        require(validPath(path),"Недопустимый путь кеша");
        File p=new File(base,path); String expected=base.getCanonicalPath()+File.separator+path.replace('/',File.separatorChar);
        require(p.getCanonicalPath().equals(expected),"Ссылка или выход за папку кеша"); return p;
    }
    private static byte[] read(InputStream input,int limit) throws IOException {
        try(InputStream in=input;ByteArrayOutputStream out=new ByteArrayOutputStream()) {
            byte[] b=new byte[32768]; int n;
            while((n=in.read(b))!=-1) { interrupted();require(out.size()<=limit-n,"Слишком большой каталог кеша");out.write(b,0,n); }
            return out.toByteArray();
        }
    }
    private static MessageDigest digest() throws IOException {
        try{return MessageDigest.getInstance("SHA-256");}catch(Exception e){throw new IOException(e);}
    }
    private static String hex(byte[] b) { StringBuilder s=new StringBuilder();for(byte v:b)s.append(String.format(Locale.ROOT,"%02x",v&255));return s.toString(); }
    private static boolean matches(File file,Entry e) throws IOException {
        if(!file.isFile()||file.length()!=e.size)return false;
        interrupted();MessageDigest h=digest();try(InputStream in=new FileInputStream(file)){byte[] b=new byte[1024*1024];int n;while((n=in.read(b))!=-1){interrupted();h.update(b,0,n);}}
        return hex(h.digest()).equals(e.hash);
    }
    private static void copyChecked(InputStream input,File dest,Entry e,Entry base) throws IOException {
        interrupted();
        require(dest.getParentFile().isDirectory()||dest.getParentFile().mkdirs(),"Не удалось создать папку кеша");
        File temp=at(dest.getParentFile(),dest.getName()+".rrp-copy");MessageDigest h=digest();long size=0,max=Math.max(e.size,base==null?0:base.size);
        try(InputStream in=input;FileOutputStream out=new FileOutputStream(temp)) {
            byte[] b=new byte[1024*1024];int n;
            while((n=in.read(b))!=-1){interrupted();require(size<=max-n,"Размер файла Wake не совпадает");out.write(b,0,n);h.update(b,0,n);size+=n;}
            out.getFD().sync();
        }catch(IOException err){temp.delete();throw err;}
        String actual=hex(h.digest());boolean target=size==e.size&&actual.equals(e.hash),stock=base!=null&&size==base.size&&actual.equals(base.hash);
        if(!target&&!stock){temp.delete();throw new IOException("Хеш файла Wake не совпадает");}
        require(!dest.exists()||dest.delete(),"Не удалось заменить подготовленный файл");
        require(temp.renameTo(dest),"Не удалось сохранить подготовленный файл");
    }
    private static Map<String,Entry> bases(Activity activity,List<Entry> targets) throws IOException {
        Map<String,Entry> out=new HashMap<String,Entry>();Set<String> allowed=new HashSet<String>();for(Entry e:targets)allowed.add(e.path);
        try {JSONObject j=new JSONObject(new String(read(activity.getAssets().open("unified/source-plan.json"),2*1024*1024),StandardCharsets.UTF_8));JSONArray a=j.getJSONArray("files");
            for(int i=0;i<a.length();i++){JSONObject row=a.getJSONObject(i),r=row.optJSONObject("recipe");if(r==null||!"ws14_patch".equals(r.optString("source")))continue;
                JSONObject b=r.getJSONObject("base");String path=row.getString("path"),hash=b.getString("sha256");long size=b.getLong("size");
                require(allowed.contains(path)&&path.equals(b.getString("member"))&&"stock".equals(b.getString("source"))&&hash.matches("[0-9a-f]{64}")&&size>=0&&size<8L*1024*1024*1024,"Некорректная основа патча");out.put(path,new Entry(path,hash,size));
            }
            for(int i=0;i<a.length();i++){JSONObject row=a.getJSONObject(i),r=row.optJSONObject("recipe");if(r==null||!"graphics_pack".equals(r.optString("source")))continue;
                JSONObject b=r.getJSONObject("base");String path=row.getString("path"),hash=b.getString("sha256");long size=b.getLong("size");
                require(allowed.contains(path)&&path.equals(b.getString("path"))&&hash.matches("[0-9a-f]{64}")&&size>=0&&size<8L*1024*1024*1024,"Некорректная основа графики");
                Entry base=new Entry(path,hash,size);base.graphics=true;base.scratch=size;JSONArray steps=r.getJSONArray("steps");require(steps.length()>0&&steps.length()<=32,"Некорректная цепочка графики");
                for(int s=0;s<steps.length();s++){JSONObject step=steps.getJSONObject(s);long input=step.getLong("inputBytes"),output=step.getLong("outputBytes");require(path.equals(step.getString("path"))&&input>=0&&output>=0&&input<8L*1024*1024*1024&&output<8L*1024*1024*1024,"Некорректный размер графики");base.scratch=Math.max(base.scratch,Math.max(input,output));}
                out.put(path,base);
            }
            for(int i=0;i<a.length();i++){JSONObject row=a.getJSONObject(i),r=row.optJSONObject("recipe");if(r==null||!"resource_pack".equals(r.optString("source")))continue;
                JSONObject step=ResourceAssets.step(row),b=r.getJSONObject("base");String path=row.getString("path"),hash=b.getString("sha256");long size=b.getLong("size");
                require(allowed.contains(path)&&validPath(path)&&hash.matches("[0-9a-f]{64}")&&size>=0&&size<8L*1024*1024*1024,"Некорректная основа ресурсов");
                Entry base=new Entry(path,hash,size);base.graphics=true;base.scratch=Math.max(size,step.getLong("outputBytes"));out.put(path,base);
            }return out;
        }catch(IOException e){throw e;}catch(Exception e){throw new IOException("Ошибка каталога патчей",e);}
    }
    private static long archiveReserve(Activity activity) throws IOException {
        try {
            JSONObject plan=new JSONObject(new String(read(activity.getAssets().open("unified/source-plan.json"),2*1024*1024),StandardCharsets.UTF_8));
            JSONObject sources=plan.getJSONObject("sources");long total=0;
            JSONObject graphics=sources.optJSONObject("graphicsPack");
            if(graphics!=null){long size=graphics.getLong("bytes");require(size>0&&size<=512L*1024*1024,"Некорректный размер пакета графики");total+=size;}
            JSONObject resources=sources.optJSONObject("resourcePack");
            if(resources!=null)total+=ResourceAssets.packSize(resources);
            require(total>=0&&total<=2560L*1024*1024,"Некорректный резерв пакетов");return total;
        }catch(IOException e){throw e;}catch(Exception e){throw new IOException("Ошибка резерва пакетов кеша",e);}
    }
    private static List<Entry> targets(Activity activity) throws IOException {
        try {
            byte[] raw=read(activity.getAssets().open("unified/target-manifest.json"),256*1024);
            require(hex(digest().digest(raw)).equals(PIN),"Подпись встроенного каталога кеша не совпадает");
            JSONObject json=new JSONObject(new String(raw,StandardCharsets.UTF_8));
            require("rrp-cache-targets-v1".equals(json.getString("schema")),"Неизвестный каталог кеша");
            JSONArray a=json.getJSONArray("files");require(a.length()==313,"Неполный каталог кеша"); // RRP_TARGET_COUNT
            List<Entry> result=new ArrayList<Entry>();Set<String> seen=new HashSet<String>();
            for(int i=0;i<a.length();i++) { Entry e=new Entry(a.getJSONObject(i));
                require(validPath(e.path)&&!LOCAL.contains(e.path)&&e.hash.matches("[0-9a-f]{64}")&&e.size>=0&&e.size<8L*1024*1024*1024&&seen.add(e.path.toLowerCase(Locale.ROOT)),"Некорректный файл в каталоге");result.add(e);
            } return result;
        }catch(IOException e){throw e;}catch(Exception e){throw new IOException("Ошибка каталога кеша",e);}
    }
    private static List<Doc> children(ContentResolver r,Uri tree,Doc dir) throws IOException {
        List<Doc> out=new ArrayList<Doc>();Uri uri=DocumentsContract.buildChildDocumentsUriUsingTree(tree,dir.id);
        try(Cursor c=r.query(uri,new String[]{DocumentsContract.Document.COLUMN_DOCUMENT_ID,DocumentsContract.Document.COLUMN_DISPLAY_NAME,DocumentsContract.Document.COLUMN_MIME_TYPE,DocumentsContract.Document.COLUMN_SIZE},null,null,null)) {
            require(c!=null,"Папка Wake недоступна");
            while(c.moveToNext()) { interrupted();require(out.size()<5000,"Слишком много файлов в папке");String name=c.getString(1);
                if(name==null||name.contains("/")||!validPath(name))continue;
                out.add(new Doc(c.getString(0),name,DocumentsContract.Document.MIME_TYPE_DIR.equals(c.getString(2)),c.isNull(3)?-1:c.getLong(3)));
            }
        }catch(SecurityException e){throw new IOException("Нет разрешения на чтение выбранной папки",e);}return out;
    }
    private static Doc resolve(ContentResolver r,Uri tree,Doc root,String path) throws IOException {
        Doc current=root;for(String part:path.split("/")) {interrupted();
            if(!current.directory)return null;Doc found=null;
            for(Doc d:children(r,tree,current))if(part.equalsIgnoreCase(d.name)) {require(found==null,"Неоднозначные имена файлов Wake");found=d;}
            if(found==null)return null;current=found;
        }return current;
    }
    private static Doc findWake(Activity a,Uri tree) throws IOException {
        try {
            String id=DocumentsContract.getTreeDocumentId(tree),relative=id.substring(id.indexOf(':')+1).replace('\\','/');
            require(!relative.equalsIgnoreCase("RMLT")&&!relative.toLowerCase(Locale.ROOT).startsWith("rmlt/"),"RMLT — папка назначения. Выберите исходную Wake или Weik");
            ContentResolver r=a.getContentResolver();List<Doc> queue=new ArrayList<Doc>();List<Integer> depths=new ArrayList<Integer>();queue.add(new Doc(id,"",true,-1));depths.add(0);
            for(int i=0;i<queue.size()&&i<64;i++){interrupted();Doc candidate=queue.get(i);boolean complete=true;
                for(String path:SIGNATURE){Doc d=resolve(r,tree,candidate,path);if(d==null||d.directory){complete=false;break;}}
                if(complete)return candidate;
                if(depths.get(i)<2)for(Doc d:children(r,tree,candidate))if(d.directory&&queue.size()<64){queue.add(d);depths.add(depths.get(i)+1);}
            }throw new IOException("В выбранной папке не найдена структура SA-кеша Wake/Weik");
        }catch(IllegalArgumentException e){throw new IOException("Выберите папку через системный диалог",e);}catch(SecurityException e){throw new IOException("Нет разрешения на чтение выбранной папки",e);}
    }
    private static void atomicText(File file,String value) throws IOException {
        require(file.getParentFile().isDirectory()||file.getParentFile().mkdirs(),"Папка журнала недоступна");
        File temp=new File(file.getParentFile(),file.getName()+".pending");
        try(FileOutputStream out=new FileOutputStream(temp)){out.write(value.getBytes(StandardCharsets.UTF_8));out.getFD().sync();}
        // Same-volume rename replaces the journal atomically on Android/Linux.
        require(temp.renameTo(file),"Не удалось записать журнал установки");
    }
    private static void recover(File root,File backup,File journal,List<Entry> entries,String expectedPin) throws IOException {
        if(!journal.exists())return;
        try {
            JSONObject j=new JSONObject(new String(read(new FileInputStream(journal),256*1024),StandardCharsets.UTF_8));require(expectedPin.equals(j.getString("manifest")),"Журнал другой версии кеша");
            Set<String> allowed=new HashSet<String>();for(Entry e:entries)allowed.add(e.path);
            JSONArray ops=j.getJSONArray("files");require(ops.length()<=entries.size(),"Некорректный журнал установки");
            Set<String> seen=new HashSet<String>();boolean committed="committed".equals(j.optString("phase"));
            for(int i=ops.length()-1;i>=0;i--){interrupted();JSONObject op=ops.getJSONObject(i);String path=op.getString("path");require(allowed.contains(path)&&seen.add(path),"Некорректный путь журнала");File old=at(backup,path),dest=at(root,path);
                if(committed){if(old.isFile())require(old.delete(),"Не удалось удалить предыдущую копию");continue;}
                if(old.isFile()){require(!dest.exists()||dest.delete(),"Не удалось восстановить старый кеш");require(dest.getParentFile().isDirectory()||dest.getParentFile().mkdirs(),"Не удалось восстановить папку");require(old.renameTo(dest),"Не удалось вернуть предыдущий файл");}
                else if(!op.getBoolean("hadOld")&&dest.exists()){Entry e=null;for(Entry x:entries)if(x.path.equals(path)){e=x;break;}require(e!=null&&matches(dest,e),"Нельзя удалить неизвестный файл при восстановлении");require(dest.delete(),"Восстановление кеша не завершено");}
            }require(journal.delete(),"Не удалось закрыть журнал восстановления");
        }catch(IOException e){throw e;}catch(Exception e){throw new IOException("Не удалось прочитать журнал установки",e);}
    }
    private static void recoverLegacy(Activity activity,File root,File parent,File journal) throws IOException {
        if(!journal.exists())return;
        try {
            JSONObject j=new JSONObject(new String(read(new FileInputStream(journal),256*1024),StandardCharsets.UTF_8));
            String legacyPin=j.getString("manifest");if(PIN.equals(legacyPin))return;
            String catalog;
            if("93fd078a5527c052fbd43f05f31e76fa45cb8b8fe0f72372674e2723f0ff87e2".equals(legacyPin))catalog="unified/legacy-target-manifest.json";
            else if("45df4c8aea338d2ca42473d77be7325f372c08f1897588eeb5e7660a45a82de6".equals(legacyPin))catalog="unified/legacy-hd-target-manifest.json";
            else if("c06540312d96ec7a20d670d746dd584ea84e683ea7b4799072ef465e17ba08c1".equals(legacyPin))catalog="unified/legacy-scene-target-manifest.json";
            else if("cdac921455f07901c5f51e73552b2fd1de2beac5421a12c5f5b55cd6ad99ae68".equals(legacyPin))catalog="unified/legacy-resource-target-manifest.json";
            else return;
            byte[] raw=read(activity.getAssets().open(catalog),256*1024);
            require(hex(digest().digest(raw)).equals(legacyPin),"Не совпадает прежний каталог кеша");
            JSONArray files=new JSONObject(new String(raw,StandardCharsets.UTF_8)).getJSONArray("files");
            require(files.length()==313,"Некорректный прежний каталог");List<Entry> entries=new ArrayList<Entry>();Set<String> seen=new HashSet<String>();
            for(int i=0;i<files.length();i++){Entry e=new Entry(files.getJSONObject(i));require(validPath(e.path)&&!LOCAL.contains(e.path)&&e.hash.matches("[0-9a-f]{64}")&&e.size>=0&&e.size<8L*1024*1024*1024&&seen.add(e.path.toLowerCase(Locale.ROOT)),"Некорректный прежний файл");entries.add(e);}
            File backup=new File(parent,".RMLT-rrp-backup-"+legacyPin.substring(0,12)).getAbsoluteFile();require(backup.getCanonicalFile().equals(backup),"Некорректная прежняя резервная папка");
            recover(root,backup,journal,entries,legacyPin);
        }catch(IOException e){throw e;}catch(Exception e){throw new IOException("Не удалось восстановить прежнюю установку",e);}
    }
    public static synchronized File prepare(Activity activity,Uri sourceTree,Progress listener) throws IOException {
        require(Looper.myLooper()!=Looper.getMainLooper(),"Подготовка кеша должна выполняться в фоне");
        interrupted();List<Entry> entries=targets(activity);Map<String,Entry> bases=bases(activity,entries);File root=BackendBridge.cacheRoot(activity).getCanonicalFile();
        File expected=new File(Environment.getExternalStorageDirectory(),"RMLT").getAbsoluteFile();require(root.equals(expected)&&expected.getCanonicalFile().equals(expected),"Путь игрового кеша не соответствует клиенту");
        File parent=root.getParentFile();require(parent!=null&&parent.isDirectory(),"Хранилище телефона недоступно");
        File stage=new File(parent,".RMLT-rrp-stage-"+PIN.substring(0,12)).getAbsoluteFile(),backup=new File(parent,".RMLT-rrp-backup-"+PIN.substring(0,12)).getAbsoluteFile();
        require(stage.getCanonicalFile().equals(stage)&&backup.getCanonicalFile().equals(backup)&&!stage.equals(root)&&!backup.equals(root),"Некорректная временная папка");
        File journal=new File(activity.getFilesDir(),"unified-cache-journal.json");
        require(root.isDirectory()||root.mkdirs(),"Нет доступа к RMLT. Разрешите доступ к файлам в настройках Android");
        recoverLegacy(activity,root,parent,journal);recover(root,backup,journal,entries,PIN);require(stage.isDirectory()||stage.mkdirs(),"Не удалось создать временную папку");
        Doc wake=sourceTree==null?null:findWake(activity,sourceTree);List<Entry> needed=new ArrayList<Entry>();long total=0,done=0;
        for(Entry e:entries)total+=e.size;
        long reserve=0,graphicsScratch=0;
        for(Entry e:entries){interrupted();File installed=at(root,e.path),staged=at(stage,e.path);require(!installed.exists()||installed.isFile(),"Вместо файла кеша обнаружена папка: "+e.path);require(!staged.exists()||staged.isFile(),"Некорректная временная папка кеша");
            if(matches(installed,e)){done+=e.size;progress(listener,"Проверяем установленный кеш",done,total);continue;}needed.add(e);Entry base=bases.get(e.path);
            if(!matches(staged,e)&&!(base!=null&&matches(staged,base)))reserve+=Math.max(e.size,base==null?0:base.size);
            if(base!=null&&base.graphics&&!matches(staged,e))graphicsScratch=Math.max(graphicsScratch,base.scratch);
        }
        File ready=at(root,".rrp-cache-ready-v1");if(!needed.isEmpty()&&ready.exists())require(ready.delete(),"Не удалось сбросить метку неполного кеша");
        long archiveReserve=graphicsScratch>0?archiveReserve(activity):0;
        require(new StatFs(stage.getAbsolutePath()).getAvailableBytes()>=reserve+graphicsScratch+archiveReserve+64L*1024*1024,"Недостаточно места для безопасного импорта Wake и графики");
        for(Entry e:needed){interrupted();File staged=at(stage,e.path),installed=at(root,e.path);Entry base=bases.get(e.path);
            if(!matches(staged,e)&&!(base!=null&&matches(staged,base))){
                require(new StatFs(stage.getAbsolutePath()).getAvailableBytes()>=Math.max(e.size,base==null?0:base.size)+64L*1024*1024,"Недостаточно места для файла кеша");
                if(base!=null&&matches(installed,base))copyChecked(new FileInputStream(installed),staged,e,base);
                else if(wake!=null){Doc d=resolve(activity.getContentResolver(),sourceTree,wake,e.path);
                    if(d!=null&&!d.directory&&(d.size<0||d.size==e.size||(base!=null&&d.size==base.size)))try{InputStream in=activity.getContentResolver().openInputStream(DocumentsContract.buildDocumentUriUsingTree(sourceTree,d.id));require(in!=null,"Не удалось прочитать файл Wake");copyChecked(in,staged,e,base);}catch(InterruptedIOException stopped){throw stopped;}catch(IOException ignored){progress(listener,"Файл Wake отличается: будет загружен заново",done,total);}
                }
            }done+=e.size;progress(listener,"Проверяем и переносим файлы Wake",done,total);
        }
        List<String> missing=new ArrayList<String>();long missingBytes=0,scratchBytes=0;
        for(Entry e:needed)if(!matches(at(stage,e.path),e)){missing.add(e.path);Entry base=bases.get(e.path);
            if(base!=null&&matches(at(stage,e.path),base)){missingBytes+=Math.max(0,e.size-base.size);scratchBytes=Math.max(scratchBytes,e.size);}
            else missingBytes+=e.size;
            if(base!=null&&base.graphics)scratchBytes=Math.max(scratchBytes,base.scratch);
        }
        require(new StatFs(stage.getAbsolutePath()).getAvailableBytes()>=missingBytes+scratchBytes+(missing.isEmpty()?0:archiveReserve)+64L*1024*1024,"Недостаточно места для безопасной подготовки кеша");
        if(!missing.isEmpty())BackendBridge.installRequired(activity,stage,missing.toArray(new String[0]),listener);
        for(Entry e:needed)require(matches(at(stage,e.path),e),"Загруженный файл не прошёл SHA-256: "+e.path);
        try {
            interrupted();JSONObject j=new JSONObject();j.put("manifest",PIN);j.put("phase","prepared");JSONArray ops=new JSONArray();
            for(Entry e:needed){JSONObject op=new JSONObject();op.put("path",e.path);op.put("hadOld",at(root,e.path).exists());ops.put(op);}j.put("files",ops);
            if(!needed.isEmpty())atomicText(journal,j.toString());
            for(Entry e:needed){interrupted();File dest=at(root,e.path),old=at(backup,e.path),src=at(stage,e.path);
                require(dest.getParentFile().isDirectory()||dest.getParentFile().mkdirs(),"Не удалось создать игровую папку");
                if(dest.exists()){require(old.getParentFile().isDirectory()||old.getParentFile().mkdirs(),"Не удалось создать резервную папку");require(!old.exists(),"Предыдущая установка требует восстановления");require(dest.renameTo(old),"Не удалось сохранить предыдущий файл");}
                require(src.renameTo(dest),"Не удалось активировать новый файл");
            }
            done=0;for(Entry e:entries){require(matches(at(root,e.path),e),"Итоговая проверка SHA-256 не пройдена: "+e.path);done+=e.size;progress(listener,"Проверяем готовый кеш",done,total);}
            BackendBridge.initializeLocalDefaults(activity,root);
            BackendBridge.applyGraphics(activity,root);
            interrupted();if(!needed.isEmpty()){j.put("phase","committed");atomicText(journal,j.toString());}
            atomicText(ready,PIN+"\n");
            for(Entry e:needed){interrupted();File old=at(backup,e.path);if(old.isFile())require(old.delete(),"Не удалось удалить старую копию кеша");}
            if(journal.exists())require(journal.delete(),"Не удалось завершить установку");
            return root;
        }catch(Exception e){boolean wasInterrupted=Thread.interrupted();try{recover(root,backup,journal,entries,PIN);}catch(IOException recovery){throw new IOException("Установка прервана; требуется восстановление",recovery);}finally{if(wasInterrupted)Thread.currentThread().interrupt();}if(e instanceof IOException)throw (IOException)e;throw new IOException("Ошибка активации кеша",e);}
    }
    private CacheGate() { }
}
