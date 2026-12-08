import pathlib,hashlib,json,subprocess,datetime
H=pathlib.Path(__file__).resolve().parent;E=H.parent.parent;W=E.parent.parent;P=E/'lighting/skinned-multi'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((P/'build-report.json').read_text())
for path,digest in receipt['sourceSHA256'].items():assert sha(W/path)==digest,path
sources=[P/'skinned_multi_transform.cpp',E/'normal_math/normal_adapter.cpp']
inputs=[P/'skinned_multi_fixture.cpp',*sources,*P.glob('*.h'),E/'normal_math/normal_adapter.h',E/'materials/material_transform.h',H/'qa_skin_oracle.h']
pins={str(p.relative_to(W)):sha(p)for p in inputs}
s=(P/'skinned_multi_fixture.cpp').read_text()
s=s.replace('#include "known_skinned_multi_profiles.h"','#include "known_skinned_multi_profiles.h"\n#include "normal_adapter.h"',1)
old='static void matrix(GLuint p,const char* name){const GLfloat i[]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniformMatrix4fv(l,1,GL_FALSE,i);}'
assert s.count(old)==1;s=s.replace(old,'#include "qa_skin_oracle.h"\nstatic void matrix(GLuint p,const char* name){qaMatrix(p,name);}')
s=s.replace('emissiveOnly?0:','(emissiveOnly||qaVaried)?0:')
for x in ['.2f:.025f','.15f:.02f','.1f:.015f']:s=s.replace('emissiveOnly?'+x,'qaVaried?0:emissiveOnly?'+x)
needle='    glDrawArrays(GL_TRIANGLES,0,6);';assert s.count(needle)==1;s=s.replace(needle,'    if(qaVaried)qaInstallVariedMesh(buffer,activeFourWeights,activeBoneBound);\n'+needle)
needle='    glUseProgram(0);glBindBuffer';assert s.count(needle)==1;s=s.replace(needle,'    if(qaVaried){glDisableVertexAttribArray(2);glDisableVertexAttribArray(4);glDisableVertexAttribArray(5);}\n'+needle)
extra=r'''
        if(bound==96){
          Candidate corrected=candidate;check(improveNormalMatrix(corrected),"actual frozen normal adapter matches new skinned family");
          const GLuint correctedProgram=program(corrected.vertex,corrected.fragment);qaVaried=true;activePose=1;
          for(qaWorldCase=0;qaWorldCase<4;qaWorldCase++)for(activeLightMode=1;activeLightMode<=3;activeLightMode++){
            const auto pixels=render(correctedProgram,true,0);
            for(const auto xy:std::array<std::array<int,2>,5>{{{96,96},{80,80},{112,80},{80,112},{112,112}}}){
              const auto expected=qaPixel(xy[0],xy[1],activeFourWeights,activePose,activeLightMode,three,diffuse,fog,wrapped,alpha);const size_t index=4*(xy[1]*width+xy[0]);
              for(unsigned c=0;c<4;c++){const unsigned error=unsigned(std::abs(int(pixels[index+c])-expected[c]));if(c==3)qaMaxAlphaError=std::max(qaMaxAlphaError,error);else qaMaxRGBError=std::max(qaMaxRGBError,error);
                check(error<=unsigned(c==3?2:5),std::string("independent varied-weights/world/barycentric oracle ")+profile.name+" world"+std::to_string(qaWorldCase)+" light"+std::to_string(activeLightMode)+" channel"+std::to_string(c));}
            }
          }
          qaWorldCase=0;qaZeroNormal=true;activeLightMode=1;const auto zero=render(correctedProgram,true,0);
          for(const auto xy:std::array<std::array<int,2>,5>{{{96,96},{80,80},{112,80},{80,112},{112,112}}}){const auto expected=qaPixel(xy[0],xy[1],activeFourWeights,1,1,three,diffuse,fog,wrapped,alpha);const size_t index=4*(xy[1]*width+xy[0]);for(unsigned c=0;c<4;c++)check(near(zero[index+c],expected[c],c==3?2:5),"zero-normal final RGBA oracle");}
          qaZeroNormal=false;qaVaried=false;qaWorldCase=0;activeLightMode=0;glDeleteProgram(correctedProgram);
        }
'''
needle='        glDeleteProgram(original);glDeleteProgram(improved);';assert s.count(needle)==1;s=s.replace(needle,extra+needle)
needle='    write(out+"-before.rgba",before);';assert s.count(needle)==1;s=s.replace(needle,'    check(qaMaxTangentError<1e-10,"independent inverse-transpose tangent orthogonality");\n'+needle)
needle='<<",\\\"profiles\\\":"<<profileIndex';assert s.count(needle)==1;s=s.replace(needle,needle+'<<",\\\"independentVariedWeights\\\":true,\\\"worldCases\\\":4,\\\"maxIndependentRGBError\\\":"<<qaMaxRGBError<<",\\\"maxIndependentAlphaError\\\":"<<qaMaxAlphaError<<",\\\"maxTangentOrthogonalityError\\\":"<<qaMaxTangentError')
source=H/'skinned_oracle_fixture.cpp';source.write_text(s,encoding='utf8');binary=H/'skinned-oracle-fixture'
cc='C:/Users/vladi/Documents/Codex/rrp-ndk-r27d/toolchains/llvm/prebuilt/windows-x86_64/bin/clang++.exe'
args=[cc,'--target=x86_64-linux-android26','-std=c++17','-Wall','-Wextra','-Werror','-O2','-static-libstdc++','-I'+str(H),'-I'+str(P),'-I'+str(E/'materials'),'-I'+str(E/'normal_math'),str(source),*map(str,sources),'-lEGL','-lGLESv2','-o',str(binary)]
r=subprocess.run(args,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(H/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')
assert pins=={str(p.relative_to(W)):sha(p)for p in inputs}
report={'createdUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourcePins':pins,'ownFixtureSourceSHA256':sha(source),'builderSHA256':sha(pathlib.Path(__file__)),'binarySHA256':sha(binary),'binaryBytes':binary.stat().st_size,'profiles':56,'worldCases':['identity','nonuniform','mirrored nonuniform','shear'],'independentOracle':'pivoted double Gaussian inverse-transpose plus projected-triangle barycentrics, per-vertex varied 3/4 weights and alpha','producerModified':False}
(H/'build-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
