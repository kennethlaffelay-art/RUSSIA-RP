package blackrussia.online;

import android.content.Context;
import java.io.*;
import java.lang.ref.WeakReference;
import java.net.URL;
import java.net.HttpURLConnection;
import java.nio.channels.FileLock;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.*;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** An APK resource reader with two independently verified, resumable data-only cache packs. */
public final class ResourceZip extends ZipFile {
    private static final String INDEX = "assets/classic38/packs.tsv";
    private static final String ORIGIN = "https://github.com/kennethlaffelay-art/RUSSIA-RP/releases/download/moshd9-cache-v1.7.38/";
    private static final ThreadLocal<WeakReference<LocalWorld.Progress>> progress = new ThreadLocal<>();
    private static final Map<String, Long> verified = new HashMap<>();
    private static volatile File directory;
    private static String catalogSource;
    private static Catalog catalog;
    private final Catalog entries;
    private final Map<Pack, ZipFile> openPacks = new HashMap<>();

    public static void bind(Context context, LocalWorld.Progress reporter) {
        File cache = context.getExternalCacheDir();
        if (cache == null) cache = context.getCacheDir();
        directory = new File(cache, "classic-hd");
        progress.set(new WeakReference<>(reporter));
    }

    private static final class Pack {
        final String id, hash;
        final long bytes;
        Pack(String[] row) {
            id = row[1]; hash = row[2]; bytes = Long.parseLong(row[3]);
            if (!(id.equals("graphics") || id.equals("defaults")) || !hash.matches("[a-f0-9]{64}") ||
                bytes <= 0 || bytes > Integer.MAX_VALUE) throw new IllegalArgumentException("Invalid pack");
        }
        String fileName() { return id + "-" + hash + ".zip"; }
    }

    private static final class Member {
        final Pack pack;
        final long bytes;
        Member(Pack pack, long bytes) { this.pack = Objects.requireNonNull(pack); this.bytes = bytes; }
    }

    private static final class Catalog {
        final Map<String,Member> members = new HashMap<>();
        Catalog(InputStream stream) throws IOException {
            Map<String,Pack> packs = new HashMap<>();
            try (BufferedReader reader = new BufferedReader(new InputStreamReader(stream, StandardCharsets.UTF_8))) {
                String line;
                while ((line = reader.readLine()) != null) {
                    String[] row = line.split("\t", -1);
                    if (row.length != 4) throw new IOException("Некорректный каталог кеша");
                    if (row[0].equals("P")) {
                        Pack pack = new Pack(row); packs.put(pack.id,pack);
                    } else if (row[0].equals("F")) {
                        members.put(row[3],new Member(packs.get(row[1]),Long.parseLong(row[2])));
                    } else throw new IOException("Некорректная запись каталога кеша");
                }
            }
        }
    }

    public ResourceZip(File source) throws IOException {
        super(source);
        try {
            ZipEntry descriptor = super.getEntry(INDEX);
            if (descriptor == null) { entries = null; return; }
            synchronized (ResourceZip.class) {
                if (!source.getAbsolutePath().equals(catalogSource)) {
                    catalog = new Catalog(super.getInputStream(descriptor));
                    catalogSource = source.getAbsolutePath();
                }
                entries = catalog;
            }
        } catch (IOException | RuntimeException ex) {
            super.close();
            throw ex;
        }
    }

    @Override public ZipEntry getEntry(String name) {
        ZipEntry embedded = super.getEntry(name);
        if (embedded != null || entries == null) return embedded;
        Member member = entries.members.get(name);
        if (member == null) return null;
        ZipEntry entry = new ZipEntry(name);
        entry.setSize(member.bytes);
        return entry;
    }

    @Override public synchronized InputStream getInputStream(ZipEntry entry) throws IOException {
        Member member = entries == null ? null : entries.members.get(entry.getName());
        if (member == null) return super.getInputStream(entry);
        ZipFile zip = openPacks.get(member.pack);
        if (zip == null) {
            zip = new ZipFile(ensure(member.pack));
            openPacks.put(member.pack, zip);
        }
        ZipEntry real = zip.getEntry(entry.getName());
        if (real == null || real.getSize() != member.bytes)
            throw new IOException("Файл отсутствует в пакете: " + entry.getName());
        return zip.getInputStream(real);
    }

    @Override public synchronized void close() throws IOException {
        try {
            if (openPacks != null) {
                for (ZipFile zip : openPacks.values()) zip.close();
                openPacks.clear();
            }
        } finally { super.close(); }
    }

