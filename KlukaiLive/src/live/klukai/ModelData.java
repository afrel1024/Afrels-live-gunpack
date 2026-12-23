package live.klukai;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import org.joml.Matrix4f;

/** Read-only render data. No game files are generated or read outside our own jar. */
final class ModelData {
    static final int ROOT=0, BODY=1, MAG=2, BOLT=3, TABLET=4, LEFT=5, RIGHT=6,
                     FILL=7, RETICLE=8, CAMERA=9, HANDLE=10, PARTS=11;
    static final int SPECIAL=0, EMPTY=1, RELOAD=2;
    static final int STRIDE=9;
    final float[] pivot;
    final Clip[] clips = new Clip[3];
    final Batch[] batches;
    final int fps;

    record Clip(float length, int samples, float[] frames) {}
    record Batch(int part, int channel, RenderType material, float[] triangles) {}

    private static float[] floats(DataInputStream in, int size) throws IOException {
        float[] dst = new float[size];
        for (int i=0;i<size;i++) dst[i]=in.readFloat();
        return dst;
    }

    private ModelData(DataInputStream in) throws IOException {
        if (in.readInt()!=0x4b4c5637 || in.readInt()!=PARTS) throw new IOException("Invalid Klukai v7 header");
        fps=in.readInt();
        pivot=floats(in,PARTS*3);
        for (int i=0;i<clips.length;i++) {
            float seconds=in.readFloat();
            int samples=in.readInt();
            clips[i]=new Clip(seconds,samples,floats(in,samples*STRIDE*PARTS));
        }
        batches=new Batch[in.readInt()];
        for (int i=0;i<batches.length;i++) {
            int part=in.readInt(), tex=in.readInt(), channel=in.readInt(), count=in.readInt();
            String file=channel==4 ? "tablet" : "part_"+tex;
            ResourceLocation id=ResourceLocation.fromNamespaceAndPath("klukailive","textures/"+file+".png");
            RenderType material=(tex==1 || tex==3) ? RenderType.m_110473_(id) : RenderType.m_110458_(id);
            float[] xyzuv=floats(in,18*count);
            // The binary uses the original 16x32 sheet. Rebase V once for the
            // two resident pages. Tablet authored base UV starts in row 4.
            if(channel==1 || channel==4) {
                if(tex!=2) throw new IOException("Unexpected screen material");
                for(int j=0;j<xyzuv.length;j+=18) for(int v=j+7;v<j+18;v+=5)
                    xyzuv[v]=pageV(channel,xyzuv[v]);
            }
            batches[i]=new Batch(part,channel,material,xyzuv);
        }
        if (in.read()!=-1) throw new IOException("Invalid Klukai mesh length");
    }

    static float pageV(int channel,float v) {
        return channel==1 ? v*32/3 : (v*32-4)/17;
    }

    static ModelData load() { return load("v7"); }

    static ModelData load(String name) {
        try (InputStream src=ModelData.class.getResourceAsStream("/assets/klukailive/"+name+".bin")) {
            if (src==null) throw new IOException("Missing "+name+".bin");
            ModelData data=new ModelData(new DataInputStream(new BufferedInputStream(src,131072)));
            int count=0;
            for(Batch b:data.batches) count+=b.triangles().length/18;
            System.getLogger("KlukaiLive").log(System.Logger.Level.INFO,
                    "Loaded klukailive:h416_steel "+name+", "+data.batches.length+" mesh batches, "+count+" triangles");
            return data;
        } catch (IOException | RuntimeException err) {
            System.getLogger("KlukaiLive").log(System.Logger.Level.ERROR,
                    "Model unavailable. Check the Klukai Live client JAR version.",err);
            return null;
        }
    }

    void sample(int action, float seconds, float[] out) {
        Clip clip=clips[action];
        int width=PARTS*STRIDE;
        float f=Math.min(clip.samples-1,Math.max(0,seconds*fps));
        int i=(int)f, j=Math.min(i+1,clip.samples-1);
        float blend=f-i;
        for(int k=0;k<width;k++) {
            float a=clip.frames[i*width+k], b=clip.frames[j*width+k];
            out[k]=a+(b-a)*blend;
        }
    }

    void transform(Matrix4f matrix, float[] pose, int part) {
        int i=STRIDE*part, j=part*3;
        matrix.translate(pivot[j]+pose[i],pivot[j+1]+pose[i+1],pivot[j+2]+pose[i+2])
              .rotateZYX(pose[i+5],pose[i+4],pose[i+3])
              .scale(pose[i+6],pose[i+7],pose[i+8]);
    }
}
