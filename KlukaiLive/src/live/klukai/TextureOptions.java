package live.klukai;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.client.ConfigScreenHandler.ConfigScreenFactory;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.common.ForgeConfigSpec;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.config.ModConfig;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import org.apache.logging.log4j.LogManager;
import org.lwjgl.glfw.GLFW;

/** Local to the client. Both the menu and the key binding edit the same option. */
final class TextureOptions {
    private static final ForgeConfigSpec SPEC;
    private static final ForgeConfigSpec.BooleanValue ANIMATED;
    private static KeyMapping toggle;
    private static boolean previous=true;
    static {
        var builder=new ForgeConfigSpec.Builder();
        ANIMATED=builder.comment("Animate the receiver screens, status lights and tablet.")
                .define("dynamicTextures",true);
        SPEC=builder.build();
    }

    static void register(FMLJavaModLoadingContext context) {
        context.registerConfig(ModConfig.Type.CLIENT,SPEC,"klukailive-client.toml");
        context.registerExtensionPoint(ConfigScreenFactory.class,
                ()->new ConfigScreenFactory((mc,parent)->new Settings(parent)));
        context.getModEventBus().addListener(TextureOptions::registerKeys);
        MinecraftForge.EVENT_BUS.addListener(TextureOptions::tick);
    }

    private static void registerKeys(RegisterKeyMappingsEvent event) {
        toggle=new KeyMapping("key.klukailive.textures",GLFW.GLFW_KEY_F9,"key.categories.klukailive");
        event.register(toggle);
    }

    static boolean enabled() {
        return !SPEC.isLoaded() || ANIMATED.get();
    }

    private static Component label() {
        return Component.m_237115_(enabled() ? "klukailive.textures.on" : "klukailive.textures.off");
    }

    private static void flip() {
        if(!SPEC.isLoaded()) return;
        ANIMATED.set(!enabled());
        ANIMATED.save();
    }

    private static void tick(TickEvent.ClientTickEvent event) {
        if(event.phase!=TickEvent.Phase.END || !SPEC.isLoaded()) return;
        Minecraft mc=Minecraft.m_91087_();
        if(toggle!=null) while(toggle.m_90859_()) {
            if(mc.f_91074_!=null && mc.f_91080_==null) {
                flip();
                mc.f_91074_.m_5661_(label(),true);
            }
        }
        boolean live=enabled();
        if(previous==live) return;
        previous=live;
        // Release only our inactive screen textures, between render passes.
        // TextureManager will load a page again only if it is drawn.
        for(String name : live ? new String[]{"still_1","still_2","still_3","still_4"}
                               : new String[]{"part_2","part_25","part_24","tablet"}) {
            mc.m_91097_().m_118513_(ResourceLocation.fromNamespaceAndPath("klukailive","textures/"+name+".png"));
        }
        LogManager.getLogger("Afrel's-live-gunpack").info("Afrel's-live-gunpack dynamicTextures={}",live);
    }

    private static final class Settings extends Screen {
        private final Screen parent;
        Settings(Screen parent) {
            super(Component.m_237115_("klukailive.settings"));
            this.parent=parent;
        }
        @Override protected void m_7856_() {
            int x=f_96543_/2-100,y=f_96544_/2;
            m_142416_(Button.m_253074_(label(),button->{
                flip();
                button.m_93666_(label());
            }).m_252987_(x,y-23,200,20).m_253136_());
            m_142416_(Button.m_253074_(Component.m_237115_("gui.done"),button->m_7379_())
                    .m_252987_(x,y+38,200,20).m_253136_());
        }
        @Override public void m_7379_() {
            f_96541_.m_91152_(parent);
        }
        @Override public void m_88315_(GuiGraphics gui,int mouseX,int mouseY,float delta) {
            m_280273_(gui);
            int x=f_96543_/2,y=f_96544_/2;
            gui.m_280653_(f_96547_,f_96539_,x,y-52,0xffffff);
            gui.m_280653_(f_96547_,Component.m_237115_("klukailive.textures.hint"),x,y+6,0xcccccc);
            if(toggle!=null) gui.m_280653_(f_96547_,Component.m_237110_("klukailive.textures.key",
                    toggle.m_90863_()),x,y+19,0xaaaaff);
            super.m_88315_(gui,mouseX,mouseY,delta);
        }
    }
}
