"""Build owned exact-native-shader A/B GPU and failure-regression fixture."""
import hashlib,json,pathlib,subprocess
OUT=pathlib.Path(__file__).resolve().parent;ROOT=OUT.parents[2]
OLD=ROOT/'work/render-upgrade-20261207/shadows'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    base=OLD/'exact_im2d_gles_fixture.cpp'; oldcore=OLD/'shadow_filter.cpp'
    assert sha(oldcore.read_bytes())=='21e2971bbcf628272278074d0611b9f1ce9612eed738192ae291f9787a80760a'
    assert sha((OUT/'shadow_filter.h').read_bytes())=='105cbb2c37f13ca6c2319e5e020b7c002d7f54a1554876a54ad6ff39b301b401'
    legacy=oldcore.read_text('utf8').replace('namespace rrp::shadowv2 {','namespace rrp::shadowv2::legacy {',1)
    (OUT/'shadow_legacy_fixture.cpp').write_text(legacy,'utf8')
    text=base.read_text('utf8')
    text=text.replace('#include "shadow_filter.h"','#include "shadow_filter.h"\n#include "draw_callback_guard.h"')
    text=text.replace('bool driver=true;','''bool driver=true;
std::array<uintptr_t,16> mockGlobals{};
std::array<uint8_t,204> mockCode{},expectedMockCode{};
bool mockDrawGuard(){return drawCallbackMatches(reinterpret_cast<uintptr_t>(mockGlobals.data()),0x50,reinterpret_cast<uintptr_t>(mockCode.data()),mockCode.data(),expectedMockCode.data(),mockCode.size());}
''')
    text=text.replace('bool driverReady(){return driver;}','bool driverReady(){return driver&&mockDrawGuard();}')
    text=text.replace('check(configure(functions()),"production-core-configured");','mockCode.fill(0x71);expectedMockCode=mockCode;mockGlobals.fill(0);mockGlobals[0x50/sizeof(uintptr_t)]=reinterpret_cast<uintptr_t>(mockCode.data());\n    check(configure(functions()),"production-core-configured");')
    text=text.replace('using namespace rrp::shadowv2;', '''using namespace rrp::shadowv2;
namespace rrp::shadowv2::legacy {
bool configure(const Api&); void managerEnter(); void managerLeave();
void afterShadowEnd(void*); void* projectedRaster(void*); bool resetForFixture();
}
''')
    text=text.replace('if(type!=4||count!=4||!current||!rw[1])return 0;', 'if(!((type==4&&count==4)||(type==3&&count==30))||!current||!rw[1])return 0;')
    text=text.replace('std::array<Vertex,4> vertices;std::copy(data,data+4,vertices.begin());','std::vector<Vertex> vertices(data,data+count);')
    text=text.replace('glBufferData(GL_ARRAY_BUFFER,sizeof vertices,vertices.data(),GL_STREAM_DRAW);','glBufferData(GL_ARRAY_BUFFER,static_cast<GLsizeiptr>(vertices.size()*sizeof(Vertex)),vertices.data(),GL_STREAM_DRAW);')
    text=text.replace('glDrawArrays(GL_TRIANGLE_STRIP,0,4);','glDrawArrays(type==3?GL_TRIANGLES:GL_TRIANGLE_STRIP,0,count);')
    # Additional A/B checks call the frozen production baseline and candidate
    # through the same queued native-RW transport model and captured GLSL pair.
    insertion=r'''
    unsigned abCases=0,abMaxError=0;uint64_t abDifferent=0;
    for(unsigned scenario=0;scenario<10;scenario++){
        std::vector<uint8_t> pixels(N*N*4);
        for(int y=0;y<N;y++)for(int x=0;x<N;x++)for(int channel=0;channel<4;channel++){
            int value=0;
            switch(scenario){
            case 0:value=x%256;break; // all UNORM constants and ramps
            case 1:value=((x==0||x==N-1||y==0||y==N-1)||(x==512&&y==512))?255:0;break;
            case 2:value=((x+y)&1)?255:0;break;
            case 3:value=((x/3+y/5)&1)?255:0;break;
            case 4:value=((x*29+y*47+channel*63)^((x+y)<<2))&255;break;
            case 5:value=(x==y||x+1==y)?255:0;break;
            default:{double edge=512.0+(scenario-6)*.25;value=static_cast<int>(std::lround(255*std::clamp(x+.5-edge+1.0,0.0,1.0)));break;}
            }
            pixels[(y*N+x)*4+channel]=static_cast<uint8_t>(value);
        }
        reset();Camera a{raster()};upload(a.raster,pixels);flush();
        const auto caller=rw;managerEnter();notify(a);managerLeave();
        check(drawCalls==2,"candidate-exactly-two-native-draws-per-map");
        check(rw==caller,"batched-draw-restores-all-native-states");
        auto out=static_cast<Raster*>(projectedRaster(a.raster));check(out!=a.raster,"batch-route-active");
        flush();auto candidate=read(out);check(read(a.raster)==pixels,"batch-input-unchanged");
        release(a.raster);reset();
        check(legacy::resetForFixture(),"baseline-core-reset");check(legacy::configure(functions()),"baseline-core-configured");
        Camera b{raster()};upload(b.raster,pixels);flush();drawCalls=0;
        legacy::managerEnter();check(begin(&b)!=nullptr,"baseline-camera-begin");check(end(&b)!=nullptr,"baseline-camera-end");legacy::afterShadowEnd(&b);legacy::managerLeave();
        check(drawCalls==10,"baseline-exactly-ten-native-draws-per-map");
        auto baselineRaster=static_cast<Raster*>(legacy::projectedRaster(b.raster));check(baselineRaster!=b.raster,"baseline-route-active");
        flush();auto baseline=read(baselineRaster);unsigned mismatch=0;
        for(size_t n=0;n<baseline.size();n++){unsigned delta=static_cast<unsigned>(std::abs(int(candidate[n])-int(baseline[n])));abMaxError=std::max(abMaxError,delta);if(delta)mismatch++;}
        abDifferent+=mismatch;check(mismatch==0,"five-tap-batched-vs-baseline-byteexact-RGBA8");
        check(legacy::resetForFixture(),"baseline-scratch-cleanup");flush();release(b.raster);reset();abCases++;
    }
'''
    marker='    reset();Camera original{raster()},sentinel{raster()};'
    assert marker in text;text=text.replace(marker,insertion+'\n'+marker,1)
    guard_tests=r'''
    // Same CPU-only stable-driver selector as the native adapter. An unknown
    // pointer must be rejected before following foreign memory or allocating
    // or changing native filter state. Mutation is rejected as well.
    for(unsigned guardCase=0;guardCase<2;guardCase++){
        Camera guarded{raster()};saved=rw;const auto beforeAllocations=allocations;
        if(guardCase==0)mockGlobals[0x50/sizeof(uintptr_t)]=0xdeadbeef;
        else mockCode[17]^=0x40;
        check(!mockDrawGuard(),"actual-adapter-guard-rejects-foreign-or-mutated-submit");
        managerEnter();notify(guarded);managerLeave();
        check(rw==saved,"foreign-submit-rejected-before-state-change");
        check(drawCalls==0&&allocations==beforeAllocations,"foreign-submit-rejected-before-allocation-or-draw");
        check(projectedRaster(guarded.raster)==guarded.raster,"foreign-submit-preserves-original-projection");
        release(guarded.raster);reset();
    }
    check(mockDrawGuard(),"stable-native-submit-guard-accepts-identical-pointer-and-full-code");
'''
    marker='    Camera foreignThread{raster()};'
    assert marker in text;text=text.replace(marker,guard_tests+'\n'+marker,1)
    # New core has only two total calls, so its second failure is the vertical
    # batch; existing drawFailureAt=2 remains a useful partial-pass regression.
    text=text.replace('if(argc!=3)return 2;std::string prefix=argv[1];int requested=std::stoi(argv[2]);queue.reserve(2048);', '''std::string prefix;int requested=0;
    if(argc==3){prefix=argv[1];requested=std::stoi(argv[2]);}
    else if(argc==5&&std::string(argv[1])=="--gles"&&std::string(argv[3])=="--out"){requested=std::stoi(argv[2]);prefix=argv[4];}
    else return 2;queue.reserve(2048);''')
    text=text.replace('<<",\\\"glesRequested\\\":"<<requested', '<<",\\\"actualGLVersion\\\":\\\""<<version<<"\\\",\\\"abCases\\\":"<<abCases<<",\\\"abMaxPixelError\\\":"<<abMaxError<<",\\\"abDifferentComponents\\\":"<<abDifferent<<",\\\"nativeDrawsBeforePerMap\\\":10,\\\"nativeDrawsAfterPerMap\\\":2,\\\"glesRequested\\\":"<<requested')
    source=OUT/'batch_gles_fixture.cpp';source.write_text(text,'utf8')
    clang=pathlib.Path('C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe')
    binary=OUT/'shadow_batch_fixture'
    command=[str(clang),'--target=x86_64-linux-android26','-std=c++17','-O2','-Wall','-Wextra','-Werror','-DRRP_SHADOW_V2_TESTING=1','-static-libstdc++',str(source),str(OUT/'shadow_filter.cpp'),str(OUT/'shadow_legacy_fixture.cpp'),'-lEGL','-lGLESv3','-o',str(binary)]
    subprocess.run(command,check=True)
    files=[pathlib.Path(__file__),source,OUT/'shadow_filter.cpp',OUT/'shadow_filter.h',OUT/'draw_callback_guard.h',OUT/'shadow_v2.cpp',OUT/'shadow_legacy_fixture.cpp',base,oldcore]
    report={'schema':'rrp-evening-shadow-batch-fixture-build-v1','sourceLock':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p.read_bytes()) for p in files},'binary':str(binary.relative_to(ROOT)).replace('\\','/'),'binarySHA256':sha(binary.read_bytes()),'command':command,'actualGameFrameVerified':False,'physicalPhoneVerified':False,'runtimeHooksInstalled':False}
    (OUT/'fixture-build.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps({'binary':report['binary'],'SHA256':report['binarySHA256']}))
if __name__=='__main__':main()
