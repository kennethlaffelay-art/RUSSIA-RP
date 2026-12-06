package com.russiarp.unified;

import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;

/** Real filesystem/codec regression checks, with no Android or JNI mocks. */
public final class GraphicsSettingsCheck {
    private static int checks;
    private static void check(boolean value, String message) {
        checks++; if (!value) throw new AssertionError(message);
    }
    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory(Paths.get(args[0]), "graphics-check-");
        byte[] expected = {3,0,0,0,3,0,0,0,100,0,0,0,0,0,1,1};
        check(Arrays.equals(GraphicsSettings.encode(3), expected), "Maximum differs from native donor layout");
        for (int quality=0; quality<4; quality++) {
            byte[] data = GraphicsSettings.encode(quality);
            ByteBuffer b = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
            check(data.length==16 && b.getInt()==quality && b.getInt()==quality, "LE water/reflections");
            int distance=b.getInt(); check(distance>=0 && distance<=100, "Native distance range");
            for (int n=12;n<16;n++) check(data[n]==0||data[n]==1, "Native boolean range");
        }
        for (int value : new int[]{-1,4,Integer.MIN_VALUE,Integer.MAX_VALUE}) {
            try { GraphicsSettings.encode(value); throw new AssertionError("Invalid profile accepted"); }
            catch (IllegalArgumentException expectedError) { checks++; }
        }
        Path cfg=root.resolve("wn_graphics.cfg"), samp=Files.createDirectory(root.resolve("SAMP"));
        byte[] personal="[client]\r\nname=Preserved_Player\r\npassword=local-only\r\n".getBytes("UTF-8");
        Files.write(samp.resolve("settings.ini"),personal);
        byte[] original={2,0,0,0,2,0,0,0,50,0,0,0,0,1,0,0};
        Files.write(cfg,original);
        GraphicsSettings.apply(root.toFile(),3);
        check(Arrays.equals(Files.readAllBytes(cfg),expected), "Maximum not activated");
        Path backup=root.resolve(".rrp-local-settings-backup/wn_graphics.cfg");
        check(Arrays.equals(Files.readAllBytes(backup),original), "Original settings backup lost");
        long changed=Files.getLastModifiedTime(cfg).toMillis();
        GraphicsSettings.apply(root.toFile(),3);
        check(Files.getLastModifiedTime(cfg).toMillis()==changed,"Idempotent application rewrites settings");
        for (int quality : new int[]{0,1,2,3}) {
            GraphicsSettings.apply(root.toFile(),quality);
            check(Arrays.equals(Files.readAllBytes(cfg),GraphicsSettings.encode(quality)),"Profile switching failed");
        }
        check(Arrays.equals(Files.readAllBytes(backup),original), "First backup overwritten");
        check(Arrays.equals(Files.readAllBytes(samp.resolve("settings.ini")),personal), "Personal settings changed");
        try (RandomAccessFile file=new RandomAccessFile(cfg.toFile(),"rw")) {file.setLength(4*1024*1024+1);}
        try {GraphicsSettings.apply(root.toFile(),3);throw new AssertionError("Oversized settings accepted");}
        catch(IOException expectedError){checks++;}
        check(Files.size(cfg)==4*1024*1024+1,"Rejected settings mutated");
        Path absent=Files.createDirectory(root.resolve("new-install"));
        GraphicsSettings.apply(absent.toFile(),3);
        check(Arrays.equals(Files.readAllBytes(absent.resolve("wn_graphics.cfg")),expected),"Fresh profile creation failed");
        Path directory=Files.createDirectory(root.resolve("bad-target"));
        Files.createDirectory(directory.resolve("wn_graphics.cfg"));
        try {GraphicsSettings.apply(directory.toFile(),3);throw new AssertionError("Directory accepted as settings");}
        catch(IOException expectedError){checks++;}
        check(Files.isDirectory(directory.resolve("wn_graphics.cfg")),"Rejected directory mutated");
        Path badBackup=Files.createDirectory(root.resolve("bad-backup"));
        Files.write(badBackup.resolve("wn_graphics.cfg"),original);
        Files.createDirectory(badBackup.resolve(".rrp-local-settings-backup"));
        Files.createDirectory(badBackup.resolve(".rrp-local-settings-backup/wn_graphics.cfg"));
        try {GraphicsSettings.apply(badBackup.toFile(),3);throw new AssertionError("Invalid backup accepted");}
        catch(IOException expectedError){checks++;}
        check(Arrays.equals(Files.readAllBytes(badBackup.resolve("wn_graphics.cfg")),original),"Original changed despite unusable backup");
        System.out.println("{\"checks\":"+checks+",\"passed\":"+checks+",\"nativeMaximumHex\":\"03000000030000006400000000000101\",\"testData\":\""+root.toString().replace("\\","/")+"\"}");
    }
}
