package live.klukai;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;

@Mod("klukailive")
public final class KlukaiLive {
    public KlukaiLive() {
        // Register before TaCZ constructs display instances during resource reload.
        if (FMLEnvironment.dist == Dist.CLIENT) Client.register();
    }

    private static final class Client {
        static void register() {
            com.tacz.guns.api.client.other.GunModelTypeManager
                    .registerModelType("klukai_live", LiveModel::new);
            System.getLogger("KlukaiLive").log(System.Logger.Level.INFO,
                    "Klukai Live registered for TaCZ 1.2.0-hotfix");
        }
    }
}
