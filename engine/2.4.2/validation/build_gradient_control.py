import pathlib,json,hashlib,re,subprocess,datetime
V=pathlib.Path(__file__).resolve().parent;E=V.parent;W=E.parent.parent;P=E/'lighting/gradient-next';H=V/'gradient-control';H.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((P/'build-report.json').read_text());inputs=[W/p for p in receipt['sourceSHA256']];pins={str(p.relative_to(W)):sha(p)for p in inputs};assert pins==receipt['sourceSHA256']
shadow=W/'work/render-upgrade-20261207/shadows/exact_im2d_gles_fixture.cpp';pins[str(shadow.relative_to(W))]=sha(shadow)
s=(P/'gradient_fixture.cpp').read_text();s=s.replace('static std::vector<unsigned char> render(','static std::array<unsigned char,4> qaClear{};\nstatic unsigned qaBlendPixels=0,qaMaxControlDelta=0;static unsigned qaBlendMode=0;static GLenum qaPrimitive=GL_TRIANGLES;\nstatic std::vector<unsigned char> render(',1)
s=s.replace('glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);','glBlendFunc(qaBlendMode==1||qaBlendMode==3?GL_ONE:GL_SRC_ALPHA,qaBlendMode>=2?GL_ONE:GL_ONE_MINUS_SRC_ALPHA);',1)
s=s.replace('glDrawArrays(GL_TRIANGLES,0,6);','glDrawArrays(qaPrimitive,0,6);',1)
s=s.replace('glClear(GL_COLOR_BUFFER_BIT);glUseProgram(p);','glClear(GL_COLOR_BUFFER_BIT);glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,qaClear.data());glUseProgram(p);',1)
extra=r'''
 // Independent GPU highp-RGB/no-dither control retains the original lowp alpha.
 const std::string controlFragment="#version 100\nprecision mediump float;varying lowp vec4 Out_Color;varying highp vec3 rrpG_Color;void main(){gl_FragColor=vec4(rrpG_Color,Out_Color.a);}";
 const GLuint control=program(candidate.vertex,controlFragment);
 for(qaBlendMode=0;qaBlendMode<4;qaBlendMode++){
 for(const GLenum primitive:{GLenum(GL_TRIANGLES),GLenum(GL_LINES),GLenum(GL_POINTS)}){qaPrimitive=primitive;for(const unsigned value:{0u,1u,16u,32u,64u,96u,127u,128u,160u,192u,224u,240u,254u,255u}){const Scene flat={"independent-flat",{double(value),double(value),double(value),127},{double(value),double(value),double(value),127},false,true};check(render(original,flat)==render(improved,flat),"flat triangles/lines/points four blend modes byte exact");}}qaPrimitive=GL_TRIANGLES;
 for(const Scene& scene:std::array<Scene,4>{{{"independent-alpha-ramp",{32,64,96,0},{34,66,98,255},false,true},{"independent-narrow",{100,100,100,127},{101,101,101,127},false,true},{"independent-alpha-only",{64,96,128,0},{64,96,128,255},false,true},{"independent-anchors",{0,0,0,32},{255,255,255,224},false,true}}}){
  for(const GLuint tested:{original,improved,control}){
   Scene opaque=scene;opaque.blend=false;const auto source=render(tested,opaque),blended=render(tested,scene);const auto background=qaClear;bool intervalValid=true;
   for(size_t n=0;n<source.size();n+=4)for(unsigned c=0;c<4;c++){
    const double s0=std::max(0.,source[n+c]-.5),s1=std::min(255.,source[n+c]+.5),a0=std::max(0.,source[n+3]-.5)/255.,a1=std::min(255.,source[n+3]+.5)/255.;
    auto blend=[&](double color,double alpha){const double sf=qaBlendMode==1||qaBlendMode==3?1:alpha,df=qaBlendMode>=2?1:1-alpha;return std::clamp(color*sf+background[c]*df,0.,255.);};
    const std::array<double,4> corners={blend(s0,a0),blend(s1,a0),blend(s0,a1),blend(s1,a1)};
    const double lo=*std::min_element(corners.begin(),corners.end())-.5001,hi=*std::max_element(corners.begin(),corners.end())+.5001;
    intervalValid&=blended[n+c]>=lo&&blended[n+c]<=hi;
   }
   check(intervalValid,std::string(scene.name)+" independent RGBA8 interval blend model from measured source and clear");qaBlendPixels+=width*height;
  }
  const auto baseline=render(original,scene),improvedBlend=render(improved,scene),controlBlend=render(control,scene);bool alpha=true;unsigned delta=0;
  for(size_t n=0;n<baseline.size();n+=4){alpha&=baseline[n+3]==improvedBlend[n+3]&&baseline[n+3]==controlBlend[n+3];for(unsigned c=0;c<3;c++)delta=std::max(delta,unsigned(std::abs(int(improvedBlend[n+c])-int(controlBlend[n+c]))));}
  qaMaxControlDelta=std::max(qaMaxControlDelta,delta);check(alpha,std::string(scene.name)+" original/control/candidate alpha exact");check(delta<=1,std::string(scene.name)+" paired highp RGB control within one output byte");
 }}qaBlendMode=0;
 glDeleteProgram(control);
 Candidate shadowSentinel;shadowSentinel.vertex="unchanged";const char* shadowReason=nullptr;
 check(!makeGradientCandidate(QA_SHADOW_VS,QA_SHADOW_FS,8,shadowSentinel,shadowReason)&&shadowSentinel.vertex=="unchanged","exact production textured0x30 shadow family excluded unchanged");
'''
old=shadow.read_text();vs=re.search(r'const char\* vs=R"GLSL\((.*?)\)GLSL";',old,re.S).group(1);fs=re.search(r'const char\* fs=R"GLSL\((.*?)\)GLSL";',old,re.S).group(1)
extra=extra.replace('QA_SHADOW_VS','R"QAS('+vs+')QAS"').replace('QA_SHADOW_FS','R"QAS('+fs+')QAS"')
needle=' write(out+"-before.rgba",witnessBefore);';assert s.count(needle)==1;s=s.replace(needle,extra+needle)
needle='<<",\\\"profiles\\\":1';assert s.count(needle)==1;s=s.replace(needle,'<<",\\\"independentBlendPixels\\\":"<<qaBlendPixels<<",\\\"maxIndependentControlDelta\\\":"<<qaMaxControlDelta'+needle)
source=H/'gradient_control_fixture.cpp';source.write_text(s);binary=H/'gradient-control-fixture';cc='C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe'
r=subprocess.run([cc,'--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++','-I'+str(P),'-I'+str(E/'materials'),str(source),str(P/'gradient_transform.cpp'),'-lEGL','-lGLESv2','-o',str(binary)],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(H/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')
assert pins=={p:sha(W/p)for p in pins};report={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourcePins':pins,'ownFixtureSourceSHA256':sha(source),'builderSHA256':sha(pathlib.Path(__file__)),'binarySHA256':sha(binary),'binaryBytes':binary.stat().st_size,'oracle':'Measured original lowp-alpha/highp-RGB no-dither control plus independent RGBA8 source/clear interval bounds for4 fixed-function blend modes; flat triangles/lines/points preservation','producerModified':False};(H/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
