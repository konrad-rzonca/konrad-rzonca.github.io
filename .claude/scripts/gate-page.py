"""A user gate page, built from a manifest.

    uv run python .claude/scripts/gate-page.py <manifest.json> <output.html>
    uv run --with pillow --with numpy python .claude/scripts/gate-page.py ...   (a manifest with bases)
    uv run python .claude/scripts/gate-page.py <manifest.json> <output.html> --linked

A gate hands the owner rendered options and takes back picks by option name. A page may also show
changes before and after, which ask nothing, beside its decisions or alone. The manifest states the
page and this script states nothing about any one page, so a round of any plan builds its page by
writing a manifest beside its evidence. A manifest with no decisions may leave out decisions,
pricing, preselected and frames. The manifest's keys:

  title        the page's title.
  intro        optional: what the owner reads first, a string or a list of paragraphs.
  tables       optional: measurements every decision shares, shown after the intro. Each has a
               caption, a header (a list of column names) and rows (lists of cells). A cell is
               text or a number, or {"head": ..., "body": ...}: the head in bold on a line of its
               own, and the body under it, its line breaks kept.
  references   optional: frames that are not options, shown side by side after the tables, such as
               the mock of a look that left the page, each a caption, a file relative to the
               manifest, and optionally a width, the CSS pixels across it is shown at, as a
               shot's.
  decisions    the decisions in the order they are read. Each has an id, a name, optionally a label,
               a word or two that names it on the picks bar, on its row of a stage that asks
               several decisions and in that stage's caption, else its name, its options (id, name,
               and optionally a tooltip shown over the option's button), its shots (id and
               name), and its axes: the decisions whose picks select its frame, its own among
               them. A decision whose look depends on another's pick names that one as an axis,
               and the two render as combinations.
               An option may name a group. A decision's options then all do, and the options of
               one group are listed one after another. Each group's buttons take a row of their
               own beside the group's name, and the table of options has a row with that name
               above the group's rows, so a long list of options reads as families.
               Optional sliders: scene variables the owner scrubs, such as a light's angle. Each
               has an id, a name, its stops (id and name) in order, optionally the stop it opens
               on as default (else its first), and wrap: true when its last stop leads back to
               its first, as an angle's does; Play then loops round it, and otherwise bounces
               between its ends. A shot lists the sliders it answers under the key sliders.
               A slider shows as a range, for a quantity the owner scrubs in order, such as an
               angle. With buttons: true its stops show instead as a row of buttons above the
               stage, with no Play and no wrap, for stops the owner compares one by one, such as
               a palette or the time of day.
               A shot may state crops, {"boxes": [[left, top, right, bottom], ...], "scale": 5},
               to read small parts large: the stage then shows only those boxes of the frame,
               stacked, each pixel enlarged scale times (1 when left out), and an animated frame
               holds still. The whole frame takes a shot of its own.
               A shot may state marks, a list of [left, top, right, bottom] in frame pixels, and
               the page rings each box, to show what a wider shot is about. An animated frame then
               holds still. A shot has crops or marks, not both.
               A shot may state width, the CSS pixels across that its frame is shown at, to judge
               a frame at the size its viewer sees it, such as a clip in a phone's feed. A shot
               has crops or a width, not both.
               A shot may state size: "full", for a subject judged at full size, one pixel of the
               frame to one pixel of the screen: its window then holds its largest focus at full
               size where the screen has room. A shot has one of crops, width and size.
               A shot may state focus, a [left, top, right, bottom] box in frame pixels around its
               subject, and a frame may state its own where its option puts the subject elsewhere.
               The Full size and Enlarged buttons open on the middle of the frame's focus, else
               the shot's, else the frame's. A shot with crops has no focus.
               A shot whose frames are videos may state frame, the video frame its stage opens on
               as the page's counter numbers it, from 1 (1 when left out), such as the moment the
               decision turns on.
               Optional note: a paragraph shown under the decision's name.
               Optional diff: changes to text, shown under the note as git shows them. Each has
               file, the path shown above it, and before and after, the file's whole text before
               and after the change. A file the change deletes has an empty after.
               Optional tables: tables only this decision needs, shaped as the page's tables and
               shown under its note.
               Optional references: frames only this decision needs, shaped as the page's
               references and shown after its stage, or after its option buttons where it has no
               stage, such as the look the owner judged before, which an option that changed it is
               read against.
               Optional stage: the id of another decision. This decision's option buttons then
               show on that decision's stage, under its own, and that decision lists this one
               among its axes. It is listed right after that decision or after another on its
               stage, and the stage follows the last of their sections. This decision has no
               axes, shots, sliders or frames. Decisions that combine into one look are read on
               one stage this way.
               Optional when, on a decision that joins another's stage: per decision id, the
               option ids under which this decision's pick changes the look, such as a light's
               color under every placement but the one that leaves the figure unlit. Under any
               other pick its buttons grey out and the picks text says it does not apply.
               A decision with nothing to render leaves out shots and axes: it shows its table and
               its option buttons, and no stage.
  pricing      per decision and option, a row of the decision's table: changes, what the option
               changes, and tradeoffs, what picking it gives up against the other options, or
               takes on that they avoid. Optionally costs, what it costs, and reading, the
               measured reading behind it. A column of either shows when some option of the
               decision gives it, and an option that leaves it out has an empty cell there.
               Optionally works: how the option works, in the plain words of someone who has
               never read the code, shown as the first column. Optionally scores: what judges
               gave the option, a list of [name, score] pairs, or text for an option they did not
               score, shown as the last column. A decision gives works for every option or for
               none, and scores the same way.
               Every cell but scores is text, or a head over a body as in a table's rows, such
               as a slide's title over its sentence.
               A row may give verdict alone instead: the owner's verdict on an option judged
               on an earlier page, a line shown across its row and, under the stage, in place of
               its trade-offs.
  preselected  per decision, the option its stage shows until the owner picks one: the owner's
               earlier pick, else the recommended option, else the one the round is drawn at.
  recommended  optional: per decision, the option the round recommends, which its table and its
               button tag as recommended, and which Pick recommended picks. A decision it leaves out
               has no recommendation. Without it, each decision's recommendation is its preselected
               option.
  previews     optional: other pages that show the current picks where they will be seen, such as
               a mock of the store page, each as the name of its link and its file, relative to the
               manifest. A link opens its page in a new tab, the middle button included, with the
               picks, each decision's id to its option's id, as JSON in its address's hash. The
               links work only while the page stays beside those files, embedded or not.
  frames       one entry per rendered combination and shot: the decision, the picks it was
               rendered under (one per axis), the shot, and the file, relative to the manifest,
               a .png or .webp, still or animated, a .gif, a still .jpg, or a video, an .mp4 or .webm, which
               needs ffprobe on the PATH to build. A video's shot has no crops, marks or range
               sliders, and its videos share one frame count and rate, since the page compares them
               frame by frame. A frame of a shot with sliders states its stop on each of them under stops.
               An optional caption states the frame's facts after its picks. An optional base
               names another still frame's file of the same size: the page then stores only the
               16 pixel tiles in which the two differ, which lets a page hold hundreds of stills
               that share most of their pixels. A video is no base and has none. A .gif quantized
               frame by frame moves pixels that hold still in its source, so an animation a look
               is judged by is a video or an animated .png or .webp. Only a video holds on a frame
               the owner picks. An animated .png or .webp plays as it is on a shot with no sliders,
               crops or marks, and holds on its first frame on any other.
  pairs        optional: the changes the page shows before and after, in the order they are read.
               Each has a name, the change in a few words. Optionally it has a note, a paragraph
               on what changed; sliders, declared as a decision's; and shots, which take a
               decision's shot's keys but id. A pair's only shot may leave out its name.
               A shot with no sliders gives before and after, each a file relative to the manifest,
               or an object of file and optionally caption, focus and base, as a frame states them.
               A shot with sliders gives frames instead, a list of entries, each its stops with its
               before and after. Both sides of an entry have one size and are both stills or both
               videos, and neither is an animated picture, which a flip would hold still.
               A shot may give one side alone, such as a window the work added. A pair with nothing
               to render leaves out shots and says the before and the after in its note, or shows a
               change to text as a diff, shaped as a decision's.

.claude/scripts/gate-page-clickthrough.py clicks every button of a built page and reports what broke.
By default the page is one dark self-contained file with every frame embedded, on disk and
published nowhere. A browser cannot open a page of some hundreds of megabytes, so --linked writes one that loads each
frame from beside the manifest instead and ignores bases: the page then works only next to its
frames. Open it by its file path. Python's http.server serves no byte ranges, so a page it
serves cannot seek its videos.
Picks are page-wide: each decision that has its own stage shows its option buttons, a Shot row and
any button sliders above the image, then the shot's other sliders, each with a button that plays
through its stops. The picked option's button is blue, and the buttons of shots and stops are
rounded, with the one shown filled light. A decision is the owner's pick only once they click one of
its options: until then none of its buttons is blue, its stage shows its preselected option, and a
line above the stage's Size row names that option and says it is not judged. The line keeps its
height once every decision on the stage is picked, so a pick does not move the window. The Shot row
has a button per shot. An only shot has no row, and its name is a caption over the image.
A stage shows its frame in a window. The window is the whole frame fitted to the page's width and
55% of the browser window's height, and no larger than full size, one frame pixel to one screen
pixel, so the stage's buttons, the window and the lines under it share one screen. A shot's width or
crops set its window instead, and a full-size shot's window holds its focus. The window keeps its size while
a shot is shown, so a pick or a zoom moves nothing around it.
Directly above the window, a stage's Size row picks the size its frame is shown at: Whole frame, Full
size, and Enlarged, four screen pixels a frame pixel, leaving out a size the whole frame already
reaches. Beside them, the stage says the scale it shows in screen pixels, counting the browser's zoom
and a pinch, in amber when no button names the scale and it is not a whole number. A reference has the
same row. A drag moves a frame larger than its window. At a whole number of screen
pixels a frame pixel, the frame is drawn from its nearest pixels. A click on a spot of the whole
frame shows the next size up there, Escape shows the whole frame, and a press of the size shown goes
back to the focus. A stage opens on its whole frame, and so does each shot clicked. A pick keeps the
same frame pixels in the window, so two options compare in place.
A mouse wheel zooms a stage about the pointer once the pointer has moved over it, or after a press on
it. Until then the wheel scrolls the page, so a stage passing under a still pointer never stops a
scroll. Ctrl and the wheel zoom the browser, as on any page. A notch goes to the next quarter
of full size below full size, and to the next whole number from full size up to 8, so the stage never
rests at a blended scale above full size. A stage keeps the wheel until the pointer leaves it, so a
notch at its smallest or largest size does nothing. A touchpad's
pinch zooms the stage under the pointer, and its two-finger scroll pans a zoomed frame and otherwise
scrolls the page.
Under the frame, a line per decision on the stage gives its shown option's Trade-offs.
A video holds still on one frame. The scrubber under it, its Previous frame and Next frame buttons,
and the arrow keys pick that frame. Play plays it muted in a loop. The frame holds per shot as picks
change, so a click between two options compares them on that frame, and an option clicked during
play plays on from the same frame. Escape and the arrow keys act on the stage last clicked or zoomed
while it is on screen, and a click outside every stage releases them.
The caption under a frame gives the frame's own caption, and says when the frame shown is the nearest
rendered one. It is as tall as the tallest caption of its shot's frames, so a pick does not move what
is under it.
The picks bar restates every decision at its current option as text, with a Copy all button, and
each decision's Copy pick button follows its option buttons and copies its pick alone. Both say "not
judged" for a decision whose options the owner has not clicked, so a copy holds only what they
picked. The bar's Pick recommended button picks, as a click would, the recommended option of each
decision the owner has not picked and whose pick applies. A page with no recommendation has no such
button. The bar is as tall as its longest text, so a pick does not move a stage's window. A copy
names each decision by its name, not its label, because a label pasted into an agent's chat does not
say which question a pick answers. Copy all puts the page's title first, then one decision per line.
In a window too narrow for the picks beside its buttons, the bar shows its buttons alone, and Show
picks opens the picks under them. In such a window a stage follows the note of the last decision asked
on it, and that decision's tables and table of options follow the stage, so its first frame shows near
its heading. The decisions asked on the stage before it keep their tables above it.
A page with no decision shows no picks bar.
Pairs follow the decisions, under one heading, and a page with decisions says under its intro how
many changes it shows before and after, as a link to them. A pair's stage is a decision's with a
Show row of Before and After in place of option buttons. It opens on After, and a flip keeps the
window, the scale and the frame pixels in the window, as a pick does. F flips the pair under the
pointer, else the pair last pressed while it is on screen. A shot that gives one side names that side
in the Show row, with no flip. A pair is no pick: the picks bar, its copies and the preview links
leave it out.
A stage that cannot decode its frame says so under it and carries the file in its data-undecoded
attribute, which gate-page-clickthrough.py reads.
A combination
no round rendered shows its nearest rendered frame, the one agreeing on the decision's own pick and
on the most other axes and stops, and says so. An option with no frame of a shot shows the nearest
frame of the nearest option that has one, the option before it in the decision's order first.
"""
import base64
import difflib
import functools
import html
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.parse

TILE = 16
# Frame pixels between a shot's stacked crops.
CROP_GAP = 4
VIDEO_TYPES = {'.mp4': 'video/mp4', '.webm': 'video/webm'}
# Screen pixels per frame pixel of a stage's Enlarged size, for reading single pixels.
ENLARGED = 4
# The most screen pixels a frame pixel the wheel and a pinch zoom to.
ZOOM_MAX = 8
# The part of the browser window's height a stage's window takes, which leaves the stage's buttons, the lines under
# it and the end of the decision's table on one screen of a 1440-pixel-tall display at a display scale of 1.25.
SHARE = 0.55
# A pair's sides, each key to its name, in the order its flip row shows them.
SIDES = {'before': 'Before', 'after': 'After'}
# The id of the button slider that flips a pair between its sides. A slider of the pair's own may not take it.
SIDE = 'side'
# A stage's Size row, which the page fills, directly above its window.
SIZES = '<div class="row size-row"><span class="label">Size</span><span class="sizes"></span><span class="scale"></span></div>'
# A pricing row's keys in the order of their columns, each with its column's header.
COLUMNS = {'works': 'How it works', 'changes': 'Changes', 'costs': 'Costs', 'reading': 'Reading',
           'tradeoffs': 'Trade-offs', 'scores': 'Scores'}
# Every pricing row gives these. A column of another key shows when some option of the decision gives it.
REQUIRED = ('changes', 'tradeoffs')
# A decision gives these for every option or for none.
WHOLE = ('works', 'scores')
# The percent of a decision's table that its Option column takes, and how the columns it shows
# share the rest, so two columns keep one ratio on every table of a page. The table's layout stays
# automatic, because a column whose text cannot wrap, as scores cannot, has to grow past its share.
OPTION_WIDTH = 12
SHARES = {'works': 4, 'changes': 4, 'costs': 2, 'reading': 3, 'tradeoffs': 3, 'scores': 2}

