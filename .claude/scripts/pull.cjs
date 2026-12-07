// Pulls the branch's upstream into a working tree that several agents share and keep dirty.
// `node .claude/scripts/pull.cjs --help` says how to call it.
//
// It never stashes, never checks out and never runs `git merge` or `git pull`: each of those writes
// the whole tree or refuses while a peer's file is dirty. It moves the branch by compare-and-swap,
// resets the shared index on the paths the new commits change, then writes each of those paths
// from what its working file held when the pull read it. A peer who writes a file in the moment
// between the pull's last read of it and its write loses that write; every other change of theirs
// is kept, merged or reported. One pull runs at a time in a checkout (`.git/pull.lock`).

'use strict';

const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');
const { saveBefore, KEEP_DAYS } = require('../hooks/git-save');

const SCRIPT = 'node .claude/scripts/pull.cjs';
const USAGE = `Usage: ${SCRIPT} [--push] [--resolved <path>]... [--merge <commit>]

Brings the commits of the checked-out branch's upstream (origin/<branch> when it has none) into
this checkout, which other agents may be editing. On each path those commits change:
- a working file with no uncommitted change gets the new content, or is deleted;
- a working file with uncommitted changes gets the new commits' change merged into it, after it is
  saved under refs/guard/;
- the index entry gets the new content, unless someone staged something else there.
Every other path, and every other index entry, stays as it is. When a path conflicts, it changes
nothing and prints a CONFLICT line for each.

  --push             Push the branch to its upstream afterwards, and pull again when someone pushed first.
  --resolved <path>  Take <path>'s working file, which you merged by hand, as the pull's result there.
  --merge <commit>   Use <commit>, a merge of the branch and its upstream you built, as the new tip.
  --help             Print this.

A run takes seconds, and waits while another pull runs in the same checkout.

Exit codes:
  0  Done: pulled, or nothing to pull, and pushed with --push.
  1  Stopped before changing anything. The lines above say what to do.
  2  A working file was not written, or the push failed. The lines above say what to do.

Example: ${SCRIPT} --push`;

const ZERO = /^0+$/;
const GITLINK = '160000';
const LOCK_WAIT_MS = 10 * 60 * 1000;

class Stop extends Error {
  constructor(message, code = 1) {
    super(message);
    this.code = code;
  }
}

// saveBefore runs git with process.env, so the pull sets it up once for both.
for (const name of ['GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_PREFIX', 'GIT_COMMON_DIR']) delete process.env[name];
Object.assign(process.env, { GIT_LITERAL_PATHSPECS: '1', GIT_TERMINAL_PROMPT: '0' });
// The git hooks a branch update or a push runs read pathspecs as their authors wrote them.
const HOOKS = { GIT_LITERAL_PATHSPECS: undefined };

let top = process.cwd();
// What the run has done so far, for its last line.
let moved = null;
let missedCount = 0;

