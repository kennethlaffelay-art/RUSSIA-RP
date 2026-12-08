// Independent QA only: varied skin weights, geometric barycentrics, Gaussian inverse.
static bool qaVaried=false,qaZeroNormal=false;
static unsigned qaWorldCase=0;
static double qaMaxTangentError=0.;static unsigned qaMaxRGBError=0,qaMaxAlphaError=0;
using QVec=std::array<double,3>;using QMat=std::array<double,9>;using QWeights=std::array<double,4>;
static const std::array<QMat,4> qaWorlds={QMat{1,0,0,0,1,0,0,0,1},QMat{1.7,0,0,0,.7,0,0,0,.5},QMat{-1.7,0,0,0,.7,0,0,0,.5},QMat{1,.4,0,.15,1,0,0,0,.8}};
static const std::array<QVec,4> qaCorners={QVec{-1,-1,0},QVec{1,-1,0},QVec{1,1,0},QVec{-1,1,0}};
static const std::array<double,4> qaAlphas={.25,.5,.75,.9};
static QWeights qaWeights(unsigned i,bool four){
 static const std::array<QWeights,4> a={QWeights{.5,.3,.2,0},QWeights{.2,.5,.3,0},QWeights{.3,.2,.5,0},QWeights{.4,.4,.2,0}};
 static const std::array<QWeights,4> b={QWeights{.4,.3,.2,.1},QWeights{.2,.4,.1,.3},QWeights{.1,.2,.4,.3},QWeights{.3,.1,.3,.3}};
 return four?b[i]:a[i];
}
static QVec qaSolve(QMat m,QVec b){
 double a[3][4]{};for(unsigned r=0;r<3;r++){for(unsigned c=0;c<3;c++)a[r][c]=m[r*3+c];a[r][3]=b[r];}
 for(unsigned c=0;c<3;c++){unsigned p=c;for(unsigned r=c+1;r<3;r++)if(std::abs(a[r][c])>std::abs(a[p][c]))p=r;
  if(std::abs(a[p][c])<1e-12){check(false,"independent selected world matrix invertible");return QVec{};}
  for(unsigned j=0;j<4;j++)std::swap(a[p][j],a[c][j]);const double d=a[c][c];for(unsigned j=c;j<4;j++)a[c][j]/=d;
  for(unsigned r=0;r<3;r++)if(r!=c){const double f=a[r][c];for(unsigned j=c;j<4;j++)a[r][j]-=f*a[c][j];}
 }return QVec{a[0][3],a[1][3],a[2][3]};
}
static double qaDot(const QVec&a,const QVec&b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static QVec qaUnit(QVec a){const double length=std::sqrt(qaDot(a,a));if(length>0)for(double& n:a)n/=length;return a;}
static QVec qaMul(const QMat&m,const QVec&v){QVec q{};for(unsigned r=0;r<3;r++)for(unsigned c=0;c<3;c++)q[r]+=m[3*r+c]*v[c];return q;}
static void qaMatrix(GLuint p,const char*name){
 GLfloat out[]={1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1};
 if(qaVaried&&(std::string(name)=="ObjMatrix"||std::string(name)=="ProjMatrix")){
  const QMat&m=qaWorlds[qaWorldCase];for(unsigned c=0;c<3;c++){QVec col{};if(std::string(name)=="ObjMatrix")for(unsigned r=0;r<3;r++)col[r]=m[3*r+c];else{QVec e{};e[c]=1;col=qaSolve(m,e);}for(unsigned r=0;r<3;r++)out[4*c+r]=GLfloat(col[r]);}
 }const auto location=glGetUniformLocation(p,name);if(location>=0)glUniformMatrix4fv(location,1,GL_FALSE,out);
}
struct QCorner {QVec p,n;double alpha;};
static QCorner qaSkinCorner(unsigned i,bool four,int pose){
 const QVec p=qaCorners[i],normal=qaZeroNormal?QVec{}:QVec{.5*p[0],.35*p[1],.8};const auto weights=qaWeights(i,four);
 const double angles[]={0,.6,-.3,1.},tx[]={0,.2,-.1,.05},ty[]={0,-.12,.15,.08},tz[]={0,.06,-.04,.08};QVec skinnedP{},skinnedN{};
 for(unsigned j=0;j<4;j++){const double angle=pose?angles[j]:0,c=std::cos(angle),s=std::sin(angle);const QVec bp={c*p[0]-s*p[1]+(pose?tx[j]:0),s*p[0]+c*p[1]+(pose?ty[j]:0),p[2]+(pose?tz[j]:0)};const QVec bn={c*normal[0]-s*normal[1],s*normal[0]+c*normal[1],normal[2]};for(unsigned k=0;k<3;k++){skinnedP[k]+=weights[j]*bp[k];skinnedN[k]+=weights[j]*bn[k];}}
 QMat transpose{};const auto&m=qaWorlds[qaWorldCase];for(unsigned r=0;r<3;r++)for(unsigned c=0;c<3;c++)transpose[r*3+c]=m[c*3+r];const QVec worldN=qaUnit(qaSolve(transpose,skinnedN));
 if(!qaZeroNormal){const QVec t1={1,0,-skinnedN[0]/skinnedN[2]},t2={0,1,-skinnedN[1]/skinnedN[2]};qaMaxTangentError=std::max({qaMaxTangentError,std::abs(qaDot(worldN,qaMul(m,t1))),std::abs(qaDot(worldN,qaMul(m,t2)))});}
 // ProjMatrix is inverse(ObjMatrix), so clip XY is exactly the independently skinned XY.
 return {skinnedP,worldN,.42*qaAlphas[i]};
}
struct QSample {QVec n;double alpha;bool covered;};
static QSample qaSample(double px,double py,bool four,int pose){
 std::array<QCorner,4> c{};for(unsigned i=0;i<4;i++)c[i]=qaSkinCorner(i,four,pose);
 for(const std::array<unsigned,3> ids:{std::array<unsigned,3>{0,1,2},std::array<unsigned,3>{0,2,3}}){
  const auto&a=c[ids[0]].p;const auto&b=c[ids[1]].p;const auto&d=c[ids[2]].p;const double denominator=(b[1]-d[1])*(a[0]-d[0])+(d[0]-b[0])*(a[1]-d[1]);
  const double wa=((b[1]-d[1])*(px-d[0])+(d[0]-b[0])*(py-d[1]))/denominator,wb=((d[1]-a[1])*(px-d[0])+(a[0]-d[0])*(py-d[1]))/denominator;const std::array<double,3> w={wa,wb,1-wa-wb};
  if(*std::min_element(w.begin(),w.end())<-1e-7)continue;QVec n{};double alpha=0;for(unsigned j=0;j<3;j++){alpha+=w[j]*c[ids[j]].alpha;for(unsigned k=0;k<3;k++)n[k]+=w[j]*c[ids[j]].n[k];}return {qaUnit(n),alpha,true};
 }return {QVec{},0,false};
}
static std::array<int,4> qaPixel(int x,int y,bool four,int pose,int lightMode,bool third,bool diffuse,bool fog,bool wrapped,bool alphaMod){
 const auto sample=qaSample(2.*(x+.5)/192-1,2.*(y+.5)/192-1,four,pose);check(sample.covered,"independent varied-skin sample lies in projected triangle");const auto&n=sample.n;
 const QVec c1={.8,.7,.6},c2={.4,.25,.15},c3={.15,.35,.25},material={.55,.65,.75},texture={153./255,179./255,204./255},fogRGB={.15,.2,.3};double l1=0,l2=0,l3=0;
 if(lightMode==1)l2=std::max(qaDot(n,QVec{std::sqrt(.5),0,std::sqrt(.5)}),0.);
 if(lightMode==2&&third)l3=std::max(qaDot(n,QVec{-.6,0,.8}),0.);
 if(lightMode==3)l1=(wrapped?std::max((-n[2]+.30)/1.30,0.):std::max(-n[2],0.))+std::max(qaDot(n,QVec{.4,.1,.6}),0.);
 std::array<int,4> out{};for(unsigned k=0;k<3;k++){double value=(l1*c1[k]+l2*c2[k]+l3*c3[k])*material[k];if(wrapped){const double h=std::max(value-.75,0.);value=std::min(value,.75)+h/(1+1.6*h);}value=std::clamp(value,0.,1.);if(diffuse)value*=texture[k];if(fog)value=.08*value+.92*fogRGB[k];out[k]=int(std::lround(std::clamp(value,0.,1.)*255));}
 out[3]=int(std::lround(sample.alpha*(diffuse?191./255:1.)*(alphaMod?.73:1.)*255));return out;
}
static void qaInstallVariedMesh(GLuint buffer,bool four,unsigned bound){
 const unsigned indices[]={0,1,2,0,2,3};std::array<GLfloat,6*18> data{};const unsigned start=bound/3-4;
 for(unsigned v=0;v<6;v++){const auto corner=indices[v];const auto&p=qaCorners[corner];const auto w=qaWeights(corner,four);GLfloat* o=data.data()+18*v;o[0]=GLfloat(p[0]);o[1]=GLfloat(p[1]);o[2]=0;o[3]=qaZeroNormal?0:GLfloat(.5*p[0]);o[4]=qaZeroNormal?0:GLfloat(.35*p[1]);o[5]=qaZeroNormal?0:.8f;o[6]=o[7]=o[8]=1;o[9]=GLfloat(qaAlphas[corner]);for(unsigned k=0;k<4;k++){o[10+k]=GLfloat(w[k]);o[14+k]=GLfloat(start+k);}}
 glBindBuffer(GL_ARRAY_BUFFER,buffer);glBufferData(GL_ARRAY_BUFFER,sizeof(data),data.data(),GL_STATIC_DRAW);
 for(const auto spec:{std::array<unsigned,3>{0,3,0},std::array<unsigned,3>{1,3,3},std::array<unsigned,3>{2,4,6},std::array<unsigned,3>{4,4,10},std::array<unsigned,3>{5,4,14}}){glEnableVertexAttribArray(spec[0]);glVertexAttribPointer(spec[0],GLint(spec[1]),GL_FLOAT,GL_FALSE,18*sizeof(float),reinterpret_cast<void*>(spec[2]*sizeof(float)));}
}
