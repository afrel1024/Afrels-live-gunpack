package live.klukai;

import com.mojang.blaze3d.shaders.Uniform;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.VertexBuffer;
import com.mojang.blaze3d.vertex.VertexFormat;
import java.io.IOException;
import java.util.Objects;
import net.minecraft.client.renderer.ShaderInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.client.event.RegisterShadersEvent;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

/** One GPU copy per rigid batch, shared across guns using the same v7 model. */
final class GpuMesh {
    private static final Logger LOG=LogManager.getLogger("Afrel's-live-gunpack");
    static final boolean DISABLED=Boolean.getBoolean("klukailive.cpu");
    private static final VertexFormat ENTITY=DefaultVertexFormat.f_85812_;
    private static GpuMesh active;
    private final ShaderInstance shader;
    private final Uniform pose, normal, uv, lighting, tint;
    private VertexBuffer[] meshes;

    private GpuMesh(ShaderInstance program) {
        shader=program;
        pose=uniform("PartPose");
        normal=uniform("PartNormal");
        uv=uniform("FrameUV");
        lighting=uniform("LightOverlay");
        tint=uniform("PartColor");
    }

    private Uniform uniform(String name) {
        return Objects.requireNonNull(shader.m_173348_(name),name);
    }

    static void registerShader(RegisterShadersEvent event) {
        if(DISABLED) {
            LOG.info("Afrel's-live-gunpack CPU rendering requested");
            return;
        }
        // Forge owns the shader. Only the vertex buffers belong to us.
        if(active!=null) active.release();
        active=null;
        try {
            ShaderInstance program=new ShaderInstance(event.getResourceProvider(),
                    ResourceLocation.fromNamespaceAndPath("klukailive","live"),ENTITY);
            event.registerShader(program,loaded->{
                try {
                    active=new GpuMesh(loaded);
                } catch(RuntimeException ex) {
                    LOG.warn("Afrel's-live-gunpack shader unavailable, using CPU rendering",ex);
                }
            });
        } catch(IOException | RuntimeException ex) {
            LOG.warn("Afrel's-live-gunpack shader failed to load, using CPU rendering",ex);
        }
    }

    static GpuMesh acquire(ModelData data) {
        GpuMesh gpu=active;
        if(gpu==null || !RenderSystem.isOnRenderThread()) return null;
        if(gpu.meshes==null) {
            try {
                gpu.upload(data);
            } catch(RuntimeException ex) {
                gpu.release();
                active=null;
                LOG.warn("Afrel's-live-gunpack GPU upload failed, using CPU rendering",ex);
                return null;
            }
        }
        return gpu;
    }

    private void release() {
        if(meshes!=null) for(VertexBuffer mesh:meshes) if(mesh!=null) mesh.close();
        meshes=null;
    }

    private void upload(ModelData data) {
        // Reuse the same staging buffer for all materials. No lighting, pose
        // or frame coordinates are baked into the immutable vertex data.
        BufferBuilder staging=new BufferBuilder(409600);
        int size=data.batches.length;
        meshes=new VertexBuffer[size*2];
        int triangles=0;
        try {
            for(int k=0;k<meshes.length;k++) {
                // Only the four small screens have another UV layout.
                if(k>=size && data.batches[k-size]==data.stills[k-size]) continue;
                float[] src=(k<size ? data.batches[k] : data.stills[k-size]).triangles();
                staging.m_166779_(VertexFormat.Mode.TRIANGLES,ENTITY);
                for(int i=0;i<src.length;i+=18) {
                    for(int j=i+3;j<i+18;j+=5) {
                        staging.m_5954_(src[j],src[j+1],src[j+2],1,1,1,1,
                                src[j+3],src[j+4],0,0,src[i],src[i+1],src[i+2]);
                    }
                }
                VertexBuffer mesh=meshes[k]=new VertexBuffer(VertexBuffer.Usage.STATIC);
                mesh.m_85921_();
                mesh.m_231221_(staging.m_231175_());
                if(k<size) triangles+=src.length/18;
            }
        } finally {
            VertexBuffer.m_85931_();
        }
        LOG.info("Afrel's-live-gunpack GPU ready: {} batches, {} triangles",size,triangles);
    }

    void begin(float r,float g,float b,float a) {
        tint.m_5805_(r,g,b,a);
    }

    void draw(int batch,Matrix4f matrix,Matrix3f direction,float du,float dv,int light,int overlay) {
        pose.m_5679_(matrix);
        normal.m_200759_(direction);
        uv.m_7971_(du,dv);
        lighting.m_142492_((light & 65535)>>>4,light>>>20,overlay & 65535,overlay>>>16);
        VertexBuffer mesh=meshes[batch];
        mesh.m_85921_();
        mesh.m_253207_(RenderSystem.getModelViewMatrix(),RenderSystem.getProjectionMatrix(),shader);
    }

    void end() {
        VertexBuffer.m_85931_();
    }
}