    private static boolean matches(File file, Pack pack) throws IOException {
        if (!file.isFile() || file.length() != pack.bytes) return false;
        MessageDigest digest;
        try { digest = MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException ex) { throw new AssertionError(ex); }
        try (InputStream in = new BufferedInputStream(new FileInputStream(file))) {
            byte[] buf = new byte[262144]; int n;
            while ((n = in.read(buf)) != -1) digest.update(buf,0,n);
        }
        byte[] result=digest.digest();
        for (int i=0;i<result.length;i++) {
            int expected=Integer.parseInt(pack.hash.substring(i*2,i*2+2),16);
            if ((result[i]&255) != expected) return false;
        }
        return true;
    }

    private static synchronized File ensure(Pack pack) throws IOException {
        File dir = directory;
        if (dir == null) throw new IOException("Хранилище кеша ещё не открыто");
        if (!dir.isDirectory() && !dir.mkdirs() && !dir.isDirectory())
            throw new IOException("Не удалось открыть папку кеша");
        File target = new File(dir, pack.fileName());
        String path = target.getAbsolutePath();
        if (target.length()==pack.bytes && Objects.equals(verified.get(path),target.lastModified())) return target;
        try (RandomAccessFile lock = new RandomAccessFile(new File(dir,pack.id+".lock"),"rw");
             FileLock owned = lock.getChannel().lock()) {
            if (!matches(target,pack)) {
                File part = new File(dir,pack.fileName()+".part");
                long free = dir.getUsableSpace();
                if (free>0 && free < pack.bytes-Math.min(part.length(),pack.bytes))
                    throw new IOException("Недостаточно места для кеша");
                for (int attempt=1; ; attempt++) {
                    try {
                        if (part.length()!=pack.bytes) download(part,pack);
                        if (!matches(part,pack)) {
                            Files.deleteIfExists(part.toPath());
                            throw new IOException("Не совпала контрольная сумма кеша");
                        }
                        Files.move(part.toPath(),target.toPath(),StandardCopyOption.REPLACE_EXISTING);
                        break;
                    } catch (IOException ex) {
                        if (attempt==3) throw new IOException("Не удалось загрузить кеш: "+ex.getMessage(),ex);
                    }
                }
                android.util.Log.i("ClassicCache","Verified "+pack.id+" bytes="+pack.bytes);
            }
            verified.put(path,target.lastModified());
        }
        return target;
    }

    private static void download(File part, Pack pack) throws IOException {
        long offset = part.length();
        if (offset>pack.bytes) { Files.delete(part.toPath()); offset=0; }
        URL url = new URL(ORIGIN + pack.fileName());
        for (int redirects=0; redirects<8; redirects++) {
            if (!"https".equals(url.getProtocol())) throw new IOException("Неверный адрес кеша");
            HttpURLConnection connection=(HttpURLConnection)url.openConnection();
            connection.setInstanceFollowRedirects(false);
            connection.setConnectTimeout(15000); connection.setReadTimeout(35000);
            connection.setRequestProperty("Accept-Encoding","identity");
            if (offset>0) connection.setRequestProperty("Range","bytes="+offset+"-");
            try {
                int code=connection.getResponseCode();
                if (code==301 || code==302 || code==303 || code==307 || code==308) {
                    String next=connection.getHeaderField("Location");
                    if (next==null) throw new IOException("Пустой адрес кеша");
                    url=new URL(url,next); continue;
                }
                if (code==200) offset=0;
                else if (code==206) {
                    String wanted="bytes "+offset+"-"+(pack.bytes-1)+"/"+pack.bytes;
                    if (!wanted.equals(connection.getHeaderField("Content-Range")))
                        throw new IOException("Сервер вернул неверную часть кеша");
                } else throw new IOException("HTTP "+code);
                try (InputStream in=connection.getInputStream();
                     OutputStream out=new BufferedOutputStream(new FileOutputStream(part,offset>0),262144)) {
                    byte[] buffer=new byte[131072]; int n; long bytes=offset, last=-1048576;
                    while ((n=in.read(buffer))!=-1) {
                        if (bytes+n>pack.bytes) throw new IOException("Превышен размер кеша");
                        out.write(buffer,0,n); bytes+=n;
                        if (bytes-last>=1048576 || bytes==pack.bytes) {
                            WeakReference<LocalWorld.Progress> ref=progress.get();
                            LocalWorld.Progress ui=ref==null?null:ref.get();
                            if (ui!=null) ui.update(pack.id.equals("graphics")?"Загрузка HD-графики":"Загрузка файлов восстановления",(int)(bytes/1024),(int)(pack.bytes/1024));
                            last=bytes;
                        }
                    }
                    if (bytes!=pack.bytes) throw new EOFException("Загрузка прервалась");
                }
                return;
            } finally { connection.disconnect(); }
        }
        throw new IOException("Слишком много перенаправлений при загрузке кеша");
    }
}
