package live.klukai.mixin;

import java.nio.file.Path;
import java.util.List;
import com.tacz.guns.resource.GunPackLoader;
import live.klukai.GunBalance;
import net.minecraftforge.fml.loading.FMLPaths;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(value=GunPackLoader.class, remap=false)
abstract class GunPackLoaderMixin {
    @Inject(method="scanExtensions(Ljava/nio/file/Path;)Ljava/util/List;", at=@At("HEAD"), require=1)
    private static void h416$balance(Path directory, CallbackInfoReturnable<List<?>> result) {
        GunBalance.apply(directory,FMLPaths.CONFIGDIR.get());
    }
}
