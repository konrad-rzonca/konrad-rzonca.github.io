"""A headless click-through of a page gate-page.py built: opens it in the installed Chrome, clicks every visible
button on it, and reports clicks that failed, console errors, horizontal overflow after any click, and each picture,
frame or video of the page that does not decode, whether or not a click showed it. Exit 1 on any finding.

    uv run --no-project --with playwright python -I .claude/scripts/gate-page-clickthrough.py <page.html>
"""
import argparse
import json
import pathlib
import sys

# Records each file a stage marks as undecoded, at any moment, so a decode that fails after a click is read too.
UNDECODED = """
window.undecoded = new Set();
new MutationObserver(function (changes) {
  changes.forEach(function (change) {
    const file = change.target.dataset && change.target.dataset.undecoded;
    if (file) window.undecoded.add(JSON.stringify([file, change.target.id]));
  });
}).observe(document, { subtree: true, attributes: true, attributeFilter: ['data-undecoded'] });
"""
# Decodes each file of the page's frames from the page's own store: a still or a tiled frame's tiles as an image, a
# video to its first frame. A tiled frame's base is a frame of its own.
DECODE_ALL = """async () => {
  const gate = JSON.parse(document.getElementById('gate').textContent);
  const store = JSON.parse(document.getElementById('frame-store').textContent);
  const extension = function (file) { return '.' + file.split('.').pop().toLowerCase(); };
  function loaded(el, ready, src) {
    return new Promise(function (resolve, reject) {
      const timer = setTimeout(function () { reject(new Error('timed out')); }, 20000);
      el.addEventListener(ready, function () { clearTimeout(timer); resolve(); }, { once: true });
      el.addEventListener('error', function () { clearTimeout(timer); reject(new Error('error')); }, { once: true });
      el.src = src;
    });
  }
  function blob(text, type) {
    const raw = atob(text), bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    return URL.createObjectURL(new Blob([bytes], { type: type }));
  }
  const failed = [];
  for (const file of new Set(gate.frames.map(function (f) { return f.file; }))) {
    const entry = store[file], type = gate.videoTypes[extension(file)];
    try {
      if (typeof entry !== 'string') {
        if (entry.tiles) await loaded(new Image(), 'load', 'data:image/webp;base64,' + entry.tiles);
      } else if (type) {
        const video = document.createElement('video');
        video.muted = true;
        video.preload = 'auto';
        await loaded(video, 'loadeddata', gate.linked ? entry : blob(entry, type));
      } else {
        await loaded(new Image(), 'load', gate.linked ? entry : 'data:image/' + extension(file).slice(1) + ';base64,' + entry);
      }
    } catch (error) {
      failed.push([file, error.message === 'timed out' ? 'timed out' : '']);
    }
  }
  return failed;
}"""


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('page', type=pathlib.Path, help='the page gate-page.py built')
    page_path = parser.parse_args().page.resolve()
    if not page_path.is_file():
        parser.error(f'{page_path} is not a file. Pass the page gate-page.py built.')
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit('Playwright is not installed. Run: uv run --no-project --with playwright python -I '
                 f'.claude/scripts/gate-page-clickthrough.py "{page_path}"')
    errors, console = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chrome', headless=True)
        page = browser.new_page(viewport={'width': 1600, 'height': 1000})
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: console.append(m.text) if m.type == 'error' else None)
        page.add_init_script(UNDECODED)
        page.goto(page_path.as_uri())
        page.wait_for_load_state('load')
        broken_query = ("() => Array.from(document.images).filter(i => i.src && i.complete && i.naturalWidth === 0"
                        " && !i.closest('.stage-host:not(.reference)'))"
                        ".map(i => (i.src.slice(0, 40) || '(no src)') + ' alt=' + i.alt + ' shown=' + (i.offsetWidth > 0))")
        broken = set(page.evaluate(broken_query))
        buttons = page.locator('button')
        count = buttons.count()
        overflow = []
        clicked = 0
        for index in range(count):
            button = buttons.nth(index)
            if not button.is_visible():
                continue
            # A click re-renders the page's buttons, so the one found can be detached as it is scrolled to: try again
            # on a fresh node before calling it an error.
            for attempt in range(2):
                try:
                    button = buttons.nth(index)
                    button.scroll_into_view_if_needed(timeout=2000)
                    button.click(timeout=2000, force=True)
                    break
                except Exception as e:  # noqa: BLE001
                    if attempt:
                        errors.append(f'button {index}: {str(e).splitlines()[0]}')
                    page.wait_for_timeout(200)
            else:
                continue
            clicked += 1
            wide = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if wide > 0:
                overflow.append((index, wide))
            broken.update(page.evaluate(broken_query))
        # One line per file. The pass over every frame comes first, so a decode the last click started has ended
        # by the time the stages' marks are read.
        undecoded = {file: reason for file, reason in page.evaluate(DECODE_ALL)}
        for file, stage in map(json.loads, page.evaluate('() => Array.from(window.undecoded)')):
            undecoded[file] = undecoded.get(file) or f'on {stage}'
        broken.update(f"could not decode {file}{f' ({how})' if how else ''}" for file, how in undecoded.items())
        browser.close()
    print(f'{clicked} of {count} buttons clicked; {len(errors)} click errors; {len(console)} console errors; {len(broken)} broken frames; {len(overflow)} overflows')
    for line in errors[:10] + console[:10] + sorted(broken)[:10] + [f'overflow after button {i}: {w} px' for i, w in overflow[:10]]:
        print(' ', line[:200])
    sys.exit(1 if errors or console or broken or overflow else 0)


if __name__ == '__main__':
    main()
