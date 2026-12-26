"""
Slice project 3MFs with the installed Bambu Studio and report what the printer would really do.

    python3 check_3mf.py part.3mf [more.3mf ...] [--detect-supports] [--as-written]

Before slicing, every setting the file does NOT register in `different_settings_to_system` is
replaced by the installed Bambu preset, because the app does that on load and the CLI does not
(see references/gotchas.md #4). `--as-written` skips that step.

Per plate it reports time, grams, slicer warnings, the features generated (supports, ironing,
brim...), the fastest travel, the layer-1 speed and the longest layer-1 jump before a wall.
A long jump is a risk to look at, not proof of a failure.
`--detect-supports` slices a second time with supports forced on and reports how much support
Bambu Studio would add. A file with supports switched off always "slices without supports", so
that second number is the one that says whether a part is support-free.

The files are never modified. This checks the file and the toolpath, not adhesion or fit.
Standard library only. Tested on macOS with Bambu Studio 2.9.2 and P2S files; elsewhere set
BAMBU_STUDIO (the executable) and BAMBU_PRESETS (the folder holding process/, filament/, machine/).
"""
import argparse, glob, json, math, os, re, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor

STUDIO = os.environ.get('BAMBU_STUDIO', '/Applications/BambuStudio.app/Contents/MacOS/BambuStudio')
PRESETS = os.environ.get('BAMBU_PRESETS', os.path.expanduser(
    '~/Library/Application Support/BambuStudio/system/BBL'))
SETTINGS, MODEL = 'Metadata/project_settings.config', 'Metadata/model_settings.config'
LONG_JUMP = 60.0      # mm of travel right before a layer-1 wall that is worth a warning
NOT_SETTINGS = {'name', 'inherits', 'from', 'type', 'setting_id', 'instantiation', 'description',
                'compatible_printers', 'include', 'version', 'filament_id', 'print_settings_id',
                'upward_compatible_machine', 'printer_settings_id', 'filament_settings_id'}


unknown = set()


def load_presets():
    found = {}
    for kind in ('process', 'filament', 'machine'):
        for f in glob.glob(os.path.join(PRESETS, kind, '**', '*.json'), recursive=True):
            with open(f, encoding='utf-8') as fh:
                d = json.load(fh)
            found[kind, d.get('name')] = d
    return found


def flatten(presets, kind, name):
    if (kind, name) not in presets:       # a custom preset, or one this Bambu Studio does not have
        if (kind, name) not in unknown:
            unknown.add((kind, name))
            print('note: no installed %s preset called "%s"; its settings are checked as written' % (kind, name))
        return {}
    d = presets[kind, name]
    out = flatten(presets, kind, d['inherits']) if d.get('inherits') else {}
    for inc in d.get('include') or []:
        out.update(flatten(presets, kind, inc))
    out.update(d)
    return out


def comparable(key, cfg):
    return key in cfg and key not in NOT_SETTINGS and 'gcode' not in key and 'variant' not in key


def same(a, b):
    try:
        return float(str(a).strip('%')) == float(str(b).strip('%'))
    except ValueError:
        return a == b


def as_app_loads_it(cfg, presets):
    """Replace unregistered settings with the installed presets. Returns {key: (file, app)}."""
    reg = [set(s.split(';')) for s in cfg['different_settings_to_system']]
    changed = {}
    for kind, name, keep in (('process', cfg['print_settings_id'], reg[0]),
                             ('machine', cfg['printer_settings_id'], reg[-1])):
        for k, new in flatten(presets, kind, name).items():
            old = cfg.get(k)
            if not comparable(k, cfg) or k in keep or 'extruder' in k or new == [] or old == []:
                continue
            if isinstance(new, list) != isinstance(old, list):
                continue
            if isinstance(new, list):
                new = (new + [new[-1]] * len(old))[:len(old)]
                if all(same(a, b) for a, b in zip(old, new)):
                    continue
            elif same(old, new):
                continue
            changed[k] = (old, new)
            cfg[k] = new
    fils = [flatten(presets, 'filament', n) for n in cfg['filament_settings_id']]
    n = len(fils)
    reg = reg[:-1] + [set()] * (n + 2 - len(reg)) + reg[-1:]      # short lists register nothing
    for k in sorted(set().union(*fils)):
        old = cfg.get(k)
        if not comparable(k, cfg) or not isinstance(old, list) or len(old) not in (n, 2 * n):
            continue
        m, new = len(old) // n, list(old)
        for i, f in enumerate(fils):
            if k not in reg[i + 1] and isinstance(f.get(k), list) and f[k]:
                for j in range(m):
                    new[i * m + j] = f[k][min(j, len(f[k]) - 1)]
        if not all(same(a, b) for a, b in zip(old, new)):
            changed[k] = (old, new)
            cfg[k] = new
    return changed


def brief(v):
    return v[0] if isinstance(v, list) and len(set(v)) == 1 else ','.join(v) if isinstance(v, list) else v


def prepare(src, dst, presets, force_supports):
    changed = {}
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as out:
        if SETTINGS not in z.namelist():
            raise ValueError('no project settings inside: this is a geometry-only 3MF')
        for name in z.namelist():
            data = z.read(name)
            if name == SETTINGS:
                cfg = json.loads(data)
                if presets:
                    changed = as_app_loads_it(cfg, presets)
                if force_supports:
                    cfg['enable_support'] = '1'
                    cfg['support_on_build_plate_only'] = '0'
                data = json.dumps(cfg).encode()
            elif name == MODEL and force_supports:      # objects can switch supports off themselves
                data = re.sub(rb'(key="enable_support" value=")0"', rb'\g<1>1"', data)
            out.writestr(name, data)
    return changed


