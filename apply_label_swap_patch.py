from pathlib import Path

p = Path("trash_detection.py")
source = p.read_text()

old = "    return {key: result[key].strip() for key in ('object', 'classification', 'reason')}"
new = """    cleaned = {key: result[key].strip() for key in ('object', 'classification', 'reason')}
    if os.environ.get('SWAP_TRASH_LABELS') == '1':
        raw = cleaned['classification']
        cleaned['classification'] = {'TRASH': 'RECYCLE', 'RECYCLE': 'TRASH'}.get(raw, raw)
        if cleaned['classification'] != raw:
            cleaned['raw_classification'] = raw
            cleaned['raw_reason'] = cleaned['reason']
            cleaned['reason'] = 'Reversed-label correction applied. Verify with known test items and local sorting rules.'
    return cleaned"""

if "SWAP_TRASH_LABELS" in source:
    print("Patch already installed.")
elif source.count(old) == 1:
    backup = p.with_name("trash_detection.py.before-label-fix")
    if not backup.exists():
        backup.write_text(source)
    updated = source.replace(old, new, 1)
    compile(updated, str(p), "exec")
    p.write_text(updated)
    print("Patch installed. Backup saved.")
else:
    raise SystemExit("Script differs. Patch not applied.")
