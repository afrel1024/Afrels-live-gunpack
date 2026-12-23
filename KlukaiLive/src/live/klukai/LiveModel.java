package live.klukai;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.tacz.guns.client.model.BedrockGunModel;
import com.tacz.guns.client.resource.pojo.model.BedrockModelPOJO;
import com.tacz.guns.client.resource.pojo.model.BedrockVersion;
import com.tacz.guns.util.RenderHelper;
import com.tacz.guns.compat.ar.ARCompat;
import com.tacz.guns.compat.oculus.OculusCompat;
import org.apache.logging.log4j.LogManager;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import static live.klukai.ModelData.*;

/** TaCZ 1.2.0-hotfix. The stock skeleton still drives draw, sway, aim and recoil. */
public final class LiveModel extends BedrockGunModel {
    private static final class Lazy {
        static final ModelData DATA=ModelData.load();
    }
    private static final class ShaderDetail {
        static final ModelData DATA=ModelData.load("v7_shader");
    }
    private static final boolean FULL_MESH=Boolean.getBoolean("klukailive.fullMesh");
    private static final boolean CAST_SHADOW=Boolean.getBoolean("klukailive.castShadow");
    private final Playback playback=new Playback();
    private final Matrix4f base=new Matrix4f();
    private final Matrix4f[] matrix=new Matrix4f[PARTS];
    private final Matrix3f[] normal=new Matrix3f[PARTS];
    private final Vector3f point=new Vector3f(), direction=new Vector3f();
    private static boolean bridgeFailed;
    private static int lastShaderStatus=-1;

    public LiveModel(BedrockModelPOJO model,BedrockVersion version) {
        super(model,version);
        for(int i=0;i<PARTS;i++) {
            matrix[i]=new Matrix4f();
            normal[i]=new Matrix3f();
        }
    }

    // TaCZ's shorter overloads dispatch here. The first-person pass is immediate.
    // Other contexts retain TaCZ's buffer ordering, including deferred GUI draws.
    @Override public void render(PoseStack stack, ItemStack item, ItemDisplayContext context,
            RenderType type,int light,int overlay,float red,float green,float blue,float alpha,
            MultiBufferSource buffers) {
        boolean shaders=OculusCompat.isUsingRenderPack();
        boolean shadow=shaders && OculusCompat.isRenderShadow();
        // Skip this model only. Oculus still draws the player and the rest of the world.
        // Do this before lazy mesh loading, animation, pose or buffer mutations.
        if (shadow && !CAST_SHADOW) {
            FrameStats.skippedShadow();
            return;
        }
        boolean reduced=shaders && !FULL_MESH && ShaderDetail.DATA!=null;
        ModelData data=reduced ? ShaderDetail.DATA : Lazy.DATA;
        if (data==null || getRootNode()==null) {
            super.render(stack,item,context,type,light,overlay,red,green,blue,alpha,buffers);
            return;
        }
        long start=System.nanoTime();
        if(buffers==null) buffers=RenderHelper.getBufferSource(context);
        boolean first=context.m_269069_();
        playback.update(data,item,first);
        boolean arms=first && getRenderHand();
        stack.m_85836_();
        try {
            getRootNode().translateAndRotateAndScale(stack);
            // Inverse translation of the authored camera (+Z forward).
            // TaCZ handles the camera rotation and idle/iron anchors separately.
            int eye=CAMERA*STRIDE;
            float scale=1.33f/16;
            base.set(stack.m_85850_().m_252922_()).translate(0,0,-0.070f)
                    .scale(scale,-scale,-scale)
                    .translate(-playback.pose[eye],-playback.pose[eye+1],-playback.pose[eye+2]);
            if(playback.cant!=0) base.translate(.00108f,3.03051f,0)
                    .rotateZ(playback.cant).translate(-.00108f,-3.03051f,0);
            data.transform(base,playback.pose,ROOT);
            if(playback.kick>0) {
                float k=playback.lock;
                float px=.00108f*k, py=1.52f+1.51051f*k, pz=-1.02f+.9014f*k;
                base.translate(px,py,pz-.135f*(1-k)*playback.kick)
                        .rotateX(playback.rise).translate(-px,-py,-pz);
            }
            // At full ADS pin the green cross at its actual optical depth
            // after TaCZ applies its own per-shot noise. Offset the entire model
            // in the first-person eye plane, so the optic cannot drift off it.
            if(playback.lock>0) {
                base.transformPosition(.00108f,3.03051f,-.1186f,point);
                base.m30(base.m30()-point.x*playback.lock);
                base.m31(base.m31()-point.y*playback.lock);
            }
            for(int i=1;i<PARTS;i++) {
                if(!visible(i,arms)) continue;
                data.transform(matrix[i].set(base),playback.pose,i);
                matrix[i].normal(normal[i]);
            }
            GpuMesh gpu=first && !shaders ? GpuMesh.acquire(data) : null;
            if(gpu!=null) {
                drawCached(gpu,data,arms,light,overlay,red,green,blue,alpha);
                return;
            }
            // Keep Oculus in control of its deferred hand and shadow passes.
            // Animated batches still use their per-frame atlas offsets below.
            boolean useAr=shaders && !GpuMesh.DISABLED && ARCompat.LOADED && !bridgeFailed;
            int cached=0, fixed=0;
            int tint=((int)(alpha*255)<<24)|((int)(red*255)<<16)|((int)(green*255)<<8)|(int)(blue*255);
            RenderType current=null;
            VertexConsumer out=null;
            for(ModelData.Batch batch:playback.dynamic ? data.batches : data.stills) {
                int part=batch.part();
                if(!visible(part,arms)) continue;
                if(current!=batch.material()) {
                    if(current!=null) RenderHelper.endBatch(buffers,current);
                    current=batch.material();
                    out=buffers.m_6299_(current);
                }
                int channel=batch.channel();
                if(channel==0 && shaders) {
                    fixed++;
                    if(useAr) {
                        try {
                            if(ShaderMeshes.submit(out,batch,matrix[part],normal[part],
                                    part==RETICLE ? 0xF000F0 : light,overlay,tint)) {
                                cached++;
                                continue;
                            }
                        } catch(LinkageError | RuntimeException err) {
                            bridgeFailed=true;
                            useAr=false;
                            LogManager.getLogger("Afrel's-live-gunpack").warn(
                                    "Afrel's-live-gunpack shader mesh bridge unavailable, reverting to CPU",err);
                        }
                    }
                }
                draw(out,batch.triangles(),matrix[part],normal[part],
                     playback.u[channel],playback.v[channel],channel!=0 || part==RETICLE ? 0xF000F0 : light,
                     overlay,red,green,blue,alpha);
            }
            if(current!=null) RenderHelper.endBatch(buffers,current);
            if(first && shaders) {
                int status=cached==0 ? 0 : cached==fixed ? 2 : 1;
                if(lastShaderStatus!=status) {
                    lastShaderStatus=status;
                    LogManager.getLogger("Afrel's-live-gunpack").info(
                            "Afrel's-live-gunpack shader meshes: {}/{} static batches accelerated, source={}",
                            cached,fixed,buffers.getClass().getSimpleName());
                }
            }
        } finally {
            stack.m_85849_();
            FrameStats.submitted(start,first,reduced,playback.openOptic,shadow);
        }
    }

