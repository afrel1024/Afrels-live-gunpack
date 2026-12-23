package live.klukai;

import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.client.gameplay.IClientPlayerGunOperator;
import net.minecraft.client.Minecraft;
import com.tacz.guns.api.client.animation.AnimationController;
import com.tacz.guns.api.client.animation.ObjectAnimationRunner;
import com.tacz.guns.api.item.IGun;
import net.minecraft.world.item.ItemStack;
import static live.klukai.ModelData.*;

/** Only the active local first-person item follows the local animation controller. */
final class Playback {
    final float[] pose=new float[PARTS*STRIDE], u=new float[5], v=new float[5];
    private int action;
    private float age, duration, shot;
    private boolean emptyReload;
    float cant, lock, kick, rise;
    boolean openOptic, dynamic;

    private void observe(ObjectAnimationRunner runner) {
        if (runner==null) return;
        if (runner.isTransitioning()) runner=runner.getTransitionTo();
        if (runner==null || runner.getAnimation()==null || runner.isStopped()) return;
        var clip=runner.getAnimation();
        String name=clip.name;
        if (name==null) return;
        float t=Math.max(0,runner.getProgressNs()*1.0e-9f);
        if (name.startsWith("shoot")) {
            shot=Math.min(shot,t);
        } else if (name.startsWith("reload_")) {
            action=RELOAD;
            emptyReload=name.startsWith("reload_empty");
            age=t;
            duration=clip.getMaxEndTimeS();
        } else if (name.startsWith("inspect") && action!=RELOAD) {
            action=name.contains("empty") ? EMPTY : SPECIAL;
            age=t;
        }
    }

    private void readTracks(AnimationController controller) {
        if (controller==null) return;
        Iterable<Integer> tracks=controller.getUpdatingTrackArray();
        if (tracks==null) {
            // The TaCZ default state machine uses low track indices. Unused slots return null.
            for(int i=0;i<32;i++) observe(controller.getAnimation(i));
        } else {
            for (Integer id:tracks) if (id!=null && id>=0) observe(controller.getAnimation(id));
        }
    }

    private static float smooth(float factor) {
        float f=Math.max(0,Math.min(1,factor));
        return f*f*(3-2*f);
    }

    private void cell(int channel,int frame,int columns,int rows,int baseRow) {
        u[channel]=(float)(frame%columns)/columns;
        v[channel]=(float)(frame/columns-baseRow)/rows;
    }

    void update(ModelData data,ItemStack stack,boolean first) {
        action=-1;
        age=duration=cant=lock=kick=rise=0;
        openOptic=false;
        shot=Float.POSITIVE_INFINITY;
        emptyReload=false;
        if (first) {
            var display=TimelessAPI.getGunDisplay(stack).orElse(null);
            var machine=display==null ? null : display.getAnimationStateMachine();
            if (machine!=null) readTracks(machine.getAnimationController());
        }
        float reloadProgress=action==RELOAD ? Math.min(1,age/Math.max(0.01f,duration)) : 0;
        if (action<0) data.sample(SPECIAL,0,pose);
        else if (action==RELOAD) data.sample(RELOAD,reloadProgress*data.clips[RELOAD].length(),pose);
        else data.sample(action,age,pose);

        // The exported empty inspection already contains a bolt track. The other
        // clips do not, so keep the open/closed state aligned with the held item.
        if (action!=EMPTY) {
            IGun gun=IGun.getIGunOrNull(stack);
            boolean open=gun!=null && gun.getCurrentAmmoCount(stack)<=0 && !gun.hasBulletInBarrel(stack);
            float travel=open ? 1:0;
            if (action==RELOAD) travel=emptyReload ? 1-smooth((reloadProgress*2.40f-1.88f)/.13f) : 0;
            if (shot<0.095f) travel=Math.max(travel,(float)Math.sin(Math.PI*shot/0.095f));
            pose[BOLT*STRIDE+2]=-1.43f*travel;
        }
        // TaCZ owns the real aim position and FOV. The renderer adds only a
        // transient roll and switches lens visibility, without stacking a second zoom.
        if (first && action<0) {
            var mc=Minecraft.m_91087_();
            if (mc.f_91074_!=null) {
                var operator=IClientPlayerGunOperator.fromLocalPlayer(mc.f_91074_);
                float p=Math.min(1,Math.max(0,operator.getClientAimingProgress(mc.m_91296_())));
                float s=(float)Math.sin(Math.PI*p);
                cant=(float)Math.toRadians(-1.6)*s*s;
                openOptic=p>=.925f;
                lock=smooth((p-.925f)/.065f);
                // Use only the most recent shot. Full auto never sums impulses.
                if (shot>=0 && shot<.113f) {
                    kick=smooth(shot/.021f)*smooth((.113f-shot)/.092f);
                    rise=(float)Math.toRadians(-.48f+.412f*lock)*kick;
                }
            }
        }
        for(int k=6;k<9;k++) pose[RETICLE*STRIDE+k]=1;
        dynamic=TextureOptions.enabled();
        if(!dynamic) {
            // No animated offset may leak across the switch, even mid-inspect.
            java.util.Arrays.fill(u,0);
            java.util.Arrays.fill(v,0);
            return;
        }
        int frame=336;
        if (action==SPECIAL && age>=4.16f && age<14.16f) {
            frame=Math.min(328,88+(int)((age-4.16f)*24.1f));
        }
        int loop=(int)Math.floorMod(System.nanoTime()/41_666_667L,36L);
        int state=loop;
        if (shot<0.60f) state=72+Math.min(35,(int)(shot*60));
        else if (action==RELOAD) state=36+(int)(age*24)%36;
        cell(1,loop,16,3,0);
        cell(2,loop,6,6,4);
        cell(3,state,16,8,0);
        cell(4,frame,16,17,5);
    }
}
