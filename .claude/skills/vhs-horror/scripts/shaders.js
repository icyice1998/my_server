const NOISE = `
float h1(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+1.),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<4;i++){s+=a*vn(p);p=p*2.03+17.1;a*=.5;}return s;}`;

export const VERT = `
uniform float uMirror,uTilt,uHang; uniform int uMat; varying vec3 vW,vN,vL; varying vec2 vUv;
void main(){ vUv=uv; vL=position; vec3 P=position;
 if(uMat==8&&uTilt!=0.){ float a=uTilt*smoothstep(.17,.02,P.y),d=min(P.y-.12,0.); P.x-=sin(a)*d; P.y+=(cos(a)-1.)*d; } // hair keeps hanging down
 vec4 w=modelMatrix*vec4(P,1.);
 if(uMat==8&&uHang>0.){ vec4 h=modelMatrix*vec4(P.x,max(P.y,.17),P.z,1.); h.y-=max(.17-P.y,0.); w=mix(w,h,uHang); } // gravity when the body is not upright
 vW=w.xyz;
 vN=mat3(modelMatrix)*normal; if(uMirror>.5) w.y=-w.y; gl_Position=projectionMatrix*viewMatrix*w; }`;

// one uber shader for the whole set; uMat picks the surface
export const FRAG = `precision highp float;
varying vec3 vW,vN,vL; varying vec2 vUv;
uniform int uMat; uniform vec3 uCol,uEmit,uCam,uFwd; uniform sampler2D uMap,uRefl; uniform vec2 uRes;
uniform vec3 uLP[7],uLC[7]; uniform float uTorch,uIR,uFigZ,uFigX,uMirror,uMouth,uFace; uniform vec3 uTC;
${NOISE}
float shadow(vec3 p,vec3 l){ if(uFigZ>50.||uMat>=6&&uMat<=8) return 1.;
 vec2 a=p.xz,d=l.xz-a,f=vec2(uFigX,uFigZ); float k=clamp(dot(f-a,d)/max(dot(d,d),1e-4),0.,1.);
 float h=mix(p.y,l.y,k); float r=length(a+d*k-f); return 1.-(1.-smoothstep(.16,.5,r))*(1.-smoothstep(1.75,2.15,h))*.92; }
void main(){
 vec3 cam=uCam; vec3 V=normalize(cam-vW); vec3 N=normalize(vN); if(dot(N,V)<0.)N=-N;
 vec3 alb=uCol; float spec=.05,gl=12.,wet=0.; vec3 em=uEmit;
 if(uMat==0){ // wall
  vec2 p=vec2(vW.z,vW.y)+(vW.x>0.?31.:0.);
  float y=vW.y, g=fbm(p*1.3), g2=fbm(p*6.);
  alb=mix(vec3(.30,.42,.35),vec3(.56,.57,.47),smoothstep(1.18,1.2,y));
  alb=mix(alb,vec3(.14,.17,.14),smoothstep(.02,.0,abs(y-1.2)-.018));
  alb*=.55+.75*g; alb*=.8+.35*g2;
  float drip=smoothstep(.52,.8,vn(vec2(p.x*7.,y*.35))*.75+.35*vn(vec2(p.x*23.,y*.8)))*smoothstep(.2,2.7,y+g);
  alb*=1.-.6*drip;
  float peel=smoothstep(.60,.63,fbm(p*2.1+7.)); alb=mix(alb,vec3(.34,.31,.26)*(.6+.7*g2),peel);
  float cr=abs(fbm(p*1.7+3.)-.5+.04*(g2-.5)); alb*=1.-.75*(1.-smoothstep(0.,.006,cr))*smoothstep(.45,.6,vn(p*.7+9.));
  float mold=smoothstep(.45,.95,fbm(p*3.+40.)+.55*smoothstep(.9,0.,y)+.35*smoothstep(2.2,2.7,y)); alb*=1.-.8*mold;
  N=normalize(N+vec3(0.,g2-.5,vn(p*9.)-.5)*.22); spec=.12*(1.-peel); gl=18.;
 } else if(uMat==1){ // floor
  vec2 p=vW.xz; vec2 c=floor(p/.45),q=fract(p/.45); float ck=mod(c.x+c.y,2.);
  alb=mix(vec3(.30,.33,.29),vec3(.44,.45,.38),ck); float sm=min(min(q.x,1.-q.x),min(q.y,1.-q.y));
  alb*=.45+.55*smoothstep(.0,.03,sm); float g=fbm(p*2.); alb*=.35+.9*g; alb*=.7+.3*h1(c);
  wet=smoothstep(.34,.62,fbm(p*.9+4.)); alb*=1.-.45*wet; spec=.25+.5*wet; gl=40.;
 } else if(uMat==2){ // ceiling
  vec2 c=floor(vW.xz/.65),q=fract(vW.xz/.65); float sm=min(min(q.x,1.-q.x),min(q.y,1.-q.y));
  alb=vec3(.40,.41,.36)*(.4+.9*fbm(vW.xz*1.6)); alb*=.35+.65*smoothstep(.01,.035,sm);
  alb*=1.-.9*step(.87,h1(c+3.)); alb*=1.-.55*smoothstep(.5,.7,fbm(vW.xz*.8+20.));
 } else if(uMat==3){ // door or label texture
  vec4 m=texture2D(uMap,vUv); alb=m.rgb*(.55+.6*fbm(vL.xy*5.+vW.z)); spec=.15;
  alb*=1.-.5*smoothstep(.5,.8,fbm(vL.xy*vec2(9.,1.5)+vW.z));
 } else if(uMat==4){ alb*=.5+.7*fbm(vL.xy*9.+vL.z*7.); spec=.5; gl=28.;
 } else if(uMat==6){ // face and skin
  float n=fbm(vL.xy*26.); alb=uCol*(.62+.5*n);
  if(uFace>.5&&vL.z>0.){
   vec2 f=vL.xy; float e=min(length((f-vec2(.043,.018))*vec2(1.,.82)),length((f+vec2(.043,-.018))*vec2(1.,.82)));
   alb*=mix(.015,1.,smoothstep(.019,.046,e));
   float m=length((f-vec2(0.,-.073-.012*uMouth))*vec2(1.15,.9/(.45+1.2*uMouth))); alb*=mix(.01,1.,smoothstep(.020,.036,m));
   alb*=1.-.55*smoothstep(.55,.72,vn(vec2(f.x*70.,f.y*12.)))*step(f.y,.0);
   em+=vec3(.9,1.,.9)*(1.-smoothstep(.0025,.0055,e))*(.25+1.6*uIR);
  } spec=.25;
 } else if(uMat==7){ // gown
  float n=fbm(vL.xy*5.+vL.z*3.); alb=uCol*(.5+.8*n); vec2 q=fract(vec2(atan(vL.x,vL.z)*9.,vL.y*16.))-.5;
  alb*=1.-.22*(1.-smoothstep(.10,.16,length(q))); alb*=mix(.28,1.,smoothstep(.15,1.,vL.y+.35*n));
  float st=smoothstep(.50,.64,fbm(vL.xy*3.2+11.)+.10*smoothstep(1.6,1.2,vL.y)); alb=mix(alb,vec3(.13,.065,.05),st*.85); spec=.03;
 } else if(uMat==8){ alb=vec3(.014)*(.4+1.2*h1(floor(vL.xz*90.))); spec=.10; gl=30.; }
 else if(uMat==9){ alb=vec3(0.); em=texture2D(uMap,vUv).rgb*uEmit; }
 else if(uMat==10){ float n=fbm(vL.xz*4.+vL.y*3.); alb=uCol*(.62+.55*n); alb=mix(alb,vec3(.13,.06,.045),.8*smoothstep(.56,.68,fbm(vL.xz*3.1+uCol.xy*9.+vL.y))); spec=.02; }
 vec3 col=em;
 float ao=1.; if(uMat<=2){ float w=1.35-abs(vW.x); float e=uMat==0?min(vW.y,2.7-vW.y):w; ao=.35+.65*smoothstep(0.,.55,e);
  if(uMat==1) ao*=1.-.75*(1.-smoothstep(.1,.55,length(vW.xz-vec2(uFigX,uFigZ)))); }
 col+=alb*vec3(.008,.011,.012)*ao;
 for(int i=0;i<7;i++){ vec3 L=uLP[i]-vW; float d2=dot(L,L); if(dot(uLC[i],uLC[i])<1e-8||d2>110.) continue; L*=inversesqrt(d2);
  float nl=max(dot(N,L),0.); if(uMat==2) nl=max(nl,.16); float s=shadow(vW,uLP[i]);
  float sp=pow(max(dot(N,normalize(L+V)),0.),gl)*spec; col+=uLC[i]*(alb*nl+sp)*s*ao/(d2+.25); }
 { vec3 L=cam+vec3(.09,-.07,0.)-vW; float d2=dot(L,L); L*=inversesqrt(d2); float c=dot(-L,uFwd);
  float cone=mix(smoothstep(.80,.985,c),smoothstep(.55,.97,c),uIR); float nl=max(dot(N,L),0.);
  col+=uTC*uTorch*cone*(alb*nl+pow(max(dot(N,normalize(L+V)),0.),gl)*spec*.3)*ao/(d2*.55+1.1); }
 float D=length(vW-cam);
 if(uMat==1&&uMirror<.5){ vec2 uv=gl_FragCoord.xy/uRes; vec2 n=vec2(vn(vW.xz*vec2(14.,5.)),vn(vW.xz*9.+5.))-.5; vec3 r=vec3(0.);
  for(int i=0;i<7;i++){ float k=float(i)-3.; r+=min(texture2D(uRefl,uv+n*vec2(.022,.05)+vec2(0.,k*.009)).rgb,vec3(4.)); } r/=7.;
  float fr=.05+.95*pow(1.-max(dot(vec3(0,1,0),V),0.),3.5); col+=r*(.16+1.5*fr)*(.25+wet); }
 col*=exp(-D*.055);
 // glow of lamps in dusty air (closed-form in-scattering)
 vec3 rd=-V; for(int i=0;i<7;i++){ vec3 q=cam-uLP[i]; float b=dot(rd,q),c=dot(q,q); float s=inversesqrt(max(c-b*b,.012)); col+=uLC[i]*.0055*s*(atan((D+b)*s)-atan(b*s)); }
 col+=uTC*uTorch*.0035*(1.-exp(-D*.4))*(.6+.8*fbm(vW.xy*2.));
 gl_FragColor=vec4(col,1.);
}`;