STYLE = '''
<style>
  :root { color-scheme: dark; }
  body { background: #121417; color: #d8dbe0; font: 14px/1.45 system-ui, sans-serif; margin: 0; padding: 24px 32px 64px; }
  h1 { font-size: 22px; margin: 0 0 8px; }
  h2 { font-size: 18px; margin: 40px 0 8px; border-top: 1px solid #2a2e35; padding-top: 24px; }
  h3 { font-size: 16px; margin: 28px 0 6px; }
  p { max-width: 110ch; }
  .note { color: #b4bac3; }
  table { border-collapse: collapse; margin: 8px 0 16px; max-width: 1400px; }
  table.options { width: 100%; }
  /* On a narrow screen an option's row is a block of its cells, each under its column's name, because four columns
     leave a long word too little room and push the page sideways. An empty cell has no block. */
  @media (max-width: 720px) {
    table.options, table.options tbody, table.options tr, table.options th, table.options td { display: block; }
    table.options colgroup, table.options tr:first-child, table.options td:empty { display: none; }
    table.options td { border-top: 0; }
    table.options td:first-child { border-top: 1px solid #2a2e35; font-weight: 600; }
    table.options td[data-head]::before { content: attr(data-head); display: block; color: #9aa1ab; font-weight: 600; }
    /* The stage before the long tables, so the first frame is near the decision's heading. */
    section.decision:has(> .stage-host) { display: flex; flex-direction: column; }
    section.decision > .tables, section.decision > table.options { order: 1; }
  }
  th, td { border: 1px solid #2a2e35; padding: 6px 10px; vertical-align: top; text-align: left; font-size: 13px; }
  th { background: #1a1d22; }
  td .head { display: block; margin-bottom: 2px; }
  td .body { white-space: pre-wrap; }
  /* A text change as git shows it: removed lines on red, added on green, the words that changed marked brighter. */
  .diff { max-width: 1400px; margin: 8px 0 12px; border: 1px solid #2a2e35; border-radius: 4px; overflow: hidden; }
  .diff-file { padding: 4px 10px; background: #1a1d22; color: #9aa1ab; font: 12px ui-monospace, Consolas, monospace; }
  .diff pre { margin: 0; padding: 4px 0; font: 12.5px/1.5 ui-monospace, Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }
  .diff pre span { display: block; padding: 0 10px 0 calc(10px + 1ch); text-indent: -1ch; }
  .diff .same { color: #9aa1ab; }
  .diff .del { background: #3a1d21; color: #f3c2c0; }
  .diff .add { background: #17321f; color: #bfe8c8; }
  .diff .gap { color: #6f7680; background: #15181c; }
  .diff .del mark { background: #7d2b33; color: #fff; }
  .diff .add mark { background: #2b6a3c; color: #fff; }
  .tag { display: inline-block; margin-left: 6px; padding: 0 6px; border-radius: 9px; background: #3a2f12; color: #f2c75c; font-size: 12px; font-weight: 600; line-height: 18px; white-space: nowrap; }
  td .tag { display: block; width: max-content; margin: 3px 0 0; }
  .score { display: flex; justify-content: space-between; gap: 12px; white-space: nowrap; }
  .row { margin: 6px 0; }
  .row .label { display: inline-block; min-width: 44px; color: #9aa1ab; font-size: 13px; margin-right: 8px; }
  .groups { display: grid; grid-template-columns: max-content auto; gap: 0 8px; align-items: baseline; margin: 6px 0; }
  .groups .row { display: contents; }
  .groups .label { margin: 0; }
  button, a.preview { background: #1e2228; color: #d8dbe0; border: 1px solid #3a3f48; border-radius: 4px; padding: 4px 10px; margin: 0 4px 4px 0; cursor: pointer; font-size: 13px; }
  button:not(.on):not(:disabled):hover, a.preview:hover { background: #2a2f37; border-color: #5a616c; }
  button.on { background: #2f6fed; border-color: #2f6fed; color: #fff; }
  button.view { background: transparent; border-radius: 999px; padding: 3px 12px; }
  button.view.on { background: #c9ced6; border-color: #c9ced6; color: #121417; }
  button:disabled { opacity: 0.4; cursor: not-allowed; }
  button.copy-pick { margin-left: 12px; background: transparent; border-color: #6b7380; }
  .stage-host, .pairs { scroll-margin-top: calc(var(--picks-height, 0px) + 12px); }
  /* The flip and a one-sided shot's line share one cell, so a shot of either kind moves nothing under the row. */
  .side-row .sides { display: inline-grid; align-items: center; }
  .side-row .sides > * { grid-area: 1 / 1; }
  .side-row .off { visibility: hidden; }
  .side-row .one-side { color: #d8dbe0; font-size: 13px; margin-bottom: 4px; }
  a.preview { display: inline-block; line-height: normal; text-decoration: none; }
  .stage { margin: 4px 0; background: #0b0c0e; border: 1px solid #2a2e35; overflow: hidden; max-width: 100%; }
  .stage > * { display: block; max-width: none; image-rendering: auto; transform-origin: 0 0; }
  .stage canvas.crops, .stage.pixels > * { image-rendering: pixelated; }
  .stage.fit > * { cursor: zoom-in; }
  .stage.zoomed { overflow: auto; cursor: grab; }
  .stage.zoomed.dragging { cursor: grabbing; }
  /* Where a mouse is the main pointer, the page drags a stage's frame, finger or mouse. Elsewhere a finger pans
     the stage. */
  @media (hover: hover) and (pointer: fine) { .stage.zoomed { overflow: hidden; touch-action: none; } }
  .size-row .scale { color: #b4bac3; font-size: 13px; margin-left: 6px; }
  .size-row .scale.unnamed { color: #e6c14f; }
  /* On a narrow screen the scale wraps, so it takes a line of its own, two lines high, and a size does not move the
     window. */
  @media (max-width: 720px) { .size-row .scale { display: block; margin-left: 0; min-height: 2.9em; } }
  .references { display: flex; flex-wrap: wrap; gap: 4px 24px; align-items: flex-start; }
  .references .stage-host { min-width: 0; max-width: 100%; }
  /* A reference's scale takes a line of its own, two lines high, so references side by side start their windows at
     one height. */
  .references .size-row .scale { display: block; margin-left: 0; min-height: 2.9em; }
  /* Every option's line is laid in one cell and only the shown one is visible, so the cell keeps the
     tallest's height, up to two lines, and a pick does not move the frame. */
  .tradeoffs { display: grid; color: #b4bac3; font-size: 13px; margin: 0 0 6px; max-width: 1200px; }
  .tradeoffs > div { grid-area: 1 / 1; visibility: hidden; max-height: 2.9em; overflow-y: auto; }
  /* A phone shows no sign that a line scrolls, so there each line shows in full. */
  @media (max-width: 720px) { .tradeoffs > div { max-height: none; } }
  .tradeoffs > div.on { visibility: visible; }
  .tradeoffs b { color: #d8dbe0; }
  .tradeoffs .head { margin-right: 6px; }
  .frame-controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 4px 0; }
  .frame-controls button { margin: 0; }
  .frame-controls input { width: min(420px, 40vw); }
  .frame-controls output { font-size: 13px; font-variant-numeric: tabular-nums; }
  .caption { color: #b4bac3; font-size: 13px; margin: 2px 0 8px; min-height: 1.45em; }
  /* Every caption a stage's shot can show is laid in one cell and only the shown one is visible, so the cell keeps
     the tallest's height and a pick does not move the lines under it. */
  .captions { display: grid; margin: 2px 0 8px; min-height: 1.45em; }
  .captions > * { grid-area: 1 / 1; margin: 0; color: #b4bac3; font-size: 13px; }
  .captions > .held { visibility: hidden; }
  .caption.nearest { color: #e6c14f; }
  /* The line naming what a stage shows of the decisions not picked yet. Its longest wording is laid in the same
     cell, hidden, so a pick that empties the line does not move the window. */
  .unpicked { display: grid; margin: 6px 0 2px; color: #e6c14f; font-size: 13px; }
  .unpicked > * { grid-area: 1 / 1; }
  .unpicked > .held { visibility: hidden; }
  .shot-name { color: #b4bac3; font-size: 13px; margin: 8px 0 4px; }
  .sliders { display: grid; grid-template-columns: max-content minmax(160px, 420px) 12ch max-content; gap: 4px 12px; align-items: center; margin: 6px 0 12px; }
  .sliders label { font-size: 13px; color: #9aa1ab; }
  .sliders output { font-size: 13px; }
  .sliders button { margin: 0; }
  .picks { position: sticky; top: 0; z-index: 2; background: #1a1d22; border: 1px solid #2a2e35; border-radius: 6px; padding: 6px 12px; margin: 0 0 16px; display: flex; gap: 12px; align-items: center; }
  .picks code { flex: 1; min-width: 0; background: #0b0c0e; padding: 2px 6px; border-radius: 3px; }
  .picks button, .picks a.preview { flex: none; margin: 0; }
  .picks[hidden] { display: none; }
  #picks-toggle { display: none; }
  /* A window too narrow for the picks beside the bar's buttons: the bar is its buttons, and Show picks opens the
     picks under them, so the bar never covers the page it sticks to. */
  @media (max-width: 720px) {
    .picks { flex-wrap: wrap; gap: 6px; }
    .picks > span { display: none; }
    #picks-toggle { display: inline-block; }
    .picks code { display: none; flex: none; order: 1; width: 100%; box-sizing: border-box; max-height: 40vh; overflow-y: auto; }
    .picks.open code { display: block; }
  }
</style>
'''