// Runs git in the checkout and returns its output as a Buffer and its stderr as text.
function run(args, { input, env } = {}) {
  const result = spawnSync('git', ['-C', top, ...args], { env: env ? { ...process.env, ...env } : process.env, input, maxBuffer: 1 << 30, windowsHide: true });
  if (result.error) throw new Error(`git ${args[0]} could not run: ${result.error.message}`);
  return { status: result.status, out: result.stdout, err: (result.stderr || '').toString().trim() };
}
const text = (args, options) => {
  const result = run(args, options);
  if (result.status !== 0) throw new Error(`git ${args.join(' ')} failed: ${result.err}`);
  return result.out.toString().trim();
};
const tryText = args => {
  const result = run(args);
  return result.status === 0 ? result.out.toString().trim() : null;
};
const isAncestor = (a, b) => run(['merge-base', '--is-ancestor', a, b]).status === 0;
const short = sha => sha.slice(0, 9);
const sleep = ms => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
const digest = buffer => buffer === null ? null : crypto.createHash('sha1').update(buffer).digest('hex');
const clock = ms => new Date(ms).toTimeString().slice(0, 5);
const counted = (n, one, many) => n === 1 ? one : many.replace('#', n);
// A path or a ref as a shell reads it back unchanged.
const quote = word => /^[\w./@:+=,-]+$/.test(word) ? word : `'${word.replace(/'/g, `'\\''`)}'`;
const indented = said => said.split('\n').filter(Boolean).map(line => `  ${line}`).join('\n');

function parseArgs(argv) {
  const options = { push: false, resolved: new Set(), merge: null, help: false };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') options.help = true;
    else if (arg === '--push') options.push = true;
    else if (arg === '--resolved' || arg === '--merge') {
      const value = argv[++i];
      if (value === undefined || value.startsWith('--')) throw new Stop(`${arg} needs a value. ${SCRIPT} --help says how to call this.`);
      if (arg === '--merge') options.merge = value;
      else options.resolved.add(value.replace(/\\/g, '/').replace(/^\.\//, ''));
    } else throw new Stop(`unknown argument '${arg}'. ${SCRIPT} --help says how to call this.`);
  }
  return options;
}

const alive = pid => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return error.code === 'EPERM';
  }
};
const readOr = (file, fallback) => {
  try {
    return fs.readFileSync(file, 'utf8');
  } catch {
    return fallback;
  }
};

// Deletes a lock its dead `holder` left. Only one waiter at a time may, and it reads the holder again
// first, so a waiter that read the dead holder late cannot delete a lock another waiter took since.
function takeOver(file, holder) {
  const gate = `${file}.takeover`;
  try {
    fs.writeFileSync(gate, String(process.pid), { flag: 'wx' });
  } catch {
    const stat = lstat(gate);
    if (stat && Date.now() - stat.mtimeMs > 30000) fs.rmSync(gate, { force: true });
    return;
  }
  try {
    if (readOr(file, '') === holder) fs.rmSync(file, { force: true });
  } finally {
    fs.rmSync(gate, { force: true });
  }
}

// Holds `file` for this process until it exits, waiting while a live process holds it.
function lock(file) {
  const started = Date.now();
  let said = 0;
  for (;;) {
    try {
      fs.writeFileSync(file, String(process.pid), { flag: 'wx' });
      process.on('exit', () => {
        if (readOr(file, '') === String(process.pid)) fs.rmSync(file, { force: true });
      });
      return;
    } catch (error) {
      if (error.code !== 'EEXIST') throw error;
    }
    const holder = readOr(file, '');
    // An empty lock is one being written, unless it stays empty.
    const stat = lstat(file);
    if (holder ? !alive(Number(holder)) : stat && Date.now() - stat.mtimeMs > 5000) {
      takeOver(file, holder);
      continue;
    }
    if (Date.now() - started > LOCK_WAIT_MS) {
      throw new Stop(`${file} has named process ${holder} for over ${LOCK_WAIT_MS / 60000} minutes. ` +
        `If process ${holder} is not a node process running pull.cjs, delete ${file}; if it is and it hangs, end it. Then run this again.`);
    }
    if (Date.now() - said >= 30000) {
      console.log(`WAIT: another pull, process ${holder}, runs in this checkout; waiting since ${clock(started)}, until ${clock(started + LOCK_WAIT_MS)} at most.`);
      said = Date.now();
    }
    sleep(500);
  }
}

// The checked-out branch and its upstream, or a Stop naming the state that keeps a pull out.
function readBranch(gitDir) {
  const states = [['MERGE_HEAD', 'a merge'], ['CHERRY_PICK_HEAD', 'a cherry-pick'], ['REVERT_HEAD', 'a revert'],
    ['rebase-merge', 'a rebase'], ['rebase-apply', 'a rebase or git am']];
  for (const [file, what] of states) {
    if (fs.existsSync(path.join(gitDir, file))) throw new Stop(`${what} is in progress in this checkout. Wait for whoever runs it to finish, then run this again.`);
  }
  const ref = tryText(['symbolic-ref', '-q', 'HEAD']);
  if (!ref || !ref.startsWith('refs/heads/')) throw new Stop('HEAD is detached, so there is no branch to pull into. Wait for whoever detached it to switch back, then run this again.');
  const branch = ref.slice('refs/heads/'.length);
  if (!tryText(['rev-parse', '-q', '--verify', `${ref}^{commit}`])) throw new Stop(`${branch} has no commit yet. Make the first commit, then run this again.`);
  const remote = tryText(['config', '--get', `branch.${branch}.remote`]) || 'origin';
  if (remote === '.') throw new Stop(`${branch}'s upstream is a local branch. Set its upstream to a remote branch, then run this again.`);
  const remoteRef = tryText(['config', '--get', `branch.${branch}.merge`]) || ref;
  const tracking = tryText(['rev-parse', '--symbolic-full-name', `${branch}@{upstream}`]) || `refs/remotes/${remote}/${remoteRef.replace(/^refs\/heads\//, '')}`;
  return { ref, branch, remote, remoteRef, tracking, upstream: tracking.replace(/^refs\/remotes\//, '') };
}

function fetch(where) {
  const result = run(['fetch', '-q', where.remote, `+${where.remoteRef}:${where.tracking}`]);
  if (result.status !== 0) throw new Stop(`fetching ${where.remote} failed:\n${indented(result.err)}\n  Check the network and the remote, then run this again.`);
  return text(['rev-parse', `${where.tracking}^{commit}`]);
}

// The commit the branch moves to: the upstream's tip when the branch is behind it, otherwise a
// merge of the two, or the merge the caller built.
function readTarget(where, old, theirs, options) {
  if (options.merge) {
    const target = tryText(['rev-parse', '-q', '--verify', `${options.merge}^{commit}`]);
    if (!target) throw new Stop(`--merge ${options.merge} names no commit. Pass the merge commit you built, then run this again.`);
    if (!isAncestor(old, target) || !isAncestor(theirs, target)) {
      throw new Stop(`--merge ${options.merge} does not contain both ${where.branch} (${short(old)}) and ${where.upstream} (${short(theirs)}). ` +
        `Build the merge with both as parents, or run ${SCRIPT}${options.push ? ' --push' : ''} without --merge.`);
    }
    return { target, how: `merge ${short(target)}` };
  }
  if (isAncestor(old, theirs)) return { target: theirs, how: 'fast-forward' };
  const merged = run(['merge-tree', '--write-tree', '--name-only', '--no-messages', old, theirs]);
  const lines = merged.out.toString().split('\n').map(line => line.trim()).filter(Boolean);
  if (merged.status === 1) {
    throw new Stop(`${where.branch} and ${where.upstream} both have new commits, and they conflict in: ${lines.slice(1).join(', ')}. ` +
      `Build their merge commit yourself (\`git merge-tree --write-tree ${quote(where.branch)} ${quote(where.upstream)}\` shows the conflicts; ` +
      `the commit's parents are ${old} and ${theirs}), then run: ${SCRIPT}${options.push ? ' --push' : ''} --merge <that commit>`);
  }
  if (merged.status !== 0) throw new Error(`git merge-tree failed: ${merged.err}`);
  const made = run(['commit-tree', lines[0], '-p', old, '-p', theirs, '-m', `Merge remote-tracking branch '${where.upstream}'`]);
  if (made.status !== 0) throw new Stop(`git could not write the merge commit:\n${indented(made.err)}\n  Fix what git says, then run this again.`);
  return { target: made.out.toString().trim(), how: `merge with ${where.upstream}` };
}

// Every path that differs between `old` and `target`, with each side's mode and blob (null where
// the path is absent).
function readChanges(old, target) {
  const fields = run(['diff', '--raw', '-z', '--no-renames', '--no-abbrev', '--no-ext-diff', '--no-relative', old, target]).out.toString().split('\0');
  const changes = [];
  for (let i = 0; i + 1 < fields.length; i += 2) {
    const [baseMode, theirsMode, base, theirs] = fields[i].slice(1).split(' ');
    changes.push({ path: fields[i + 1], baseMode, theirsMode, base: ZERO.test(base) ? null : base, theirs: ZERO.test(theirs) ? null : theirs, old, target });
  }
  return changes;
}

const lstat = file => {
  try {
    return fs.lstatSync(file);
  } catch {
    return null;
  }
};
const readFile = file => {
  const stat = lstat(file);
  return stat && stat.isFile() ? fs.readFileSync(file) : null;
};

// The blobs' raw contents, in one call.
function readBlobs(shas) {
  const wanted = [...new Set(shas)];
  const blobs = new Map();
  if (wanted.length === 0) return blobs;
  const out = run(['cat-file', '--batch'], { input: wanted.map(sha => `${sha}\n`).join('') }).out;
  let at = 0;
  for (const sha of wanted) {
    const header = out.indexOf(0x0a, at);
    const size = Number(out.toString('latin1', at, header).split(' ')[2]);
    blobs.set(sha, out.subarray(header + 1, header + 1 + size));
    at = header + 1 + size + 1;
  }
  return blobs;
}

const isBinary = buffer => buffer.subarray(0, 8000).includes(0);
const toLf = buffer => Buffer.from(buffer.toString('latin1').replace(/\r\n/g, '\n'), 'latin1');
const toCrlf = buffer => Buffer.from(buffer.toString('latin1').replace(/\n/g, '\r\n'), 'latin1');
const hasMarkers = buffer => /^<{7}( |$)/m.test(buffer.toString('latin1')) && /^>{7}( |$)/m.test(buffer.toString('latin1'));

function writeFile(file, data) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, data);
}

