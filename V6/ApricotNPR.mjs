// Optional Three.js WebGLRenderer adapter for the V6 skin. No external shader files.
const vertex = `
#include <common>
#include <morphtarget_pars_vertex>
#include <skinning_pars_vertex>
varying vec3 worldPos;
#ifdef PIG_BODY
attribute vec3 pigZone;
attribute vec3 pigShape;
varying vec3 region;
varying vec3 contour;
#endif
void main(){
  #include <skinbase_vertex>
  #include <begin_vertex>
  #include <morphtarget_vertex>
  #include <skinning_vertex>
  #include <project_vertex>
  worldPos=(modelMatrix*vec4(transformed,1.)).xyz;
  #ifdef PIG_BODY
  region=pigZone;
  contour=pigShape;
  #endif
}`;
const fragment = `
uniform mat4 bodyInv, headInv, noseInv;
uniform vec3 incoming, keyUp, shot;
uniform float blink, parallelView;
uniform vec4 feet[4];
varying vec3 worldPos;
#ifdef PIG_BODY
varying vec3 region;
varying vec3 contour;
#endif
const vec3 ink=vec3(.022174,.019382,.027321);
float sq(float x){return x*x;}
float eye(vec3 p,vec3 v,float s){
  vec3 norm=vec3(.527262*s,-.751942,.39570);
  vec3 across=vec3(.818770,.574122*s,0.);
  vec3 up=vec3(-.227180*s,.323988,.91838);
  float vis=dot(v,norm), low=1.-smoothstep(-.52,-.17,v.z);
  float incidence=vis+smoothstep(0.,.36,v.y)*mix(-.137,-.047,smoothstep(.25,.56,v.z))+.055*low;
  float show=smoothstep(-.012,.192,incidence), edge=1.-smoothstep(.05,.38,incidence);
  vec3 center=vec3(.48*s,-1.682119,1.714);
  center+=across*(v.x*max(0.,-v.y)*(.278+.095*edge))+up*(low*(-.047-.065*edge));
  vec3 d=p-center;
  float r=dot(d,d), x=dot(d,across), y=dot(d,up);
  float opened=sqrt(max(0.,r-clamp(.48*vis+.73,.2,.9)*sq(dot(d,v))+.12*x*x))-.139*show;
  float closed=length(vec2(max(0.,abs(x)-.126*show),y-max(-.017,.033-3.15*x*x)))-.029*show;
  return r<.1024 && show>.125 && mix(opened,closed,blink)<0. ? 1.:0.;
}
#ifdef PIG_BODY
float legs(vec3 v,vec3 ray){
  float side=v.x*region.x, depth=v.y*region.y;
  float tint=(1.-smoothstep(.211,.452,side))*(1.-smoothstep(.221,.523,depth));
  float above=smoothstep(-.13,.06,v.z);
  float lift=above*(1.-smoothstep(-.94,-.66,depth))*contour.y;
  float prone=(1.-above)*.13*(1.-smoothstep(-.72,-.25,depth));
  float alt=contour.z*(prone+above*mix(.035,.338,smoothstep(-.03,.30,depth)));
  float height=.73+lift*mix(.434,.27,smoothstep(.115,.25,v.z))+alt-.105*(1.-tint);
  if(contour.x>=height)return 0.;
  int idx=(region.y>0.?2:0)+(region.x<0.?1:0);
  vec4 foot=feet[idx];
  vec3 radius=vec3(1.14,1.94,1.05);
  vec3 p=(foot.xyz-vec3(0.,0.,1.55))/radius;
  vec3 l=normalize(ray/radius);
  float dist=length(p-min(0.,dot(p,l))*l);
  float shadow=mix(1.,.15,smoothstep(.72,1.30,dist));
  return clamp(tint*shadow+foot.w*smoothstep(.994,.9999,dot(v,normalize(shot))),0.,1.);
}
#endif
void main(){
  vec3 viewRay=parallelView>.5?incoming:normalize(cameraPosition-worldPos);
  vec3 color;
  #ifdef PIG_BODY
  vec3 v=normalize(mat3(bodyInv)*viewRay);
  vec3 local=(headInv*vec4(worldPos,1.)).xyz+vec3(0.,-.965,1.57);
  vec3 look=normalize(mat3(headInv)*viewRay);
  color=mix(vec3(1.,.637597,.407240),vec3(1.,.371238,.366253),
    legs(v,mat3(bodyInv)*(keyUp+.38*viewRay)));
  color=mix(color,ink,max(eye(local,look,-1.),eye(local,look,1.)));
  #else
  vec3 p=(noseInv*vec4(worldPos,1.)).xyz;
  vec3 v=normalize(mat3(noseInv)*viewRay);
  float graze=smoothstep(-.56,0.,v.y);
  float x=p.x-v.x*(.117+.072*graze);
  float width=max(x*v.x>0.?1.:0.,1.-smoothstep(-.48,-.10,v.y))*(1.-smoothstep(.012,.213,v.y));
  vec3 q=vec3((abs(x)-.148)*(12.23-1.23*graze),2.4*(p.y+.164),8.48*(p.z-.052*v.z));
  color=p.y<-.046 && dot(q,q)<width*width ? ink:vec3(1.,.201556,.258183);
  #endif
  gl_FragColor=vec4(color,1.);
  #include <colorspace_fragment>
}`;