SCRIPT = '''
<script>
(function () {
  const store = JSON.parse(document.getElementById('frame-store').textContent);
  const gate = JSON.parse(document.getElementById('gate').textContent);
  const picks = Object.assign({}, gate.preselected);
  // The decisions the owner has picked by a click on one of their options.
  const judged = {};
  const recommend = document.getElementById('picks-recommended');
  const names = {};
  const titles = {};
  gate.decisions.forEach(function (d) {
    titles[d.id] = d.name;
    names[d.id] = {};
    d.options.forEach(function (o) { names[d.id][o.id] = o.name; });
  });
  const byId = {};
  gate.decisions.forEach(function (d) { byId[d.id] = d; });
  // Every stage, keyed by its element's id. A decision's stage shows the frame of its decision's pick. A pair's
  // stage asks nothing: it has no decision and no axes, and its sides are a button slider.
  const stages = gate.stages;
  const shots = {};
  const stops = {};
  const shotById = {};
  const sliderById = {};
  // Per stage and shot, the video frame its clips hold, and per stage whether its clip plays.
  const clipFrames = {};
  const clipPlaying = {};
  stages.forEach(function (stage) {
    shots[stage.id] = stage.shots[0].id;
    stops[stage.id] = {};
    shotById[stage.id] = {};
    sliderById[stage.id] = {};
    clipFrames[stage.id] = {};
    stage.shots.forEach(function (s) { shotById[stage.id][s.id] = s; clipFrames[stage.id][s.id] = (s.frame || 1) - 1; });
    stage.sliders.forEach(function (s) { sliderById[stage.id][s.id] = s; stops[stage.id][s.id] = s.default || s.stops[0].id; });
  });
  function options(stage) { return stage.decision ? byId[stage.decision].options : []; }
  // Whether a decision's pick changes the look under the other picks (its when).
  function applies(decision) {
    return Object.keys(decision.when || {}).every(function (other) { return decision.when[other].indexOf(picks[other]) >= 0; });
  }

  function shotSliders(stage) { return shotById[stage.id][shots[stage.id]].sliders || []; }

  // Per decision's stage, the decisions asked on it, in the order their buttons show.
  const onStage = {};
  stages.forEach(function (stage) {
    if (stage.decision) onStage[stage.id] = [byId[stage.decision]].concat(gate.decisions.filter(function (g) { return g.stage === stage.decision; }));
  });
  function picked(button) { return !!judged[button.dataset.decision] && picks[button.dataset.decision] === button.dataset.option; }
  function recommendable(d) { return !judged[d.id] && d.id in gate.recommended && applies(d); }
  function unpickedName(d, option) { return names[d.id][option] + (gate.recommended[d.id] === option ? ' (recommended)' : ''); }
  // The line over a stage: for each decision in open, which the owner has not picked, the option its frame shows, as
  // option(d) returns it.
  function unpickedText(stage, open, option) {
    if (!open.length) return '';
    return 'Not judged yet. Showing ' + open.map(function (d) {
      return (stage.length > 1 ? (d.label || d.name) + ': ' : '') + unpickedName(d, option(d));
    }).join('; ') + '. Click an option to pick it.';
  }
  Object.keys(onStage).forEach(function (id) {
    document.getElementById(id).querySelector('.unpicked > .held').textContent = unpickedText(onStage[id], onStage[id], function (a) {
      return a.options.map(function (o) { return o.id; }).reduce(function (x, y) { return unpickedName(a, y).length > unpickedName(a, x).length ? y : x; });
    });
  });

  const UNRENDERED = 'No round rendered this option on this shot.';
  // Shows text under a stage's frame, beside every caption its shot's frames can show, which hold its height.
  function setCaption(stage, text, nearest) {
    const cell = document.getElementById(stage.id).querySelector('.captions');
    const held = gate.frames.filter(function (f) { return f.stage === stage.id && f.shot === shots[stage.id] && f.caption; })
      .map(function (f) { return f.caption; }).concat([UNRENDERED]);
    const shown = cell.querySelector('.caption');
    shown.textContent = text;
    shown.className = nearest ? 'caption nearest' : 'caption';
    cell.replaceChildren(shown, ...held.map(function (line) {
      const el = document.createElement('div');
      el.className = 'held';
      el.setAttribute('aria-hidden', 'true');
      el.textContent = line;
      return el;
    }));
  }
  // Marks a stage with a file it could not decode, for a check to read, also when the stage shows another frame by
  // the time the decode fails.
  function marked(stage, file) { document.getElementById(stage.id).dataset.undecoded = file; }
  // Says under a stage that its frame could not be decoded, and marks the stage.
  function undecoded(stage, file, words) {
    setCaption(stage, words + file, true);
    marked(stage, file);
    layout(views[stage.id]);
  }

  // The frame a stage shows of a shot under picks and stops, the stage's own when left out.
  function find(stage, shot, chosen, at) {
    chosen = chosen || picks;
    at = at || stops[stage.id];
    const own = shotSliders(stage);
    const ofShot = gate.frames.filter(function (f) { return f.stage === stage.id && f.shot === shot; });
    let candidates = ofShot;
    const decision = stage.decision;
    if (decision) {
      candidates = ofShot.filter(function (f) { return f.picks[decision] === chosen[decision]; });
      if (candidates.length === 0) {
        // An option with no frame of the shot shows the frames of the nearest option that has one, the one before it
        // in the decision's order first.
        const order = options(stage).map(function (o) { return o.id; });
        const here = order.indexOf(chosen[decision]);
        const distance = function (id) { const i = order.indexOf(id); return i < here ? 2 * (here - i) - 1 : 2 * (i - here); };
        const held = ofShot.map(function (f) { return f.picks[decision]; });
        const near = held.reduce(function (best, id) { return best === null || distance(id) < distance(best) ? id : best; }, null);
        candidates = ofShot.filter(function (f) { return f.picks[decision] === near; });
      }
    }
    let best = null, bestScore = -1;
    candidates.forEach(function (f) {
      const score = stage.axes.filter(function (axis) { return f.picks[axis] === chosen[axis]; }).length
        + own.filter(function (s) { return f.stops && f.stops[s] === at[s]; }).length;
      if (score > bestScore) { best = f; bestScore = score; }
    });
    return best === null ? null : { frame: best, exact: bestScore === stage.axes.length + own.length };
  }
  // A pair's nearest frame is always of the side shown, so its side goes unsaid.
  function spell(stage, framePicks, frameStops) {
    // Several decisions can share an option name, so each pick is named with its decision.
    const parts = stage.axes.map(function (axis) {
      return (stage.axes.length > 1 ? (byId[axis].label || titles[axis]) + ': ' : '') + names[axis][framePicks[axis]];
    });
    shotSliders(stage).forEach(function (id) {
      const slider = sliderById[stage.id][id];
      const stop = slider.stops.find(function (s) { return s.id === frameStops[id]; });
      if (stop && !slider.side) parts.push(slider.name + ' ' + stop.name);
    });
    return parts.join(', ');
  }

  // Decoded frames, as canvases, the most recently used last.
  const decoded = new Map();
  const DECODED_KEPT = 64;
  // A linked page stores each frame's address, an embedded one its bytes.
  function extension(file) { return '.' + file.split('.').pop().toLowerCase(); }
  function isVideo(file) { return extension(file) in gate.videoTypes; }
  function frameSource(file) {
    if (gate.linked) return store[file];
    return 'data:image/' + extension(file).slice(1).replace('jpg', 'jpeg') + ';base64,' + store[file];
  }
  // An embedded video plays from a blob, made once, which seeks without decoding its text again.
  const blobs = {};
  function clipSource(file) {
    if (gate.linked) return store[file];
    if (!blobs[file]) {
      const text = atob(store[file]);
      const bytes = new Uint8Array(text.length);
      for (let i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
      blobs[file] = URL.createObjectURL(new Blob([bytes], { type: gate.videoTypes[extension(file)] }));
    }
    return blobs[file];
  }
  function loadImage(source) {
    return new Promise(function (resolve, reject) {
      const image = new Image();
      image.onload = function () { resolve(image); };
      image.onerror = reject;
      image.src = source;
    });
  }
  function keep(file, canvas) {
    decoded.delete(file);
    decoded.set(file, canvas);
    while (decoded.size > DECODED_KEPT) decoded.delete(decoded.keys().next().value);
    return canvas;
  }
  async function frameCanvas(file) {
    if (decoded.has(file)) return keep(file, decoded.get(file));
    const entry = store[file];
    let canvas;
    if (typeof entry === 'string') {
      const image = await loadImage(frameSource(file));
      canvas = document.createElement('canvas');
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      canvas.getContext('2d').drawImage(image, 0, 0);
    } else {
      const base = await frameCanvas(entry.base);
      canvas = document.createElement('canvas');
      canvas.width = base.width;
      canvas.height = base.height;
      const context = canvas.getContext('2d');
      context.drawImage(base, 0, 0);
      if (entry.at.length > 0) {
        const atlas = await loadImage('data:image/webp;base64,' + entry.tiles);
        const across = Math.floor(atlas.naturalWidth / entry.tile);
        entry.at.forEach(function (at, i) {
          const sx = (i % across) * entry.tile, sy = Math.floor(i / across) * entry.tile;
          const w = Math.min(entry.tile, canvas.width - at[0]), h = Math.min(entry.tile, canvas.height - at[1]);
          context.clearRect(at[0], at[1], w, h);
          context.drawImage(atlas, sx, sy, w, h, at[0], at[1], w, h);
        });
      }
    }
    return keep(file, canvas);
  }
  // A ring around a shot's box, past the middle of each side and through its corners, which a
  // figure rarely fills. Dark under light, so it reads on any frame.
  function ring(context, box, frameWidth) {
    const reach = 0.62;
    const x = (box[0] + box[2]) / 2, y = (box[1] + box[3]) / 2;
    const rx = (box[2] - box[0]) * reach, ry = (box[3] - box[1]) * reach;
    const width = Math.max(2, frameWidth / 640);  // 3 pixels on a 1920 frame
    [['#000', width * 2], ['#ffe14d', width]].forEach(function (pass) {
      context.strokeStyle = pass[0];
      context.lineWidth = pass[1];
      context.beginPath();
      context.ellipse(x, y, rx, ry, 0, 0, 2 * Math.PI);
      context.stroke();
    });
  }
  function draw(target, source, shot) {
    const context = target.getContext('2d');
    const crops = shot.crops;
    if (!crops) {
      target.width = source.width;
      target.height = source.height;
      target.className = '';
      context.drawImage(source, 0, 0);
      (shot.marks || []).forEach(function (box) { ring(context, box, source.width); });
      return;
    }
    const gap = gate.cropGap, scale = crops.scale || 1;
    const width = Math.max.apply(null, crops.boxes.map(function (b) { return b[2] - b[0]; }));
    const height = crops.boxes.reduce(function (sum, b) { return sum + b[3] - b[1]; }, 0) + gap * (crops.boxes.length - 1);
    target.width = width * scale;
    target.height = height * scale;
    target.className = 'crops';
    context.imageSmoothingEnabled = false;
    context.fillStyle = '#3c4048';
    context.fillRect(0, 0, target.width, target.height);
    let y = 0;
    crops.boxes.forEach(function (b) {
      const w = b[2] - b[0], h = b[3] - b[1];
      context.drawImage(source, b[0], b[1], w, h, 0, y * scale, w * scale, h * scale);
      y += h + gap;
    });
  }

  // Per stage, a decision's, a pair's or a reference's, how it shows its frame: size, 0 for the whole frame, else the
  // screen pixels it shows each frame pixel at, such as 1 for full size; and while it shows a size, center, the
  // frame pixel it holds at the middle of its window. A size counts device pixels, so 1 is full size at any
  // display scale.
  const views = {};
  const viewOfStage = new Map();
  function stageOf(id) { return document.getElementById(id).querySelector('.stage'); }
  function shown(stage) {
    return Array.prototype.find.call(stage.children, function (el) { return el.style.display !== 'none'; });
  }
  function natural(el) {
    if (el.tagName === 'IMG') return [el.naturalWidth, el.naturalHeight];
    if (el.tagName === 'VIDEO') return [el.videoWidth, el.videoHeight];
    return [el.width, el.height];
  }
  function ready(el) { return Boolean(el) && natural(el)[0] > 0; }
  // Scales this close count as one, so rounding in the layout never makes two sizes of one.
  const NEAR = 0.005;
  function same(a, b) { return Math.abs(a - b) <= NEAR * Math.max(a, b); }
  // A pinch enlarges the page without changing its layout or devicePixelRatio.
  function pinch() { return window.visualViewport ? visualViewport.scale : 1; }
  // The frame pixels across an element, which a shot's crops draw enlarged.
  function across(view, el) {
    const crops = view.shot().crops;
    return natural(el)[0] / ((crops && crops.scale) || 1);
  }
  // The CSS pixels of height a window may take to hold a shot's focus: what the stage's buttons above it, the
  // lines under it and the sticky picks leave of the browser window.
  function roomHeight(view) {
    holdPicks();
    let chrome = view.stage.getBoundingClientRect().top - view.host.getBoundingClientRect().top + document.querySelector('.picks').offsetHeight + 32;
    for (let el = view.stage.nextElementSibling; el; el = el.nextElementSibling) chrome += el.offsetHeight;
    return innerHeight - chrome;
  }
  // The window's CSS pixels across and down while the element's shot is shown. A stated width or crops set it.
  // Otherwise it is the frame's shape fitted to the page's width and gate.share of the browser window's height,
  // widened to hold the shot's largest focus at full size where the room allows. A small frame gets the whole
  // window too, so its larger sizes have room.
  function windowBox(view, el) {
    const shot = view.shot(), pixels = natural(el), aspect = pixels[1] / pixels[0], room = view.room();
    let width;
    if (shot.width) width = Math.min(shot.width, room);
    else if (shot.crops) width = Math.min(pixels[0] / devicePixelRatio, room);
    else width = Math.min(room, gate.share * innerHeight / aspect);
    const box = [width, width * aspect], reach = shot.size === 'full' && view.reach();
    if (!reach) return box;
    return [Math.max(box[0], Math.min(reach[0] / devicePixelRatio, room)),
            Math.max(box[1], Math.min(reach[1] / devicePixelRatio, roomHeight(view)))];
  }
  // The CSS pixels across of the element's whole frame: fitted to its window, and no larger than full size unless
  // the shot states its width, so a whole frame is never blended above full size.
  function wholeWidth(view, el, box) {
    const pixels = natural(el), fitted = Math.min(box[0], box[1] * pixels[0] / pixels[1]);
    return view.shot().width ? fitted : Math.min(fitted, pixels[0] / devicePixelRatio);
  }
  // The screen pixels a frame pixel takes at the whole frame.
  function wholeScale(view, el) {
    return wholeWidth(view, el, windowBox(view, el)) * devicePixelRatio / across(view, el);
  }
  // The named sizes past its whole frame that a stage shows its frame at. A small frame's whole frame is often at
  // full size already.
  function larger(view, el) {
    const whole = wholeScale(view, el);
    return [1, gate.enlarged].filter(function (size) { return size > whole * (1 + NEAR); });
  }
  // The frame pixel a size opens on: the middle of the frame's focus, else of its shot's, else of the frame.
  function middle(view, el) {
    const box = view.focus();
    if (box) return [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2];
    const k = natural(el)[0] / across(view, el);
    return [natural(el)[0] / k / 2, natural(el)[1] / k / 2];
  }
  function place(view, el) {
    const k = el.getBoundingClientRect().width / across(view, el);
    view.stage.scrollLeft = view.center[0] * k - view.stage.clientWidth / 2;
    view.stage.scrollTop = view.center[1] * k - view.stage.clientHeight / 2;
  }
  function layout(view) {
    const stage = view.stage, el = shown(stage);
    let zoomed = view.size > 0;
    // The Size buttons and text first, since roomHeight measures the row they are on.
    tell(view);
    if (!ready(el)) {
      stage.classList.remove('zoomed');
      return;
    }
    // A size the whole frame already reaches is the whole frame, as for a small frame on a full-size shot.
    if (view.size && view.size <= wholeScale(view, el) * (1 + NEAR)) {
      view.size = 0;
      zoomed = false;
      tell(view);
    }
    stage.classList.toggle('zoomed', zoomed);
    const box = windowBox(view, el);
    stage.style.width = box[0] + 'px';
    stage.style.height = box[1] + 'px';
    // A reference's caption and Size row wrap to its window's width, so references lie side by side.
    if (view.reference) view.host.style.width = box[0] + 2 + 'px';
    // At a display scale of 3, a frame of 1,600 rows laid out 533.33 CSS pixels tall drops a row on screen. Laid
    // out at its screen pixels and shrunk by a transform, it covers them exactly. At a scale halfway between whole
    // numbers, such as 150%, a scroll of a whole number of CSS pixels can leave a frame pixel's edge on a screen
    // pixel's middle, and Chrome then draws a few scattered lines from the neighboring frame line, whatever the layout.
    const ratio = devicePixelRatio;
    Array.prototype.forEach.call(stage.children, function (child) {
      if (!natural(child)[0]) return;
      const width = zoomed ? across(view, child) * view.size / ratio : wholeWidth(view, child, box);
      const height = width * natural(child)[1] / natural(child)[0];
      child.style.width = width * ratio + 'px';
      child.style.height = height * ratio + 'px';
      child.style.transform = 'scale(' + 1 / ratio + ')';
      // The window scrolls only over the frame as drawn. Without these margins it scrolls over the larger layout
      // box: at a display scale of 2, a whole frame scrolls its own width past its edge.
      child.style.marginRight = width - width * ratio + 'px';
      child.style.marginBottom = height - height * ratio + 'px';
      // A frame narrower or shorter than its window sits in the window's middle, at every size.
      child.style.marginLeft = Math.max(0, (box[0] - width) / 2) + 'px';
      child.style.marginTop = Math.max(0, (box[1] - height) / 2) + 'px';
    });
    // At a whole number of screen pixels a frame pixel, each screen pixel takes one frame pixel's color. A display
    // scale such as 125% puts a frame pixel between two screen pixels, where a browser would blend its neighbors.
    // Between whole numbers, nearest pixels would double every few rows, so the browser blends.
    const scale = el.getBoundingClientRect().width * devicePixelRatio / across(view, el);
    stage.classList.toggle('pixels', scale >= 1 - NEAR && same(scale, Math.round(scale)));
    stage.classList.toggle('fit', !zoomed && larger(view, el).length > 0);
    if (zoomed) {
      if (!view.center) view.center = middle(view, el);
      place(view, el);
    }
    tell(view);
  }
  // Shows a stage at a size, on the middle of its focus. A press of the size shown brings the focus back.
  function choose(view, size) {
    view.size = size;
    view.center = null;
    layout(view);
  }
  // Shows a stage at a size, keeping the frame pixel under the client point where it is.
  function zoomAt(view, size, x, y) {
    const stage = view.stage, el = shown(stage);
    const box = el.getBoundingClientRect(), k = box.width / across(view, el);
    const spot = [(x - box.left) / k, (y - box.top) / k];
    view.size = size;
    view.center = size ? spot : null;
    layout(view);
    if (!size) return;
    const frame = stage.getBoundingClientRect(), after = el.getBoundingClientRect().width / across(view, el);
    view.center = [spot[0] + (frame.left + stage.clientLeft + stage.clientWidth / 2 - x) / after,
                   spot[1] + (frame.top + stage.clientTop + stage.clientHeight / 2 - y) / after];
    place(view, el);
  }
  // The size a notch of the wheel goes to: a multiple of a quarter of full size below it, a whole number from it
  // up, so the stage never rests at a blended scale above full size. Down past the whole frame is the whole frame.
  const QUARTERS = 4;
  // A notch moves at least this much of full size, so a whole frame just under a quarter does not step by 1%.
  const LEAST = 0.05;
  function notched(view, el, up) {
    const whole = wholeScale(view, el), now = view.size || whole;
    if (up) {
      const next = now < 1 - NEAR ? Math.min(1, (Math.floor((now + LEAST) * QUARTERS + NEAR) + 1) / QUARTERS)
        : Math.min(gate.zoomMax, Math.floor(now + NEAR) + 1);
      return next > now + NEAR ? next : view.size;
    }
    const next = now > 1 + NEAR ? Math.ceil(now - NEAR) - 1 : (Math.ceil((now - LEAST) * QUARTERS - NEAR) - 1) / QUARTERS;
    return next > whole * (1 + NEAR) ? next : 0;
  }
  const touch = matchMedia('(hover: none)').matches;
  const SIZE_NAMES = { 0: 'Whole frame', 1: 'Full size' };
  SIZE_NAMES[gate.enlarged] = 'Enlarged';
  // Says the scale a stage shows its frame at, with a button for each named size it can show.
  function tell(view) {
    const el = shown(view.stage), sizes = [0].concat(ready(el) ? larger(view, el) : []);
    const holder = view.row.querySelector('.sizes');
    if (holder.dataset.sizes !== sizes.join()) {
      holder.dataset.sizes = sizes.join();
      holder.replaceChildren.apply(holder, sizes.map(function (size) {
        const b = document.createElement('button');
        b.className = 'view';
        b.dataset.size = String(size);
        b.textContent = SIZE_NAMES[size];
        b.addEventListener('click', function () { choose(view, size); });
        return b;
      }));
    }
    let named = false;
    holder.querySelectorAll('button').forEach(function (b) {
      const on = same(Number(b.dataset.size), view.size);
      named = named || on;
      press(b, on);
    });
    const line = view.row.querySelector('.scale');
    let words = '', unnamed = false;
    if (ready(el)) {
      const width = el.getBoundingClientRect().width, screen = width * devicePixelRatio / across(view, el), scale = screen * pinch();
      words = Math.abs(scale - 1) >= NEAR ? Math.round(scale * 100) + '% of full size.'
        : touch ? 'Full size.' : 'Full size: one frame pixel to one screen pixel.';
      // A shot with a width is judged against the width its viewer sees it at.
      if (!view.size && view.shot().width) words = 'Shown ' + Math.round(width) + ' pixels wide, ' + words.charAt(0).toLowerCase() + words.slice(1);
      if (view.size) words += touch ? ' Drag to move.' : ' Drag to move, Escape for the whole frame.';
      else if (larger(view, el).length) words += touch ? ' Tap to zoom.' : ' Click or scroll to zoom.';
      // A scale no button names, between whole numbers, is blended, and must not pass for full size.
      unnamed = !named && !same(screen, Math.round(screen));
    }
    line.textContent = words;
    line.classList.toggle('unnamed', unnamed);
  }
  // The stage the owner last pressed or zoomed takes Escape, and the arrow keys where it shows a video, while it
  // is on screen.
  let active = null;
  document.addEventListener('pointerdown', function (event) {
    if (!event.target.closest('.stage-host')) active = null;
  });

  // A stage takes a mouse wheel once the pointer has moved over it since the page last scrolled, or after a press
  // on it, so a reader scrolling the page keeps scrolling it when a stage passes under a still pointer. After a
  // scroll Chrome sends a mousemove at the same screen point to the element now under the pointer, which is no move.
  // pointerAt is the mouse's last place in the browser window, which F reads.
  let armed = null, pointer = null, pointerAt = null;
  document.addEventListener('pointermove', function (event) {
    if (event.pointerType !== 'mouse') return;
    pointerAt = [event.clientX, event.clientY];
    if (pointer && pointer[0] === event.screenX && pointer[1] === event.screenY) return;
    pointer = [event.screenX, event.screenY];
    const stage = event.target.closest && event.target.closest('.stage');
    armed = stage ? viewOfStage.get(stage) : null;
  });
  addEventListener('scroll', function () { armed = null; }, { passive: true });
  document.addEventListener('mouseout', function (event) { if (!event.relatedTarget) pointerAt = null; });
  // A pinch arrives as many events. One that comes more than PINCH_GAP ms after the last starts a new pinch from
  // the scale shown.
  const PINCH_GAP = 400;
  let pinching = null, pinchedAt = 0;
  // A mouse's notch has a wheelDeltaY of 120. Chrome 157 gives a notch Playwright sends at a display scale of 125%
  // as 96, 120 over the scale, so a scaled 120 either way counts. A touchpad's scroll is many small deltas.
  function notch(event) {
    if (event.deltaMode) return true;
    const units = [event.wheelDeltaY, event.wheelDeltaY * devicePixelRatio, event.wheelDeltaY / devicePixelRatio];
    return event.wheelDeltaY !== 0 && units.some(function (units) {
      return Math.abs(units - Math.round(units)) < 0.01 && Math.round(units) % 120 === 0;
    });
  }
  function wheel(over, event) {
    const now = performance.now();
    // Chrome sends a touchpad's pinch as the wheel with Ctrl. A pinch never means a scroll, so it zooms the stage
    // under the pointer at once. Ctrl and a mouse's wheel zoom the browser.
    if (event.ctrlKey) {
      if (notch(event)) return;
      const view = over;
      if (!ready(shown(view.stage))) return;
      event.preventDefault();
      const el = shown(view.stage), whole = wholeScale(view, el);
      if (pinching !== view || now - pinchedAt > PINCH_GAP) view.pinched = view.size || whole;
      pinching = active = view;
      pinchedAt = now;
      view.pinched = Math.max(whole, Math.min(gate.zoomMax, view.pinched * Math.exp(-event.deltaY / 100)));
      const size = view.pinched <= whole * (1 + NEAR) ? 0 : view.pinched > 1 ? Math.round(view.pinched) : view.pinched;
      if (!same(size, view.size)) zoomAt(view, size, event.clientX, event.clientY);
      return;
    }
    const view = armed === over ? over : null;
    if (!view || !ready(shown(view.stage))) return;
    // On a touchpad two fingers mean a scroll, so they pan a zoomed frame.
    if (!notch(event)) {
      if (!view.size) return;
      event.preventDefault();
      view.stage.scrollLeft += event.deltaX;
      view.stage.scrollTop += event.deltaY;
      active = view;
      return;
    }
    const up = event.deltaY < 0;
    event.preventDefault();
    active = view;
    const size = notched(view, shown(view.stage), up);
    if (!same(size, view.size)) zoomAt(view, size, event.clientX, event.clientY);
  }

  function sizing(view) {
    const stage = view.stage;
    views[view.id] = view;
    viewOfStage.set(stage, view);
    view.host.addEventListener('pointerdown', function () { active = view; });
    view.host.addEventListener('focusin', function () { active = view; });
    stage.addEventListener('pointerdown', function () { armed = view; });
    stage.addEventListener('wheel', function (event) { wheel(view, event); }, { passive: false });
    stage.querySelector('img').addEventListener('load', function () { layout(view); });
    addEventListener('resize', function () { layout(view); });
    if (window.visualViewport) visualViewport.addEventListener('resize', function () { tell(view); });
    // A click on a spot of the whole frame shows the next size up, with that spot under the pointer.
    stage.addEventListener('click', function (event) {
      const el = shown(stage);
      if (view.size || event.target === stage || !ready(el)) return;
      const next = larger(view, el)[0];
      if (next) zoomAt(view, next, event.clientX, event.clientY);
    });
    // The frame pixel at the middle of the window follows a drag and a finger's pan.
    stage.addEventListener('scroll', function () {
      const el = shown(stage);
      if (!view.size || !ready(el)) return;
      const k = el.getBoundingClientRect().width / across(view, el);
      view.center = [(stage.scrollLeft + stage.clientWidth / 2 - parseFloat(el.style.marginLeft || 0)) / k,
                     (stage.scrollTop + stage.clientHeight / 2 - parseFloat(el.style.marginTop || 0)) / k];
    });
    let drag = null;
    stage.addEventListener('pointerdown', function (event) {
      if (!view.size || event.button !== 0 || event.pointerType === 'touch' && getComputedStyle(stage).overflowX !== 'hidden') return;
      drag = { x: event.clientX, y: event.clientY, left: stage.scrollLeft, top: stage.scrollTop };
      stage.setPointerCapture(event.pointerId);
      stage.classList.add('dragging');
      event.preventDefault();
    });
    stage.addEventListener('pointermove', function (event) {
      if (!drag) return;
      stage.scrollLeft = drag.left - (event.clientX - drag.x);
      stage.scrollTop = drag.top - (event.clientY - drag.y);
    });
    ['pointerup', 'pointercancel'].forEach(function (type) {
      stage.addEventListener(type, function () { drag = null; stage.classList.remove('dragging'); });
    });
  }

  // The frames one click away from what a stage shows of its shot: under each other option of its decision, and at
  // each other stop of each button slider.
  function neighbors(stage) {
    const shot = shots[stage.id], found = [];
    options(stage).forEach(function (option) {
      if (option.id === picks[stage.decision]) return;
      const chosen = Object.assign({}, picks);
      chosen[stage.decision] = option.id;
      found.push(find(stage, shot, chosen));
    });
    shotSliders(stage).forEach(function (id) {
      const slider = sliderById[stage.id][id];
      if (!slider.buttons) return;
      slider.stops.forEach(function (stop) {
        if (stop.id === stops[stage.id][id]) return;
        const at = Object.assign({}, stops[stage.id]);
        at[id] = stop.id;
        found.push(find(stage, shot, picks, at));
      });
    });
    return found.filter(Boolean);
  }
  // Per stage, a video element per clip it showed, the most recently used last, so a click back to
  // an option or a stop shows its clip without loading it again. A stage keeps the clips of two
  // shots, each shot's shown clip and those one click away, so the clips of one shot, which it seeks
  // together, never push each other out, and a click back to the shot before finds its clips loaded.
  const videos = {};
  const kept = {};
  stages.forEach(function (stage) {
    videos[stage.id] = new Map();
    kept[stage.id] = 2 * Math.max.apply(null, stage.shots.map(function (shot) {
      return (shot.sliders || []).reduce(function (sum, id) {
        const slider = sliderById[stage.id][id];
        return sum + (slider.buttons ? slider.stops.length - 1 : 0);
      }, Math.max(1, options(stage).length));
    }));
  });
  function videoOf(stage, file) {
    const clips = videos[stage.id];
    let video = clips.get(file);
    if (video) {
      clips.delete(file);
      clips.set(file, video);
      return video;
    }
    video = document.createElement('video');
    video.muted = true;
    video.loop = true;
    video.playsInline = true;
    video.preload = 'auto';
    video.style.display = 'none';
    video.dataset.file = file;
    video.addEventListener('loadedmetadata', function () { if (shown(stageOf(stage.id)) === video) layout(views[stage.id]); });
    video.src = clipSource(file);
    stageOf(stage.id).appendChild(video);
    clips.set(file, video);
    for (const [old, el] of clips) {
      if (clips.size <= kept[stage.id]) break;
      if (el.style.display !== 'none') continue;
      el.removeAttribute('src');
      el.load();
      el.remove();
      clips.delete(old);
    }
    return video;
  }
  function lastFrame(file) { return gate.clips[file].frames - 1; }
  // A frame is sought at its middle, so the seek lands on it however the stream rounds its times.
  function seek(video, frame) {
    return new Promise(function (resolve, reject) {
      // An element that failed once fires no second error.
      if (video.error) { reject(video.error); return; }
      video.addEventListener('error', reject, { once: true });
      function done() {
        video.removeEventListener('error', reject);
        resolve();
      }
      function go() {
        const time = (frame + 0.5) / gate.clips[video.dataset.file].fps;
        if (!video.seeking && video.readyState >= 2 && Math.abs(video.currentTime - time) < 1e-3) { done(); return; }
        video.addEventListener('seeked', done, { once: true });
        video.currentTime = time;
      }
      if (video.readyState >= 1) { go(); return; }
      video.addEventListener('loadedmetadata', go, { once: true });
    });
  }
  // While a clip plays, its stage's frame is the frame on screen, read from each presented frame:
  // currentTime runs up to two frames behind it, so a pause read from currentTime steps back.
  // A stage follows one clip at a time, so a pause and a play do not leave two readers running.
  const followed = {};
  function follow(stage, video) {
    const before = followed[stage.id];
    if (before) before.video.cancelVideoFrameCallback(before.handle);
    function next() {
      followed[stage.id] = { video: video, handle: video.requestVideoFrameCallback(function (now, presented) {
        if (!clipPlaying[stage.id] || shownClip(stage) !== video) return;
        const clip = gate.clips[video.dataset.file];
        clipFrames[stage.id][shots[stage.id]] = Math.min(clip.frames - 1, Math.round(presented.mediaTime * clip.fps));
        clipControls(stage, video.dataset.file);
        next();
      }) };
    }
    next();
  }
  function shownClip(stage) {
    const el = shown(stageOf(stage.id));
    return el && el.tagName === 'VIDEO' ? el : null;
  }
  function clipControls(stage, file) {
    const row = document.getElementById(stage.id).querySelector('.frame-controls');
    if (!row) return;
    // Hidden, not removed, so the shot buttons under it stay put.
    row.style.visibility = file ? '' : 'hidden';
    if (!file) return;
    const frame = clipFrames[stage.id][shots[stage.id]];
    const input = row.querySelector('input');
    input.max = String(lastFrame(file));
    input.value = String(frame);
    row.querySelector('output').textContent = 'Frame ' + (frame + 1) + ' of ' + gate.clips[file].frames;
    row.querySelector('button[data-clip-play]').textContent = clipPlaying[stage.id] ? 'Pause' : 'Play';
  }
  // Shows a clip at its stage's frame. The frame shown before stays until the clip has sought, so
  // the stage never goes blank between two options.
  function showClip(stage, file, token) {
    const pane = stageOf(stage.id);
    const target = videoOf(stage, file);
    if (clipPlaying[stage.id] && shownClip(stage) === target) return;
    const frame = clipFrames[stage.id][shots[stage.id]];
    if (!clipPlaying[stage.id]) target.pause();
    seek(target, frame).then(function () {
      if (tokens[stage.id] !== token) return;
      Array.prototype.forEach.call(pane.children, function (el) {
        if (el === target) return;
        el.style.display = 'none';
        if (el.tagName === 'VIDEO') el.pause();
      });
      target.style.display = '';
      if (clipPlaying[stage.id]) {
        // A pause before playback starts rejects play(), which is no fault.
        target.play().catch(function () {});
        follow(stage, target);
      }
      layout(views[stage.id]);
      clipControls(stage, file);
    }, function () {
      if (tokens[stage.id] !== token) return marked(stage, file);
      // Nothing stays on the stage, so the option picked last is never shown another option's frame.
      Array.prototype.forEach.call(pane.children, function (el) {
        el.style.display = 'none';
        if (el.tagName === 'VIDEO') el.pause();
      });
      undecoded(stage, file, 'This video could not be decoded: ');
      clipPlaying[stage.id] = false;
      clipControls(stage, file);
    });
    if (clipPlaying[stage.id]) return;
    // The clips one click away seek to the frame too, so a click to one shows it at once.
    neighbors(stage).forEach(function (other) {
      if (isVideo(other.frame.file)) seek(videoOf(stage, other.frame.file), frame).catch(function () {});
    });
    // Touches the shown clip again, so the preloads are evicted before it.
    videoOf(stage, file);
  }
  function setClipPlaying(stage, on) {
    const video = shownClip(stage);
    if (!video || !!clipPlaying[stage.id] === on) return;
    clipPlaying[stage.id] = on;
    if (on) {
      video.play().catch(function () {});
      follow(stage, video);
      clipControls(stage, video.dataset.file);
      return;
    }
    video.pause();
    // Seeks the paused clip to the middle of the last frame shown, the frame the counter names.
    render();
  }
  function stepClip(stage, delta) {
    const video = shownClip(stage);
    if (!video) return;
    setClipPlaying(stage, false);
    const shot = shots[stage.id];
    clipFrames[stage.id][shot] = Math.max(0, Math.min(lastFrame(video.dataset.file), clipFrames[stage.id][shot] + delta));
    render();
  }

  const tokens = {};
  function render() {
    stages.forEach(function (stage) {
      // Every pass takes a new token, so a decode still pending from an earlier pass never draws
      // over what this pass shows.
      const token = (tokens[stage.id] || 0) + 1;
      tokens[stage.id] = token;
      const box = document.getElementById(stage.id);
      delete box.dataset.undecoded;
      const shot = shotById[stage.id][shots[stage.id]];
      if (stage.decision) {
        box.querySelectorAll('button[data-option]').forEach(function (b) { press(b, picked(b)); });
        box.querySelector('.unpicked > :first-child').textContent = unpickedText(onStage[stage.id],
          onStage[stage.id].filter(function (d) { return !judged[d.id] && applies(d); }), function (d) { return picks[d.id]; });
        box.querySelectorAll('.tradeoffs').forEach(function (line) {
          const asked = byId[line.dataset.tradeoffs], on = applies(asked) ? picks[asked.id] : null;
          Array.prototype.forEach.call(line.children, function (el) { el.classList.toggle('on', el.dataset.for === on); });
        });
      }
      box.querySelectorAll('button[data-shot]').forEach(function (b) { press(b, shots[stage.id] === b.dataset.shot); });
      const flips = box.querySelector('.side-row .flip');
      if (flips) {
        // A shot that gives one side shows its name in place of the flip.
        flips.classList.toggle('off', !!shot.side);
        box.querySelectorAll('.side-row .one-side').forEach(function (el) { el.classList.toggle('off', el.dataset.side !== shot.side); });
      }
      const own = shot.sliders || [];
      box.querySelectorAll('[data-slider-row]').forEach(function (el) { el.style.display = own.indexOf(el.dataset.sliderRow) >= 0 ? '' : 'none'; });
      box.querySelectorAll('button[data-stop-of]').forEach(function (b) { press(b, stops[stage.id][b.dataset.stopOf] === b.dataset.stop); });
      box.querySelectorAll('input[data-slider]').forEach(function (input) {
        const slider = sliderById[stage.id][input.dataset.slider];
        const index = slider.stops.findIndex(function (s) { return s.id === stops[stage.id][slider.id]; });
        input.value = String(index);
        box.querySelector('output[data-slider="' + slider.id + '"]').textContent = slider.stops[index].name;
      });
      const found = find(stage, shots[stage.id]);
      const image = box.querySelector('img');
      const canvas = box.querySelector('canvas');
      const isVideoFrame = found !== null && isVideo(found.frame.file);
      clipControls(stage, isVideoFrame ? found.frame.file : null);
      if (!isVideoFrame) {
        clipPlaying[stage.id] = false;
        box.querySelectorAll('video').forEach(function (video) { video.pause(); video.style.display = 'none'; });
      }
      if (found === null) {
        image.removeAttribute('src');
        image.style.display = '';
        canvas.style.display = 'none';
        setCaption(stage, UNRENDERED, true);
        layout(views[stage.id]);
        return;
      }
      // The buttons show the picks, so an exact frame's caption is only its own.
      setCaption(stage, [found.exact ? '' : 'No round rendered ' + spell(stage, picks, stops[stage.id])
        + '. Showing the nearest rendered frame: ' + spell(stage, found.frame.picks, found.frame.stops || {}) + '.',
        found.frame.caption || ''].filter(Boolean).join(' '), !found.exact);
      const file = found.frame.file;
      if (isVideoFrame) {
        showClip(stage, file, token);
        return;
      }
      if (typeof store[file] === 'string' && own.length === 0 && !shot.crops && !shot.marks) {
        // A browser plays an animated PNG or WebP as it is.
        const source = frameSource(file);
        // An error from a picture since replaced or removed is not this one's.
        image.onerror = function () {
          if (image.getAttribute('src') !== source) return;
          if (tokens[stage.id] !== token) return marked(stage, file);
          image.style.display = 'none';
          undecoded(stage, file, 'This frame could not be decoded: ');
        };
        image.src = source;
        image.style.display = '';
        canvas.style.display = 'none';
        // A picture still loading shows the one before it, so its load lays the stage out instead, on its own
        // size and middle.
        if (image.complete && image.naturalWidth) layout(views[stage.id]);
        return;
      }
      frameCanvas(file).then(function (source) {
        if (tokens[stage.id] !== token) return;
        draw(canvas, source, shot);
        // A check reads which file the canvas draws, as an image's source says it.
        canvas.dataset.file = file;
        canvas.style.display = '';
        image.style.display = 'none';
        layout(views[stage.id]);
      }, function () {
        if (tokens[stage.id] !== token) return marked(stage, file);
        canvas.style.display = 'none';
        undecoded(stage, file, 'This frame could not be decoded: ');
      });
    });
    document.querySelectorAll('.unstaged button[data-option]').forEach(function (b) { press(b, picked(b)); });
    recommend.disabled = !gate.decisions.some(recommendable);
    document.querySelectorAll('button[data-option]').forEach(function (b) {
      const d = byId[b.dataset.decision];
      b.disabled = !applies(d);
      b.title = b.disabled
        ? 'Does not apply under your answer to ' + ruledOutBy(d).map(quoted).join(' and ') + '.'
        : (b.dataset.tooltip || '');
    });
    document.querySelectorAll('a.preview').forEach(function (a) { a.href = a.dataset.page + '#' + encodeURIComponent(JSON.stringify(picks)); });
    document.getElementById('picks-text').textContent = gate.decisions.map(pickText).join('; ');
    picksHeight();
  }
  // The picks bar holds the height of its longest text, each decision at its longest pick, so a click that wraps
  // the bar moves no stage's window, whose height roomHeight measures under the bar. Each reader of the bar's
  // height holds it first, since the width of the window sets it.
  function holdPicks() {
    const text = document.getElementById('picks-text'), shown = text.textContent;
    text.style.minHeight = '';
    text.textContent = gate.decisions.map(function (d) {
      const said = ['not judged'].concat(Object.keys(d.when || {}).length ? ['does not apply'] : [], d.options.map(function (o) { return o.name; }));
      return (d.label || d.name) + ': ' + said.reduce(function (a, b) { return b.length > a.length ? b : a; });
    }).join('; ');
    text.style.minHeight = getComputedStyle(text).height;
    text.textContent = shown;
  }
  // A stage's link scrolls it to just under the sticky picks bar, whose height follows its longest text.
  function picksHeight() {
    holdPicks();
    document.documentElement.style.setProperty('--picks-height', document.querySelector('.picks').offsetHeight + 'px');
  }
  addEventListener('resize', picksHeight);
  const picksToggle = document.getElementById('picks-toggle');
  picksToggle.addEventListener('click', function () {
    const open = document.querySelector('.picks').classList.toggle('open');
    picksToggle.textContent = open ? 'Hide picks' : 'Show picks';
    picksToggle.setAttribute('aria-expanded', String(open));
    picksHeight();
  });
  function press(button, on) {
    button.classList.toggle('on', on);
    button.setAttribute('aria-pressed', String(on));
  }
  function pickText(d) {
    return (d.label || d.name) + ': ' + (applies(d) ? pickName(d) : 'does not apply');
  }
  function ruledOutBy(d) {
    return Object.keys(d.when).filter(function (other) { return d.when[other].indexOf(picks[other]) < 0; }).map(function (other) { return byId[other]; });
  }
  function quoted(d) { return '"' + d.name + '"'; }
  function pickName(d) { return judged[d.id] ? names[d.id][picks[d.id]] : 'not judged'; }
  function copyPick(d) { return quoted(d) + ' Pick: ' + pickName(d); }
  function copyText(d) {
    return applies(d) ? copyPick(d) : quoted(d) + ' does not apply under ' + ruledOutBy(d).map(copyPick).join(' and ') + '.';
  }

  const sweeps = {};
  function stopSweep(id) {
    const sweep = sweeps[id];
    if (!sweep) return;
    clearInterval(sweep.timer);
    sweep.button.textContent = 'Play';
    delete sweeps[id];
  }
  document.querySelectorAll('button[data-option]').forEach(function (b) {
    b.addEventListener('click', function () { picks[b.dataset.decision] = b.dataset.option; judged[b.dataset.decision] = true; render(); });
  });
  // A pick can change whether another decision applies, so each pick finds the next decision afresh.
  recommend.addEventListener('click', function () {
    for (let d; (d = gate.decisions.find(recommendable)); ) { picks[d.id] = gate.recommended[d.id]; judged[d.id] = true; }
    render();
  });
  document.querySelectorAll('button[data-shot]').forEach(function (b) {
    b.addEventListener('click', function () {
      const id = b.dataset.stage;
      stopSweep(id);
      setClipPlaying(views[id].staged, false);
      shots[id] = b.dataset.shot;
      views[id].size = 0;
      views[id].center = null;
      render();
    });
  });
  document.querySelectorAll('button[data-stop-of]').forEach(function (b) {
    b.addEventListener('click', function () {
      stopSweep(b.dataset.stage);
      stops[b.dataset.stage][b.dataset.stopOf] = b.dataset.stop;
      render();
    });
  });
  document.querySelectorAll('input[data-slider]').forEach(function (input) {
    input.addEventListener('input', function () {
      const id = input.dataset.stage;
      stopSweep(id);
      stops[id][input.dataset.slider] = sliderById[id][input.dataset.slider].stops[Number(input.value)].id;
      render();
    });
  });
  document.querySelectorAll('button[data-play]').forEach(function (b) {
    b.addEventListener('click', function () {
      const stage = b.dataset.stage, id = b.dataset.play;
      const sweeping = sweeps[stage] && sweeps[stage].slider === id;
      stopSweep(stage);
      if (sweeping) return;
      const slider = sliderById[stage][id];
      const last = slider.stops.length - 1;
      let step = 1;
      b.textContent = 'Stop';
      sweeps[stage] = { slider: id, button: b, timer: setInterval(function () {
        const index = slider.stops.findIndex(function (s) { return s.id === stops[stage][id]; });
        let next;
        if (slider.wrap) {
          next = (index + 1) % slider.stops.length;
        } else {
          if (index + step > last || index + step < 0) step = -step;
          next = Math.max(0, Math.min(last, index + step));
        }
        stops[stage][id] = slider.stops[next].id;
        render();
      }, 450) };
    });
  });
  stages.forEach(function (stage) {
    const host = document.getElementById(stage.id);
    sizing({
      id: stage.id, staged: stage, host: host, stage: stageOf(stage.id), row: host.querySelector('.size-row'),
      size: 0, center: null,
      room: function () { return host.clientWidth - 2; },
      shot: function () { return shotById[stage.id][shots[stage.id]]; },
      focus: function () {
        const found = find(stage, shots[stage.id]);
        return (found && found.frame.focus) || shotById[stage.id][shots[stage.id]].focus || null;
      },
      // The frame pixels across and down of the largest focus the shot and its frames state, so a pick between
      // frames whose options put the subject elsewhere keeps the window's size.
      reach: function () {
        const shot = shots[stage.id];
        const boxes = [shotById[stage.id][shot].focus].concat(gate.frames.filter(function (f) {
          return f.stage === stage.id && f.shot === shot;
        }).map(function (f) { return f.focus; })).filter(Boolean);
        if (!boxes.length) return null;
        return [Math.max.apply(null, boxes.map(function (b) { return b[2] - b[0]; })),
                Math.max.apply(null, boxes.map(function (b) { return b[3] - b[1]; }))];
      },
    });
    const controls = host.querySelector('.frame-controls');
    if (controls) {
      controls.querySelector('button[data-clip-play]').addEventListener('click', function () { setClipPlaying(stage, !clipPlaying[stage.id]); });
      controls.querySelectorAll('button[data-clip-step]').forEach(function (b) {
        b.addEventListener('click', function () { stepClip(stage, Number(b.dataset.clipStep)); });
      });
      controls.querySelector('input').addEventListener('input', function (event) {
        // Read before the pause, whose render writes the playing frame back into the scrubber.
        const frame = Number(event.target.value);
        setClipPlaying(stage, false);
        clipFrames[stage.id][shots[stage.id]] = frame;
        render();
      });
    }
  });
  // A picture that is no option is a stage of one frame.
  document.querySelectorAll('.stage-host.reference').forEach(function (host, index) {
    const shot = { width: Number(host.dataset.width) || 0 };
    const view = { id: 'reference-' + index, host: host, stage: host.querySelector('.stage'), row: host.querySelector('.size-row'),
                   size: 0, center: null, reference: true,
                   room: function () { return host.parentElement.clientWidth - 2; },
                   shot: function () { return shot; }, focus: function () { return null; }, reach: function () { return null; } };
    sizing(view);
    layout(view);
  });
  function onScreen(view) {
    const box = view.host.getBoundingClientRect();
    return box.bottom > Math.max(0, document.querySelector('.picks').getBoundingClientRect().bottom) && box.top < innerHeight;
  }
  // Shows a pair's other side, where its shot has two.
  function flip(stage) {
    const slider = sliderById[stage.id][gate.side];
    if (shotSliders(stage).indexOf(gate.side) < 0) return;
    stopSweep(stage.id);
    stops[stage.id][gate.side] = slider.stops.find(function (s) { return s.id !== stops[stage.id][gate.side]; }).id;
    render();
  }
  // The pair under the pointer's last place, which a scroll under a still pointer changes.
  function pairUnderPointer() {
    const el = pointerAt && document.elementFromPoint(pointerAt[0], pointerAt[1]);
    const host = el && el.closest('.stage-host.pair');
    return host ? views[host.id] : null;
  }
  document.addEventListener('keydown', function (event) {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    // F flips the pair under the pointer, else the pair last pressed while it is on screen, so the eye stays on the
    // frame.
    // The letter F, or the key in F's place on a layout whose letters are of another alphabet.
    const latin = /^[a-z]$/i.test(event.key);
    if (event.key === 'f' || event.key === 'F' || !latin && event.code === 'KeyF') {
      if (event.repeat || event.target.closest('input, textarea, select')) return;
      const view = pairUnderPointer() || (active && active.staged && !active.staged.decision && onScreen(active) ? active : null);
      if (view) flip(view.staged);
      return;
    }
    if (!active || !onScreen(active)) return;
    if (event.key === 'Escape' && active.size) {
      choose(active, 0);
      return;
    }
    // A focused scrubber steps itself.
    if (event.target.tagName === 'INPUT' || !active.staged) return;
    const delta = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!delta || !shownClip(active.staged)) return;
    event.preventDefault();
    stepClip(active.staged, delta);
  });
  // A copy button says how its copy went, in its own text, at a width that fits every wording.
  const COPY_SHOWN = 1500;
  document.querySelectorAll('#picks-copy, button[data-copy]').forEach(function (b) {
    const label = b.textContent;
    const widths = [label, 'Copied', 'Copy failed'].map(function (wording) { b.textContent = wording; return b.offsetWidth; });
    b.textContent = label;
    b.style.minWidth = Math.max.apply(null, widths) + 'px';
    let timer;
    function show(wording) {
      clearTimeout(timer);
      b.textContent = wording;
      timer = setTimeout(function () { b.textContent = label; }, COPY_SHOWN);
    }
    b.addEventListener('click', function () {
      const text = b.dataset.copy ? copyText(byId[b.dataset.copy]) : [document.title].concat(gate.decisions.map(copyText)).join('\\n');
      let written;
      try {
        written = navigator.clipboard.writeText(text);
      } catch (error) {
        // Outside a secure context navigator.clipboard is undefined, so the call throws instead of rejecting.
        written = Promise.reject(error);
      }
      written.then(function () { show('Copied'); }, function () { show('Copy failed'); });
    });
  });
  render();
})();
</script>
'''


