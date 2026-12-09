import java.io.ByteArrayOutputStream;
import java.io.DataOutputStream;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;

/** Local Java codec fixture. Does not load the APK, Android, JNI, or a socket. */
public final class UnicodeWireProbe {
    static String hex(byte[] data) {
        StringBuilder s = new StringBuilder();
        for (byte b : data) s.append(String.format("%02x", b & 255));
        return s.toString();
    }
    static byte[] modified(String s) throws Exception {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        new DataOutputStream(b).writeUTF(s);
        byte[] all = b.toByteArray();
        int n = ((all[0] & 255) << 8) | (all[1] & 255);
        if (n != all.length - 2) throw new AssertionError("writeUTF length");
        return java.util.Arrays.copyOfRange(all, 2, all.length);
    }
    static String jsonString(String text) {
        StringBuilder s = new StringBuilder("\"");
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (c == '\\' || c == '"') s.append('\\').append(c);
            else if (c < 32) s.append(String.format("\\u%04x", (int)c));
            else s.append(c);
        }
        return s.append('"').toString();
    }
    static String strict1251(String s) throws CharacterCodingException {
        ByteBuffer b = Charset.forName("windows-1251").newEncoder()
            .onMalformedInput(CodingErrorAction.REPORT)
            .onUnmappableCharacter(CodingErrorAction.REPORT).encode(java.nio.CharBuffer.wrap(s));
        byte[] out = new byte[b.remaining()]; b.get(out); return hex(out);
    }
    public static void main(String[] args) throws Exception {
        if (args.length != 0) throw new IllegalArgumentException("fixed fixtures only");
        String[][] cases = {
            {"ascii", "RUSSIA RP"},
            {"cyrillic", "\u041f\u0440\u0438\u0432\u0435\u0442, \u0451\u0436!"},
            {"numero", "\u2116 15"},
            {"euro", "50 \u20ac"},
            {"nul", "A\u0000B"},
            {"emoji", "\ud83d\ude97"},
            {"quotes_controls", "a\"b\\c\n\t"}
        };
        System.out.println("{\"javaVersion\":\"" + System.getProperty("java.version") + "\",\"cases\":[");
        for (int i = 0; i < cases.length; i++) {
            String name = cases[i][0], s = cases[i][1];
            String json = "{\"text\":" + jsonString(s) + "}";
            String cp;
            try { cp = "\"" + strict1251(s) + "\""; }
            catch (CharacterCodingException e) { cp = "null"; }
            System.out.print("{\"name\":\""+name+"\",\"utf16Units\":"+s.length()
                +",\"codePoints\":"+s.codePointCount(0,s.length())
                +",\"utf8\":\""+hex(s.getBytes(StandardCharsets.UTF_8))+"\""
                +",\"modifiedUtf8\":\""+hex(modified(s))+"\""
                +",\"cp1251Strict\":"+cp
                +",\"cp1251Default\":\""+hex(s.getBytes("windows-1251"))+"\""
                +",\"jsonUtf8\":\""+hex(json.getBytes(StandardCharsets.UTF_8))+"\""
                +",\"jsonModifiedUtf8\":\""+hex(modified(json))+"\"}");
            System.out.println(i + 1 == cases.length ? "" : ",");
        }
        System.out.println("]}");
    }
}