export const QUAD = `varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`;
export const BLUR = `precision highp float; varying vec2 vUv; uniform sampler2D uT; uniform vec2 uD; uniform float uCut;
void main(){ vec3 s=vec3(0.);float w=0.; for(int i=-7;i<=7;i++){float k=exp(-float(i*i)/18.); s+=k*max(texture2D(uT,vUv+uD*float(i)).rgb-uCut,0.);w+=k;} gl_FragColor=vec4(min(s/w,vec3(6.)),1.);}`;

// bloom + auto-gain + tone curve, done once at half size so the tape shader needs few lookups
export const TONE = `precision highp float; varying vec2 vUv; uniform sampler2D uT,uB; uniform float uExp;
void main(){ vec3 c=(texture2D(uT,vUv).rgb+texture2D(uB,vUv).rgb*.55)*uExp; gl_FragColor=vec4(c/(1.+c*.75),1.); }`;

// the camcorder + VHS tape
export const POST = `precision highp float; varying vec2 vUv;
uniform sampler2D uT,uO; uniform vec2 uRes; uniform float uTime,uG,uNight,uBlue,uGrain,uBlurAF,uPx;
${NOISE}
vec3 soft(vec2 u,float r,int n){ vec3 s=vec3(0.);float a0=6.283*h1(floor(vUv*uRes/uPx)+floor(uTime*30.+.5)*7.);for(int i=0;i<12;i++){if(i>=n)break;float a=a0+float(i)*2.4,q=sqrt((float(i)+.5)/float(n))*r*2.;s+=texture2D(uT,u+vec2(cos(a),sin(a)*uRes.x/uRes.y)*q).rgb;}return s/float(n); }
void main(){
 float fr=floor(uTime*30.+.5); vec2 asp=uRes/min(uRes.x,uRes.y);
 vec2 c=(vUv-.5); vec2 e=c*asp; vec2 u=.5+c*(1.+.055*dot(e,e)); // barrel
 float ln=floor(vUv.y*240.); // tape lines
 float j=(h1(vec2(ln,fr))-.5)*.0016*asp.y+(vn(vec2(vUv.y*5.,uTime*3.))-.5)*.003;
 float big=step(1.-uG*.55,h1(vec2(floor(ln/3.),fr+7.)))*(h1(vec2(ln,fr+3.))-.5); j+=big*.16*uG+uG*.02*sin(vUv.y*9.+uTime*40.);
 float by=fract(uTime*.55+h1(vec2(floor(uTime*2.),2.))*.3); float bar=uG*(1.-smoothstep(.0,.035,abs(vUv.y-by))); j+=bar*(h1(vec2(ln,fr))-.5)*.12;
 float sw=1.-smoothstep(.0,.022,vUv.y); j+=sw*.03*(1.+h1(vec2(ln,fr))); // head-switch tear
 u.x+=j; float R=.0011+uBlurAF*.0045;
 vec3 y=soft(u,R,uBlurAF>.05?12:6); vec3 cr=soft(u+vec2(.0045,0.),R*3.5,5), cb=soft(u-vec2(.004,0.),R*3.5,5);
 float Y=dot(y,vec3(.3,.59,.11)); float Yr=dot(cr,vec3(.3,.59,.11)),Yb=dot(cb,vec3(.3,.59,.11));
 vec3 col=vec3(Y+(cr.r-Yr),0.,Y+(cb.b-Yb)); col.g=(Y-.3*col.r-.11*col.b)/.59;
 col=mix(vec3(Y),col,.95)*vec3(.88,1.06,.90);
 float ys=dot(y,vec3(.33)); vec3 nv=vec3(.10,1.,.24)*pow(ys,.85)*1.15+vec3(.55,.5,.5)*smoothstep(.55,1.,ys); nv*=1.-.55*smoothstep(.35,.95,length(e));
 col=mix(col,nv,uNight);
 float gr=h1(floor(vUv*uRes/uPx*vec2(.5,1.))+vec2(fr*37.,fr*17.))-.5; float gr2=vn(vUv*uRes/uPx*vec2(.09,.9)+vec2(fr*7.3,fr*31.7))-.5;
 col+=(gr*.55+gr2*.6)*uGrain*mix(vec3(1.),vec3(.25,1.2,.35),uNight);
 vec3 blue=vec3(.155,.18,.345)+(vn(vec2(0.,ln*.9+fr*5.))-.5)*.03+gr*.03; col=mix(col,blue,uBlue);
 for(int i=0;i<9;i++){ float k=float(i); float on=step(1.-(.11+.6*uG)*(1.-uBlue*.6),h1(vec2(k,fr*3.1))); float yy=h1(vec2(k+9.,fr)),xx=h1(vec2(k+19.,fr))*1.1-.1,w=.05+.25*h1(vec2(k+29.,fr));
  float dash=mix(1.,step(.35,vn(vec2(vUv.x*60.,k+fr))),step(.6,h1(vec2(k,fr+5.))));
  col=mix(col,vec3(.85),on*dash*step(abs(vUv.y-yy)*uRes.y,1.1*uPx)*step(xx,vUv.x)*step(vUv.x,xx+w)*.8); }
 col+=bar*(.28+.3*h1(vec2(floor(vUv.x*200.),ln+fr))); col+=sw*h1(vec2(floor(vUv.x*160.),ln+fr))*.16;
 col*=.93+.07*sin(vUv.y*480.*3.14159); col*=1.-.30*smoothstep(.3,1.15,length(e))*(1.-uBlue);
 vec4 o=texture2D(uO,vUv+vec2(j*.12,0.)); float sh=texture2D(uO,vUv+vec2(-.0015,.0015)).a; col=mix(col,vec3(0.),sh*.55); col=mix(col,o.rgb/max(o.a,.001),o.a*.93);
 vec2 q=abs(u-.5)*2.; vec2 rd=(q-1.)*asp+.05; float edge=length(max(rd,0.))-.05; col*=mix(1.-smoothstep(-.012,.004,edge),1.,uBlue);
 col=max(col,0.)+.008; gl_FragColor=vec4(pow(col,vec3(1./1.35)),1.);
}`;