# The keys each part of a manifest may have. A key the page does not read is a misspelling or a
# feature the page lacks, and either would leave the page short of what its author meant.
KEYS = {
    'manifest': {'title', 'intro', 'tables', 'references', 'decisions', 'pricing', 'preselected', 'recommended', 'previews', 'frames',
                 'pairs'},
    'pair': {'name', 'note', 'diff', 'sliders', 'shots'},
    'pair shot': {'name', 'crops', 'marks', 'width', 'size', 'focus', 'frame', 'sliders', 'before', 'after', 'frames'},
    'pair entry': {'stops', 'before', 'after'},
    'side': {'file', 'caption', 'focus', 'base'},
    'decision': {'id', 'name', 'label', 'options', 'shots', 'axes', 'sliders', 'note', 'diff', 'tables', 'references', 'stage',
                 'when'},
    'option': {'id', 'name', 'tooltip', 'group'},
    'shot': {'id', 'name', 'crops', 'marks', 'width', 'size', 'focus', 'frame', 'sliders'},
    'slider': {'id', 'name', 'stops', 'default', 'wrap', 'buttons'},
    'stop': {'id', 'name'},
    'frame': {'decision', 'picks', 'shot', 'file', 'stops', 'caption', 'base', 'focus'},
    'reference': {'caption', 'file', 'width'},
    'preview': {'name', 'file'},
    'table': {'caption', 'header', 'rows'},
    'pricing row': set(COLUMNS) | {'verdict'},
}


