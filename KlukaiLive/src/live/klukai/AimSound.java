package live.klukai;

import com.tacz.guns.api.client.gameplay.IClientPlayerGunOperator;
import com.tacz.guns.api.item.IGun;
import com.tacz.guns.client.sound.SoundPlayManager;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.event.TickEvent;

/** Listen to the local aim state once per tick, independent of the number of render passes. */
final class AimSound {
    private static final ResourceLocation GUN = id("h416_steel");
    private static final ResourceLocation IN = id("h416_steel/aim_in");
    private static final ResourceLocation OUT = id("h416_steel/aim_out");
    private static boolean active, aiming;

    private static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath("klukailive", path);
    }

    static void tick(TickEvent.ClientTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        var mc = Minecraft.m_91087_();
        var player = mc.f_91074_;
        if (player == null || mc.f_91073_ == null || mc.f_91080_ != null || mc.m_91104_()
                || !mc.f_91066_.m_92176_().m_90612_()) {
            active = false;
            return;
        }
        var item = player.m_21205_();
        IGun gun = IGun.getIGunOrNull(item);
        if (gun == null || !GUN.equals(gun.getGunId(item))) {
            active = false;
            return;
        }
        boolean next = IClientPlayerGunOperator.fromLocalPlayer(player).isAim();
        if (active && aiming != next) {
            SoundPlayManager.playAnimationSound(player, next ? IN : OUT, 0.72f, 1.0f, 8);
        }
        active = true;
        aiming = next;
    }
}
