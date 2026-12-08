package com.russiarp.sceneabiqa;
import android.app.Activity;import android.os.Bundle;import com.russiarp.scene.ShadowBridge;import org.json.*;import java.io.*;import java.nio.file.Files;import java.nio.charset.StandardCharsets;
/** Offline scene library load/JNI/lifecycle smoke; Game is deliberately absent. */
public final class SceneABIActivity extends Activity {
 private static int checks;
 private static void check(boolean b,String why)throws Exception{checks++;if(!b)throw new IllegalStateException(why);}
 private static void inactive(Object value)throws Exception{
  if(!(value instanceof JSONObject))return;JSONObject o=(JSONObject)value;java.util.Iterator<String> it=o.keys();
  while(it.hasNext()){String k=it.next();Object q=o.get(k);if(k.equals("enabled")||k.equals("installed")||k.equals("attached"))check(Boolean.FALSE.equals(q),"active flag without Game: "+k);if(k.equals("installedHooks"))check(((Number)q).intValue()==0,"hooks unexpectedly installed");if(q instanceof JSONObject)inactive(q);}
 }
 private static boolean gameMapped()throws Exception{
  String m=new String(Files.readAllBytes(new File("/proc/self/maps").toPath()),StandardCharsets.UTF_8);return m.contains("libGame.so")||m.contains("libMP.so")||m.contains("libGTASA.so")||m.contains("libSAMP.so");
 }
 @Override public void onCreate(Bundle b){super.onCreate(b);String r=getIntent().getStringExtra("run");final String run=r!=null&&r.matches("[a-z0-9]{32}")?r:"invalid";new Thread(()->{
  JSONObject result=new JSONObject();JSONArray phases=new JSONArray();try{
   check(!gameMapped(),"Game absent before load");boolean expected64=getPackageName().endsWith("64");check(android.os.Process.is64Bit()==expected64,"forced ABI/process bits");
   ShadowBridge.disable();JSONObject initial=new JSONObject(ShadowBridge.getStatsJSON());inactive(initial);phases.put(new JSONObject().put("phase","initial-disabled").put("stats",initial));
   for(int i=0;i<3;i++){check(!ShadowBridge.install(),"missing Game install must fail closed");JSONObject q=new JSONObject(ShadowBridge.getStatsJSON());inactive(q);check(!q.getBoolean("enabled"),"combined disabled");check(!q.getBoolean("physicalGameFrameVerified"),"no Game frame claim");phases.put(new JSONObject().put("phase","install-"+i).put("result",false).put("stats",q));ShadowBridge.disable();ShadowBridge.disable();q=new JSONObject(ShadowBridge.getStatsJSON());inactive(q);phases.put(new JSONObject().put("phase","disabled-"+i).put("stats",q));check(!gameMapped(),"Game absent after cycle");}
   result.put("passed",true).put("checks",checks).put("process64Bit",android.os.Process.is64Bit()).put("phases",phases).put("productionGameLoaded",false).put("GameStarted",false).put("installedHooks",0).put("actualAndroidNativeBridge",true).put("uid",android.os.Process.myUid()).put("forcedABI",expected64?"arm64-v8a":"armeabi-v7a").put("physicalARMGameVerified",false);
  }catch(Throwable failure){try{result.put("passed",false).put("checks",checks).put("failure",failure.toString()).put("phases",phases);}catch(Exception ignored){}}
  try{Files.write(new File(getFilesDir(),"report-"+run+".json").toPath(),result.toString(2).getBytes(StandardCharsets.UTF_8));}catch(Exception ignored){}
 },"owned-scene-abi-qa").start();}
}