def unknown_keys(manifest):
    """Each key of the manifest that its part does not take, as 'part: key'."""
    parts = [('manifest', manifest)]
    parts += [('decision', d) for d in manifest.get('decisions', ())]
    parts += [('option', o) for d in manifest.get('decisions', ()) for o in d.get('options', ())]
    parts += [('shot', s) for d in manifest.get('decisions', ()) for s in d.get('shots') or ()]
    parts += [('slider', s) for d in manifest.get('decisions', ()) for s in d.get('sliders') or ()]
    parts += [('stop', stop) for d in manifest.get('decisions', ()) for s in d.get('sliders') or () for stop in s.get('stops', ())]
    parts += [('frame', f) for f in manifest.get('frames', ())]
    parts += [('reference', r) for r in (manifest.get('references') or []) + [r for d in manifest.get('decisions', ()) for r in d.get('references') or []]]
    parts += [('preview', p) for p in manifest.get('previews', ())]
    parts += [('table', t) for t in (manifest.get('tables') or []) + [t for d in manifest.get('decisions', ()) for t in d.get('tables') or []]]
    parts += [('pricing row', row) for rows in (manifest.get('pricing') or {}).values() for row in rows.values()]
    pairs = [p for p in manifest['pairs'] if isinstance(p, dict)] if isinstance(manifest.get('pairs'), list) else []
    parts += [('pair', p) for p in pairs]
    sliders = [s for p in pairs if isinstance(p.get('sliders'), list) for s in p['sliders'] if isinstance(s, dict)]
    parts += [('slider', s) for s in sliders]
    parts += [('stop', stop) for s in sliders for stop in s.get('stops', ())]
    shots = [s for p in pairs if isinstance(p.get('shots'), list) for s in p['shots'] if isinstance(s, dict)]
    parts += [('pair shot', s) for s in shots]
    entries = [entry for s in shots if isinstance(s.get('frames'), list) for entry in s['frames'] if isinstance(entry, dict)]
    parts += [('pair entry', entry) for entry in entries]
    parts += [('side', value) for entry in shots + entries for side in SIDES
              if isinstance(value := entry.get(side), dict)]
    return sorted({f'{part}: {key}' for part, value in parts for key in set(value) - KEYS[part]})


