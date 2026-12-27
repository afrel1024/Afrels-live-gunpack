package live.klukai;

import com.tacz.guns.api.resource.ResourceManager;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.loading.FMLEnvironment;

@Mod("klukailive")
public final class KlukaiLive {
    public KlukaiLive() {
        // TaCZ exports registered directories before scanning gun packs on both sides.
        ResourceManager.registerExportResource(KlukaiLive.class, "/assets/klukailive/custom/klukai_h416_steel");
        // Register before TaCZ constructs display instances during resource reload.
        if (FMLEnvironment.dist == Dist.CLIENT) Client.register();
    }

    private static final class Client {
        static void register() {
            net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(FrameStats::onFrame);
            net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(AimSound::tick);
            var context=net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext.get();
            context.getModEventBus().addListener(GpuMesh::registerShader);
            TextureOptions.register(context);
            com.tacz.guns.api.client.other.GunModelTypeManager
                    .registerModelType("klukai_live", LiveModel::new);
            System.getLogger("Afrel's-live-gunpack").log(System.Logger.Level.INFO,
                    "Afrel's-live-gunpack registered for TaCZ 1.2.0-hotfix");
        }
    }
}
