"""Exercise the built JAR in a temporary instance, without starting the game."""
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from rig import GUN_DEFAULTS, GUNPACK, VERSION

ROOT = Path(__file__).resolve().parent
INSTANCE = Path(sys.argv[1]) if len(sys.argv)>1 else Path(os.environ['TACZ_INSTANCE'])
LIBS = INSTANCE.resolve().parent.parent / "libraries"
JAR = ROOT / "dist" / f"Afrels-live-gunpack-{VERSION}-mc1.20.1-tacz1.2.0-hotfix.jar"
REL = 'data/klukailive/data/guns/h416_steel_data.json'
GSON = next(LIBS.rglob('gson-2.10.1.jar'))

with ZipFile(JAR) as archive:
    defaults = archive.read(GUNPACK + REL)
    assert json.loads(defaults) == json.loads(GUN_DEFAULTS.read_text('utf-8-sig'))
    assert b'MixinConfigs: klukailive.mixins.json' in archive.read('META-INF/MANIFEST.MF')
    mixin = json.loads(archive.read('klukailive.mixins.json'))
    assert 'GunPackLoaderMixin' in mixin['mixins']
    assert mixin['package'].replace('.', '/') + '/GunPackLoaderMixin.class' in archive.namelist()

with TemporaryDirectory() as folder:
    work = Path(folder)
    config = work / 'config/klukailive/h416_steel_data.json'
    extracted = work / 'tacz/klukai_h416_steel' / REL
    extracted.parent.mkdir(parents=True)
    cp = os.pathsep.join(map(str, (work, JAR, GSON)))
    (work/'Probe.java').write_text("""
        import java.nio.file.Path;
        public class Probe {
            public static void main(String[] args) {
                live.klukai.GunBalance.apply(Path.of("tacz"), Path.of("config"));
            }
        }
    """, encoding='utf8')
    subprocess.run(['javac','-proc:none','--release','17','-cp',cp,'Probe.java'],cwd=work,check=True)

    def restart(expect_error=False):
        r = subprocess.run(['java','-cp',cp,'Probe'],cwd=work,check=True,capture_output=True)
        assert (b'Invalid ' in r.stderr) == expect_error, r.stderr
        return json.loads(extracted.read_bytes())

    base = json.loads(defaults)
    extracted.write_bytes(defaults)
    assert restart() == base and config.read_bytes() == defaults
    # A partial edit keeps the other fields. Repeat a simulated TaCZ export.
    partial = b'{"rpm":812,"bullet":{"damage":11}}'
    config.write_bytes(partial)
    for i in range(2):
        extracted.write_bytes(defaults)
        actual = restart()
        assert actual['rpm']==812 and actual['bullet']['damage']==11
        assert actual['bullet']['speed']==base['bullet']['speed']
        assert config.read_bytes()==partial
    modified = json.loads(defaults)
    modified['ammo_amount'] = base['ammo_amount']+1
    modified['bullet']['extra_damage']['damage_adjust'] = [
        {'distance':25,'damage':12},{'distance':'infinite','damage':6}]
    config.write_text(json.dumps(modified),encoding='utf-8-sig')
    assert restart()==modified
    before=extracted.stat().st_mtime_ns
    assert restart()==modified and extracted.stat().st_mtime_ns==before
    for wrong in ('{"rpm":', '{"rpm":0}', '{"ammo_amount":2.5}', '{"rpm":"990"}',
                  '{"recoil":{"pitch":[{"time":0}]}}', '{"bullet":{"damag":7}}',
                  '{"bullet":{"extra_damage":{"damage_adjust":[{"distance":20,"damage":5},{"distance":10,"damage":4}]}}}'):
        config.write_text(wrong,encoding='utf8')
        assert restart(True)==base and config.read_text('utf8')==wrong
    # Exercise the existing local balance without writing to the actual instance.
    local = INSTANCE / 'config/klukailive/h416_steel_data.json'
    if not local.exists():
        local = INSTANCE / 'tacz/klukai_h416_steel' / REL
    if local.exists():
        config.write_bytes(local.read_bytes())
        data = restart()
        print("Existing configuration", data['ammo_amount'], data['rpm'], data['bullet']['damage'])
    config.unlink()
    assert restart()==base and config.read_bytes()==defaults
    print("PASS defaults, partial settings, update, no-op, invalid JSON, curves and reset")