BOX = '[left, top, right, bottom] in whole pixels with left below right and top below bottom'
HEADED = '{"head": ..., "body": ...} with text in both'


def is_box(b):
    return isinstance(b, list) and len(b) == 4 and all(type(v) is int for v in b) and 0 <= b[0] < b[2] and 0 <= b[1] < b[3]


def check_diff(said, diff):
    """Refuses a diff the page would draw wrong or not at all."""
    if not (isinstance(diff, list) and diff and all(
            isinstance(f, dict) and set(f) == {'file', 'before', 'after'} and all(isinstance(v, str) for v in f.values())
            and f['file'] for f in diff)):
        raise SystemExit(f"{said}: its diff is a list of changes, each a file and the text before and after.")
    for f in diff:
        if f['before'].replace('\r\n', '\n') == f['after'].replace('\r\n', '\n'):
            raise SystemExit(f"{said}: its diff of {f['file']} changes nothing.")


# Unchanged lines a hunk shows around a change, as git shows them.
DIFF_CONTEXT = 3
# Removed or added lines a hunk shows in a row before one line counts the rest, so a deleted file
# does not run on for pages.
DIFF_RUN = 40


def word_runs(a, b):
    """Lines a and b as [changed, text] runs, the words that differ marked changed."""
    split = functools.partial(re.findall, r'\w+|\s+|[^\w\s]')
    ta, tb = split(a), split(b)
    ra, rb = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=ta, b=tb, autojunk=False).get_opcodes():
        for runs, text in ((ra, ''.join(ta[i1:i2])), (rb, ''.join(tb[j1:j2]))):
            if text:
                if runs and runs[-1][0] == (op != 'equal'):
                    runs[-1][1] += text
                else:
                    runs.append([op != 'equal', text])
    return ra, rb


def hunks(before, after):
    """The change from before to after as git's hunks: each a header and its lines, each a kind
    (' ', '-', '+' or '…' for a run cut short) and its [changed, text] runs."""
    a = before.replace('\r\n', '\n').rstrip('\n').split('\n') if before else []
    b = after.replace('\r\n', '\n').rstrip('\n').split('\n') if after else []
    out = []
    for group in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_grouped_opcodes(DIFF_CONTEXT):
        i0, j0 = group[0][1], group[0][3]
        lines = []

        def run(kind, texts):
            lines.extend((kind, [[False, t]]) for t in texts[:DIFF_RUN])
            if len(texts) > DIFF_RUN:
                lines.append(('…', [[False, f'{len(texts) - DIFF_RUN} more lines']]))
        for op, i1, i2, j1, j2 in group:
            if op == 'equal':
                lines.extend((' ', [[False, t]]) for t in a[i1:i2])
            elif op == 'replace' and i2 - i1 == j2 - j1:
                pairs = [word_runs(x, y) for x, y in zip(a[i1:i2], b[j1:j2])]
                lines.extend(('-', x) for x, _ in pairs)
                lines.extend(('+', y) for _, y in pairs)
            else:
                run('-', a[i1:i2])
                run('+', b[j1:j2])
        out.append((f'line {i0 + 1}' if a else 'new file', lines))
    return out


def is_headed(cell):
    """Whether a table cell is a head over a body."""
    return isinstance(cell, dict) and set(cell) == {'head', 'body'} and all(isinstance(v, str) and v for v in cell.values())


def stages(manifest):
    """Every stage of the page and the frames it shows, in the one form check() and the page read.

    A stage has the id of its element, its decision's id, said (how a refusal names it), shots, each
    with said too, sliders and axes. A frame has its stage's id, picks (one per axis), its shot, stops
    (one per slider of its shot) and its file, caption, focus and base.
    A pair's stage has no decision and no axes, and its first slider is the side, whose stops are
    Before and After. A shot that gives both sides answers it, and a shot that gives one states that
    side as its side. A pair's ids start pair-, which no decision's stage-<id> equals."""
    found = []
    for d in manifest['decisions']:
        if d.get('stage') or not d.get('shots'):
            continue
        found.append({'id': f"stage-{d['id']}", 'decision': d['id'], 'said': d['id'],
                      'shots': [dict(s, said=f"{d['id']}: shot {s['id']}") for s in d['shots']],
                      'sliders': d.get('sliders') or [], 'axes': d.get('axes') or []})
    frames = [dict(f, stage=f"stage-{f['decision']}") for f in manifest['frames']]
    side = {'id': SIDE, 'name': 'Show', 'buttons': True, 'side': True, 'default': 'after',
            'stops': [{'id': key, 'name': name} for key, name in SIDES.items()]}
    for n, p in enumerate(manifest.get('pairs') or [], 1):
        if not p.get('shots'):
            continue
        stage = {'id': f'pair-{n}', 'decision': None, 'said': f'pair "{p["name"]}"', 'shots': [],
                 'sliders': [side] + (p.get('sliders') or []), 'axes': []}
        for k, s in enumerate(p['shots'], 1):
            entries = s['frames'] if s.get('sliders') else [s]
            given = [key for key in SIDES if key in entries[0]]
            shot = {key: value for key, value in s.items() if key not in ('before', 'after', 'frames')}
            shot |= {'id': str(k), 'said': f'{stage["said"]}: ' + (f'shot "{s["name"]}"' if s.get('name') else 'its shot'),
                     'sliders': ([SIDE] if len(given) == 2 else []) + (s.get('sliders') or [])}
            if len(given) == 1:
                shot['side'] = given[0]
            stage['shots'].append(shot)
            for entry in entries:
                for key in given:
                    value = entry[key] if isinstance(entry[key], dict) else {'file': entry[key]}
                    stops = dict(entry.get('stops') or {}) | ({SIDE: key} if len(given) == 2 else {})
                    frames.append(value | {'stage': stage['id'], 'picks': {}, 'shot': shot['id'], 'stops': stops})
        found.append(stage)
    return found, frames


def check_pairs(manifest):
    """Refuses a pair that stages() cannot read. check() then checks a pair's shots and frames in the
    stages() form, through the code that checks a decision's."""
    pairs = manifest.get('pairs') or []
    if not isinstance(pairs, list) or not all(isinstance(p, dict) for p in pairs):
        raise SystemExit('pairs is a list of the changes the page shows before and after, each an object.')
    for p in pairs:
        if not isinstance(p.get('name'), str) or not p['name']:
            raise SystemExit('a pair has no name. Give each pair the change in a few words as its name.')
    named = [p['name'] for p in pairs]
    if len(set(named)) != len(named):
        raise SystemExit(f"pairs: {', '.join(sorted({n for n in named if named.count(n) > 1}))} names more than one pair. "
                         'Give each pair a name of its own.')
    for p in pairs:
        said = f'pair "{p["name"]}"'
        shots = p.get('shots') or []
        if not isinstance(shots, list) or not all(isinstance(s, dict) for s in shots):
            raise SystemExit(f"{said}: its shots are a list of objects.")
        if 'note' in p and not isinstance(p['note'], str):
            raise SystemExit(f"{said}: its note is a paragraph of text.")
        if 'diff' in p:
            check_diff(said, p['diff'])
        if not shots and not p.get('note') and not p.get('diff'):
            raise SystemExit(f"{said}: a pair shows the change in shots, or says it in a note or a diff when nothing renders "
                             'it. Give it one.')
        if p.get('sliders') and not shots:
            raise SystemExit(f"{said}: a pair with no shots has no sliders.")
        if not isinstance(p.get('sliders') or [], list) or not all(isinstance(s, dict) for s in p.get('sliders') or []):
            raise SystemExit(f"{said}: its sliders are a list of objects, declared as a decision's.")
        answered = [s.get('sliders') or [] for s in shots]
        if not all(isinstance(ids, list) and all(isinstance(i, str) for i in ids) for ids in answered):
            raise SystemExit(f"{said}: a shot's sliders are a list of the ids of the pair's sliders.")
        stops = [entry.get('stops') or {} for s in shots for entry in (s.get('frames') if isinstance(s.get('frames'), list) else [])
                 if isinstance(entry, dict)]
        own = [s.get('id') for s in p.get('sliders') or []] + [i for ids in answered for i in ids]
        if SIDE in own or any(isinstance(at, dict) and SIDE in at for at in stops):
            raise SystemExit(f"{said}: the slider id {SIDE} is the page's own, for Before and After. "
                             'Give the slider another id.')
        if len(shots) > 1 and not all(s.get('name') for s in shots):
            raise SystemExit(f"{said}: each of its shots has a name, which its button shows. "
                             "Only a pair's only shot may leave it out.")
        shot_names = [s.get('name') for s in shots]
        if len(shots) > 1 and len(set(shot_names)) != len(shot_names):
            raise SystemExit(f"{said}: {', '.join(sorted({n for n in shot_names if shot_names.count(n) > 1}))} "
                             'names more than one shot. Give each shot a name of its own.')
        for s in shots:
            shot_said = f'{said}: ' + (f'shot "{s["name"]}"' if s.get('name') else 'its shot')
            if s.get('sliders'):
                if ('before' in s or 'after' in s or not isinstance(s.get('frames'), list) or not s['frames']
                        or not all(isinstance(entry, dict) for entry in s['frames'])):
                    raise SystemExit(f"{shot_said} answers sliders, so it gives frames: a list of entries, each an "
                                     'object of its stops with its before, its after or both.')
                entries = s['frames']
            else:
                if 'frames' in s or not ('before' in s or 'after' in s):
                    raise SystemExit(f"{shot_said} gives before, after or both, each a file or an object of file and "
                                     'optionally caption, focus and base. A shot with sliders gives frames instead.')
                entries = [s]
            sides = None
            for entry in entries:
                given = [key for key in SIDES if key in entry]
                if not given:
                    raise SystemExit(f"{shot_said}: an entry of its frames gives before, after or both.")
                if sides is not None and given != sides:
                    raise SystemExit(f"{shot_said}: every entry of its frames gives the same sides.")
                sides = given
                for key in given:
                    value = entry[key]
                    if not (isinstance(value, str) and value
                            or isinstance(value, dict) and isinstance(value.get('file'), str) and value['file']):
                        raise SystemExit(f"{shot_said}'s {key} is a file, or an object of file and optionally "
                                         'caption, focus and base.')


def check_sides(staged, frames, root):
    """Refuses two entries of a pair's shot at one stop, which would hide one, and two sides that do not
    compare in place: frames of two sizes, a still against a video, or an animated picture, which a shot
    that flips draws still."""
    for stage in staged:
        if stage['decision']:
            continue
        for shot in stage['shots']:
            entries = {}
            for f in frames:
                if f['stage'] != stage['id'] or f['shot'] != shot['id']:
                    continue
                stops = tuple(sorted((k, v) for k, v in f['stops'].items() if k != SIDE))
                side = f['stops'].get(SIDE, shot.get('side'))
                if side in entries.setdefault(stops, {}):
                    raise SystemExit(f"{shot['said']}: two entries of its frames give the stops {dict(stops)}.")
                entries[stops][side] = f['file']
            if SIDE not in shot['sliders']:
                continue
            for sides in entries.values():
                before, after = sides['before'], sides['after']
                if is_video(before) != is_video(after):
                    kinds = ('a video', 'a still') if is_video(before) else ('a still', 'a video')
                    raise SystemExit(f"{shot['said']}: Before {before} is {kinds[0]} and After {after} is {kinds[1]}. "
                                     'Give both sides as stills or both as videos.')
                if size(root / before) != size(root / after):
                    raise SystemExit(f"{shot['said']}: Before {before} is {'x'.join(map(str, size(root / before)))} and "
                                     f"After {after} is {'x'.join(map(str, size(root / after)))}, so they do not compare "
                                     'in place. Capture both sides over one area, at one size.')
                for file in (before, after):
                    if not is_video(file) and animated(root / file):
                        raise SystemExit(f"{shot['said']}: {file} is an animated picture, which holds still on a shot "
                                         'that flips Before and After. Give both sides as videos, an .mp4 or a .webm, '
                                         'to show motion.')


def filled(manifest):
    """The manifest with the keys a page without decisions leaves out."""
    return {'decisions': [], 'pricing': {}, 'preselected': {}, 'frames': []} | manifest