// Call update(camera, action.time) after the animation mixer, before rendering.
export function attachApricotNPR(THREE, root, lightBuffer) {
  const track=new Float32Array(lightBuffer);
  if(track.length!==840*19)throw Error('Expected Apricot_Light.bin');
  const meshes=[];
  root.traverse(o=>{if(o.isSkinnedMesh)meshes.push(o)});
  const body=meshes.find(m=>m.geometry.getAttribute('_leg_id'));
  const nose=meshes.find(m=>/snuffle/i.test(m.name));
  const eyes=meshes.filter(m=>m.morphTargetDictionary?.Smile!==undefined);
  if(!body||!nose||eyes.length!==2)throw Error('Expected the original Apricot V6 GLB attributes');
  const joints=['Body','Head','Nose'].map(n=>body.skeleton.getBoneByName(n));
  if(joints.some(j=>!j))throw Error('Missing Apricot joints');
  const uniforms={};
  for(const name of ['bodyInv','headInv','noseInv'])uniforms[name]={value:new THREE.Matrix4()};
  for(const name of ['incoming','keyUp','shot'])uniforms[name]={value:new THREE.Vector3()};
  uniforms.feet={value:Array.from({length:4},()=>new THREE.Vector4())};
  uniforms.blink={value:0};
  uniforms.parallelView={value:1};
  const geo=body.geometry;
  geo.setAttribute('pigZone',geo.getAttribute('_leg_id'));
  geo.setAttribute('pigShape',geo.getAttribute('_leg_shape'));
  const old=meshes.map(m=>[m,m.material,m.visible,m.frustumCulled]);
  for(const m of meshes)m.frustumCulled=false;
  for(const m of eyes)m.visible=false;
  for(const m of [body,nose])m.material=new THREE.ShaderMaterial({
    uniforms,defines:m===body?{PIG_BODY:1}:{},vertexShader:vertex,fragmentShader:fragment,
    toneMapped:false,side:THREE.DoubleSide
  });
  const sample=new Float32Array(19);
  return {
    update(camera,seconds){
      root.updateWorldMatrix(true,true);
      camera.updateWorldMatrix(true,false);
      for(const [i,n] of ['bodyInv','headInv','noseInv'].entries())
        uniforms[n].value.copy(joints[i].matrixWorld).invert();
      const M=camera.matrixWorld;
      uniforms.parallelView.value=camera.isOrthographicCamera?1:0;
      uniforms.incoming.value.setFromMatrixColumn(M,2).normalize();
      uniforms.keyUp.value.setFromMatrixColumn(M,1).addScaledVector(new THREE.Vector3().setFromMatrixColumn(M,0),-.2);
      uniforms.blink.value=eyes[0].morphTargetInfluences[eyes[0].morphTargetDictionary.Smile];
      const f=Math.max(0,Math.min(839,seconds*24-1)),a=Math.floor(f),z=Math.min(839,a+1);
      for(let j=0;j<19;j++)sample[j]=track[19*a+j]*(1-f+a)+track[19*z+j]*(f-a);
      uniforms.shot.value.fromArray(sample);
      uniforms.feet.value.forEach((v,i)=>v.fromArray(sample,3+4*i));
    },
    dispose(){
      body.material.dispose();nose.material.dispose();
      for(const [o,m,v,c] of old){o.material=m;o.visible=v;o.frustumCulled=c}
    }
  };
}
