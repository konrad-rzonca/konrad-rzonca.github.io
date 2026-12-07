# /// script
# dependencies = ["pillow", "numpy", "playwright"]
# ///
"""Tests gate-page.py over manifests, frames and clips it makes in a temporary folder: check() refuses
each misuse of a shot's size and focus, of a joined decision's place and of a pair; a page shown in
the installed Chrome shows each stage at the size its Size row says and flips a pair in place without
asking for a pick; and gate-page-clickthrough.py passes those pages and fails one with a frame or a
video no browser decodes.
Run: uv run .claude/scripts/test-gate-page.py

It ends 0 when every case passed, 1 when one failed, and 3 when Chrome could not start, after the
cases that need no browser ran and passed, or when every case but those with a video passed and
ffmpeg or ffprobe is not on the PATH. It never passes without the browser and the clips."""
import contextlib
import functools
import importlib.util
import io
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('gate_page', HERE / 'gate-page.py')
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

# Frames larger than the window, so a stage at full size scrolls both ways.
FRAME = (1400, 1000)
# Its middle is where a window of the test's size can center it at display scales 1 and 1.25.
FOCUS = [600, 440, 700, 500]
# A focus wider than a window fitted to the share, which still fits the page's width at display scale 1.
WIDE = [200, 400, 1100, 600]
WINDOW = {'width': 1000, 'height': 800}
# The mean difference of a channel between the screen and the file below which the screen shows the file's
# pixels. A browser that blends neighbors differs by tens on a frame of noise.
SAME = 2.0
COLD = 'Cold, under a name long enough to take the picks bar onto a second line of the window when it is picked'


def noise(path, seed, size=FRAME):
    pixels = numpy.random.default_rng(seed).integers(0, 256, (size[1], size[0], 3), dtype=numpy.uint8)
    Image.fromarray(pixels, 'RGB').save(path)


def manifest():
    """A page with a stage of two decisions, its shots, a button slider and references."""
    pricing = {o: {'changes': f'{o} changes.', 'tradeoffs': f'{o} gives up something.'} for o in ('a1', 'a2')}
    # Option Three was judged on an earlier page, so its row is the owner's verdict alone.
    pricing['a3'] = {'verdict': 'You found it too dark.'}
    return {
        'title': 'Test gate',
        'references': [{'caption': 'Before.', 'file': 'a1.png'}, {'caption': 'Small.', 'file': 'small.png'}],
        'decisions': [
            {'id': 'look', 'name': 'Which look?', 'label': 'Look', 'options': [{'id': 'a1', 'name': 'One'}, {'id': 'a2', 'name': 'Two'}, {'id': 'a3', 'name': 'Three'}],
             'axes': ['look', 'light'],
             'references': [{'caption': 'Judged before.', 'file': 'a1.png'}],
             'sliders': [{'id': 'view', 'name': 'View', 'buttons': True, 'stops': [{'id': 'v1', 'name': 'Near'}, {'id': 'v2', 'name': 'Far'}]}],
             'shots': [{'id': 'close', 'name': 'Close', 'size': 'full', 'focus': FOCUS},
                       {'id': 'wide', 'name': 'Wide', 'size': 'full', 'focus': WIDE, 'sliders': ['view']},
                       {'id': 'gap', 'name': 'Gap'},
                       {'id': 'void', 'name': 'Void'},
                       {'id': 'hall', 'name': 'Hall'},
                       {'id': 'feed', 'name': 'Feed', 'width': 300},
                       {'id': 'ringed', 'name': 'Ringed', 'marks': [[10, 10, 50, 50]]},
                       {'id': 'parts', 'name': 'Parts', 'crops': {'boxes': [[0, 0, 200, 150], [300, 300, 500, 450]] * 3, 'scale': 3}}]},
            {'id': 'light', 'name': 'Which light?', 'label': 'Light', 'stage': 'look',
             # Cold's name wraps the picks bar onto another line once it is picked.
             'options': [{'id': 'b1', 'name': 'Warm', 'group': 'Warm tones'}, {'id': 'b2', 'name': COLD, 'group': 'Cold tones'}]},
        ],
        # Light's table has five columns, and long words in two, which a phone's width cannot set side by side.
        'pricing': {'look': pricing, 'light': {'b1': {'changes': 'Warm.', 'costs': 'Incomprehensibilities cost.',
                                                      'reading': 'Incomprehensibilities read.', 'tradeoffs': 'Warm costs a long ' + 'sentence ' * 30},
                                              'b2': {'changes': 'Cold.', 'tradeoffs': 'Cold costs.'}}},
        'preselected': {'look': 'a1', 'light': 'b1'},
        # The Hall shot's frames are another size, so a switch to it changes the frame's size.
        # Option Two's Close frames have a caption several lines long.
        'frames': [{'decision': 'look', 'picks': {'look': a, 'light': b}, 'shot': s, 'file': f'{a}-hall.png' if s == 'hall' else f'{a}.png'}
                   | ({'caption': 'Two is drawn ' + 'with a long caption ' * 40} if (a, s) == ('a2', 'close') else {})
                   for a in ('a1', 'a2') for b in ('b1', 'b2') for s in ('close', 'hall', 'feed', 'ringed', 'parts')]
                  + [{'decision': 'look', 'picks': {'look': a, 'light': b}, 'shot': 'wide', 'stops': {'view': v}, 'file': f'{a}.png'}
                     for a in ('a1', 'a2') for b in ('b1', 'b2') for v in ('v1', 'v2')]
                  # No round rendered option Two on the Gap shot, which the options on each side of it hold, and
                  # option Three only on the Gap shot. No option holds the Void shot.
                  + [{'decision': 'look', 'picks': {'look': a, 'light': b}, 'shot': 'gap', 'file': f'{a}.png'} for a in ('a1', 'a3') for b in ('b1', 'b2')],
    }


FOLDER = tempfile.TemporaryDirectory()
ROOT = pathlib.Path(FOLDER.name)
noise(ROOT / 'a1.png', 1)
noise(ROOT / 'a2.png', 2)
noise(ROOT / 'a1-hall.png', 3, (1800, 1300))
noise(ROOT / 'a2-hall.png', 4, (1800, 1300))
noise(ROOT / 'small.png', 5, (300, 200))
noise(ROOT / 'a3.png', 6)
# A two-frame animated PNG of the small frame's size.
Image.fromarray(numpy.zeros((200, 300, 3), numpy.uint8)).save(
    ROOT / 'moving.png', save_all=True, append_images=[Image.fromarray(numpy.full((200, 300, 3), 255, numpy.uint8))])
# A PNG whose header says 300 by 200 and whose pixels no browser can decode.
(ROOT / 'broken.png').write_bytes((ROOT / 'small.png').read_bytes()[:33] + bytes(range(256)) * 4)
(ROOT / 'preview.html').write_text('<!doctype html><title>Preview</title>', encoding='utf-8')
FFMPEG = shutil.which('ffmpeg') and shutil.which('ffprobe')
# Clips of 20 frames at 10 fps, each frame numbered. Chrome plays H.264 and no MPEG-4 part 2.
CLIPS = {'before.mp4': ('testsrc', 'libx264'), 'after.mp4': ('testsrc2', 'libx264'), 'undecodable.mp4': ('testsrc', 'mpeg4')}
if FFMPEG:
    for name, (source, codec) in CLIPS.items():
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'{source}=size=320x240:rate=10', '-frames:v', '20',
                        '-c:v', codec, '-pix_fmt', 'yuv420p', '-bf', '0', str(ROOT / name)], check=True)


def refusal(change):
    """What check() says of the test manifest after change, or None where it passes."""
    m = manifest()
    change(m)
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            gate.check(m, ROOT)
        except SystemExit as error:
            return str(error)
    return None


def shot(m, id_):
    return next(s for s in m['decisions'][0]['shots'] if s['id'] == id_)


def pairs():
    """Three changes shown before and after: Fog with a full-size shot, a shot with a button slider and a one-sided
    shot; Words with nothing to render; and Glow, whose only shot has no name."""
    return [
        {'name': 'Fog', 'note': 'The fog lifts.',
         'sliders': [{'id': 'view', 'name': 'View', 'buttons': True, 'stops': [{'id': 'v1', 'name': 'Near'}, {'id': 'v2', 'name': 'Far'}]}],
         'shots': [{'name': 'Close', 'size': 'full', 'focus': FOCUS, 'before': 'a1.png', 'after': {'file': 'a2.png', 'caption': 'After.'}},
                   {'name': 'Views', 'sliders': ['view'], 'frames': [{'stops': {'view': 'v1'}, 'before': 'a1.png', 'after': 'a2.png'},
                                                                     {'stops': {'view': 'v2'}, 'before': 'a3.png', 'after': 'a1.png'}]},
                   {'name': 'New', 'after': 'small.png'}]},
        {'name': 'Words', 'note': 'Before: a warning. After: none.'},
        {'name': 'Glow', 'shots': [{'before': 'a3.png', 'after': 'a1.png'}]},
    ]