def check(manifest, root):
    """A manifest that names an option, a shot, a stop or a file nothing else states builds a page
    that shows the wrong frame without saying so, so it is refused here."""
    unknown = unknown_keys(manifest)
    if unknown:
        parts = dict.fromkeys(entry.split(':')[0] for entry in unknown)
        raise SystemExit(f"the manifest has keys no page reads: {', '.join(unknown)}. "
                         + ' '.join(f"A {part} takes {', '.join(sorted(KEYS[part]))}." for part in parts))
    if not isinstance(manifest.get('title'), str) or not manifest['title']:
        raise SystemExit('the manifest has no title. Give it the title the page shows at its top.')
    manifest = filled(manifest)
    if manifest.get('previews') and not manifest['decisions']:
        raise SystemExit('a page with no decisions has no picks for previews to show. Leave out previews.')
    decisions = {d['id']: d for d in manifest['decisions']}
    if len(decisions) != len(manifest['decisions']):
        raise SystemExit(f"decisions: {', '.join(sorted({d['id'] for d in manifest['decisions'] if [e['id'] for e in manifest['decisions']].count(d['id']) > 1}))} "
                         'names more than one decision. Give each decision an id of its own.')
    for decision, option in (manifest.get('recommended') or {}).items():
        if decision not in decisions or option not in {o['id'] for o in decisions[decision]['options']}:
            raise SystemExit(f"{decision}: the recommendation names no option of a declared decision.")
    for preview in manifest.get('previews', ()):
        if not (root / preview['file']).is_file():
            raise SystemExit(f"{preview['file']}: the preview page is missing.")
    for d in manifest['decisions']:
        options = {o['id'] for o in d['options']}
        if 'diff' in d:
            check_diff(d['id'], d['diff'])
        if d.get('stage'):
            host = decisions.get(d['stage'])
            if host is None or host.get('stage') or not host.get('shots'):
                raise SystemExit(f"{d['id']}: its stage names no decision that has a stage of its own.")
            if d['id'] not in host['axes']:
                raise SystemExit(f"{d['id']}: the decision whose stage it joins names it as no axis.")
            at = manifest['decisions'].index(d)
            before = manifest['decisions'][at - 1] if at else {}
            if before.get('id') != d['stage'] and before.get('stage') != d['stage']:
                raise SystemExit(f"{d['id']}: a decision on another's stage is listed right after {d['stage']} or after "
                                 'another decision on its stage, since the page shows the stage after their sections.')
            if d.get('shots') or d.get('sliders') or any(f['decision'] == d['id'] for f in manifest['frames']):
                raise SystemExit(f"{d['id']}: a decision on another's stage has no shots, sliders or frames.")
            for other, under in (d.get('when') or {}).items():
                if other not in decisions or not set(under) <= {o['id'] for o in decisions[other]['options']}:
                    raise SystemExit(f"{d['id']}: its when names {other}: {under}, which states no such decision or options.")
        elif d.get('when'):
            raise SystemExit(f"{d['id']}: only a decision on another's stage has a when.")
        elif not d.get('shots'):
            if d.get('axes') or d.get('sliders') or any(f['decision'] == d['id'] for f in manifest['frames']):
                raise SystemExit(f"{d['id']}: a decision with no shots has no axes, sliders or frames.")
        elif d['id'] not in d['axes']:
            raise SystemExit(f"{d['id']}: a decision is one of its own axes.")
        for axis in d.get('axes') or []:
            if axis not in decisions:
                raise SystemExit(f"{d['id']}: axis {axis} names no decision.")
        groups = [o.get('group') for o in d['options']]
        runs = [g for i, g in enumerate(groups) if i == 0 or g != groups[i - 1]]
        if any(groups) and (not all(groups) or len(runs) != len(set(runs))):
            raise SystemExit(f"{d['id']}: every option names a group, and a group's options are listed one after another.")
        if manifest['preselected'].get(d['id']) not in options:
            raise SystemExit(f"{d['id']}: the preselection names no option.")
        if set(manifest['pricing'].get(d['id'], {})) != options:
            raise SystemExit(f"{d['id']}: every option has one pricing row.")
        for o, row in manifest['pricing'][d['id']].items():
            if 'verdict' in row:
                if set(row) != {'verdict'} or not isinstance(row['verdict'], str) or not row['verdict']:
                    raise SystemExit(f"{d['id']}: option {o}'s pricing row gives a verdict, which is a line of text "
                                     f"and stands alone. Leave out {', '.join(sorted(set(row) - {'verdict'})) or 'nothing'}.")
                continue
            if not all(row.get(key) for key in REQUIRED):
                raise SystemExit(f"{d['id']}: option {o}'s pricing row has no "
                                 f"{' or '.join(key for key in REQUIRED if not row.get(key))}. "
                                 f"Give every pricing row {' and '.join(REQUIRED)}.")
            for key, value in row.items():
                if key != 'scores' and value and not isinstance(value, str) and not is_headed(value):
                    raise SystemExit(f"{d['id']}: option {o}'s {key} is text, or {HEADED}.")
        for key in WHOLE:
            given = [bool(row.get(key)) for row in manifest['pricing'][d['id']].values() if 'verdict' not in row]
            if any(given) and not all(given):
                raise SystemExit(f"{d['id']}: give {key} for every option or for none.")
    for t in (manifest.get('tables') or []) + [t for d in manifest['decisions'] for t in d.get('tables') or []]:
        if any(isinstance(cell, dict) and not is_headed(cell) for row in t['rows'] for cell in row):
            raise SystemExit(f"{t['caption']}: a cell of this table that is an object is {HEADED}.")
    for r in (manifest.get('references') or []) + [r for d in manifest['decisions'] for r in d.get('references') or []]:
        if not (root / r['file']).is_file():
            raise SystemExit(f"{r['file']}: no such reference beside the manifest.")
        if is_video(r['file']):
            raise SystemExit(f"{r['file']}: a reference is a picture. A video is a frame of a decision.")
        if 'width' in r and (type(r['width']) is not int or r['width'] < 1):
            raise SystemExit(f"{r['file']}: a reference's width is a whole number of pixels from 1.")
    check_pairs(manifest)
    staged, frames = stages(manifest)
    for stage in staged:
        sliders = {s['id']: s for s in stage['sliders']}
        for s in stage['sliders']:
            if s.get('default', s['stops'][0]['id']) not in {stop['id'] for stop in s['stops']}:
                raise SystemExit(f"{stage['said']}: slider {s['id']} opens on no stop of its own.")
            if 'buttons' in s and type(s['buttons']) is not bool:
                raise SystemExit(f"{stage['said']}: slider {s['id']}'s buttons is true or false.")
            if s.get('buttons') and s.get('wrap'):
                raise SystemExit(f"{stage['said']}: slider {s['id']} has buttons, which do not wrap. Leave out wrap.")
        for shot in stage['shots']:
            said = shot['said']
            crops = shot.get('crops')
            marks = shot.get('marks')
            if marks is not None and (crops is not None or not isinstance(marks, list) or not marks
                                      or not all(is_box(b) for b in marks)):
                raise SystemExit(f"{said}'s marks are a list of {BOX}, on a shot with no crops.")
            width = shot.get('width')
            if width is not None and (type(width) is not int or width < 1 or crops is not None):
                raise SystemExit(f"{said}'s width is a whole number of pixels, on a shot with no crops.")
            if 'size' in shot and (shot['size'] != 'full' or crops is not None or width is not None):
                raise SystemExit(f"{said}'s size is \"full\", on a shot with no crops or width, "
                                 'each of which states the size the shot opens at.')
            if 'focus' in shot and (crops is not None or not is_box(shot['focus'])):
                raise SystemExit(f"{said}'s focus is {BOX}, on a shot with no crops.")
            if crops is not None:
                boxes = crops.get('boxes') if isinstance(crops, dict) else None
                scale = crops.get('scale', 1) if isinstance(crops, dict) else None
                if (not isinstance(boxes, list) or not boxes or type(scale) is not int or scale < 1
                        or not all(is_box(b) for b in boxes)):
                    raise SystemExit(f"{said}'s crops must be an object: boxes, a list of "
                                     f"{BOX}, and optionally scale, a whole number from 1.")
            for slider in shot.get('sliders') or []:
                if slider not in sliders:
                    raise SystemExit(f"{said} answers slider {slider}, which is not declared.")
    by_id = {stage['id']: stage for stage in staged}
    files = {f['file'] for f in frames}
    for f in frames:
        if 'decision' in f and f['decision'] not in decisions:
            raise SystemExit(f"{f['file']}: decision {f['decision']} is not declared.")
        stage = by_id[f['stage']]
        if set(f['picks']) != set(stage['axes']):
            raise SystemExit(f"{f['file']}: a frame states one pick per axis of its decision.")
        for axis, option in f['picks'].items():
            if option not in {o['id'] for o in decisions[axis]['options']}:
                raise SystemExit(f"{f['file']}: {axis} has no option {option}.")
        shot = next((s for s in stage['shots'] if s['id'] == f['shot']), None)
        if shot is None:
            raise SystemExit(f"{f['file']}: {f['decision']} has no shot {f['shot']}.")
        sliders = {s['id']: s for s in stage['sliders']}
        if set(f.get('stops') or {}) != set(shot.get('sliders') or []):
            raise SystemExit(f"{f['file']}: a frame states one stop per slider of its shot.")
        for slider, stop in (f.get('stops') or {}).items():
            if stop not in {s['id'] for s in sliders[slider]['stops']}:
                raise SystemExit(f"{f['file']}: slider {slider} has no stop {stop}.")
        if f.get('base') and f['base'] not in files:
            raise SystemExit(f"{f['file']}: its base {f['base']} is no frame's file.")
        # A range slider has a Play of its own, which would run beside the clip's.
        ranged = [s for s in shot.get('sliders') or [] if not sliders[s].get('buttons')]
        if is_video(f['file']) and (shot.get('crops') or shot.get('marks') or ranged or f.get('base')):
            raise SystemExit(f"{f['file']}: a video's shot has no crops, marks or range sliders, and a video has no base.")
        if f.get('base') and is_video(f['base']):
            raise SystemExit(f"{f['file']}: its base {f['base']} is a video.")
        if not (root / f['file']).is_file():
            raise SystemExit(f"{f['file']}: no such frame beside the manifest.")
        if 'frame' in shot and not is_video(f['file']):
            raise SystemExit(f"{f['file']}: {shot['said']} states a frame, so it holds only videos, and this frame is a still.")
        if 'frame' in shot and (type(shot['frame']) is not int or not 1 <= shot['frame'] <= clip(root / f['file'])['frames']):
            raise SystemExit(f"{f['file']}: {shot['said']}'s frame is {shot['frame']!r}, and this video has "
                             f"{clip(root / f['file'])['frames']} frames. Give a whole number from 1 to that count.")
        if 'focus' in f and (shot.get('crops') or not is_box(f['focus'])):
            raise SystemExit(f"{f['file']}: its focus is {BOX}, on a frame of a shot with no crops.")
        width, height = size(root / f['file'])
        boxes = ((shot.get('crops') or {}).get('boxes') or []) + (shot.get('marks') or [])
        for box in boxes + [b for b in (shot.get('focus'), f.get('focus')) if b]:
            if box[2] > width or box[3] > height:
                raise SystemExit(f"{f['file']}: {shot['said']}'s box {box} reaches past the frame, which is {width}x{height}.")
    check_sides(staged, frames, root)
    # The page shows frame n of a video at (n + 0.5) / fps and holds n across a shot's options and stops.
    timings = {}
    for f in frames:
        if is_video(f['file']):
            video = clip(root / f['file'])
            if video['offset'] >= 0.5:
                raise SystemExit(f"{f['file']}: a frame is shown {video['offset']:.2f} frames away from its place "
                                 f"at {video['fps']:g} fps, so the page would show it at the wrong moment. "
                                 'Encode it at a constant frame rate, starting at 0.')
            shot = next(s for s in by_id[f['stage']]['shots'] if s['id'] == f['shot'])
            timings.setdefault(shot['said'], {})[f['file']] = (video['frames'], video['fps'])
    for said, files in timings.items():
        if len(set(files.values())) > 1:
            listed = ', '.join(f"{file} {count} frames at {rate:g} fps" for file, (count, rate) in files.items())
            raise SystemExit(f"{said}'s videos differ in frame count or rate, so one frame "
                             f"shows them at different moments: {listed}. Render them at one rate and length, "
                             'or as animated .webp files, which each play at their own.')