// The three-way merge of a working file's uncommitted change onto the target's blob, with one
// line ending: a CRLF working file merged with LF blobs would conflict on every line.
function mergeText(work, base, theirs, scratch, labels) {
  const files = ['ours', 'base', 'theirs'].map(name => path.join(scratch, name));
  [work, base, theirs].forEach((data, index) => writeFile(files[index], toLf(data)));
  const result = spawnSync('git', ['merge-file', '-p', '-L', labels[0], '-L', labels[1], '-L', labels[2], ...files], { maxBuffer: 1 << 30, windowsHide: true });
  const merged = work.includes('\r\n') ? toCrlf(result.stdout) : result.stdout;
  return { conflicts: result.status, merged };
}

// The repository paths of the files under `dir`.
const filesUnder = dir => fs.readdirSync(dir, { recursive: true, withFileTypes: true })
  .filter(entry => !entry.isDirectory())
  .map(entry => path.relative(top, path.join(entry.parentPath || entry.path, entry.name)).replace(/\\/g, '/'));

// Sorts each changed path by what its working file holds, and merges the dirty ones. A row ends
// with a `kind` (same, write, delete, merge, resolved, gitlink) or a `problem`.
function classify(changes, options, where, scratch) {
  const rows = changes.map(change => {
    const row = { ...change, file: path.join(top, change.path), work: null, rawDigest: null };
    const stat = lstat(row.file);
    if (change.baseMode === GITLINK || change.theirsMode === GITLINK) row.kind = 'gitlink';
    else if (stat && stat.isDirectory()) row.folder = true;
    else if (stat && stat.isSymbolicLink()) row.problem = 'a symbolic link is there. Replace it with the file you want, then run this again';
    else if (stat) row.rawDigest = digest(fs.readFileSync(row.file));
    return row;
  });
  const hashed = rows.filter(row => row.rawDigest !== null);
  if (hashed.length > 0) {
    const ids = text(['hash-object', '--stdin-paths'], { input: hashed.map(row => `${row.path}\n`).join('') }).split('\n');
    if (ids.length !== hashed.length) throw new Error(`git hash-object printed ${ids.length} ids for ${hashed.length} files`);
    hashed.forEach((row, index) => row.work = ids[index].trim());
  }
  const unknown = [...options.resolved].filter(name => !rows.some(row => row.path === name));
  if (unknown.length > 0) throw new Stop(`--resolved names a path the pull does not change: ${unknown.join(', ')}. Pass only paths a CONFLICT line named, then run this again.`);

  // On a filesystem that ignores case, a rename that changes only case is one working file seen
  // under both names: it is deleted under the old name, then written under the new one.
  const paired = new Set();
  if (tryText(['config', '--bool', 'core.ignorecase']) === 'true') {
    const byFolded = new Map();
    for (const row of rows) byFolded.set(row.path.toLowerCase(), [...(byFolded.get(row.path.toLowerCase()) || []), row]);
    for (const group of byFolded.values()) {
      const gone = group.find(row => row.base && !row.theirs);
      const added = group.find(row => !row.base && row.theirs);
      if (group.length !== 2 || !gone || !added || gone.kind || added.kind || gone.problem) continue;
      paired.add(gone).add(added);
      if (gone.work === gone.base || gone.work === added.theirs || gone.work === null) {
        gone.kind = 'delete';
        Object.assign(added, { kind: 'write', rawDigest: null });
      } else {
        gone.problem = `the new commits rename it to ${added.path}, and it has uncommitted changes. Move it aside, run this again, then bring your change into ${added.path}`;
        added.kind = 'same';
      }
    }
  }

  const dirty = [];
  for (const row of rows) {
    if (row.kind || row.problem || row.folder || paired.has(row)) continue;
    if (row.work === row.theirs) row.kind = 'same';
    else if (row.work === row.base) row.kind = row.theirs ? 'write' : 'delete';
    else dirty.push(row);
  }

  // A dirty file is read again, and only while it still has the content the pull hashed. Only
  // these rows need blob contents.
  const blobs = readBlobs(dirty.flatMap(row => row.base && row.theirs && row.work ? [row.base, row.theirs] : []));
  for (const row of dirty) {
    const raw = row.rawDigest === null ? null : readFile(row.file);
    row.resolvable = true;
    if (digest(raw) !== row.rawDigest) Object.assign(row, { problem: 'it changed while the pull read it. Run this again', resolvable: false });
    else if (options.resolved.has(row.path)) {
      if (raw !== null && hasMarkers(raw)) row.problem = 'you passed it as resolved, but it still has conflict markers';
      else row.kind = 'resolved';
    } else if (!row.base) row.problem = 'an untracked file is in the way of the file the new commits add';
    else if (!row.theirs) row.problem = 'the new commits delete it, and it has uncommitted changes';
    else if (raw === null) row.problem = 'it is deleted here, and the new commits change it';
    else if ([raw, blobs.get(row.base), blobs.get(row.theirs)].some(isBinary)) row.problem = 'a binary file changed both here and in the new commits';
    else {
      const { conflicts, merged } = mergeText(raw, blobs.get(row.base), blobs.get(row.theirs), scratch,
        [`${row.path} (working file)`, `${row.path} (${where.branch} ${short(row.old)})`, `${row.path} (${short(row.target)})`]);
      if (conflicts === 0) Object.assign(row, { kind: 'merge', merged, mode: lstat(row.file).mode });
      else if (conflicts > 0 && conflicts < 128) Object.assign(row, { problem: 'it has uncommitted changes to lines the new commits change too', conflictCopy: merged });
      else row.problem = 'git merge-file could not merge it, usually because it is binary';
    }
  }

  // A folder where the new commits write a file is in the way, unless the pull deletes every file in it.
  const deleted = new Set(rows.filter(row => row.kind === 'delete').map(row => row.path));
  for (const row of rows.filter(row => row.folder)) {
    if (row.theirs && filesUnder(row.file).every(name => deleted.has(name))) Object.assign(row, { kind: 'write', rawDigest: null });
    else row.problem = 'a folder is in the way of the file the new commits write there, and it holds files the new commits do not track. Move them out of it, then run this again';
  }
  return rows;
}

