package live.klukai;

import com.github.argon4w.acceleratedrendering.core.buffers.accelerated.builders.IAcceleratedVertexConsumer;
import com.github.argon4w.acceleratedrendering.core.buffers.accelerated.renderers.IAcceleratedRenderer;
import com.github.argon4w.acceleratedrendering.core.buffers.memory.VertexLayout;
import com.github.argon4w.acceleratedrendering.core.meshes.IMesh;
import com.github.argon4w.acceleratedrendering.core.meshes.collectors.SimpleMeshCollector;
import com.github.argon4w.acceleratedrendering.features.entities.AcceleratedEntityRenderingFeature;
import com.mojang.blaze3d.vertex.VertexConsumer;
import java.util.IdentityHashMap;
import java.util.Map;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

/** Optional Accelerated Rendering integration. Only resolve this class if AR is installed. */
final class ShaderMeshes implements IAcceleratedRenderer<ModelData.Batch> {
    private static final ShaderMeshes INSTANCE=new ShaderMeshes();
    // AR owns the normal (non-reloadable) mesh pool. The v7 geometry is constant
    // for the entire session. The vertex layout may change with the shader pack.
    private final Map<VertexLayout,Map<ModelData.Batch,IMesh>> layouts=new IdentityHashMap<>();

    static boolean submit(VertexConsumer out,ModelData.Batch batch,Matrix4f transform,Matrix3f normal,
                          int light,int overlay,int tint) {
        if(batch.channel()!=0 || !(out instanceof IAcceleratedVertexConsumer ar) || !ar.isAccelerated())
            return false;
        ar.doRender(INSTANCE,batch,transform,normal,light,overlay,tint);
        return true;
    }

    @Override public void render(VertexConsumer consumer,ModelData.Batch batch,Matrix4f transform,
                                 Matrix3f normal,int light,int overlay,int tint) {
        IAcceleratedVertexConsumer ar=(IAcceleratedVertexConsumer)consumer;
        VertexLayout layout=ar.getLayout();
        Map<ModelData.Batch,IMesh> cache=layouts.computeIfAbsent(layout,k->new IdentityHashMap<>());
        IMesh mesh=cache.get(batch);
        if(mesh==null) {
            mesh=bake(ar,layout,batch.triangles());
            cache.put(batch,mesh);
        }
        ar.beginTransform(transform,normal);
        try {
            mesh.write(ar,tint,light,overlay);
        } finally {
            ar.endTransform();
        }
    }

    private static IMesh bake(IAcceleratedVertexConsumer ar,VertexLayout layout,float[] src) {
        // Skip texture readback and alpha culling. All authored faces are retained.
        SimpleMeshCollector collector=new SimpleMeshCollector(layout);
        VertexConsumer vertices=ar.decorate(collector);
        int width=ar.getPolygonSize();
        if(width!=3 && width!=4) throw new IllegalArgumentException("Unsupported polygon size "+width);
        for(int i=0;i<src.length;i+=18) {
            for(int k=0;k<width;k++) {
                // Entity materials normally consume quads, i.e. ABC becomes ABCC.
                int j=i+3+5*Math.min(2,k);
                vertices.m_5954_(src[j],src[j+1],src[j+2],1,1,1,1,src[j+3],src[j+4],
                        0,0,src[i],src[i+1],src[i+2]);
            }
        }
        collector.flush();
        return AcceleratedEntityRenderingFeature.getMeshType().getBuilder().build(collector);
    }
}