def tiled(root, file, base):
    """The tiles of a frame that differ from its base's, packed into one lossless WebP."""
    import numpy as np
    from PIL import Image

    frame = np.asarray(Image.open(root / file).convert('RGBA'))
    under = np.asarray(Image.open(root / base).convert('RGBA'))
    if frame.shape != under.shape:
        raise SystemExit(f"{file}: its base {base} is another size.")
    height, width = frame.shape[:2]
    at = []
    for y in range(0, height, TILE):
        for x in range(0, width, TILE):
            if (frame[y:y + TILE, x:x + TILE] != under[y:y + TILE, x:x + TILE]).any():
                at.append([x, y])
    entry = {'base': base, 'tile': TILE, 'at': at, 'tiles': ''}
    if at:
        across = min(len(at), 64)
        atlas = np.zeros((-(-len(at) // across) * TILE, across * TILE, 4), np.uint8)
        for i, (x, y) in enumerate(at):
            part = frame[y:y + TILE, x:x + TILE]
            ty, tx = (i // across) * TILE, (i % across) * TILE
            atlas[ty:ty + part.shape[0], tx:tx + part.shape[1]] = part
        data = io.BytesIO()
        Image.fromarray(atlas, 'RGBA').save(data, 'WEBP', lossless=True, quality=100, method=4, exact=True)
        entry['tiles'] = base64.b64encode(data.getvalue()).decode('ascii')
    return entry


def is_video(file):
    return pathlib.PurePosixPath(file).suffix.lower() in VIDEO_TYPES


@functools.cache
def clip(path):
    """A video's width and height in pixels, its frame count, its frames per second, and the most
    any frame's time lies off its place at that rate, in frames, from ffprobe."""
    try:
        probe = subprocess.run(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
             'stream=width,height,avg_frame_rate,r_frame_rate:packet=pts_time', '-of', 'json', str(path)],
            capture_output=True, text=True, check=True)
        data = json.loads(probe.stdout)
        stream = data['streams'][0]
        # A stream that states no average rate reads 0/0 there.
        rate = stream['avg_frame_rate'] if not stream['avg_frame_rate'].startswith('0/') else stream['r_frame_rate']
        numerator, denominator = rate.split('/')
        fps = int(numerator) / int(denominator)
        times = sorted(float(packet['pts_time']) for packet in data['packets'])
        return {'width': int(stream['width']), 'height': int(stream['height']), 'frames': len(times), 'fps': fps,
                'offset': max(abs(time * fps - n) for n, time in enumerate(times))}
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, IndexError, ZeroDivisionError) as error:
        raise SystemExit(f"{path}: ffprobe could not read the video's size, frames and rate ({error}).")


def animated(path):
    """Whether a PNG, WebP or GIF holds more than one frame, read from its chunks or blocks."""
    data = path.read_bytes()
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        at = 8
        while at + 8 <= len(data):
            kind = data[at + 4:at + 8]
            if kind in (b'acTL', b'IDAT'):
                return kind == b'acTL'
            at += 12 + int.from_bytes(data[at:at + 4], 'big')
        return False
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return data[12:16] == b'VP8X' and bool(data[20] & 0x02)
    if data[:4] == b'GIF8':
        def table(flags):
            return 3 * 2 ** ((flags & 7) + 1) if flags & 0x80 else 0
        at, images = 13 + table(data[10]), 0
        while at < len(data) and data[at] != 0x3B:
            if data[at] == 0x2C:
                images += 1
                at += 11 + table(data[at + 9])
            elif data[at] == 0x21:
                at += 2
            else:
                break
            while at < len(data) and data[at]:
                at += data[at] + 1
            at += 1
        return images > 1
    return False


def size(path):
    """A frame's width and height in pixels: a picture's from its header, a video's from ffprobe."""
    if is_video(path.name):
        video = clip(path)
        return video['width'], video['height']
    with path.open('rb') as file:
        head = file.read(30)
    if head[:8] == b'\x89PNG\r\n\x1a\n':
        return int.from_bytes(head[16:20], 'big'), int.from_bytes(head[20:24], 'big')
    if head[:4] == b'GIF8':
        return int.from_bytes(head[6:8], 'little'), int.from_bytes(head[8:10], 'little')
    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
        if head[12:16] == b'VP8X':
            return int.from_bytes(head[24:27], 'little') + 1, int.from_bytes(head[27:30], 'little') + 1
        if head[12:16] == b'VP8L':
            bits = int.from_bytes(head[21:25], 'little')
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        if head[12:16] == b'VP8 ':
            return int.from_bytes(head[26:28], 'little') & 0x3FFF, int.from_bytes(head[28:30], 'little') & 0x3FFF
    if head[:2] == b'\xff\xd8':
        # A JPEG's size is in its first start-of-frame segment, SOF0 to SOF15 but for DHT, JPG and DAC.
        data = path.read_bytes()
        at = 2
        while at + 9 <= len(data) and data[at] == 0xFF:
            marker = data[at + 1]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(data[at + 7:at + 9], 'big'), int.from_bytes(data[at + 5:at + 7], 'big')
            at += 2 + int.from_bytes(data[at + 2:at + 4], 'big')
    raise SystemExit(f"{path}: not a PNG, WebP, GIF, JPEG, MP4 or WebM.")


def build(manifest_path, output_path, linked=False):
    manifest_path = pathlib.Path(manifest_path).absolute()
    root = manifest_path.parent
    output = pathlib.Path(output_path).absolute()
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    check(manifest, root)
    manifest = filled(manifest)
    staged, frames = stages(manifest)

    def address(file):
        return urllib.parse.quote(pathlib.Path(os.path.relpath(root / file, output.parent)).as_posix())

    store = {}
    # A file several frames reuse keeps the first base any of them names.
    bases = {}
    for f in frames:
        bases[f['file']] = bases.get(f['file']) or f.get('base')
    for f in frames:
        if f['file'] in store:
            continue
        if linked:
            store[f['file']] = address(f['file'])
        elif bases[f['file']]:
            store[f['file']] = tiled(root, f['file'], bases[f['file']])
        else:
            store[f['file']] = base64.b64encode((root / f['file']).read_bytes()).decode('ascii')
    # A chain of bases must end on a stored image, not loop.
    for file in store:
        seen = set()
        while isinstance(store[file], dict):
            if file in seen:
                raise SystemExit(f"{file}: its bases loop.")
            seen.add(file)
            file = store[file]['base']

    e = html.escape
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(manifest['title'])}</title>", STYLE, '</head><body>',
        f"<h1>{e(manifest['title'])}</h1>",
    ]
    intro = manifest.get('intro') or []
    for paragraph in [intro] if isinstance(intro, str) else intro:
        parts.append(f"<p>{e(paragraph)}</p>")
    # Pairs follow the decisions' long tables, where the owner would not look for them.
    pairs = manifest.get('pairs') or []
    if pairs and manifest['decisions']:
        parts.append(f"<p><a href=\"#pairs\">Changes shown before and after: {len(pairs)}</a></p>")

    def diff(files):
        if not files:
            return
        kinds = {' ': 'same', '-': 'del', '+': 'add', '…': 'gap'}
        for f in files:
            rows = []
            for header, lines in hunks(f['before'], f['after']):
                rows.append(f"<span class=\"gap\">{e(header)}</span>")
                for kind, runs in lines:
                    body = ''.join(f"<mark>{e(t)}</mark>" if changed else e(t) for changed, t in runs)
                    rows.append(f"<span class=\"{kinds[kind]}\">{e(kind)}{body}</span>")
            gone = ' (deleted)' if not f['after'] else ''
            parts.append(f"<div class=\"diff\"><div class=\"diff-file\">{e(f['file'])}{gone}</div><pre>{''.join(rows)}</pre></div>")

    def cell(value):
        if isinstance(value, dict):
            return f"<b class=\"head\">{e(value['head'])}</b><span class=\"body\">{e(value['body'])}</span>"
        return e(str(value))

    # A pricing cell: scores as a line each, or a cell as a table's.
    def priced_cell(value):
        if isinstance(value, list):
            return ''.join(f"<div class=\"score\"><span>{e(name)}</span><b>{e(str(score))}</b></div>" for name, score in value)
        return cell(value)

    def tables(items):
        if not items:
            return
        parts.append('<div class="tables">')
        for table in items:
            parts.append(f"<p class=\"note\">{e(table['caption'])}</p><table>")
            parts.append('<tr>' + ''.join(f"<th>{e(str(c))}</th>" for c in table['header']) + '</tr>')
            for row in table['rows']:
                parts.append('<tr>' + ''.join(f"<td>{cell(c)}</td>" for c in row) + '</tr>')
            parts.append('</table>')
        parts.append('</div>')

    # References lie side by side in one row that wraps.
    def references(items):
        if not items:
            return
        parts.append('<div class="references">')
        for r in items:
            if linked:
                source = address(r['file'])
            else:
                data = base64.b64encode((root / r['file']).read_bytes()).decode('ascii')
                source = f"data:image/{r['file'].split('.')[-1].lower().replace('jpg', 'jpeg')};base64,{data}"
            width = f" data-width=\"{r['width']}\"" if 'width' in r else ''
            parts.append(
                f"<div class=\"stage-host reference\"{width}>{SIZES}<div class=\"stage\"><img alt=\"\" src=\"{e(source)}\"></div>"
                f"<div class=\"caption\">{e(r['caption'])}</div></div>")
        parts.append('</div>')

    recommended = manifest['recommended'] if 'recommended' in manifest else manifest['preselected']

    # An option's name as its button and its table row show it.
    def named(decision, option):
        tag = '<span class="tag">recommended</span>' if option['id'] == recommended.get(decision['id']) else ''
        return e(option['name']) + tag

    def buttons(decision, options):
        return ''.join(
            f"<button data-decision=\"{e(decision['id'])}\" data-option=\"{e(o['id'])}\" title=\"{e(o.get('tooltip', ''))}\" data-tooltip=\"{e(o.get('tooltip', ''))}\">{named(decision, o)}</button>"
            for o in options)

    # A decision's option buttons, under its name where its stage holds several decisions' buttons.
    # after is a row that follows the options, set in their groups' grid so its buttons line up.
    def option_rows(decision, name=None, after=''):
        copy = f"<button class=\"copy-pick\" data-copy=\"{e(decision['id'])}\">Copy pick</button>"
        if not decision['options'][0].get('group'):
            parts.append(f"<div class=\"row\"><span class=\"label\">{e(name or 'Option')}</span>"
                         + buttons(decision, decision['options']) + copy + '</div>' + after)
            return
        if name:
            parts.append(f"<div class=\"row\"><span class=\"label\">{e(name)}</span></div>")
        groups = list(dict.fromkeys(o['group'] for o in decision['options']))
        parts.append('<div class="groups">')
        for group in groups:
            parts.append(f"<div class=\"row\"><span class=\"label\">{e(group)}</span><span>"
                         + buttons(decision, [o for o in decision['options'] if o['group'] == group])
                         + (copy if group == groups[-1] else '') + '</span></div>')
        parts.append(after + '</div>')

    decisions = {d['id']: d for d in manifest['decisions']}
    joiners = {d['id']: [g for g in manifest['decisions'] if g.get('stage') == d['id']] for d in manifest['decisions']}
    by_id = {stage['id']: stage for stage in staged}
    by_decision = {stage['decision']: stage for stage in staged if stage['decision']}

    # A lone shot is no choice, so it has no button: its name is a caption over the stage.
    def shot_row(stage):
        if len(stage['shots']) == 1:
            return ''
        return '<div class="row"><span class="label">Shot</span><span>' + ''.join(
            f"<button class=\"view\" data-stage=\"{e(stage['id'])}\" data-shot=\"{e(s['id'])}\">{e(s['name'])}</button>"
            for s in stage['shots']) + '</span></div>'

    def stop_rows(stage):
        return ''.join(
            f"<div class=\"row\" data-slider-row=\"{e(s['id'])}\"><span class=\"label\">{e(s['name'])}</span><span>"
            + ''.join(f"<button class=\"view\" data-stage=\"{e(stage['id'])}\" data-stop-of=\"{e(s['id'])}\" "
                      f"data-stop=\"{e(stop['id'])}\">{e(stop['name'])}</button>" for stop in s['stops'])
            + '</span></div>'
            for s in stage['sliders'] if s.get('buttons') and not s.get('side'))

    # A pair's side row: Before and After, or the one side a shot gives, which the page shows by the shot.
    def side_row(stage):
        side = stage['sliders'][0]
        flips = ''.join(
            f"<button class=\"view\" data-stage=\"{e(stage['id'])}\" data-stop-of=\"{e(side['id'])}\" data-stop=\"{e(stop['id'])}\" "
            f"title=\"Press F to flip between Before and After.\">{e(stop['name'])}</button>" for stop in side['stops'])
        only = ''.join(f"<span class=\"one-side off\" data-side=\"{e(stop['id'])}\">{e(stop['name'])} only</span>"
                       for stop in side['stops'])
        return (f"<div class=\"row side-row\"><span class=\"label\">{e(side['name'])}</span><span class=\"sides\">"
                f"<span class=\"flip\">{flips}</span>{only}</span></div>")

    # A stage's window and what follows it: its frame controls, its captions, under (the lines a decision's stage
    # shows of the options shown), and its range sliders. It closes the stage's element.
    def window(stage, under=()):
        shots = stage['shots']
        if len(shots) == 1 and shots[0].get('name'):
            parts.append(f"<div class=\"shot-name\">{e(shots[0]['name'])}</div>")
        parts.append(SIZES + '<div class="stage"><img alt=""><canvas style="display:none"></canvas></div>')
        if any(is_video(f['file']) for f in frames if f['stage'] == stage['id']):
            parts.append(
                '<div class="frame-controls"><button data-clip-step="-1" title="Left arrow">Previous frame</button>'
                '<button data-clip-play>Play</button><button data-clip-step="1" title="Right arrow">Next frame</button>'
                '<input type="range" min="0" step="1" value="0" aria-label="Frame"><output></output></div>')
        parts.append('<div class="captions"><div class="caption"></div></div>')
        parts.extend(under)
        ranged = [s for s in stage['sliders'] if not s.get('buttons')]
        if ranged:
            parts.append('<div class="sliders">')
            for s in ranged:
                parts.append(
                    f"<label data-slider-row=\"{e(s['id'])}\">{e(s['name'])}</label>"
                    f"<input data-slider-row=\"{e(s['id'])}\" type=\"range\" min=\"0\" max=\"{len(s['stops']) - 1}\" step=\"1\" "
                    f"data-stage=\"{e(stage['id'])}\" data-slider=\"{e(s['id'])}\">"
                    f"<output data-slider-row=\"{e(s['id'])}\" data-slider=\"{e(s['id'])}\"></output>"
                    f"<button data-slider-row=\"{e(s['id'])}\" data-stage=\"{e(stage['id'])}\" data-play=\"{e(s['id'])}\">Play</button>")
            parts.append('</div>')
        parts.append('</div>')
    tables(manifest.get('tables'))
    references(manifest.get('references'))
    parts.append(
        f"<div class=\"picks\"{'' if manifest['decisions'] else ' hidden'}>"
        '<span>Picks</span><code id="picks-text"></code><button id="picks-toggle" aria-expanded="false">Show picks</button>'
        f"<button id=\"picks-recommended\"{'' if recommended else ' hidden'} title=\"Picks the recommended option of each decision you have not picked.\">Pick recommended</button>"
        '<button id="picks-copy">Copy all</button>'
        + ''.join(f"<a class=\"preview\" target=\"_blank\" data-page=\"{e(address(preview['file']))}\">{e(preview['name'])}</a>"
                  for preview in manifest.get('previews', ()))
        + '</div>')
    for d in manifest['decisions']:
        # Each decision's section, so a narrow window can show its stage before its tables.
        parts.append(f"<section class=\"decision\"><h2>{e(d['name'])}</h2>")
        if d.get('note'):
            parts.append(f"<p class=\"note\">{e(d['note'])}</p>")
        diff(d.get('diff'))
        tables(d.get('tables'))
        priced = manifest['pricing'][d['id']]
        columns = [key for key in COLUMNS if key in REQUIRED or any(row.get(key) for row in priced.values())]
        share = (100 - OPTION_WIDTH) / sum(SHARES[key] for key in columns)
        parts.append('<table class="options"><colgroup>' + ''.join(
            f'<col style="width: {width:.4g}%">' for width in [OPTION_WIDTH] + [SHARES[key] * share for key in columns])
            + '</colgroup>')
        parts.append('<tr><th>Option</th>' + ''.join(f'<th>{e(COLUMNS[key])}</th>' for key in columns) + '</tr>')
        group = None
        for o in d['options']:
            if o.get('group') != group:
                group = o['group']
                parts.append(f"<tr><th colspan=\"{len(columns) + 1}\">{e(group)}</th></tr>")
            row = priced[o['id']]
            if 'verdict' in row:
                parts.append(f"<tr><td>{named(d, o)}</td><td colspan=\"{len(columns)}\" data-head=\"Verdict\">"
                             f"{e(row['verdict'])}</td></tr>")
                continue
            parts.append(f"<tr><td>{named(d, o)}</td>" + ''.join(
                f"<td data-head=\"{e(COLUMNS[key])}\">{priced_cell(row.get(key) or '')}</td>" for key in columns) + '</tr>')
        parts.append('</table>')
        if not d.get('shots') and not d.get('stage'):
            parts.append('<div class="unstaged">')
            option_rows(d)
            parts.append('</div>')
            references(d.get('references'))
            parts.append('</section>')
            continue
        # A stage follows the sections of every decision asked on it, which check() lists right after its own.
        host = decisions[d.get('stage') or d['id']]
        if host is not d and d is not joiners[host['id']][-1] or host is d and joiners[d['id']]:
            parts.append('</section>')
            continue
        d = host
        stage = by_decision[d['id']]
        parts.append(f"<div class=\"stage-host\" id=\"{e(stage['id'])}\">")
        rows = joiners[d['id']]
        option_rows(d, (d.get('label') or d['name']) if rows else None, '' if rows else shot_row(stage) + stop_rows(stage))
        for row in rows:
            option_rows(row, row.get('label') or row['name'], shot_row(stage) + stop_rows(stage) if row is rows[-1] else '')
        parts.append('<div class="unpicked"><div></div><div class="held" aria-hidden="true"></div></div>')
        # The Trade-offs of each option shown, a line per decision asked on the stage.
        lines = []
        for asked in [d] + rows:
            named_by = f"{e(asked.get('label') or asked['name'])}: " if rows else ''
            said = {o['id']: ('verdict', row['verdict']) if 'verdict' in row else ('trade-offs', row['tradeoffs'])
                    for o in asked['options'] for row in [manifest['pricing'][asked['id']][o['id']]]}
            lines.append(f"<div class=\"tradeoffs\" data-tradeoffs=\"{e(asked['id'])}\">" + ''.join(
                f"<div data-for=\"{e(o['id'])}\"><b>{named_by}{e(o['name'])}, {said[o['id']][0]}:</b> {cell(said[o['id']][1])}</div>"
                for o in asked['options']) + '</div>')
        window(stage, lines)
        # References are read against the stage, so they follow it.
        references([r for asked in [d] + rows for r in asked.get('references') or []])
        parts.append('</section>')
    if pairs:
        parts.append('<section class="pairs" id="pairs"><h2>Before and after</h2>')
        for n, pair in enumerate(pairs, 1):
            parts.append(f"<section class=\"pair\"><h3>{e(pair['name'])}</h3>")
            if pair.get('note'):
                parts.append(f"<p class=\"note\">{e(pair['note'])}</p>")
            diff(pair.get('diff'))
            stage = by_id.get(f'pair-{n}')
            if stage:
                parts.append(f"<div class=\"stage-host pair\" id=\"{e(stage['id'])}\">" + side_row(stage) + shot_row(stage)
                             + stop_rows(stage))
                window(stage)
            parts.append('</section>')
        parts.append('</section>')

    # A diff is drawn here, so the script never reads its files' text.
    gate = {'decisions': [{key: value for key, value in d.items() if key != 'diff'} for d in manifest['decisions']],
            'preselected': manifest['preselected']}
    gate['stages'] = [{'id': stage['id'], 'decision': stage['decision'], 'axes': stage['axes'], 'sliders': stage['sliders'],
                       'shots': [{key: value for key, value in shot.items() if key != 'said'} for shot in stage['shots']]}
                      for stage in staged]
    gate['frames'] = [{key: f[key] for key in ('stage', 'picks', 'shot', 'stops', 'file', 'caption', 'focus') if key in f}
                      for f in frames]
    gate['recommended'] = recommended
    gate['cropGap'] = CROP_GAP
    gate['enlarged'] = ENLARGED
    gate['zoomMax'] = ZOOM_MAX
    gate['share'] = SHARE
    gate['linked'] = linked
    gate['side'] = SIDE
    gate['videoTypes'] = VIDEO_TYPES
    gate['clips'] = {f['file']: {key: clip(root / f['file'])[key] for key in ('frames', 'fps')}
                     for f in frames if is_video(f['file'])}
    parts.append(f'<script id="frame-store" type="application/json">{json.dumps(store)}</script>')
    parts.append(
        '<script id="gate" type="application/json">'
        + json.dumps(gate).replace('</', '<\\/') + '</script>')
    parts.append(SCRIPT)
    parts.append('</body></html>')
    output.write_text('\n'.join(parts), encoding='utf-8', newline='\n')
    print(f"{output}: {len(manifest['decisions'])} decisions, {len(pairs)} pairs, {len(store)} frames, "
          f"{output.stat().st_size / 1e6:.1f} MB")


if __name__ == '__main__':
    arguments = [a for a in sys.argv[1:] if a != '--linked']
    if len(arguments) != 2:
        raise SystemExit(__doc__)
    build(*arguments, linked='--linked' in sys.argv[1:])