// Saves `rows`' working files under refs/guard/, as the guard hooks do before a git command
// discards one, and returns the ref.
async function saveDirty(rows, gitDir, scratch) {
  if (rows.length === 0) return null;
  const list = path.join(scratch, 'saved-paths');
  fs.writeFileSync(list, rows.map(row => `${row.path}\0`).join(''));
  const refs = await saveBefore({ top, gitDir, dir: top }, { tree: 'tracked', pathspecFile: list, pathspecNul: true }, Date.now() + 120000);
  return refs[0].ref;
}

// Reads the shared index's entries for the paths in `wanted`.
function readIndex(wanted) {
  const entries = new Map();
  for (const record of run(['ls-files', '-s', '-z']).out.toString().split('\0')) {
    const tab = record.indexOf('\t');
    if (tab < 0) continue;
    const name = record.slice(tab + 1);
    if (!wanted.has(name)) continue;
    const [mode, sha, stage] = record.slice(0, tab).split(' ');
    const entry = entries.get(name) || { sha: null, mode: null, stages: 0 };
    if (stage === '0') Object.assign(entry, { mode, sha });
    else entry.stages++;
    entries.set(name, entry);
  }
  return entries;
}

// Resets the shared index on the paths whose entry still has the old commit's blob, and returns the
// rows someone staged something else on.
function resetIndex(rows, work) {
  const entries = readIndex(new Set(rows.map(row => row.path)));
  const reset = [];
  const staged = [];
  for (const row of rows) {
    const entry = entries.get(row.path) || { sha: null, mode: null, stages: 0 };
    if (entry.stages > 0) staged.push(row);
    else if (entry.sha === row.theirs && (!row.theirs || entry.mode === row.theirsMode)) continue;
    else if (entry.sha === row.base || entry.sha === row.theirs) reset.push(row.path);
    else staged.push(row);
  }
  if (reset.length > 0) {
    const list = path.join(work, 'reset-paths');
    fs.writeFileSync(list, reset.map(name => `${name}\0`).join(''));
    let result;
    // A peer's `git status` on a large tree can hold the index lock for many seconds.
    for (let attempt = 0; attempt < 120; attempt++) {
      result = run(['reset', '-q', `--pathspec-from-file=${list}`, '--pathspec-file-nul', '--']);
      if (result.status === 0 || !/index\.lock/.test(result.err)) break;
      sleep(250);
    }
    if (result.status !== 0) {
      throw new Stop(`resetting the index on ${counted(reset.length, 'the changed path', 'the # changed paths')} failed:\n${indented(result.err)}\n` +
        `  Run, once nothing else is running git here: GIT_LITERAL_PATHSPECS=1 git reset -q --pathspec-from-file=${quote(list.replace(/\\/g, '/'))} --pathspec-file-nul --`, 2);
    }
  }
  return staged;
}

