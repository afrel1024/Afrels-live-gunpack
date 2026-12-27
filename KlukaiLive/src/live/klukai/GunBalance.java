package live.klukai;

import com.google.gson.*;
import com.google.gson.stream.*;
import java.io.*;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import static java.nio.file.StandardCopyOption.*;

/** Apply one per-instance balance file after TaCZ exports its bundled resources. */
public final class GunBalance {
    private static final String FILE = "h416_steel_data.json";
    private static final String REL = "klukai_h416_steel/data/klukailive/data/guns/" + FILE;
    private static final System.Logger LOG = System.getLogger("Afrel's-live-gunpack");
    private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();

    private static JsonObject parse(byte[] data) throws IOException {
        try (var reader = new JsonReader(new StringReader(new String(data, StandardCharsets.UTF_8)))) {
            reader.setLenient(false);
            JsonElement element = GSON.getAdapter(JsonElement.class).read(reader);
            if (!element.isJsonObject() || reader.peek() != JsonToken.END_DOCUMENT)
                throw new IOException("Expected a single JSON object");
            return element.getAsJsonObject();
        }
    }

    // Missing keys follow the bundled defaults. Arrays replace the whole curve.
    private static JsonElement merge(JsonElement base, JsonElement value, String key) {
        if (base.isJsonObject() && value.isJsonObject()) {
            var out = base.getAsJsonObject().deepCopy();
            for (var e : value.getAsJsonObject().entrySet()) {
                var k = e.getKey();
                if (!out.has(k)) throw new IllegalArgumentException("Unknown field " + key + "." + k);
                out.add(k, merge(out.get(k), e.getValue(), key + "." + k));
            }
            return out;
        }
        if (base.isJsonArray() && value.isJsonArray()) {
            var src = base.getAsJsonArray();
            var items = value.getAsJsonArray();
            if (items.size()==0 || (key.endsWith(".value") && items.size()!=2))
                throw new IllegalArgumentException("Invalid array " + key);
            var out = new JsonArray();
            for (var item : items) {
                // Do not invent missing points by copying the first knot of the default curve.
                if (src.get(0).isJsonObject() && (!item.isJsonObject()
                        || !item.getAsJsonObject().keySet().equals(src.get(0).getAsJsonObject().keySet())))
                    throw new IllegalArgumentException("Incomplete curve entry in " + key);
                out.add(merge(src.get(0),item,key+"[]"));
            }
            String axis = key.endsWith(".damage_adjust") ? "distance" : key.startsWith("gun.recoil.") && !key.endsWith(".value") ? "time" : null;
            if (axis != null) {
                double previous = -1;
                for (var point : out) {
                    JsonElement field = point.getAsJsonObject().get(axis);
                    double current = field.getAsString().equals("infinite") ? Double.POSITIVE_INFINITY : field.getAsDouble();
                    if (current < 0 || current <= previous)
                        throw new IllegalArgumentException("Invalid " + axis + " order in " + key);
                    previous = current;
                }
            }
            return out;
        }
        if (base.isJsonPrimitive() && value.isJsonPrimitive()) {
            var a = base.getAsJsonPrimitive();
            var b = value.getAsJsonPrimitive();
            if (key.endsWith(".damage_adjust[].distance")) {
                if ((b.isString() && b.getAsString().equals("infinite"))
                        || (b.isNumber() && Float.isFinite(b.getAsFloat()))) return b;
                throw new IllegalArgumentException("Invalid damage distance");
            }
            if (a.isBoolean() && b.isBoolean() || a.isString() && b.isString() && !b.getAsString().isBlank())
                return b;
            if (a.isNumber() && b.isNumber() && Float.isFinite(b.getAsFloat())) {
                double n = b.getAsDouble();
                if (key.matches(".*[.](rpm|ammo_amount|bullet_amount|pierce|tracer_count_interval)")
                        && (n!=Math.rint(n) || n>Integer.MAX_VALUE || n<0))
                    throw new IllegalArgumentException("Invalid count " + key);
                if (key.matches(".*[.](rpm|ammo_amount|bullet_amount|life)") && n<=0
                        || key.matches(".*[.](damage|speed|time|.*_time|empty|tactical)") && n<0)
                    throw new IllegalArgumentException("Invalid value " + key);
                return b;
            }
        }
        throw new IllegalArgumentException("Invalid field " + key);
    }

    public static synchronized void apply(Path packs, Path config) {
        Path target = packs.resolve(REL);
        Path file = config.resolve("klukailive").resolve(FILE);
        if (!Files.isRegularFile(target, LinkOption.NOFOLLOW_LINKS)) return;
        try (var in = GunBalance.class.getResourceAsStream("/assets/klukailive/custom/" + REL)) {
            if (in == null) throw new IOException("Missing gun defaults");
            byte[] defaults = in.readAllBytes();
            Files.createDirectories(file.getParent());
            if (Files.notExists(file)) {
                Files.write(file,defaults,StandardOpenOption.CREATE_NEW);
                LOG.log(System.Logger.Level.INFO,"Created H416 configuration " + file);
            }
            JsonObject base = parse(defaults);
            byte[] selected = defaults;
            String source = file.toString();
            try {
                var values = merge(base,parse(Files.readAllBytes(file)),"gun").getAsJsonObject();
                if (!values.equals(base)) selected = GSON.toJson(values).getBytes(StandardCharsets.UTF_8);
            } catch (IOException | RuntimeException ex) {
                source = "built-in defaults";
                LOG.log(System.Logger.Level.ERROR, "Invalid " + file + ", using built-in defaults",ex);
            }
            if (Arrays.equals(Files.readAllBytes(target),selected)) return;
            Path tmp = Files.createTempFile(target.getParent(),"h416-", ".tmp");
            try {
                Files.write(tmp,selected);
                try { Files.move(tmp,target,ATOMIC_MOVE,REPLACE_EXISTING); }
                catch (AtomicMoveNotSupportedException ex) { Files.move(tmp,target,REPLACE_EXISTING); }
            } finally { Files.deleteIfExists(tmp); }
            LOG.log(System.Logger.Level.INFO,"Applied gun data from " + source);
        } catch (IOException | RuntimeException ex) {
            LOG.log(System.Logger.Level.ERROR,"Cannot update H416 gun data from " + file,ex);
        }
    }
}
