package live.klukai;

import com.tacz.guns.compat.oculus.OculusCompat;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraftforge.event.TickEvent;
import org.apache.logging.log4j.LogManager;
import org.lwjgl.opengl.GL;
import org.lwjgl.opengl.GL11C;
import org.lwjgl.opengl.NVXGPUMemoryInfo;

/** Count displayed frames at Forge's END event, never individual hand/shadow passes. */
final class FrameStats {
    private static boolean first, ads, lod;
    private static int draws, shadows, skipped;
    private static long cost;
    private static final Window window=new Window();

    static void skippedShadow() { skipped++; }

    static void submitted(long start,boolean hand,boolean reduced,boolean scoped,boolean shadow) {
        cost+=System.nanoTime()-start;
        draws++;
        if(shadow) shadows++;
        if(hand && !shadow) {
            first=true;
            ads|=scoped;
            lod|=reduced;
        }
    }

    static void onFrame(TickEvent.RenderTickEvent event) {
        if(event.phase!=TickEvent.Phase.END) return;
        Minecraft mc=Minecraft.m_91087_();
        if(mc.f_91073_==null || mc.f_91074_==null || mc.f_91080_!=null || mc.m_91104_()) {
            window.reset();
        } else {
            String view=first ? (ads ? "ads" : "held") :
                    (mc.f_91074_.m_21205_().m_41619_() ? "empty_main" : "other");
            boolean pack=OculusCompat.isUsingRenderPack();
            if(window.sample(System.nanoTime(),view,pack,lod,TextureOptions.enabled(),cost,draws,shadows,skipped)) {
                int free=GL.getCapabilities().GL_NVX_gpu_memory_info ?
                        GL11C.glGetInteger(NVXGPUMemoryInfo.GL_GPU_MEMORY_INFO_CURRENT_AVAILABLE_VIDMEM_NVX)/1024 : -1;
                LogManager.getLogger("Afrel's-live-gunpack").info(window.report(free));
            }
        }
        first=ads=lod=false;
        draws=shadows=skipped=0;
        cost=0;
    }

    // Discard the first second after switching, including first-load stalls.
    // Submission time is render-thread wall time, not a GPU timer.
    static final class Window {
        private String mode;
        private boolean shaders,reduced,dynamic;
        private long warm, begin, end, submit, calls, shadowCalls, shadowSkips;
        private int frames;

        void reset() { mode=null; }

        boolean sample(long now,String view,boolean pack,boolean low,boolean moving,long ns,int renders,int shadow,int skips) {
            if(!view.equals(mode) || pack!=shaders || low!=reduced || moving!=dynamic) {
                dynamic=moving;
                mode=view;
                shaders=pack;
                reduced=low;
                warm=now+1_000_000_000L;
                begin=0;
            }
            if(now<warm) return false;
            if(begin==0 || end-begin>=4_000_000_000L) {
                begin=begin==0 ? now : end;
                end=begin;
                submit=calls=shadowCalls=shadowSkips=frames=0;
                if(now==begin) return false;
            }
            end=now;
            frames++;
            submit+=ns;
            calls+=renders;
            shadowCalls+=shadow;
            shadowSkips+=skips;
            return end-begin>=4_000_000_000L;
        }

        String report(int free) {
            return String.format(Locale.ROOT,
                "Afrel's-live-gunpack perf view=%s shaders=%s dynamicTextures=%s mesh=%s fps=%.1f frame_ms=%.2f submit_ms=%.3f calls=%.2f shadow=%.2f shadow_skipped=%.2f free_vram_mib=%d",
                mode,shaders,dynamic,mode.equals("held") || mode.equals("ads") ? (reduced ? "lod" : "full") : "-",
                frames*1e9/(end-begin),(end-begin)*1e-6/frames,submit*1e-6/frames,
                calls/(double)frames,shadowCalls/(double)frames,shadowSkips/(double)frames,free);
        }
    }
}