def slice_file(path, folder):
    r = subprocess.run([STUDIO, '--slice', '0', '--outputdir', folder, '--export-3mf', 'o.gcode.3mf', path],
                       capture_output=True, text=True)
    out = os.path.join(folder, 'o.gcode.3mf')
    if not os.path.exists(out):
        raise ValueError('did not slice: ' + (r.stdout + r.stderr).strip()[-400:])
    return zipfile.ZipFile(out)


def read_gcode(text):
    """Walk the moves between the first layer marker and the end code."""
    feature, x, y, z, speed = '', 0.0, 0.0, 0.0, 0.0
    layer1 = None
    printing, travel, features = False, 0.0, set()
    top = {'travel': 0.0, 'layer1': 0.0}
    jump, support_mm = (0.0, ''), 0.0
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith('; Z_HEIGHT:'):
            z, printing = float(s.split(':')[1]), True
            layer1 = z if layer1 is None else layer1
        elif s.startswith('; MACHINE_END'):
            printing = False
        elif s.startswith('; FEATURE:'):
            feature = s[10:].strip()
            features.add(feature)
        elif s.startswith('M620 S'):      # the printer's own filament-change moves: ignore them
            feature = ''
        elif re.match(r'G[0123] ', s):
            m = {k: float(v) for k, v in re.findall(r'([XYEF])(-?\d*\.?\d+)', s.split(';')[0])}
            speed = m.get('F', speed)
            nx, ny = m.get('X', x), m.get('Y', y)
            dist = math.hypot(nx - x, ny - y)
            x, y = nx, ny
            if not printing or feature in ('', 'Custom') or not dist:
                continue
            if m.get('E', 0) > 0:
                if 'upport' in feature:
                    support_mm += m['E']
                if z <= layer1:
                    top['layer1'] = max(top['layer1'], speed / 60)
                    if 'wall' in feature.lower() and travel > jump[0]:
                        jump = (travel, feature)
                travel = 0.0
            elif 'E' not in m:
                travel += dist
                top['travel'] = max(top['travel'], speed / 60)
    grams = support_mm * math.pi * (1.75 / 2) ** 2 * 1.24 / 1000      # 1.75 mm PLA
    return features, top, jump, grams


def check(path, presets, detect):
    problems = 0
    with tempfile.TemporaryDirectory() as tmp:
        ready = os.path.join(tmp, 'in.3mf')
        changed = prepare(path, ready, presets, False)
        print(os.path.basename(path))
        if changed:
            print('  app will replace (not registered): ' + '; '.join(
                '%s %s -> %s' % (k, brief(a), brief(b)) for k, (a, b) in list(changed.items())[:12])
                + (' ... %d more' % (len(changed) - 12) if len(changed) > 12 else ''))
        wanted = {}
        jobs = [(ready, tmp)]
        if detect:
            d = os.path.join(tmp, 'sup')
            os.mkdir(d)
            forced = os.path.join(d, 'in.3mf')
            prepare(path, forced, presets, True)
            jobs.append((forced, d))
        with ThreadPoolExecutor(2) as pool:
            done = list(pool.map(lambda j: slice_file(*j), jobs))
        for z in done[1:]:
            for n in z.namelist():
                if re.fullmatch(r'Metadata/plate_\d+\.gcode', n):
                    wanted[n] = read_gcode(z.read(n).decode(errors='ignore'))[3]
            z.close()
        with done[0] as z:
            info = z.read('Metadata/slice_info.config').decode()
            for block in re.findall(r'<plate>.*?</plate>', info, re.S):
                num = re.search(r'key="index" value="(\d+)"', block).group(1)
                name = 'Metadata/plate_%s.gcode' % num
                feats, top, jump, sup = read_gcode(z.read(name).decode(errors='ignore'))
                sec = int(float(re.search(r'key="prediction" value="([\d.]+)"', block).group(1)))
                used = re.findall(r'<filament id="(\d+)".*?used_g="([\d.]+)"', block)
                print('  plate %s: %dh%02d, %s' % (num, sec // 3600, sec % 3600 // 60,
                      ', '.join('filament %s %s g' % u for u in used)))
                shown = [f for f in ('Support', 'Support interface', 'Bridge', 'Ironing', 'Brim',
                                     'Skirt', 'Prime tower') if f in feats]
                print('    generated: ' + (', '.join(shown) or 'walls and infill only'))
                print('    travel up to %.0f mm/s; layer 1 up to %.0f mm/s; longest layer-1 jump before a wall %.0f mm'
                      % (top['travel'], top['layer1'], jump[0]))
                if detect:
                    print('    supports: %.1f g now, %.1f g if Bambu Studio decides' % (sup, wanted.get(name, 0)))
                warns = re.findall(r'<warning msg="([^"]+)"', block)
                if jump[0] > LONG_JUMP:
                    warns.append('a layer-1 wall starts after a %.0f mm jump; it may not stick' % jump[0])
                for w in warns:
                    print('    WARNING: ' + w)
                problems += len(warns)
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--detect-supports', action='store_true')
    ap.add_argument('--as-written', action='store_true')
    a = ap.parse_args()
    if not os.path.exists(STUDIO):
        sys.exit('Bambu Studio not found at %s. Set BAMBU_STUDIO.' % STUDIO)
    presets = None if a.as_written else load_presets()
    if presets == {}:
        sys.exit('No presets under %s. Set BAMBU_PRESETS or use --as-written.' % PRESETS)
    failed = 0
    for f in a.files:
        try:
            check(os.path.abspath(f), presets, a.detect_supports)
        except (ValueError, KeyError, zipfile.BadZipFile) as e:
            failed += 1
            print('%s\n  FAILED: %s' % (os.path.basename(f), e))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