// Puts each row's new content in place, deletions first, unless its working file changed since the
// pull read it. Returns the rows it could not write, each with why and what to do.
function writeRows(rows, stage) {
  const missed = [];
  const byHand = row => `Bring the new commits' change into it by hand: \`git diff ${short(row.old)} ${short(row.target)} -- ${quote(row.path)}\` shows it.`;
  const order = [...rows.filter(row => row.kind === 'delete'), ...rows.filter(row => row.kind === 'write' || row.kind === 'merge')];
  for (const row of order) {
    const staged = path.join(stage, row.path);
    try {
      const now = readFile(row.file);
      if (digest(now) !== row.rawDigest) {
        missed.push({ row, why: 'a peer changed it while the pull ran, so it still holds their edit over the old commit', fix: byHand(row) });
        continue;
      }
      if (row.kind === 'delete') {
        if (now !== null) fs.unlinkSync(row.file);
        removeEmptyFolders(path.dirname(row.file));
      } else {
        fs.mkdirSync(path.dirname(row.file), { recursive: true });
        fs.renameSync(staged, row.file);
      }
    } catch (error) {
      const why = `it could not be ${row.kind === 'delete' ? 'deleted' : 'written'} (${error.code || error.message})`;
      if (row.kind === 'delete') {
        missed.push({ row, why, fix: 'Delete it once nothing holds it open.' });
        continue;
      }
      // The new content goes into the object store, where no later run deletes it.
      const blob = run(['hash-object', '-w', '--path', row.path, '--', staged]);
      missed.push({ row, why, fix: blob.status !== 0 ? byHand(row)
        : `Once nothing holds it open, write it: git cat-file --filters --path=${quote(row.path)} ${blob.out.toString().trim()} > ${quote(row.path)}` });
    }
  }
  return missed;
}