    private void drawCached(GpuMesh gpu,ModelData data,boolean arms,int light,int overlay,
                            float red,float green,float blue,float alpha) {
        gpu.begin(red,green,blue,alpha);
        RenderType current=null;
        try {
            ModelData.Batch[] batches=playback.dynamic ? data.batches : data.stills;
            for(int i=0;i<batches.length;i++) {
                ModelData.Batch batch=batches[i];
                int part=batch.part();
                if(!visible(part,arms)) continue;
                if(current!=batch.material()) {
                    if(current!=null) current.m_110188_();
                    current=batch.material();
                    current.m_110185_();
                }
                int c=batch.channel();
                int index=playback.dynamic || c==0 ? i : i+batches.length;
                gpu.draw(index,matrix[part],normal[part],playback.u[c],playback.v[c],
                        c!=0 || part==RETICLE ? 0xF000F0 : light,overlay);
            }
        } finally {
            gpu.end();
            if(current!=null) current.m_110188_();
        }
    }

    private boolean visible(int part,boolean arms) {
        if(part==CAMERA) return false;
        if((part==LEFT || part==RIGHT) && !arms) return false;
        if(part==FILL) return !playback.openOptic;
        if(part==RETICLE) return playback.openOptic;
        if(part==TABLET && playback.pose[part*STRIDE+6]<0.01f) return false;
        return true;
    }

    @Override public void renderAccelerated(PoseStack stack, ItemStack item, ItemDisplayContext context,
            RenderType type,int light,int overlay,MultiBufferSource buffers) {
        render(stack,item,context,type,light,overlay,1,1,1,1,buffers);
    }

    private void draw(VertexConsumer out,float[] src,Matrix4f m,Matrix3f n,float du,float dv,
                      int light,int overlay,float r,float g,float b,float a) {
        for(int i=0;i<src.length;i+=18) {
            n.transform(src[i],src[i+1],src[i+2],direction).normalize();
            for(int j=i+3;j<i+18;j+=5) {
                m.transformPosition(src[j],src[j+1],src[j+2],point);
                out.m_5954_(point.x,point.y,point.z,r,g,b,a,src[j+3]+du,src[j+4]+dv,
                           overlay,light,direction.x,direction.y,direction.z);
            }
            // Vanilla entity render types consume QUADS. Close ABC as ABCC.
            out.m_5954_(point.x,point.y,point.z,r,g,b,a,src[i+16]+du,src[i+17]+dv,
                       overlay,light,direction.x,direction.y,direction.z);
        }
    }
}