def pair_refusal(change):
    """What check() says of a page of pairs alone after change, or None where it passes."""
    m = {'title': 'Pairs', 'pairs': pairs()}
    change(m)
    try:
        gate.check(m, ROOT)
    except SystemExit as error:
        return str(error)
    return None


def fog(m, name=None):
    """Fog, or its shot of that name."""
    return m['pairs'][0] if name is None else next(s for s in m['pairs'][0]['shots'] if s.get('name') == name)


class PairCheck(unittest.TestCase):
    def test_passes_without_decisions(self):
        self.assertIsNone(pair_refusal(lambda m: None))

    def test_title(self):
        self.assertIn('no title', pair_refusal(lambda m: m.pop('title')))

    def test_name(self):
        self.assertIn('a pair has no name', pair_refusal(lambda m: m['pairs'][1].pop('name')))
        self.assertIn('Fog names more than one pair', pair_refusal(lambda m: m['pairs'][1].update(name='Fog')))

    def test_shot_or_note(self):
        self.assertIn('pair "Words": a pair shows the change in shots', pair_refusal(lambda m: m['pairs'][1].pop('note')))

    def test_diff(self):
        words = [{'file': 'Docs/Notes.md', 'before': 'Kept.\nAsk twice.\n', 'after': 'Kept.\nAsk once.\n'}]
        self.assertIsNone(pair_refusal(lambda m: m['pairs'][1].update(diff=words)))
        self.assertIsNone(pair_refusal(lambda m: m['pairs'][1].update(diff=words) or m['pairs'][1].pop('note')))
        self.assertIn('its diff is a list of changes', pair_refusal(lambda m: m['pairs'][1].update(diff=[{'file': 'a', 'lines': []}])))
        self.assertIn('its diff is a list of changes', pair_refusal(lambda m: m['pairs'][1].update(diff=[{'before': 'x', 'after': ''}])))
        self.assertIn('its diff of a changes nothing', pair_refusal(lambda m: m['pairs'][1].update(diff=[{'file': 'a', 'before': 'x\r\n', 'after': 'x\n'}])))

    def test_unknown_key(self):
        self.assertIn('pair shot: id', pair_refusal(lambda m: fog(m, 'Close').update(id='close')))
        self.assertIn('side: name', pair_refusal(lambda m: fog(m, 'Close')['after'].update(name='After')))

    def test_shot_names(self):
        self.assertIn('each of its shots has a name', pair_refusal(lambda m: fog(m, 'New').pop('name')))
        self.assertIn('New names more than one shot', pair_refusal(lambda m: fog(m, 'Close').update(name='New')))

    def test_forms(self):
        self.assertIn('pair "Fog": shot "Views" answers sliders, so it gives frames',
                      pair_refusal(lambda m: fog(m, 'Views').update(before='a1.png')))
        self.assertIn('pair "Fog": shot "Close" gives before, after or both',
                      pair_refusal(lambda m: fog(m, 'Close').update(frames=[])))
        self.assertIn('the same sides', pair_refusal(lambda m: fog(m, 'Views')['frames'][1].pop('before')))
        self.assertIn("shot \"Close\"'s after is a file", pair_refusal(lambda m: fog(m, 'Close').update(after={'caption': 'x'})))
        self.assertIn('two entries of its frames give the stops',
                      pair_refusal(lambda m: fog(m, 'Views')['frames'][1]['stops'].update(view='v1')))

    def test_shapes(self):
        def no_side(m):
            for key in ('before', 'after'):
                fog(m, 'Views')['frames'][0].pop(key)
        self.assertIn('pairs is a list', pair_refusal(lambda m: m.update(pairs={'name': 'Fog'})))
        self.assertIn('its shots are a list of objects', pair_refusal(lambda m: fog(m).update(shots=['a1.png'])))
        self.assertIn('its note is a paragraph', pair_refusal(lambda m: fog(m).update(note=['The fog lifts.'])))
        self.assertIn('a pair with no shots has no sliders', pair_refusal(lambda m: fog(m).pop('shots')))
        self.assertIn('each an object', pair_refusal(lambda m: fog(m, 'Views').update(frames=['a1.png'])))
        self.assertIn('an entry of its frames gives before, after or both', pair_refusal(no_side))
        self.assertIn('no picks for previews to show', pair_refusal(lambda m: m.update(previews=[{'name': 'Store', 'file': 'preview.html'}])))
        self.assertIn('its sliders are a list of objects', pair_refusal(lambda m: fog(m).update(sliders='view')))
        self.assertIn("a shot's sliders are a list of the ids", pair_refusal(lambda m: fog(m, 'Views').update(sliders='view')))

    def test_one_sided_entries_differ(self):
        def one_sided(m):
            for entry in fog(m, 'Views')['frames']:
                entry.pop('before')
            fog(m, 'Views')['frames'][1]['stops']['view'] = 'v1'
        self.assertIn('two entries of its frames give the stops', pair_refusal(one_sided))

    def test_side_is_the_pages(self):
        def take(m):
            fog(m)['sliders'][0]['id'] = 'side'
            fog(m, 'Views')['sliders'] = ['side']
            for entry in fog(m, 'Views')['frames']:
                entry['stops'] = {'side': entry['stops']['view']}
        self.assertIn("the slider id side is the page's own", pair_refusal(take))
        self.assertIn("the slider id side is the page's own", pair_refusal(lambda m: fog(m, 'Views')['sliders'].append('side')))
        self.assertIn("the slider id side is the page's own", pair_refusal(lambda m: fog(m, 'Views')['frames'][0]['stops'].update(side='after')))

    def test_sides_one_size(self):
        message = pair_refusal(lambda m: m['pairs'][2]['shots'][0].update(before='small.png'))
        self.assertIn('pair "Glow": its shot: Before small.png is 300x200 and After a1.png is 1400x1000', message)

    def test_animated_side(self):
        self.assertIn('pair "Glow": its shot: moving.png is an animated picture, which holds still',
                      pair_refusal(lambda m: m['pairs'][2]['shots'][0].update(before='moving.png', after='small.png')))
        # One side alone, with no slider, plays.
        self.assertIsNone(pair_refusal(lambda m: fog(m, 'New').update(after='moving.png')))

    def test_shot_and_frame_checks_are_a_decisions(self):
        self.assertIn('pair "Fog": shot "Close"\'s size', pair_refusal(lambda m: fog(m, 'Close').update(width=300)))
        self.assertIn("pair \"Glow\": its shot's marks", pair_refusal(lambda m: m['pairs'][2]['shots'][0].update(marks=[1])))
        self.assertIn('reaches past', pair_refusal(lambda m: fog(m, 'Close')['after'].update(focus=[0, 0, FRAME[0] + 1, 10])))
        self.assertIn('one stop per slider', pair_refusal(lambda m: fog(m, 'Views')['frames'][0].update(stops={})))
        self.assertIn('answers slider hour', pair_refusal(lambda m: fog(m, 'Views').update(sliders=['hour'])))

    def test_no_decision_names_a_pair(self):
        def join(m):
            m.update(manifest())
            m['pairs'] = pairs()
            m['decisions'][1]['stage'] = 'pair-1'
        self.assertIn('its stage names no decision', pair_refusal(join))

    def test_builds_pairs_alone(self):
        path = ROOT / 'pairs-alone.json'
        path.write_text(json.dumps({'title': 'Pairs', 'pairs': pairs()}), encoding='utf-8')
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            gate.build(path, ROOT / 'pairs-alone.html')
        self.assertIn('0 decisions, 3 pairs,', printed.getvalue())
        text = (ROOT / 'pairs-alone.html').read_text(encoding='utf-8')
        self.assertIn('<div class="picks" hidden>', text)
        self.assertNotIn('href="#pairs"', text)

    def test_draws_a_diff(self):
        # Twenty lines before the change, of which the hunk shows the last three it keeps around it.
        far = ''.join(f'Line {n}.\n' for n in range(1, 21))
        m = {'title': 'Diff', 'decisions': [{'id': 'cut', 'name': 'Cut it?', 'options': [{'id': 'yes', 'name': 'Yes'}],
                                             'diff': [{'file': 'AGENTS.md', 'before': far + 'Kept <line>.\nAsk twice.\n',
                                                       'after': far + 'Kept <line>.\nAsk once.\n'},
                                                      {'file': 'Old.md', 'before': ''.join(f'{n}\n' for n in range(45)), 'after': ''}]}],
             'pricing': {'cut': {'yes': {'changes': 'Cuts.', 'tradeoffs': 'None.'}}}, 'preselected': {'cut': 'yes'}, 'frames': []}
        path = ROOT / 'diff.json'
        path.write_text(json.dumps(m), encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            gate.build(path, ROOT / 'diff.html')
        text = (ROOT / 'diff.html').read_text(encoding='utf-8')
        self.assertIn('<div class="diff-file">AGENTS.md</div>', text)
        self.assertIn('<span class="gap">line 19</span>', text)
        self.assertNotIn('Line 18.', text)
        self.assertIn('<span class="same"> Kept &lt;line&gt;.</span>', text)
        self.assertIn('<span class="del">-Ask <mark>twice</mark>.</span>', text)
        self.assertIn('<span class="add">+Ask <mark>once</mark>.</span>', text)
        self.assertIn('<div class="diff-file">Old.md (deleted)</div>', text)
        self.assertIn('<span class="gap">…5 more lines</span>', text)

    @unittest.skipUnless(FFMPEG, 'ffmpeg is not on the PATH')
    def test_videos(self):
        clip_shot = {'before': 'before.mp4', 'after': 'after.mp4'}
        self.assertIsNone(pair_refusal(lambda m: m['pairs'][2]['shots'][0].update(clip_shot)))
        self.assertIn('pair "Glow": its shot: Before before.mp4 is a video and After small.png is a still',
                      pair_refusal(lambda m: m['pairs'][2]['shots'][0].update(before='before.mp4', after='small.png')))

    @unittest.skipUnless(FFMPEG, 'ffmpeg is not on the PATH')
    def test_decision_video_takes_button_sliders(self):
        def videos(buttons):
            def change(m):
                look = m['decisions'][0]
                look['sliders'][0]['buttons'] = buttons
                look['shots'].append({'id': 'clip', 'name': 'Clip', 'sliders': ['view']})
                m['frames'] += [{'decision': 'look', 'picks': {'look': a, 'light': b}, 'shot': 'clip', 'stops': {'view': v},
                                 'file': 'before.mp4' if v == 'v1' else 'after.mp4'}
                                for a in ('a1', 'a2') for b in ('b1', 'b2') for v in ('v1', 'v2')]
            return change
        self.assertIsNone(refusal(videos(True)))
        self.assertIn('no crops, marks or range sliders', refusal(videos(False)))


class StillSize(unittest.TestCase):
    def test_every_still_type(self):
        """size() reads each still type's header, a JPEG's start of frame after its other segments."""
        kinds = {'png': {}, 'gif': {}, 'jpg': {'exif': b'Exif\0\0' + bytes(600)},
                 'progressive.jpg': {'progressive': True}, 'lossy.webp': {'quality': 80},
                 'lossless.webp': {'lossless': True}, 'alpha.webp': {'quality': 80}}
        with tempfile.TemporaryDirectory() as folder:
            for kind, options in kinds.items():
                with self.subTest(kind):
                    path = pathlib.Path(folder) / f'frame.{kind}'
                    picture = Image.new('RGBA' if kind == 'alpha.webp' else 'RGB', (321, 123), (10, 20, 30, 128))
                    picture.save(path, **options)
                    self.assertEqual(gate.size(path), (321, 123))


class Check(unittest.TestCase):
    def test_passes(self):
        self.assertIsNone(refusal(lambda m: None))

    def test_unknown_key_lists_keys(self):
        self.assertIn('A shot takes crops, focus,', refusal(lambda m: shot(m, 'hall').update(zoom=2)))

    def test_size_is_full(self):
        self.assertIn('size', refusal(lambda m: shot(m, 'hall').update(size='whole')))

    def test_size_with_width(self):
        self.assertIn('size', refusal(lambda m: shot(m, 'feed').update(size='full')))

    def test_size_with_crops(self):
        self.assertIn('size', refusal(lambda m: shot(m, 'hall').update(size='full', crops={'boxes': [[0, 0, 10, 10]]})))

    def test_focus_is_box(self):
        self.assertIn('focus', refusal(lambda m: shot(m, 'hall').update(focus=[0.5, 0.5])))

    def test_focus_with_crops(self):
        self.assertIn('focus', refusal(lambda m: shot(m, 'hall').update(focus=FOCUS, crops={'boxes': [[0, 0, 10, 10]]})))

    def test_focus_inside_frame(self):
        self.assertIn('reaches past', refusal(lambda m: shot(m, 'ringed').update(focus=[0, 0, FRAME[0] + 1, 10])))

    def test_frame_focus(self):
        self.assertIsNone(refusal(lambda m: m['frames'][0].update(focus=[0, 0, 10, 10])))
        self.assertIn('focus', refusal(lambda m: m['frames'][0].update(focus='middle')))

    def test_verdict_stands_alone(self):
        self.assertIn('stands alone', refusal(lambda m: m['pricing']['look']['a3'].update(changes='Three changes.')))
        self.assertIn('line of text', refusal(lambda m: m['pricing']['look']['a3'].update(verdict='')))

    def test_joined_decision_follows_its_stage(self):
        def move(m):
            m['decisions'].insert(0, m['decisions'].pop())
        self.assertIn('listed right after', refusal(move))

    def test_builds_embedded(self):
        path = ROOT / 'embedded.json'
        path.write_text(json.dumps(manifest()), encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            gate.build(path, ROOT / 'embedded.html')
        text = (ROOT / 'embedded.html').read_text(encoding='utf-8')
        self.assertIn('name="viewport"', text)
        # The joined decision's section is above the stage, so nothing a pick needs is below the picture.
        self.assertLess(text.index('Which light?</h2>'), text.index('id="stage-look"'))
        # A decision's references follow its stage, which they are read against.
        self.assertLess(text.index('id="stage-look"'), text.index('Judged before.'))
        self.assertNotIn('id="picks-recommended" hidden', text)

    def test_no_recommendation_no_pick_recommended(self):
        m = manifest()
        m['recommended'] = {}
        path = ROOT / 'unrecommended.json'
        path.write_text(json.dumps(m), encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            gate.build(path, ROOT / 'unrecommended.html')
        self.assertIn('id="picks-recommended" hidden', (ROOT / 'unrecommended.html').read_text(encoding='utf-8'))


PAGE = ROOT / 'page.html'
(ROOT / 'page.json').write_text(json.dumps(manifest()), encoding='utf-8')
with contextlib.redirect_stdout(io.StringIO()):
    gate.build(ROOT / 'page.json', PAGE, linked=True)
# The light changes the look only under option One, which the page opens on, and Two is recommended.
WHEN = ROOT / 'when.html'
when = manifest()
when['decisions'][1]['when'] = {'look': ['a1']}
when['recommended'] = {'look': 'a2', 'light': 'b1'}
(ROOT / 'when.json').write_text(json.dumps(when), encoding='utf-8')
with contextlib.redirect_stdout(io.StringIO()):
    gate.build(ROOT / 'when.json', WHEN, linked=True)

STATE = """() => {
  const host = document.getElementById('stage-look'), stage = host.querySelector('.stage');
  const el = Array.prototype.find.call(stage.children, function (c) { return c.style.display !== 'none'; });
  const box = el.getBoundingClientRect(), frame = stage.getBoundingClientRect();
  const across = el.naturalWidth || el.width, k = box.width / across;
  return { scale: box.width * devicePixelRatio / across, width: box.width, left: stage.scrollLeft, top: stage.scrollTop,
           center: [(stage.scrollLeft + stage.clientWidth / 2 - parseFloat(el.style.marginLeft || 0)) / k,
                    (stage.scrollTop + stage.clientHeight / 2 - parseFloat(el.style.marginTop || 0)) / k],
           inner: [frame.left + stage.clientLeft, frame.top + stage.clientTop, stage.clientWidth, stage.clientHeight],
           unnamed: host.querySelector('.size-row .scale').classList.contains('unnamed'),
           text: host.querySelector('.size-row .scale').textContent,
           sizes: Array.prototype.map.call(host.querySelectorAll('.sizes button'), function (b) { return b.textContent + (b.classList.contains('on') ? '*' : ''); }),
           rows: Array.prototype.map.call(host.querySelectorAll('.row .label'), function (l) { return l.textContent; }),
           tradeoffs: Array.prototype.map.call(host.querySelectorAll('.tradeoffs'), function (t) { const on = t.querySelector('.on'); return [on ? on.textContent : '', t.offsetHeight]; }),
           src: el.tagName === 'IMG' ? el.currentSrc : el.dataset.file || '' };
}"""


BAR = "() => document.getElementById('picks-text').textContent"
UNPICKED = "() => document.querySelector('#stage-look .unpicked > :first-child').textContent"


class Browser(unittest.TestCase):
    """The page in Chrome at a display scale of 1, as most of the owner's checks run."""
    scale = 1

    def setUp(self):
        self.page = BROWSER.new_page(viewport=WINDOW, device_scale_factor=self.scale)
        self.page.goto(PAGE.as_uri())
        self.page.wait_for_function("() => document.querySelector('#stage-look .sizes button.on')")
        self.page.wait_for_timeout(100)

    def tearDown(self):
        self.page.close()

    def state(self):
        return self.page.evaluate(STATE)

    def press(self, text):
        self.page.locator('#stage-look button', has_text=text).first.click()
        self.page.wait_for_timeout(100)

    def screen_matches_file(self, file):
        """Whether a square in the stage's window shows the file's pixels, one for one."""
        self.page.locator('#stage-look .stage').scroll_into_view_if_needed()
        state = self.state()
        shot = numpy.asarray(Image.open(io.BytesIO(self.page.screenshot(scale='device'))).convert('RGB')).astype(numpy.int16)
        x0, y0 = round((state['inner'][0] + 20) * self.scale), round((state['inner'][1] + 20) * self.scale)
        seen = shot[y0:y0 + 120, x0:x0 + 120]
        frame = numpy.asarray(Image.open(ROOT / file).convert('RGB')).astype(numpy.int16)
        left, top = round(state['left'] * self.scale + 20 * self.scale), round(state['top'] * self.scale + 20 * self.scale)
        best = min(numpy.abs(frame[y:y + 120, x:x + 120] - seen).mean()
                   for x in range(left - 4, left + 5) for y in range(top - 4, top + 5))
        return best < SAME, best

    def test_opens_on_the_whole_frame(self):
        self.assertEqual(self.state()['sizes'][0], 'Whole frame*')
        self.press('Hall')
        self.press('Full size')
        self.press('Close')
        self.assertEqual(self.state()['sizes'][0], 'Whole frame*')

    def test_full_size_opens_on_focus(self):
        self.press('Full size')
        state = self.state()
        self.assertAlmostEqual(state['scale'], 1, places=2)
        self.assertTrue(state['text'].startswith('Full size'), state['text'])
        self.assertIn('Full size*', state['sizes'])
        self.assertLess(abs(state['center'][0] - 650), 2, state)
        self.assertLess(abs(state['center'][1] - 470), 2, state)
        matches, by = self.screen_matches_file('a1.png')
        self.assertTrue(matches, f'the screen differs from the file by {by:.2f} a channel')

    def test_option_keeps_pixels(self):
        self.press('Full size')
        self.page.mouse.move(*[v + 100 for v in self.state()['inner'][:2]])
        self.page.mouse.down()
        self.page.mouse.move(self.state()['inner'][0] + 40, self.state()['inner'][1] + 60, steps=4)
        self.page.mouse.up()
        before = self.state()
        self.press('Two')
        self.page.wait_for_function("() => document.querySelector('#stage-look img').currentSrc.endsWith('a2.png')")
        self.page.wait_for_timeout(100)
        after = self.state()
        self.assertEqual((before['left'], before['top']), (after['left'], after['top']))
        self.assertIn('Look: Two, trade-offs: a2 gives up something.', [t[0] for t in after['tradeoffs']])

    def test_drag_moves(self):
        self.press('Full size')
        before = self.state()
        inner = before['inner']
        self.page.mouse.move(inner[0] + 200, inner[1] + 200)
        self.page.mouse.down()
        self.page.mouse.move(inner[0] + 100, inner[1] + 150, steps=4)
        self.page.mouse.up()
        after = self.state()
        self.assertAlmostEqual(after['left'] - before['left'], 100, delta=1)
        self.assertAlmostEqual(after['top'] - before['top'], 50, delta=1)
        # A press of the size shown goes back to the focus.
        self.press('Full size')
        self.assertLess(abs(self.state()['center'][0] - 650), 2)

    def test_new_frame_opens_on_its_middle(self):
        # Hall states no focus, so Full size shows the middle of its frame.
        self.press('Hall')
        self.page.wait_for_function("() => document.querySelector('#stage-look img').naturalWidth === 1800")
        self.press('Full size')
        state = self.state()
        self.assertAlmostEqual(state['scale'], 1, places=2)
        self.assertLess(abs(state['center'][0] - 900), 2, state)
        self.assertLess(abs(state['center'][1] - 650), 2, state)

    def scroll_to_stage(self, above=100):
        self.page.evaluate("above => { document.body.style.paddingBottom = '3000px'; "
                           "scrollTo(0, document.querySelector('#stage-look .stage').getBoundingClientRect().top + scrollY - above); }", above)
        self.page.wait_for_timeout(100)

    def point_at_stage(self):
        inner = self.state()['inner']
        self.page.mouse.move(inner[0] + 60, inner[1] + 60)
        self.page.mouse.move(inner[0] + 50, inner[1] + 50)

    def notch(self, up):
        """Turns the wheel a notch, and says whether the page scrolled."""
        before = self.page.evaluate('scrollY')
        self.page.mouse.wheel(0, -100 if up else 100)
        self.page.wait_for_timeout(150)
        return self.page.evaluate('scrollY') != before

    def test_wheel_scrolls_page_under_a_still_pointer(self):
        # The pointer rests above the stage, and the page scrolls the stage under it.
        self.scroll_to_stage(400)
        inner = self.state()['inner']
        self.page.mouse.move(inner[0] + 50, inner[1] - 150)
        self.page.evaluate('scrollBy(0, 250)')
        self.page.wait_for_timeout(100)
        scale = self.state()['scale']
        self.assertTrue(self.notch(up=False))
        self.assertTrue(self.notch(up=True))
        self.assertAlmostEqual(self.state()['scale'], scale, places=3)

    def test_wheel_zooms_in_steps(self):
        self.scroll_to_stage()
        whole = self.state()
        self.point_at_stage()
        # Up from the whole frame, to the next quarter of full size, which no Size button names.
        self.assertFalse(self.notch(up=True))
        quarter = self.state()
        self.assertAlmostEqual(quarter['scale'], (int(whole['scale'] * 4) + 1) / 4, places=2)
        self.assertEqual(quarter['inner'][2:], whole['inner'][2:])
        self.assertTrue(quarter['unnamed'], quarter)
        while self.state()['scale'] < 0.995:
            self.notch(up=True)
        self.assertAlmostEqual(self.state()['scale'], 1, places=2)
        self.assertIn('Full size*', self.state()['sizes'])
        # Up from full size, to whole numbers only.
        self.notch(up=True)
        self.assertAlmostEqual(self.state()['scale'], 2, places=2)
        self.assertFalse(self.state()['unnamed'])
        # Escape acts on the stage the wheel zoomed.
        self.page.keyboard.press('Escape')
        self.assertEqual(self.state()['sizes'][0], 'Whole frame*')

    def test_ctrl_and_a_notch_zoom_the_browser(self):
        self.scroll_to_stage()
        self.point_at_stage()
        scale = self.state()['scale']
        self.page.keyboard.down('Control')
        self.page.mouse.wheel(0, -100)
        self.page.keyboard.up('Control')
        self.page.wait_for_timeout(150)
        self.assertAlmostEqual(self.state()['scale'], scale, places=3)

    def test_pinch(self):
        self.scroll_to_stage()
        inner = self.state()['inner']
        pinch = ("delta => { const el = document.querySelector('#stage-look img'); el.dispatchEvent(new WheelEvent('wheel', "
                 "{ ctrlKey: true, deltaY: delta, clientX: %d, clientY: %d, bubbles: true, cancelable: true })); }"
                 % (inner[0] + 50, inner[1] + 50))
        # A constructed event has no wheelDeltaY, as a pinch's, so it zooms by its amount: below full size to any
        # scale, in amber, and above it to whole numbers only.
        self.page.evaluate(pinch, -10)
        small = self.state()
        self.assertTrue(0 < small['scale'] < 1 and small['unnamed'], small)
        for _ in range(12):
            self.page.evaluate(pinch, -10)
        big = self.state()
        self.assertGreater(big['scale'], 1)
        self.assertAlmostEqual(big['scale'], round(big['scale']), places=2)

    def test_wheel_down_at_the_whole_frame(self):
        self.press('Full size')
        self.scroll_to_stage()
        self.point_at_stage()
        # A stage that has the wheel keeps it: down to the whole frame, and then nothing, however long after.
        for _ in range(8):
            self.assertFalse(self.notch(up=False))
        self.assertEqual(self.state()['sizes'][0], 'Whole frame*')
        self.page.wait_for_timeout(500)
        self.assertFalse(self.notch(up=False))
        self.assertEqual(self.state()['sizes'][0], 'Whole frame*')

    def test_sizes(self):
        self.press('Hall')
        whole = self.state()
        self.assertLess(whole['scale'], 1)
        self.assertEqual(whole['sizes'], ['Whole frame*', 'Full size', 'Enlarged'])
        self.assertEqual(whole['text'].split('%')[0], str(round(whole['scale'] * 100)))
        # A click on a spot of the whole frame goes to full size there, and Escape back.
        inner = whole['inner']
        self.page.mouse.click(inner[0] + 30, inner[1] + 30)
        self.assertAlmostEqual(self.state()['scale'], 1, places=2)
        self.page.keyboard.press('Escape')
        self.assertEqual(self.state()['sizes'][0], 'Whole frame*')
        self.press('Enlarged')
        self.assertAlmostEqual(self.state()['scale'], gate.ENLARGED, places=2)
        self.assertIn('400% of full size', self.state()['text'])
        # A shot with a width opens at it.
        self.press('Feed')
        feed = self.state()
        self.assertAlmostEqual(feed['width'], 300, places=0)
        self.assertTrue(feed['text'].startswith('Shown 300 pixels wide'), feed['text'])
        # Crops open at their scale in screen pixels, however tall their stack is.
        self.press('Parts')
        self.assertAlmostEqual(self.page.evaluate("() => document.querySelector('#stage-look canvas').getBoundingClientRect().width"),
                               200 * 3 / self.scale, delta=0.5)
        self.assertIn('300% of full size', self.state()['text'])

    def test_rows_and_tradeoffs(self):
        state = self.state()
        labels = [r for r in state['rows'] if r in ('Look', 'Light', 'Shot', 'View', 'Size')]
        self.assertEqual(labels, ['Look', 'Light', 'Shot', 'View', 'Size'])
        # The Size row is the stage's last row, directly above its window.
        self.assertTrue(self.page.evaluate("() => document.querySelector('#stage-look .stage').previousElementSibling.classList.contains('size-row')"))
        heights = [t[1] for t in state['tradeoffs']]
        self.press('Cold')
        self.assertEqual([t[1] for t in self.state()['tradeoffs']], heights)

    def test_verdict_row(self):
        # A verdict is one cell across the row's columns, and the line under the stage when its option is shown.
        cells = self.page.evaluate("() => Array.from(document.querySelector('table.options').rows)"
                                   ".filter(r => r.cells[0].textContent.startsWith('Three'))"
                                   ".map(r => Array.from(r.cells).slice(1).map(c => [c.colSpan, c.textContent]))")
        self.assertEqual(cells, [[[2, 'You found it too dark.']]])
        self.press('Gap')
        self.press('Three')
        self.assertIn('Look: Three, verdict: You found it too dark.', [t[0] for t in self.state()['tradeoffs']])

    def test_canvas_names_its_file(self):
        # A shot with crops draws its frame on a canvas, which names the file it draws for a check.
        self.press('Parts')
        self.press('Two')
        self.page.wait_for_function("() => document.querySelector('#stage-look canvas').dataset.file === 'a2.png'")
        self.assertEqual(self.state()['src'], 'a2.png')

    def test_window_keeps_its_size(self):
        self.press('Hall')
        whole = self.state()
        # The window is the whole frame fitted to the share of the browser window's height, with no strip beside it.
        self.assertAlmostEqual(whole['inner'][3], gate.SHARE * WINDOW['height'], delta=1)
        self.assertAlmostEqual(whole['inner'][2], gate.SHARE * WINDOW['height'] * 1800 / 1300, delta=1)
        self.assertAlmostEqual(whole['width'], whole['inner'][2], delta=1)
        below = "() => document.querySelector('#stage-look .caption').getBoundingClientRect().top"
        top = self.page.evaluate(below)
        for press in ('Full size', 'Enlarged', 'Two', 'Cold'):
            self.press(press)
            self.assertEqual(self.state()['inner'][2:], whole['inner'][2:], press)
            self.assertEqual(self.page.evaluate(below), top, press)

    def test_caption_keeps_its_height(self):
        under = "() => document.querySelector('#stage-look .tradeoffs').getBoundingClientRect().top + scrollY"
        top = self.page.evaluate(under)
        self.press('Two')
        self.assertTrue(self.page.evaluate("() => document.querySelector('#stage-look .caption').textContent").startswith('Two is drawn'))
        self.assertEqual(self.page.evaluate(under), top)

    def test_pick_is_the_owners_once_clicked(self):
        # The stage shows the preselected One, but no button looks picked until the owner clicks one.
        button = "() => { const b = document.querySelector('#stage-look button[data-option=\"a1\"]'); return [b.classList.contains('on'), b.getAttribute('aria-pressed')]; }"
        self.assertEqual(self.page.evaluate("() => document.querySelectorAll('button[data-option].on').length"), 0)
        self.assertEqual(self.page.evaluate(button), [False, 'false'])
        self.assertEqual(self.page.evaluate(BAR), 'Look: not judged; Light: not judged')
        self.assertEqual(self.page.evaluate(UNPICKED), 'Not judged yet. Showing Look: One (recommended); Light: Warm (recommended). Click an option to pick it.')
        self.press('One')
        self.assertEqual(self.page.evaluate(button), [True, 'true'])
        self.assertEqual(self.page.evaluate(BAR), 'Look: One; Light: not judged')
        self.assertEqual(self.page.evaluate(UNPICKED), 'Not judged yet. Showing Light: Warm (recommended). Click an option to pick it.')

    def test_pick_recommended_keeps_the_owners_picks(self):
        window = "() => document.querySelector('#stage-look .stage').getBoundingClientRect().top + scrollY"
        self.press('Two')
        top = self.page.evaluate(window)
        self.page.click('#picks-recommended')
        self.page.wait_for_timeout(100)
        self.assertEqual(self.page.evaluate(BAR), 'Look: Two; Light: Warm')
        self.assertEqual(self.page.evaluate(UNPICKED), '')
        self.assertTrue(self.page.evaluate("() => document.getElementById('picks-recommended').disabled"))
        # The emptied line keeps its height, so the window stays where it was.
        self.assertEqual(self.page.evaluate(window), top)

    def test_pick_recommended_skips_what_does_not_apply(self):
        self.page.goto(WHEN.as_uri())
        self.page.wait_for_function("() => document.querySelector('#stage-look .sizes button.on')")
        self.page.click('#picks-recommended')
        self.page.wait_for_timeout(100)
        self.assertEqual(self.page.evaluate(BAR), 'Look: Two; Light: does not apply')
        self.assertEqual(self.page.evaluate(UNPICKED), '')
        self.press('One')
        self.assertEqual(self.page.evaluate(BAR), 'Look: One; Light: not judged')
        self.assertEqual(self.page.evaluate(UNPICKED), 'Not judged yet. Showing Light: Warm (recommended). Click an option to pick it.')

    def test_picks_bar_keeps_its_height(self):
        self.press('Full size')
        bar = "() => document.querySelector('.picks').offsetHeight"
        height, before = self.page.evaluate(bar), self.state()
        self.press('Cold')
        self.assertTrue(self.page.evaluate("() => document.getElementById('picks-text').textContent").endswith(COLD))
        after = self.state()
        self.assertEqual(self.page.evaluate(bar), height)
        self.assertEqual((after['inner'][2:], after['left'], after['top']), (before['inner'][2:], before['left'], before['top']))

    def test_gap_shows_the_option_before_and_keeps_the_window(self):
        self.press('Gap')
        before = self.state()['inner'][2:]
        self.press('Two')
        shown = self.page.evaluate("() => { const c = document.querySelector('#stage-look .caption'); return [c.textContent, c.className]; }")
        self.assertTrue(shown[0].startswith('No round rendered Look: Two'), shown[0])
        self.assertIn('Showing the nearest rendered frame: Look: One', shown[0])
        self.assertIn('nearest', shown[1])
        after = self.state()
        self.assertTrue(after['src'].endswith('a1.png'), after['src'])
        self.assertEqual(after['inner'][2:], before)
        self.press('Three')
        self.assertTrue(self.state()['src'].endswith('a3.png'))
        self.assertEqual(self.page.evaluate("() => document.querySelector('#stage-look .caption').textContent"), '')

    def test_shot_no_option_holds(self):
        self.press('Void')
        self.assertEqual(self.page.evaluate("() => document.querySelector('#stage-look .caption').textContent"),
                         'No round rendered this option on this shot.')

    def test_zoom_in_a_wide_window_centers(self):
        # The Wide shot's window holds its focus, so it can be wider than the frame a notch above the whole frame.
        self.press('Wide')
        self.scroll_to_stage()
        self.point_at_stage()
        self.notch(up=True)
        state = self.state()
        frame = self.page.evaluate("() => { const r = Array.prototype.find.call(document.querySelector('#stage-look .stage').children, "
                                   "function (c) { return c.style.display !== 'none'; }).getBoundingClientRect(); return [r.left, r.right]; }")
        self.assertLess(state['scale'], 1)
        left, right = frame[0] - state['inner'][0], state['inner'][0] + state['inner'][2] - frame[1]
        # At display scale 1 the frame is narrower than its window and has even margins. At 1.25 it is wider and
        # leaves no strip.
        if self.scale == 1:
            self.assertGreater(left, 1)
            self.assertAlmostEqual(left, right, delta=1)
        else:
            self.assertLessEqual(max(left, right), 0)

    def test_wide_focus_in_view(self):
        self.press('Wide')
        self.press('Full size')
        state = self.state()
        k = state['width'] / FRAME[0]
        self.assertAlmostEqual(state['scale'], 1, places=2)
        self.assertLessEqual(state['left'], WIDE[0] * k + 1)
        self.assertGreaterEqual(state['left'] + state['inner'][2], WIDE[2] * k - 1)

    def test_reference_has_size_row(self):
        text = self.page.evaluate("() => document.querySelector('.stage-host.reference .scale').textContent")
        self.assertIn('% of full size', text)

    def test_pictures_load(self):
        self.assertTrue(self.page.evaluate("() => Array.prototype.every.call(document.images, function (i) { return !i.src || i.naturalWidth > 0; })"))


class Scaled(Browser):
    """The page at a display scale of 125%, where a frame drawn with blending would differ from its file."""
    scale = 1.25

    def test_small_frame_whole_at_full_size(self):
        # A whole frame is no larger than full size, so a small one shows its own pixels, not blended at 125%.
        host = "document.querySelectorAll('.stage-host.reference')[1]"
        self.assertEqual(self.page.evaluate(f"() => getComputedStyle({host}.querySelector('img')).imageRendering"), 'pixelated')
        self.assertTrue(self.page.evaluate(f"() => {host}.querySelector('.scale').textContent").startswith('Full size'))

    def test_full_size_shows_file(self):
        self.press('Full size')
        matches, by = self.screen_matches_file('a1.png')
        self.assertTrue(matches, f'the screen differs from the file by {by:.2f} a channel')

    def test_scrolls_only_over_the_frame(self):
        # A frame is laid out larger than it is drawn, and the window scrolls only as far as the frame drawn.
        extent = ("() => { const s = document.querySelector('#stage-look .stage'), b = s.querySelector('img').getBoundingClientRect();"
                  " return [s.scrollWidth - Math.max(b.width, s.clientWidth), s.scrollHeight - Math.max(b.height, s.clientHeight)]; }")
        for size in ('Whole frame', 'Full size'):
            self.press(size)
            self.assertTrue(all(abs(d) <= 1 for d in self.page.evaluate(extent)), (size, self.page.evaluate(extent)))


# Where the stage's window and its frame are on the screen, in device pixels, below the picks bar.
DRAWN = """() => {
  const stage = document.querySelector('#stage-look .stage'), r = devicePixelRatio;
  const el = Array.prototype.find.call(stage.children, function (c) { return c.style.display !== 'none'; });
  const s = stage.getBoundingClientRect(), f = el.getBoundingClientRect(), bar = document.querySelector('.picks').getBoundingClientRect();
  return { ratio: r, frame: [f.left * r, f.top * r, f.width * r, f.height * r],
           seen: [Math.max(s.left + stage.clientLeft, f.left) * r, Math.max(s.top + stage.clientTop, f.top, bar.bottom) * r,
                  Math.min(s.left + stage.clientLeft + stage.clientWidth, f.right, innerWidth) * r,
                  Math.min(s.top + stage.clientTop + stage.clientHeight, f.bottom, innerHeight) * r] };
}"""


class Exact(unittest.TestCase):
    """Full size at display scales where a frame's size in CSS pixels is not whole, over all of the window: a row or
    column dropped or doubled anywhere moves every line after it off the file's. At 150% Chrome draws a few scattered
    lines from the neighboring frame line (gate-page.py, layout), so there most pixels are the file's, where a blend
    leaves almost none of a frame of noise."""
    WINDOWS = (('scale 1.5', WINDOW, 1.5, False), ('scale 2', WINDOW, 2, False), ('phone', {'width': 390, 'height': 800}, 3, True))

    def drawn(self, page, file):
        """The largest mean difference of a screen row or column of the window from the file's, and the share of the
        window's pixels that are the file's, at the offset that fits the window best."""
        page.locator('#stage-look .stage').scroll_into_view_if_needed()
        page.wait_for_timeout(100)
        drawn = page.evaluate(DRAWN)
        # A few pixels in from each side, clear of the window's border and a phone's scrollbar.
        x0, y0 = int(drawn['seen'][0]) + 6, int(drawn['seen'][1]) + 6
        x1, y1 = int(drawn['seen'][2]) - 6, int(drawn['seen'][3]) - 6
        frame = numpy.asarray(Image.open(ROOT / file).convert('RGB')).astype(numpy.int16)
        # Only the part of the window the file's pixels cover.
        x1, y1 = min(x1, int(drawn['frame'][0]) + frame.shape[1] - 6), min(y1, int(drawn['frame'][1]) + frame.shape[0] - 6)
        shot = numpy.asarray(Image.open(io.BytesIO(page.screenshot(scale='device'))).convert('RGB')).astype(numpy.int16)
        seen = shot[y0:y1, x0:x1]
        left, top = round(x0 - drawn['frame'][0]), round(y0 - drawn['frame'][1])
        best = None
        for x in range(max(left - 2, 0), left + 3):
            for y in range(max(top - 2, 0), top + 3):
                part = frame[y:y + seen.shape[0], x:x + seen.shape[1]]
                if part.shape != seen.shape:
                    continue
                d = numpy.abs(part - seen)
                if best is None or d.mean() < best[0]:
                    best = (d.mean(), max(d.mean(axis=(1, 2)).max(), d.mean(axis=(0, 2)).max()), (d.max(axis=2) == 0).mean())
        self.assertIsNotNone(best, drawn)
        return best[1:]

    def test_full_size_draws_every_line(self):
        for name, viewport, scale, phone in self.WINDOWS:
            for shot, file in (('Close', 'a1.png'), ('Hall', 'a1-hall.png')):
                with self.subTest(window=name, shot=shot):
                    page = BROWSER.new_page(viewport=viewport, device_scale_factor=scale, is_mobile=phone, has_touch=phone)
                    page.goto(PAGE.as_uri())
                    page.wait_for_function("() => document.querySelector('#stage-look .sizes button.on')")
                    page.locator('#stage-look button', has_text=shot).first.click()
                    page.wait_for_timeout(100)
                    full = page.locator('#stage-look .sizes button', has_text='Full size')
                    if full.count():
                        full.click()
                        page.wait_for_timeout(100)
                    self.assertTrue(page.evaluate("() => document.querySelector('#stage-look .size-row .scale').textContent").startswith('Full size'))
                    worst, same = self.drawn(page, file)
                    page.close()
                    if scale * 2 % 2 == 1:
                        self.assertGreater(same, 0.9, f'{same:.1%} of the window is the file')
                    else:
                        self.assertLess(worst, SAME, f'a line of the window differs from the file by {worst:.1f} a channel')


class Phone(unittest.TestCase):
    def test_lays_out_at_its_width(self):
        page = BROWSER.new_page(viewport={'width': 390, 'height': 800}, device_scale_factor=3, is_mobile=True, has_touch=True)
        page.goto(PAGE.as_uri())
        page.wait_for_function("() => document.querySelector('#stage-look .sizes button.on')")
        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), 390)
        # A size moves nothing around the window, though the scale's words change.
        top = "() => document.querySelector('#stage-look .stage').getBoundingClientRect().top"
        tops = set()
        for size in ('Whole frame', 'Full size', 'Enlarged'):
            page.locator('#stage-look .sizes button', has_text=size).click()
            page.wait_for_timeout(100)
            tops.add(page.evaluate(top))
        self.assertEqual(len(tops), 1, tops)
        page.close()

    def test_tradeoffs_in_full(self):
        # Warm's trade-offs run to several lines, and a phone shows each line whole.
        page = BROWSER.new_page(viewport={'width': 390, 'height': 800}, device_scale_factor=3, is_mobile=True, has_touch=True)
        page.goto(PAGE.as_uri())
        page.wait_for_function("() => document.querySelector('#stage-look .sizes button.on')")
        cut = page.evaluate("() => Array.from(document.querySelectorAll('.tradeoffs > div.on')).map(d => d.scrollHeight - d.clientHeight)")
        self.assertTrue(cut and all(c <= 1 for c in cut), cut)
        page.close()

    def test_stage_before_its_tables(self):
        # Light's table of options is long, and the stage it is asked on follows it in a wide window.
        where = ("() => [document.querySelector('#stage-look').getBoundingClientRect().top,"
                 " document.querySelectorAll('table.options')[1].getBoundingClientRect().top]")
        for width, first in ((390, 'stage'), (1000, 'table')):
            page = BROWSER.new_page(viewport={'width': width, 'height': 800})
            page.goto(PAGE.as_uri())
            stage, table = page.evaluate(where)
            self.assertEqual('stage' if stage < table else 'table', first, (width, stage, table))
            page.close()


def built(name, m):
    """The linked page of manifest m, built beside the test's frames."""
    (ROOT / f'{name}.json').write_text(json.dumps(m), encoding='utf-8')
    with contextlib.redirect_stdout(io.StringIO()):
        gate.build(ROOT / f'{name}.json', ROOT / f'{name}.html', linked=True)
    return ROOT / f'{name}.html'


# Built when a case first needs them, so a build that fails is that case's failure.
@functools.cache
def pairs_page():
    return built('pairs', {'title': 'Pairs', 'pairs': pairs()})


@functools.cache
def mixed_page():
    return built('mixed', manifest() | {'pairs': pairs(), 'previews': [{'name': 'Store', 'file': 'preview.html'}]})

# A stage's state, as STATE gives it, for the stage element of the id given.
PAIR_STATE = """id => {
  const host = document.getElementById(id), stage = host.querySelector('.stage');
  const el = Array.prototype.find.call(stage.children, function (c) { return c.style.display !== 'none'; });
  const box = el.getBoundingClientRect(), frame = stage.getBoundingClientRect();
  const across = el.naturalWidth || el.videoWidth || el.width;
  return { scale: box.width * devicePixelRatio / across, left: stage.scrollLeft, top: stage.scrollTop,
           window: [frame.left, frame.top + scrollY, frame.width, frame.height],
           inner: [frame.left + stage.clientLeft, frame.top + stage.clientTop, stage.clientWidth, stage.clientHeight],
           shown: Array.prototype.map.call(host.querySelectorAll('.side-row button.on'), function (b) { return b.textContent; }),
           flip: !host.querySelector('.side-row .flip').classList.contains('off'),
           only: Array.prototype.filter.call(host.querySelectorAll('.side-row .one-side'), function (s) { return !s.classList.contains('off'); })
             .map(function (s) { return s.textContent; }),
           src: el.tagName === 'IMG' ? decodeURIComponent(el.currentSrc.split('/').pop()) : el.dataset.file || '' };
}"""


class PairBrowser(unittest.TestCase):
    """A page of pairs alone, and one with decisions and pairs."""

    def open(self, path, viewport=WINDOW, **options):
        self.page = BROWSER.new_page(viewport=viewport, **options)
        self.page.goto(path.as_uri())
        self.page.wait_for_function("() => document.querySelector('#pair-1 .sizes button.on')")
        self.settle('pair-1', 'a2.png')

    def tearDown(self):
        self.page.close()

    def state(self, id_='pair-1'):
        return self.page.evaluate(PAIR_STATE, id_)

    def settle(self, id_, file):
        self.page.wait_for_function(f"() => {{ const c = document.querySelector('#{id_} canvas'), i = document.querySelector('#{id_} img');"
                                    f" return c.dataset.file === '{file}' && c.style.display !== 'none' || i.style.display !== 'none' && i.currentSrc.endsWith('{file}'); }}")
        self.page.wait_for_timeout(100)

    def test_pairs_alone(self):
        self.open(pairs_page())
        self.assertFalse(self.page.evaluate("() => document.querySelector('.picks').offsetHeight"))
        state = self.state()
        # A stage opens on After.
        self.assertEqual(state['shown'], ['After'])
        self.assertEqual(state['src'], 'a2.png')
        self.assertTrue(self.page.evaluate("() => document.querySelector('#pair-1 .side-row button').title.includes('F')"))
        self.assertEqual(self.page.evaluate("() => document.querySelector('#pair-1 .caption').textContent"), 'After.')

    def full_size_and_drag(self):
        self.page.locator('#pair-1 .sizes button', has_text='Full size').click()
        self.page.wait_for_timeout(100)
        inner = self.state()['inner']
        self.page.mouse.move(inner[0] + 100, inner[1] + 100)
        self.page.mouse.down()
        self.page.mouse.move(inner[0] + 40, inner[1] + 60, steps=4)
        self.page.mouse.up()
        return self.state()

    def assert_flipped_in_place(self, before, file):
        self.settle('pair-1', file)
        after = self.state()
        self.assertEqual(after['src'], file)
        for key in ('scale', 'left', 'top', 'window'):
            self.assertEqual(after[key], before[key], key)

    def test_flip_by_button(self):
        self.open(pairs_page())
        before = self.full_size_and_drag()
        self.assertAlmostEqual(before['scale'], 1, places=2)
        self.page.locator('#pair-1 .side-row button', has_text='Before').click()
        self.assert_flipped_in_place(before, 'a1.png')
        self.assertEqual(self.state()['shown'], ['Before'])

    def test_flip_by_key(self):
        self.open(pairs_page())
        before = self.full_size_and_drag()
        self.page.keyboard.press('f')
        self.assert_flipped_in_place(before, 'a1.png')
        self.page.keyboard.press('F')
        self.assert_flipped_in_place(before, 'a2.png')

    def test_key_flips_the_pair_under_the_pointer(self):
        self.open(pairs_page())
        self.page.evaluate("() => { document.body.style.paddingBottom = '3000px'; }")
        inner = self.state()['inner']
        self.page.mouse.move(inner[0] + 50, inner[1] + 50)
        # Glow's stage scrolls under the still pointer.
        self.page.evaluate("y => scrollBy(0, document.querySelector('#pair-3 .stage').getBoundingClientRect().top + 50 - y)", inner[1] + 50)
        self.page.wait_for_timeout(100)
        self.page.keyboard.press('f')
        self.settle('pair-3', 'a3.png')
        self.assertEqual(self.state('pair-3')['shown'], ['Before'])
        self.assertEqual(self.state()['shown'], ['After'])

    def test_key_flips_the_pair_last_pressed(self):
        self.open(pairs_page())
        self.page.locator('#pair-1 .sizes button', has_text='Whole frame').click()
        # The pointer rests on the page's title, over no pair.
        self.page.mouse.move(40, 30)
        self.page.keyboard.press('f')
        self.settle('pair-1', 'a1.png')

    def test_pointer_wins_over_the_pair_last_pressed(self):
        self.open(pairs_page())
        self.page.locator('#pair-1 .sizes button', has_text='Whole frame').click()
        self.page.locator('#pair-3 .stage').scroll_into_view_if_needed()
        inner = self.state('pair-3')['inner']
        self.page.mouse.move(inner[0] + 50, inner[1] + 50)
        self.page.keyboard.press('f')
        self.settle('pair-3', 'a3.png')
        self.assertEqual(self.state()['shown'], ['After'])

    def test_one_sided_shot(self):
        self.open(pairs_page())
        row = "() => document.querySelector('#pair-1 .side-row').getBoundingClientRect().height"
        height = self.page.evaluate(row)
        self.page.locator('#pair-1 button[data-shot]', has_text='New').click()
        self.settle('pair-1', 'small.png')
        state = self.state()
        self.assertFalse(state['flip'])
        self.assertEqual(state['only'], ['After only'])
        self.assertEqual(self.page.evaluate(row), height)
        # F does nothing on a shot with one side.
        self.page.locator('#pair-1 .sizes button', has_text='Whole frame').click()
        self.page.keyboard.press('f')
        self.page.wait_for_timeout(100)
        self.assertEqual(self.state()['src'], 'small.png')

    def test_slider_and_side(self):
        self.open(pairs_page())
        self.page.locator('#pair-1 button[data-shot]', has_text='Views').click()
        self.page.locator('#pair-1 button[data-stop-of="view"]', has_text='Far').click()
        self.settle('pair-1', 'a1.png')
        self.page.locator('#pair-1 .side-row button', has_text='Before').click()
        self.settle('pair-1', 'a3.png')
        self.assertEqual(self.page.evaluate("() => document.querySelector('#pair-1 .caption').textContent"), '')

    def test_side_on_a_base(self):
        # An embedded page stores Glow's After as the tiles where it differs from its Before.
        m = {'title': 'Pairs', 'pairs': pairs()}
        m['pairs'][2]['shots'][0]['after'] = {'file': 'a1.png', 'base': 'a3.png'}
        (ROOT / 'based.json').write_text(json.dumps(m), encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            gate.build(ROOT / 'based.json', ROOT / 'based.html')
        self.open(ROOT / 'based.html')
        self.assertEqual(self.page.evaluate("() => typeof JSON.parse(document.getElementById('frame-store').textContent)['a1.png']"), 'object')
        self.page.locator('#pair-3 .stage').scroll_into_view_if_needed()
        self.settle('pair-3', 'a1.png')
        self.assertIsNone(self.page.evaluate("() => document.getElementById('pair-3').dataset.undecoded || null"))

    def test_undecodable_picture_says_so(self):
        # A one-sided shot with no slider shows its side as a picture, which says when it does not decode.
        path = built('broken-one-side', {'title': 'Broken', 'pairs': [{'name': 'Broken', 'shots': [{'after': 'broken.png'}]}]})
        self.page = BROWSER.new_page(viewport=WINDOW)
        self.page.goto(path.as_uri())
        self.page.wait_for_function("() => document.getElementById('pair-1').dataset.undecoded === 'broken.png'")
        self.assertEqual(self.page.evaluate("() => document.querySelector('#pair-1 .caption').textContent"),
                         'This frame could not be decoded: broken.png')

    def test_pair_with_no_shots(self):
        self.open(pairs_page())
        section = self.page.evaluate("() => { const h = Array.from(document.querySelectorAll('h3')).find(h => h.textContent === 'Words');"
                                     " return [h.parentElement.querySelector('.note').textContent, h.parentElement.querySelectorAll('.stage-host').length]; }")
        self.assertEqual(section, ['Before: a warning. After: none.', 0])

    def test_phone(self):
        self.open(pairs_page(), {'width': 390, 'height': 800}, device_scale_factor=3, is_mobile=True, has_touch=True)
        self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'), 390)

    def test_with_decisions_asks_nothing(self):
        self.open(mixed_page())
        self.page.evaluate("() => { window.copied = []; Object.defineProperty(navigator, 'clipboard', "
                           "{ value: { writeText: function (t) { window.copied.push(t); return Promise.resolve(); } } }); }")
        self.page.locator('#pair-1 .side-row button', has_text='Before').click()
        self.page.click('#picks-copy')
        self.assertEqual(self.page.evaluate(BAR), 'Look: not judged; Light: not judged')
        copied = self.page.evaluate('window.copied')[0]
        self.assertNotIn('Fog', copied)
        self.assertEqual(copied.count('\n'), 2)
        link = self.page.evaluate("() => decodeURIComponent(document.querySelector('a.preview').href.split('#')[1])")
        self.assertEqual(set(json.loads(link)), {'look', 'light'})
        self.assertEqual(self.page.evaluate(UNPICKED).split('.')[0], 'Not judged yet')
        # The line near the top counts the pairs and takes the owner to them.
        top = self.page.locator('a[href="#pairs"]')
        self.assertEqual(top.text_content(), 'Changes shown before and after: 3')
        top.click()
        self.page.wait_for_timeout(200)
        heading = self.page.evaluate("() => [document.querySelector('#pairs h2').getBoundingClientRect().top,"
                                     " document.querySelector('.picks').getBoundingClientRect().bottom]")
        self.assertGreaterEqual(heading[0], heading[1])
        self.assertLess(heading[0], 200)


class PairVideo(unittest.TestCase):
    @unittest.skipUnless(FFMPEG, 'ffmpeg is not on the PATH')
    def test_holds_its_frame_across_a_flip(self):
        path = built('clip', {'title': 'Clip', 'pairs': [{'name': 'Clip', 'shots': [{'before': 'before.mp4', 'after': 'after.mp4'}]}]})
        page = BROWSER.new_page(viewport=WINDOW)
        page.goto(path.as_uri())
        shown = ("() => { const v = Array.from(document.querySelectorAll('#pair-1 video')).find(v => v.style.display !== 'none');"
                 " return v ? [v.dataset.file, Math.round(v.currentTime * 10 - 0.5), document.querySelector('#pair-1 .frame-controls output').textContent] : null; }")
        page.wait_for_function(f"() => ({shown})() && ({shown})()[0] === 'after.mp4'")
        for _ in range(4):
            page.locator('#pair-1 button[data-clip-step="1"]').click()
            page.wait_for_timeout(100)
        page.wait_for_function(f"() => ({shown})()[1] === 4")
        self.assertEqual(page.evaluate(shown), ['after.mp4', 4, 'Frame 5 of 20'])
        page.locator('#pair-1 .side-row button', has_text='Before').click()
        page.wait_for_function(f"() => ({shown})()[0] === 'before.mp4'")
        self.assertEqual(page.evaluate(shown), ['before.mp4', 4, 'Frame 5 of 20'])
        # A flip during play plays on from the frame shown.
        page.locator('#pair-1 button[data-clip-play]').click()
        page.wait_for_timeout(300)
        page.locator('#pair-1 .side-row button', has_text='After').click()
        page.wait_for_function(f"() => ({shown})()[0] === 'after.mp4'")
        page.wait_for_timeout(200)
        self.assertFalse(page.evaluate("() => Array.from(document.querySelectorAll('#pair-1 video')).find(v => v.style.display !== 'none').paused"))
        self.assertGreater(page.evaluate(shown)[1], 4)
        page.close()


    @unittest.skipUnless(FFMPEG, 'ffmpeg is not on the PATH')
    def test_decision_holds_its_frame_across_a_stop(self):
        m = manifest()
        m['decisions'][0]['shots'].insert(0, {'id': 'clip', 'name': 'Clip', 'sliders': ['view']})
        m['frames'] += [{'decision': 'look', 'picks': {'look': a, 'light': b}, 'shot': 'clip', 'stops': {'view': v},
                         'file': 'before.mp4' if v == 'v1' else 'after.mp4'}
                        for a in ('a1', 'a2') for b in ('b1', 'b2') for v in ('v1', 'v2')]
        page = BROWSER.new_page(viewport=WINDOW)
        page.goto(built('decision-clip', m).as_uri())
        shown = ("() => { const v = Array.from(document.querySelectorAll('#stage-look video')).find(v => v.style.display !== 'none');"
                 " return v ? [v.dataset.file, Math.round(v.currentTime * 10 - 0.5)] : null; }")
        page.wait_for_function(f"() => ({shown})() && ({shown})()[0] === 'before.mp4'")
        for _ in range(3):
            page.locator('#stage-look button[data-clip-step="1"]').click()
            page.wait_for_timeout(100)
        page.wait_for_function(f"() => ({shown})()[1] === 3")
        # The stop's clip was sought to the frame before the click, so it shows without loading again.
        page.wait_for_function("() => Array.from(document.querySelectorAll('#stage-look video'))"
                               ".some(v => v.dataset.file === 'after.mp4' && v.readyState >= 2)")
        loads = page.evaluate("() => document.querySelectorAll('#stage-look video').length")
        page.locator('#stage-look button[data-stop-of="view"]', has_text='Far').click()
        page.wait_for_function(f"() => ({shown})()[0] === 'after.mp4'")
        self.assertEqual(page.evaluate(shown), ['after.mp4', 3])
        self.assertEqual(page.evaluate("() => document.querySelectorAll('#stage-look video').length"), loads)
        page.close()


CLICKTHROUGH = HERE / 'gate-page-clickthrough.py'


class ClickThrough(unittest.TestCase):
    """gate-page-clickthrough.py over pages with pairs, and over frames no browser can decode."""

    def clicked(self, path):
        return subprocess.run([sys.executable, '-I', str(CLICKTHROUGH), str(path)], capture_output=True, text=True)

    def test_pages_with_pairs(self):
        for path in (pairs_page(), mixed_page()):
            with self.subTest(page=path.name):
                result = self.clicked(path)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_undecodable_still(self):
        # The broken side is Before on a second shot, which no click leaves shown.
        shots = [{'name': 'One', 'before': 'a3.png', 'after': 'a1.png'}, {'name': 'Two', 'before': 'broken.png', 'after': 'small.png'}]
        (ROOT / 'broken-still.json').write_text(json.dumps({'title': 'Broken', 'pairs': [{'name': 'Broken', 'shots': shots}]}), encoding='utf-8')
        for linked in (True, False):
            with self.subTest(linked=linked):
                with contextlib.redirect_stdout(io.StringIO()):
                    gate.build(ROOT / 'broken-still.json', ROOT / 'broken-still.html', linked=linked)
                result = self.clicked(ROOT / 'broken-still.html')
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                # One line for the one file.
                self.assertIn('1 broken frames', result.stdout)
                self.assertIn('could not decode broken.png', result.stdout)

    @unittest.skipUnless(FFMPEG, 'ffmpeg is not on the PATH')
    def test_undecodable_video(self):
        path = built('broken-video', {'title': 'Broken', 'pairs': [{'name': 'Broken', 'shots': [{'before': 'before.mp4', 'after': 'undecodable.mp4'}]}]})
        result = self.clicked(path)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('undecodable.mp4', result.stdout)


def run(cases):
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(case) for case in cases)
    return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


if __name__ == '__main__':
    passed = run([Check, PairCheck, StillSize])
    try:
        from playwright.sync_api import sync_playwright
        playwright = sync_playwright().start()
        BROWSER = playwright.chromium.launch(channel='chrome')
    except Exception as error:
        print(f'Chrome did not start, so the page was not tested in a browser: {error}'.splitlines()[0])
        sys.exit(1 if not passed else 3)
    passed = run([Browser, Scaled, Exact, Phone, PairBrowser, PairVideo, ClickThrough]) and passed
    BROWSER.close()
    playwright.stop()
    if passed and not FFMPEG:
        print('ffmpeg or ffprobe is not on the PATH, so no case with a video ran.')
        sys.exit(3)
    sys.exit(0 if passed else 1)