function removeEmptyFolders(dir) {
  for (let relative = path.relative(top, dir); relative && !relative.startsWith('..'); relative = path.relative(top, dir)) {
    try {
      fs.rmdirSync(dir);
    } catch {
      return;
    }
    dir = path.dirname(dir);
  }
}

function report({ rows, saved, missed, staged }) {
  const merged = rows.filter(row => row.kind === 'merge');
  if (saved) {
    console.log(`SAVED: the working files of ${merged.map(row => row.path).join(', ')}, before the new commits were merged into them, under ${saved}. ` +
      `\`git show ${saved}:<path>\` prints one. Guard refs are deleted after ${KEEP_DAYS} days.`);
  }
  for (const { row, why, fix } of missed) console.log(`NOT-WRITTEN: ${row.path}: ${why}. ${fix}`);
  for (const row of staged) {
    console.log(`LEFT-STAGED: ${row.path}: someone staged a version other than the old commit's, so its index entry stays. \`git diff --cached -- ${quote(row.path)}\` shows it.`);
  }
  for (const row of rows.filter(row => row.kind === 'gitlink')) {
    console.log(`SUBMODULE: ${row.path} moved. \`git submodule update -- ${quote(row.path)}\` checks out its new commit.`);
  }
}

// One pull. Returns { state: 'current' | 'pulled' | 'retry', ... }.
async function pullOnce(options, gitDir, work) {
  const where = readBranch(gitDir);
  const theirs = fetch(where);
  const old = text(['rev-parse', `${where.ref}^{commit}`]);
  if (!options.merge && isAncestor(theirs, old)) return { state: 'current', where };
  const { target, how } = readTarget(where, old, theirs, options);

  const scratch = path.join(work, 'scratch');
  const stage = path.join(work, 'stage');
  const copies = path.join(work, 'conflicts');
  for (const dir of [scratch, stage, copies]) fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(scratch, { recursive: true });
  const rows = classify(readChanges(old, target), options, where, scratch);

  const conflicts = rows.filter(row => row.problem);
  if (conflicts.length > 0) {
    for (const row of conflicts) {
      let note = '';
      if (row.conflictCopy) {
        const copy = path.join(copies, row.path);
        writeFile(copy, row.conflictCopy);
        note = ` The merge with conflict markers is at ${copy}`;
      }
      console.log(`CONFLICT: ${row.path}: ${row.problem}.${note}`);
    }
    const resolvable = conflicts.filter(row => row.resolvable);
    const resume = resolvable.length === 0 ? '' : ` For each CONFLICT line that names no other step, make the working file the result you want, as its owner would; ` +
      `\`git diff ${short(old)} ${short(target)} -- <path>\` shows what the new commits change there. Then run: ` +
      `${SCRIPT}${options.push ? ' --push' : ''} ${resolvable.map(row => `--resolved ${quote(row.path)}`).join(' ')}`;
    throw new Stop(`${counted(conflicts.length, 'a path conflicts', '# paths conflict')}, so nothing was changed.${resume}`);
  }

  // The new content of every path to write, outside the tree until the branch has moved.
  fs.mkdirSync(stage, { recursive: true });
  const writes = rows.filter(row => row.kind === 'write');
  if (writes.length > 0) {
    const index = { GIT_INDEX_FILE: path.join(scratch, 'target.index') };
    text(['read-tree', target], { env: index });
    text(['checkout-index', '-f', '-z', '--stdin', `--prefix=${stage.replace(/\\/g, '/')}/`], { env: index, input: writes.map(row => `${row.path}\0`).join('') });
  }
  for (const row of rows.filter(row => row.kind === 'merge')) {
    writeFile(path.join(stage, row.path), row.merged);
    if (process.platform !== 'win32') fs.chmodSync(path.join(stage, row.path), row.mode & 0o777);
  }

  const saved = await saveDirty(rows.filter(row => row.kind === 'merge'), gitDir, scratch);
  const commits = Number(text(['rev-list', '--count', `${old}..${target}`]));

  if (tryText(['symbolic-ref', '-q', 'HEAD']) !== where.ref) throw new Stop(`HEAD left ${where.branch} while the pull ran. Wait for whoever moved it to switch back, then run this again.`);
  const swap = run(['update-ref', '-m', `pull: ${how}`, where.ref, target, old], { env: HOOKS });
  if (swap.status !== 0) {
    if (tryText(['rev-parse', where.ref]) !== old) return { state: 'retry', why: `a peer committed on ${where.branch}` };
    throw new Stop(`moving ${where.branch} to ${short(target)} failed:\n${indented(swap.err)}\n  Fix what git says above, then run this again.`);
  }
  moved = { old: moved ? moved.old : old, target, commits: (moved ? moved.commits : 0) + commits };

  // The index first: until it has the new blobs, it holds a staged revert of the new commits.
  const result = { rows, saved, missed: [], staged: [] };
  try {
    result.staged = resetIndex(rows, work);
  } finally {
    result.missed = writeRows(rows, stage);
    missedCount += result.missed.length;
    report(result);
  }
  return { state: 'pulled', where };
}

