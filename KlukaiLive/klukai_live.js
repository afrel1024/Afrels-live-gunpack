// Klukai Live 2 • Blockbench 5 • v3/v4/v5 display buffers and v4 camera preview.
(function () {
  'use strict';
  const targets = new Set(['body_hd_mesh','body_legacy_mesh','tablet_mesh']);
  const channels = {
    'abi_r10_tablet.png': 'portrait',
    'abi_r10_body_small.png': 'signature',
    'abi_r10_action.png': 'status'
  };
  let project, enabled = true, raf = 0, dirty = true, lastScan = 0, flash = -1, call = -1;
  const actions = [], tracks = new Map();
  let view=null;
  function releaseView() {
    if (!view) return;
    const {p,pos,rot,target,enabled,unlinked,near,fov}=view;
    view=null;
    p.controls.enabled=enabled;
    p.controls.unlinked=unlinked;
    p.camera.position.copy(pos);
    p.camera.quaternion.copy(rot);
    p.controls.target.copy(target);
    p.camera.near=near;
    p.setFOV(fov);
    p.camera.updateProjectionMatrix();
  }
  function switchView() {
    if (view) {releaseView();return;}
    const bone=Group.all.find(g=>g.name==='camera');
    const p=Preview.selected;
    if(!bone?.mesh || !Group.all.some(g=>g.name==='ocular_center') || !p)
      return Blockbench.showQuickMessage('请先打开钢铁泪滴 v5 工程');
    if(p.isOrtho)return Blockbench.showQuickMessage('切换至透视视图后再开启第一人称');
    view={bone,p,owner:Project,pos:p.camera.position.clone(),rot:p.camera.quaternion.clone(),
      target:p.controls.target.clone(),near:p.camera.near,enabled:p.controls.enabled,
      unlinked:p.controls.unlinked,fov:p.camera.fov,offset:new THREE.Vector3(),
      flip:new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0,1,0), Math.PI)};
    p.controls.unlinked=true;
    p.controls.enabled=false;
    p.camera.near=.05;
    p.camera.updateProjectionMatrix();
    Blockbench.showQuickMessage('已连接相机，再次点此菜单即可返回自由视角');
  }
  function followCamera() {
    if (!view) return;
    if(typeof Project==='undefined' || Project!==view.owner || !view.bone.mesh || view.p.isOrtho) {
      releaseView();return;
    }
    const {p,bone,flip,offset}=view;
    bone.mesh.updateWorldMatrix(true,false);
    bone.mesh.getWorldPosition(p.camera.position);
    bone.mesh.getWorldQuaternion(p.camera.quaternion).multiply(flip);
    p.controls.target.copy(p.camera.position).add(offset.set(0,0,-12).applyQuaternion(p.camera.quaternion));
    const clip=Modes.animate && Animation.selected;
    const live=clip && Object.values(clip.animators).find(a=>a.type==='camera'&&a.name==='H416_POV');
    let fov=60;
    if(live?.fov?.length && Number.isFinite(live.element?.mesh?.fov)) {
      fov=live.element.mesh.fov;
    } else if(clip && ['aim','aim_hold','aim_out','shoot_ads'].includes(clip.name)){
      const r=Timeline.time/clip.length;
      const a=['aim_hold','shoot_ads'].includes(clip.name)?1:clip.name==='aim_out'?1-r:r;
      const t=Math.max(0,Math.min(1,(a-.17)/.83));
      fov=60-30*(t<.5?4*t*t*t:1-4*(1-t)**3);
    }
    if (Math.abs(p.camera.fov-fov)>.0001) p.setFOV(fov);
    p.camera.updateMatrixWorld();
  }
  const cell = (frame, nx, ny) => [(frame % nx)/nx, -Math.floor(frame/nx)/ny];
  function offsets(now) {
    const edit = !Modes.animate;
    const clip = edit ? '' : (Animation.selected?.name || '').toLowerCase();
    const t = edit ? now : Math.max(0, Timeline.time || 0);
    const fire = now < flash || /shoot|fire/.test(clip);
    const reload = /reload/.test(clip);
    const loop = Math.floor(t * 24) % 36;
    const status = (fire ? 72 : reload ? 36 : 0) + loop;
    const v5=typeof Animation!=='undefined' && Animation.all.some(a=>a.name==='shoot_ads');
    const seconds = edit && now >= call && call >= 0 ? now-call :
        /(^|[.:])inspect_special$/.test(clip) ? t-(v5?4.16:3.5) : -1;
    const frame = v5 ? (seconds>=0 && seconds<10 ? Math.min(328,88+Math.floor(seconds*24.1)) : 336) :
        seconds>=0 && seconds<12.4 ? 37+Math.min(291,Math.floor(seconds*292/12.4)) : 64;
    const tab = cell(frame,16,32), sig = cell(loop,6,6);
    tab[1] += 4/32;
    sig[1] += 4/6;
    return {portrait:cell(loop,16,32),signature:sig,status:cell(status,16,8),tablet:tab};
  }
  function collect(el, uv) {
    const table = new Map(Texture.all.map(t=>[t.uuid,channels[t.name]]));
    let cursor = 0;
    const marks = [];
    for (const f of Object.values(el.faces)) {
      if (f.vertices.length < 3) continue;
      let role = table.get(f.texture);
      if (role === 'portrait' && el.name === 'tablet_mesh') role = 'tablet';
      if (role) {
        for (let v = 0; v < f.vertices.length; v++) {
          const i = cursor + v*2;
          marks.push([i,uv.array[i],uv.array[i+1],role]);
        }
      }
      cursor += 2*f.vertices.length;
    }
    if (cursor !== uv.array.length || !marks.length) return null;
    // Require the v3 atlas layout. Do not animate an earlier broken mapping.
    for (const [,x,y,role] of marks) {
      if (x<0 || x>1 || y<0 || y>1) return null;
      if (role==='portrait' && (x>1/16 || y<1-1/32)) return null;
      if (role==='tablet' && (x>1/16 || y<1-5/32 || y>1-4/32)) return null;
      if (role==='signature' && (x>1/6 || y<1/6 || y>2/6)) return null;
      if (role==='status' && (x>1/16 || y<7/8)) return null;
    }
    return {uv, marks, last:''};
  }
  function apply(track, values) {
    if (!track) return;
    const {uv,marks} = track;
    let lo=Infinity,hi=-1;
    for (const [i,x,y,role] of marks) {
      const [u,v] = values ? values[role] : [0,0];
      const a=Math.fround(x+u),b=Math.fround(y+v);
      if (uv.array[i]===a && uv.array[i+1]===b) continue;
      uv.array[i]=a; uv.array[i+1]=b;
      lo=Math.min(i,lo); hi=Math.max(i+2,hi);
    }
    if (hi>lo) {
      if (uv.addUpdateRange && !uv.updateRanges?.length) uv.addUpdateRange(lo,hi-lo);
      else if (uv.clearUpdateRanges) uv.clearUpdateRanges();
      uv.needsUpdate=true;
    }
  }
  function restore() {
    for (const t of tracks.values()) apply(t,null);
    tracks.clear();
    project=null; dirty=true; flash=call=-1;
  }
  function tick() {
    raf=requestAnimationFrame(tick);
    followCamera();
    if (!enabled) return;
    const active = typeof Project!=='undefined' && Project && Project.view_mode!=='uv' ? Project : null;
    if (active!==project) { restore(); project=active; }
    if (!project) return;
    const now=performance.now()/1000;
    if (dirty || now-lastScan>0.4) {
      lastScan=now;
      dirty=false;
      const live = new Set();
      for (const el of Mesh.all) {
        if (!targets.has(el.name)) continue;
        const uv=el.mesh?.geometry?.attributes?.uv;
        if (!uv) continue;
        live.add(el);
        if (tracks.get(el)?.uv!==uv) {
          const track=collect(el,uv);
          tracks.set(el,track || {uv,marks:[]});
        }
      }
      for (const [el,track] of tracks) {
        if (!live.has(el)) {apply(track,null);tracks.delete(el);}
      }
    }
    if (!tracks.size) return;
    const values=offsets(now);
    for (const t of tracks.values()) apply(t,values);
  }
  function add(id,name,icon,click) {
    const action=new Action('klukai_live_'+id,{name,icon,click});
    actions.push(action);
    MenuBar.addAction(action,'tools');
  }
  BBPlugin.register('klukai_live',{
    title:'Klukai Live · 钢铁泪滴',
    author:'Klukai Live',icon:'ondemand_video',version:'2.1.0',
    description:'v5 第一人称镜头、开镜及 v3/v4/v5 动态贴图预览。保存时保留静态 UV。',
    variant:'both',min_version:'5.0.0',
    onload() {
      enabled=true;
      add('camera','钢铁泪滴 · 切换第一人称','videocam',switchView);
      add('toggle','钢铁泪滴 · 开关动态贴图','ondemand_video',()=>{
        enabled=!enabled;
        if (!enabled) restore();
        Blockbench.showQuickMessage(enabled?'已启用动态预览':'已恢复静态 UV');
      });
      add('call','钢铁泪滴 · 预览平板通话','video_call',()=>{
        if (Modes.animate) return Blockbench.showQuickMessage('请播放 inspect_special 或切回编辑模式');
        enabled=true;
        call=performance.now()/1000;
      });
      add('flash','钢铁泪滴 · 预览射击指示','flash_on',()=>{
        enabled=true;
        flash=performance.now()/1000+1.5;
      });
      add('info','钢铁泪滴 · 查看识别结果','info',()=>{
        const roles=new Set();
        for (const track of tracks.values()) for (const mark of track.marks) roles.add(mark[3]);
        Blockbench.showMessageBox({title:'Klukai Live',message:!enabled?'预览已暂停。':
          '识别到 '+roles.size+' / 4 个区域。 '+[...roles].join(' · ')+
          (roles.size<4?'  请确认当前项目是钢铁泪滴 v3、v4 或 v5，且使用原始网格和图集。':'')});
      });
      raf=requestAnimationFrame(tick);
    },
    onunload() {
      cancelAnimationFrame(raf);
      releaseView();
      restore();
      for (const action of actions.splice(0)) action.delete();
    }
  });
})();
