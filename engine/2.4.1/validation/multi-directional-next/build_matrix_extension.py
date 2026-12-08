"""QA-only extension, independent Gaussian inverse and barycentric normal oracle."""
import pathlib,json,hashlib,subprocess
H=pathlib.Path(__file__).resolve().parent;E=H.parent.parent;P=E/'lighting/multi-directional-next';B=H/'matrix-extension';B.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
require={'multi_fixture.cpp':'8605aeaa185dcedffd1a41830c06e248dca8f0824c4b70194c90eddca1b8f59f','multi_transform.cpp':'7a30c34ebd96a7839d3f5a5d135ab38f21a7057decbe8d5e8426716effd475bd','known_multi_profiles.h':'78cbdfb8e56cdf947109f1618bd7e86bc8c380b6c52d346abfb870ab099a9da9'}
for n,h in require.items():assert sha(P/n)==h
text=(P/'multi_fixture.cpp').read_text('utf8')
helper=r'''
static unsigned qaMatrixCase{};static bool qaZeroNormal{};static double qaMaxTangentError{};
using QV=std::array<double,3>;using QM=std::array<double,9>;
static const std::array<QM,4> qaMatrices={QM{1,0,0,0,1,0,0,0,1},QM{2,0,0,0,1,0,0,0,.5},QM{-2,0,0,0,1,0,0,0,.5},QM{1,.7,0,.2,1,0,0,0,.8}};
static QV qaSolve(QM m,QV b){
 double a[3][4]{};for(unsigned r=0;r<3;r++){for(unsigned c=0;c<3;c++)a[r][c]=m[r*3+c];a[r][3]=b[r];}
 for(unsigned c=0;c<3;c++){unsigned p=c;for(unsigned r=c+1;r<3;r++)if(std::abs(a[r][c])>std::abs(a[p][c]))p=r;
  if(std::abs(a[p][c])<1e-12){check(false,"independent selected matrix invertible");return QV{0,0,0};}
  for(unsigned j=0;j<4;j++)std::swap(a[c][j],a[p][j]);const double d=a[c][c];for(unsigned j=c;j<4;j++)a[c][j]/=d;
  for(unsigned r=0;r<3;r++)if(r!=c){const double f=a[r][c];for(unsigned j=c;j<4;j++)a[r][j]-=f*a[c][j];}
 }return QV{a[0][3],a[1][3],a[2][3]};
}
static QV qaUnit(QV v){const double l=std::sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2]);if(l>0)for(double& n:v)n/=l;return v;}
static QV qaMul(const QM&m,const QV&v){QV r{};for(unsigned i=0;i<3;i++)for(unsigned j=0;j<3;j++)r[i]+=m[i*3+j]*v[j];return r;}
static double qaDot(const QV&a,const QV&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static QV qaInterpolatedInverseNormal(double px,double py){
 const QM&m=qaMatrices[qaMatrixCase];QM trans{};for(unsigned i=0;i<3;i++)for(unsigned j=0;j<3;j++)trans[i*3+j]=m[j*3+i];
 const std::array<QV,4> objectNormals={QV{-.5,-.35,.8},QV{.5,-.35,.8},QV{.5,.35,.8},QV{-.5,.35,.8}};std::array<QV,4> n{};
 for(unsigned i=0;i<4;i++){n[i]=qaUnit(qaSolve(trans,objectNormals[i]));const QV t1={1,0,-objectNormals[i][0]/.8},t2={0,1,-objectNormals[i][1]/.8};qaMaxTangentError=std::max({qaMaxTangentError,std::abs(qaDot(n[i],qaMul(m,t1))),std::abs(qaDot(n[i],qaMul(m,t2)))});}
 std::array<double,4>w{};if(py<=px)w={(1-px)/2,(px-py)/2,(1+py)/2,0};else w={(1-py)/2,0,(1+px)/2,(py-px)/2};QV out{};
 for(unsigned i=0;i<4;i++)for(unsigned c=0;c<3;c++)out[c]+=w[i]*n[i][c];return qaUnit(out);
}
static void qaMatrixUniform(GLuint p,const char*name){
 GLfloat out[16]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
 if(qaMatrixCase&&(std::string(name)=="ObjMatrix"||std::string(name)=="ProjMatrix")){
  const auto&m=qaMatrices[qaMatrixCase];for(unsigned c=0;c<3;c++){QV col{};if(std::string(name)=="ObjMatrix")for(unsigned r=0;r<3;r++)col[r]=m[r*3+c];else{QV e{};e[c]=1;col=qaSolve(m,e);}for(unsigned r=0;r<3;r++)out[c*4+r]=static_cast<GLfloat>(col[r]);}
 }const GLint l=glGetUniformLocation(p,name);if(l>=0)glUniformMatrix4fv(l,1,GL_FALSE,out);
}
'''
start=text.index('static void matrix(');end=text.index('\nstatic void scalar',start);text=text[:start]+helper+'\nstatic void matrix(GLuint p,const char*name){qaMatrixUniform(p,name);}\n'+text[end:]
old='const float z=curved?.8f:1.f,nx=curved?.5f:0.f,ny=curved?.35f:0.f;';assert text.count(old)==1;text=text.replace(old,'const float z=qaZeroNormal?0.f:curved?.8f:1.f,nx=qaZeroNormal?0.f:curved?.5f:0.f,ny=qaZeroNormal?0.f:curved?.35f:0.f;')
extra=r'''
        // Independent inverse transpose solve, per-corner normalization, barycentric interpolation.
        for(qaMatrixCase=1;qaMatrixCase<=3;qaMatrixCase++){
            const auto matrixPixels=render(improved,true,0,true,false,6,true,false);const bool third=std::string(profile.vertex).find("DirLight3Direction")!=std::string::npos;
            for(const auto&xy:std::array<std::array<int,2>,5>{{{96,96},{24,24},{167,24},{24,167},{167,167}}}){
                const double px=2.*(xy[0]+.5)/width-1.,py=2.*(xy[1]+.5)/height-1.;const QV normal=qaInterpolatedInverseNormal(px,py);
                const double d2=std::max(qaDot(normal,QV{std::sqrt(.5),0,std::sqrt(.5)}),0.),d3=third?std::max(qaDot(normal,QV{-.6,0,.8}),0.):0.;
                const QV c2={.4,.25,.15},c3={.15,.35,.25},material={.55,.65,.75},texture={153./255,179./255,204./255},fog={.15,.2,.3};const size_t index=4*(xy[1]*width+xy[0]);
                for(unsigned channel=0;channel<3;channel++){double value=(d2*c2[channel]+d3*c3[channel])*material[channel];if(hasDiffuse)value*=texture[channel];if(hasFog)value=value*.08+fog[channel]*.92;
                    check(near(matrixPixels[index+channel],int(std::lround(std::clamp(value,0.,1.)*255)),5),"independent Gaussian inverse transpose multi-light oracle");}
                check(near(matrixPixels[index+3],int(std::lround(.42*.6*(hasDiffuse?191./255:1.)*255)),2),"matrix-case alpha preserved");
            }
        }
        qaMatrixCase=0;qaZeroNormal=true;const auto zeroPixels=render(improved,true,0,true,false,6,true,false);qaZeroNormal=false;
        for(const auto&xy:std::array<std::array<int,2>,3>{{{96,96},{24,24},{167,167}}}){
            const size_t index=4*(xy[1]*width+xy[0]);for(unsigned c=0;c<3;c++){const double expected=hasFog?QV{.15,.2,.3}[c]*.92*255:0;
                check(near(zeroPixels[index+c],int(std::lround(expected)),2),"zero-normal has finite secondary output/fog");}
            check(near(zeroPixels[index+3],int(std::lround(.42*.6*(hasDiffuse?191./255:1.)*255)),2),"zero-normal alpha preserved");
        }
'''
marker='        glDeleteProgram(original);glDeleteProgram(improved);++profileIndex;';assert text.count(marker)==1;text=text.replace(marker,extra+'\n'+marker)
marker='    check(glGetError()==GL_NO_ERROR,"final GL errors");';assert text.count(marker)==1;text=text.replace(marker,'    check(qaMaxTangentError<1e-10,"independent inverse-transpose tangent orthogonality");\n'+marker)
old=r',\"syntheticSceneOnly\":true,\"physicalGameFrameVerified\":false}\n";'
# Match literal C++ escapes directly, keeping the producer JSON framing intact.
old=',\\"syntheticSceneOnly\\":true,\\"physicalGameFrameVerified\\":false}\\n";'.replace('\\\\','\\')
if old not in text:old=r',"syntheticSceneOnly":true,"physicalGameFrameVerified":false}\n";'
# Simpler stable insertion at the final stream statement before metadata suffix.
needle='<<"],\\"images\\":['.replace('\\\\','\\')
# Additional evidence is held in the build report; assertion labels distinguish added checks.
source=B/'multi_matrix_fixture.cpp';source.write_text(text,encoding='utf8');report=json.loads((P/'build-report.json').read_text('utf8'));args=[str(x)for x in report['args']];args[args.index(str(P/'multi_fixture.cpp'))]=str(source);args.insert(1,'-I'+str(P));binary=B/'multi-matrix-fixture';args[-1]=str(binary)
r=subprocess.run(args,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW);(B/'compile.log').write_bytes(r.stdout+r.stderr);assert r.returncode==0,(r.stdout+r.stderr).decode('utf8','replace')
for n,h in require.items():assert sha(P/n)==h
out={'schema':'rrp-multi-light-independent-matrix-fixture-build-v1','binarySHA256':sha(binary),'binaryBytes':binary.stat().st_size,'baseProducerPins':require,'ownSourceSHA256':sha(source),'builderSHA256':sha(pathlib.Path(__file__)),'normalAdapterSHA256':sha(E/'normal_math/normal_adapter.cpp'),'cases':['nonuniformdiag(2,1,.5)','mirrordiag(-2,1,.5)','shearxy(.7,.2),z.8','zero-normal secondary-only'],'oracle':'Independent pivoted Gaussian solve of transpose system per corner; normalized-corner barycentric interpolation; tangent orthogonality; secondary-only colored Lambert oracle, texture/fog/alpha','productionOrProducerModified':False};(B/'build-report.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8');print(json.dumps(out))