// Pushes the branch. Returns null when it went through, or git's reason.
function push(where) {
  const result = run(['push', '-q', where.remote, `${where.ref}:${where.remoteRef}`], { env: HOOKS });
  return result.status === 0 ? null : result.err;
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  if (options.help) {
    console.log(USAGE);
    return 0;
  }
  const found = run(['rev-parse', '--show-toplevel']);
  if (found.status !== 0) throw new Stop(`${process.cwd()} is not in a git checkout. Run this from the checkout to pull into.`);
  top = found.out.toString().trim();
  const gitDir = text(['rev-parse', '--absolute-git-dir']);
  const work = path.join(gitDir, 'pull');
  lock(path.join(gitDir, 'pull.lock'));
  const first = readBranch(gitDir);
  if (!tryText(['config', '--get', `remote.${first.remote}.url`])) {
    console.log(`EXIT: 0 local: this checkout has no remote named ${first.remote}, so there is nothing to pull or push.`);
    return 0;
  }

  let pushed = false;
  let pushProblem = null;
  let asked = options;
  let retries = 0;
  for (let round = 1; ; round++) {
    const result = await pullOnce(asked, gitDir, work);
    if (result.state === 'retry') {
      if (++retries >= 5) throw new Stop(`${result.why} during each of ${retries} tries. Run this again.`);
      continue;
    }
    // A later round pulls what someone pushed meanwhile, which the caller's options do not name.
    if (result.state === 'pulled') asked = { ...options, resolved: new Set(), merge: null };
    const { where } = result;
    if (!options.push || text(['rev-parse', where.ref]) === text(['rev-parse', where.tracking])) break;
    pushProblem = push(where);
    pushed = !pushProblem;
    if (pushed || round >= 5) break;
    fetch(where);
    if (isAncestor(where.tracking, where.ref)) break;
  }

  const where = readBranch(gitDir);
  const movedText = moved
    ? `${where.branch} moved from ${short(moved.old)} to ${short(moved.target)} (${counted(moved.commits, 'one new commit', '# new commits')})`
    : `${where.branch} already had every commit of ${where.upstream}`;
  const pushedText = pushed ? ` and was pushed to ${where.upstream}` : '';
  if (missedCount > 0) {
    console.log(`EXIT: 2 partial: ${movedText}${pushedText}, but ${counted(missedCount, 'a working file was', '# working files were')} not written. Do what each NOT-WRITTEN line says.`);
    return 2;
  }
  if (pushProblem) {
    console.log(`push to ${where.upstream} failed:\n${indented(pushProblem)}`);
    console.log(`EXIT: 2 push-failed: ${movedText}, but the push failed. Fix what git says above, then run: ${SCRIPT} --push`);
    return 2;
  }
  fs.rmSync(work, { recursive: true, force: true });
  console.log(`EXIT: 0 ${moved ? 'pulled' : 'current'}: ${movedText}${moved ? `, and the working tree has ${moved.commits === 1 ? 'it' : 'them'}` : ''}${pushedText}.`);
  return 0;
}

main().then(code => process.exit(code), error => {
  const done = moved ? `${short(moved.old)} moved to ${short(moved.target)}, but the run stopped after that` : 'nothing was changed';
  if (!(error instanceof Stop)) {
    console.log(`ERROR: the script failed on a fault of its own: ${error.stack}`);
    console.log(`EXIT: ${moved ? 2 : 1} fault: ${done}. Report the lines above to the owner.`);
    process.exit(moved ? 2 : 1);
  }
  const code = moved ? 2 : error.code;
  console.log(`${code === 1 ? 'STOPPED' : 'ERROR'}: ${error.message}`);
  console.log(`EXIT: ${code} ${code === 1 ? 'stopped' : 'partial'}: ${done}. Do what the line above says.`);
  process.exit(code);
});
