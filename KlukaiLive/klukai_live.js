// Klukai Live • Blockbench 5 • uses the display buffers, never the saved UV map.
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
  const cell = (frame, nx, ny) => [(frame % nx)/nx, -Math.floor(frame/nx)/ny];
  function offsets(now) {
    const edit = !Modes.animate;
    const clip = edit ? '' : (Animation.selected?.name || '').toLowerCase();
    const t = edit ? now : Math.max(0, Timeline.time || 0);
    const fire = now < flash || /shoot|fire/.test(clip);
    const reload = /reload/.test(clip);
    const loop = Math.floor(t * 24) % 36;
    const status = (fire ? 72 : reload ? 36 : 0) + loop;
    // Only 37..328 contain the call. The two near-black separator frames
    // are intentionally kept. The default preview UV points at frame 64.
    const seconds = edit && now >= call && call >= 0 ? now-call :
        /(^|[.:])inspect_special$/.test(clip) ? t-3.5 : -1;
    const frame = seconds >= 0 && seconds < 12.4 ?
      37 + Math.min(291,Math.floor(seconds*292/12.4)) : 64;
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
    author:'Klukai Live',icon:'ondemand_video',version:'1.0.0',
    description:'v3 机匣与平板动态 UV 预览。使用动画时间轴同步检视，保存时保留原始静态帧。',
    variant:'both',min_version:'5.0.0',
    onload() {
      enabled=true;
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
          (roles.size<4?'  请确认当前项目是 klukai-hk416-v3，且使用原始网格和图集。':'')});
      });
      raf=requestAnimationFrame(tick);
    },
    onunload() {
      cancelAnimationFrame(raf);
      restore();
      for (const action of actions.splice(0)) action.delete();
    }
  });
})();
