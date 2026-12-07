// Checks pull.cjs in throwaway repositories: `node .claude/scripts/test-pull.cjs`.
//
// Each case clones a bare `remote.git` twice: `shared`, the checkout pull.cjs runs in, with
// core.autocrlf on so its working files are CRLF unless the case says otherwise, and `upstream`,
// which pushes the commits to pull. Git hooks in `shared` stand in for a peer acting mid-pull.
//
// - A fast-forward writes the files the new commits change, adds and deletes, and leaves an
//   unrelated dirty file, an untracked file and an unrelated staged entry as they were.
// - A dirty file gets the new commits' change merged into it, keeps its line endings, and is saved
//   under refs/guard/ first.
// - A conflict, an untracked file in the way, a dirty file the new commits delete and a binary file
//   changed on both sides write nothing.
// - --resolved takes the working file as the result, and refuses one with conflict markers left.
// - Diverged histories get a merge commit with both parents, which --push publishes; when they
//   conflict, --merge takes a merge built by hand.
// - The index entry of each pulled path ends at the new commit's blob, except one a peer staged.
// - A peer's write while the branch moves is kept and reported; a refused branch update changes
//   nothing; a push that loses the race pulls again and pushes.
// - Paths with spaces, quotes, brackets and non-ASCII letters; a rename that changes only case; a
//   folder replaced by a file; two pulls at once.

const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawn, spawnSync } = require('child_process');

const PULL = path.join(__dirname, 'pull.cjs');

let failures = 0;
const ok = label => console.log(`OK   ${label}`);
const fail = label => {
  console.log(`FAIL ${label}`);
  failures++;
};
const expect = (condition, label, detail = '') => condition ? ok(label) : fail(`${label}${detail ? ` (${detail})` : ''}`);

const env = { ...process.env, GIT_AUTHOR_NAME: 'test', GIT_AUTHOR_EMAIL: 'test@localhost', GIT_COMMITTER_NAME: 'test',
  GIT_COMMITTER_EMAIL: 'test@localhost', GIT_CONFIG_NOSYSTEM: '1', GIT_TERMINAL_PROMPT: '0' };
for (const name of ['GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_PREFIX', 'GIT_COMMON_DIR']) delete env[name];

function git(cwd, ...args) {
  const result = spawnSync('git', ['-C', cwd, ...args], { env, encoding: 'utf8' });
  if (result.status !== 0) throw new Error(`git ${args.join(' ')} failed in ${cwd}: ${result.stderr}`);
  return result.stdout.trim();
}
const read = (repo, name) => fs.readFileSync(path.join(repo, name), 'latin1');
const write = (repo, name, data) => {
  fs.mkdirSync(path.dirname(path.join(repo, name)), { recursive: true });
  fs.writeFileSync(path.join(repo, name), data, 'latin1');
};
const exists = (repo, name) => fs.existsSync(path.join(repo, name));
const lines = (...items) => items.map(item => `${item}\n`).join('');
const crlf = textValue => textValue.replace(/\n/g, '\r\n');
const TEN = Array.from({ length: 10 }, (_, index) => `line ${index + 1}`);
const tenWith = changes => lines(...TEN.map((line, index) => changes[index + 1] ?? line));
const hook = (repo, name, body) => {
  const file = path.join(repo, '.git', 'hooks', name);
  fs.writeFileSync(file, `#!/bin/sh\n${body}\n`);
  fs.chmodSync(file, 0o755);
};

// Commits `files` (name to content, null to delete) in `repo` and pushes it.
function commitPush(repo, files, message) {
  for (const [name, data] of Object.entries(files)) {
    if (data === null) git(repo, 'rm', '-q', '--', name);
    else {
      fs.mkdirSync(path.dirname(path.join(repo, name)), { recursive: true });
      fs.writeFileSync(path.join(repo, name), data);
      git(repo, 'add', '--', name);
    }
  }
  git(repo, 'commit', '-q', '-m', message);
  git(repo, 'push', '-q', 'origin', 'HEAD:main');
}

const pull = (repo, ...args) => {
  const result = spawnSync('node', [PULL, ...args], { cwd: repo, env, encoding: 'utf8' });
  return { status: result.status, said: `${result.stdout}${result.stderr}`.trim() };
};
const pullLater = (repo, ...args) => new Promise(resolve => {
  const child = spawn('node', [PULL, ...args], { cwd: repo, env });
  let said = '';
  child.stdout.on('data', chunk => said += chunk);
  child.stderr.on('data', chunk => said += chunk);
  child.on('close', status => resolve({ status, said: said.trim() }));
});
const head = repo => git(repo, 'rev-parse', 'HEAD');
const cachedNames = repo => git(repo, 'diff', '--cached', '--name-only');
const indexBlob = (repo, name) => git(repo, 'ls-files', '-s', '--', name).split(/\s+/)[1];
const guardRefs = repo => git(repo, 'for-each-ref', '--format=%(refname)', 'refs/guard/').split('\n').filter(Boolean);
const status = repo => git(repo, '-c', 'core.quotepath=off', 'status', '--porcelain', '-uall');

const root = fs.mkdtempSync(path.join(os.tmpdir(), 'pull-'));
let count = 0;

// A remote with the first commit, the shared checkout and the upstream clone.
function fixture(files, { autocrlf = 'true' } = {}) {
  const dir = path.join(root, String(++count));
  const remote = path.join(dir, 'remote.git');
  const seed = path.join(dir, 'seed');
  fs.mkdirSync(dir, { recursive: true });
  git(dir, 'init', '-q', '--bare', '-b', 'main', remote);
  git(dir, 'init', '-q', '-b', 'main', seed);
  git(seed, 'config', 'core.autocrlf', 'false');
  git(seed, 'remote', 'add', 'origin', remote);
  commitPush(seed, files, 'first');
  const shared = path.join(dir, 'shared');
  const upstream = path.join(dir, 'upstream');
  git(dir, '-c', `core.autocrlf=${autocrlf}`, 'clone', '-q', remote, shared);
  git(shared, 'config', 'core.autocrlf', autocrlf);
  git(dir, '-c', 'core.autocrlf=false', 'clone', '-q', remote, upstream);
  git(upstream, 'config', 'core.autocrlf', 'false');
  return { shared, upstream };
}

async function run(label, body) {
  try {
    await body();
  } catch (error) {
    fail(`${label}: the fixture failed: ${error.message}`);
  }
}

async function cases() {
  await run('fast-forward', () => {
    const { shared, upstream } = fixture({ 'a.txt': lines('a'), 'gone/old.txt': lines('old'), 'gone2.txt': lines('g'), 'u.txt': lines('u'), 'k.txt': lines('k') });
    write(shared, 'u.txt', crlf(lines('u', 'dirty here')));
    write(shared, 'loose.txt', 'untracked\r\n');
    write(shared, 'k.txt', crlf(lines('k', 'staged here')));
    git(shared, 'add', 'k.txt');
    git(shared, 'rm', '-q', '--cached', 'gone2.txt');
    const kStaged = indexBlob(shared, 'k.txt');
    commitPush(upstream, { 'a.txt': lines('a', 'more'), 'new/n.txt': lines('n'), 'gone/old.txt': null, 'gone2.txt': null }, 'second');
    const result = pull(shared);
    expect(result.status === 0 && /^EXIT: 0 pulled: .*one new commit/m.test(result.said), 'a fast-forward pulls', result.said);
    expect(head(shared) === head(upstream), 'the branch is at the upstream tip');
    expect(read(shared, 'a.txt') === crlf(lines('a', 'more')) && read(shared, 'new/n.txt') === crlf(lines('n')),
      'a clean file and a new file get the new content, with the checkout\'s line endings');
    expect(!exists(shared, 'gone') && !exists(shared, 'gone2.txt'), 'a deleted file goes, and so does the folder it leaves empty');
    expect(!/LEFT-STAGED/.test(result.said), 'a path whose deletion a peer already staged is not reported', result.said);
    expect(read(shared, 'u.txt') === crlf(lines('u', 'dirty here')) && read(shared, 'loose.txt') === 'untracked\r\n',
      'a dirty file and an untracked file on paths the pull does not change stay as they were');
    expect(cachedNames(shared) === 'k.txt' && indexBlob(shared, 'k.txt') === kStaged, 'an entry staged on a path the pull does not change stays staged');
    expect(guardRefs(shared).length === 0, 'a pull with no dirty file to merge saves nothing');
    const again = pull(shared);
    expect(again.status === 0 && /^EXIT: 0 current: /m.test(again.said), 'a second run has nothing to pull', again.said);
  });

  for (const autocrlf of ['true', 'false']) {
    await run(`dirty merge, autocrlf ${autocrlf}`, () => {
      const ending = autocrlf === 'true' ? crlf : textValue => textValue;
      const { shared, upstream } = fixture({ 'm.txt': tenWith({}), 'x.txt': lines('x') }, { autocrlf });
      write(shared, 'm.txt', ending(tenWith({ 1: 'line 1 here' })));
      commitPush(upstream, { 'm.txt': tenWith({ 9: 'line 9 upstream' }), 'x.txt': lines('x', 'upstream') }, 'second');
      const result = pull(shared);
      expect(result.status === 0, `with autocrlf ${autocrlf}, a dirty file whose change does not touch the new commits' lines pulls`, result.said);
      expect(read(shared, 'm.txt') === ending(tenWith({ 1: 'line 1 here', 9: 'line 9 upstream' })), 'it holds both changes, with its own line endings');
      expect(cachedNames(shared) === '' && git(shared, 'diff', '--name-only') === 'm.txt', 'the index has the new blobs, and the working change is still uncommitted');
      const refs = guardRefs(shared);
      expect(refs.length === 1 && /SAVED: .*m\.txt/.test(result.said), 'the dirty file is saved under refs/guard/ before the merge', result.said);
      if (refs.length === 1) expect(git(shared, 'show', `${refs[0]}:m.txt`) === tenWith({ 1: 'line 1 here' }).trim(), 'the save holds the working file as it was');
    });
  }

  await run('conflict and resolve', () => {
    const { shared, upstream } = fixture({ 'c.txt': tenWith({}), 'x.txt': lines('x') });
    write(shared, 'c.txt', crlf(tenWith({ 3: 'line 3 here' })));
    commitPush(upstream, { 'c.txt': tenWith({ 3: 'line 3 upstream' }), 'x.txt': lines('x', 'upstream') }, 'second');
    const old = head(shared);
    const result = pull(shared);
    expect(result.status === 1 && /^CONFLICT: c\.txt: /m.test(result.said) && /--resolved c\.txt/.test(result.said), 'a conflict stops the pull and names the path and the option', result.said);
    expect(head(shared) === old && read(shared, 'c.txt') === crlf(tenWith({ 3: 'line 3 here' })) && read(shared, 'x.txt') === crlf(lines('x')) &&
      cachedNames(shared) === '' && guardRefs(shared).length === 0, 'a conflict writes nothing');
    const copy = /The merge with conflict markers is at (.+)$/m.exec(result.said);
    expect(copy && fs.readFileSync(copy[1].trim(), 'latin1').includes('<<<<<<< '), 'the merge with conflict markers is kept for the agent', result.said);

    write(shared, 'c.txt', fs.readFileSync(copy[1].trim(), 'latin1'));
    const marked = pull(shared, '--resolved', 'c.txt');
    expect(marked.status === 1 && /still has conflict markers/.test(marked.said) && head(shared) === old, '--resolved refuses a file with conflict markers left', marked.said);

    const resolved = crlf(tenWith({ 3: 'line 3 both' }));
    write(shared, 'c.txt', resolved);
    const done = pull(shared, '--resolved', 'c.txt');
    expect(done.status === 0 && head(shared) === head(upstream), '--resolved pulls', done.said);
    expect(read(shared, 'c.txt') === resolved && read(shared, 'x.txt') === crlf(lines('x', 'upstream')), 'the resolved file keeps its content, and the others are written');
    expect(cachedNames(shared) === '' && indexBlob(shared, 'c.txt') === git(shared, 'rev-parse', 'HEAD:c.txt'), 'the resolved path\'s index entry has the new commit\'s blob');
  });

  await run('other conflicts', () => {
    const { shared, upstream } = fixture({ 'del.txt': lines('d'), 'bin.dat': 'a\0b', 'a.txt': lines('a') });
    write(shared, 'new.txt', 'mine\r\n');
    write(shared, 'del.txt', 'd\r\nmine\r\n');
    write(shared, 'bin.dat', 'a\0mine');
    commitPush(upstream, { 'new.txt': lines('theirs'), 'del.txt': null, 'bin.dat': 'a\0theirs', 'a.txt': lines('a', 'b') }, 'second');
    const old = head(shared);
    const result = pull(shared);
    expect(result.status === 1 && /^CONFLICT: new\.txt: an untracked file/m.test(result.said), 'an untracked file in the way of a new file stops the pull', result.said);
    expect(/^CONFLICT: del\.txt: the new commits delete it/m.test(result.said), 'so does a dirty file the new commits delete');
    expect(/^CONFLICT: bin\.dat: a binary file/m.test(result.said), 'and a binary file changed on both sides');
    expect(head(shared) === old && read(shared, 'new.txt') === 'mine\r\n' && read(shared, 'a.txt') === crlf(lines('a')), 'they write nothing');
  });

  await run('diverged', () => {
    const { shared, upstream } = fixture({ 'l.txt': lines('l'), 'r.txt': lines('r') });
    write(shared, 'l.txt', lines('l', 'local'));
    git(shared, 'add', 'l.txt');
    git(shared, 'commit', '-q', '-m', 'local');
    const local = head(shared);
    commitPush(upstream, { 'r.txt': lines('r', 'upstream') }, 'second');
    const theirs = head(upstream);
    const result = pull(shared, '--push');
    expect(result.status === 0 && /and was pushed/.test(result.said), 'diverged histories pull and push', result.said);
    expect(git(shared, 'rev-list', '--parents', '-n', '1', 'HEAD').split(' ').slice(1).join(' ') === `${local} ${theirs}`, 'the branch is a merge of both');
    expect(read(shared, 'r.txt') === crlf(lines('r', 'upstream')) && read(shared, 'l.txt').replace(/\r/g, '') === lines('l', 'local'), 'the working tree has both sides');
    git(shared, 'fetch', '-q');
    expect(git(shared, 'rev-parse', 'origin/main') === head(shared), 'the remote has the merge');
  });

  await run('merge by hand', () => {
    const { shared, upstream } = fixture({ 'f.txt': tenWith({}) });
    write(shared, 'f.txt', tenWith({ 3: 'line 3 local' }));
    git(shared, 'add', 'f.txt');
    git(shared, 'commit', '-q', '-m', 'local');
    commitPush(upstream, { 'f.txt': tenWith({ 3: 'line 3 upstream' }) }, 'second');
    const old = head(shared);
    const result = pull(shared);
    expect(result.status === 1 && /conflict in: f\.txt/.test(result.said) && /--merge <that commit>/.test(result.said) && head(shared) === old,
      'diverged histories that conflict stop the pull and name --merge', result.said);
    const own = { ...env, GIT_INDEX_FILE: path.join(root, `merge-${count}.index`) };
    const gitOwn = (args, input) => spawnSync('git', ['-C', shared, ...args], { env: own, encoding: 'utf8', input }).stdout.trim();
    gitOwn(['read-tree', 'HEAD']);
    gitOwn(['update-index', '--cacheinfo', `100644,${gitOwn(['hash-object', '-w', '--stdin'], tenWith({ 3: 'line 3 both' }))},f.txt`]);
    const merge = gitOwn(['commit-tree', gitOwn(['write-tree']), '-p', 'HEAD', '-p', 'origin/main', '-m', 'merge']);
    const done = pull(shared, '--merge', merge);
    expect(done.status === 0 && head(shared) === merge && read(shared, 'f.txt') === crlf(tenWith({ 3: 'line 3 both' })), '--merge moves the branch to that merge and writes its files', done.said);
  });

  await run('peer staged', () => {
    const { shared, upstream } = fixture({ 's.txt': tenWith({}) });
    write(shared, 's.txt', crlf(tenWith({ 1: 'line 1 peer' })));
    git(shared, 'add', 's.txt');
    const staged = indexBlob(shared, 's.txt');
    commitPush(upstream, { 's.txt': tenWith({ 9: 'line 9 upstream' }) }, 'second');
    const result = pull(shared);
    expect(result.status === 0 && /^LEFT-STAGED: s\.txt: /m.test(result.said), 'a pull over a peer\'s staged entry reports it', result.said);
    expect(indexBlob(shared, 's.txt') === staged, 'the peer\'s staged blob stays in the index');
    expect(read(shared, 's.txt') === crlf(tenWith({ 1: 'line 1 peer', 9: 'line 9 upstream' })), 'the working file gets the merge');
  });

  await run('peer writes mid-pull', () => {
    const { shared, upstream } = fixture({ 'p.txt': lines('p'), 'q.txt': lines('q') });
    commitPush(upstream, { 'p.txt': lines('p', 'upstream'), 'q.txt': lines('q', 'upstream') }, 'second');
    hook(shared, 'reference-transaction', `[ "$1" = prepared ] || exit 0\ngrep -q ' refs/heads/main$' || exit 0\nprintf 'peer\\r\\n' > p.txt`);
    const result = pull(shared);
    expect(result.status === 2 && /^NOT-WRITTEN: p\.txt: a peer changed it/m.test(result.said) && /^EXIT: 2 partial: /m.test(result.said),
      'a file a peer writes while the branch moves is reported', result.said);
    expect(read(shared, 'p.txt') === 'peer\r\n' && read(shared, 'q.txt') === crlf(lines('q', 'upstream')) && head(shared) === head(upstream),
      'the peer\'s write is kept, and every other file is written');
    expect(cachedNames(shared) === '', 'the index has the new blobs');
  });

  await run('refused update', () => {
    const { shared, upstream } = fixture({ 'a.txt': lines('a') });
    commitPush(upstream, { 'a.txt': lines('a', 'upstream') }, 'second');
    hook(shared, 'reference-transaction', `[ "$1" = prepared ] || exit 0\ngrep -q ' refs/heads/main$' || exit 0\necho 'a check refuses this' >&2\nexit 1`);
    const old = head(shared);
    const result = pull(shared);
    expect(result.status === 1 && /a check refuses this/.test(result.said) && head(shared) === old && read(shared, 'a.txt') === crlf(lines('a')),
      'a refused branch update changes nothing and shows the refusal', result.said);
  });

  await run('push race', () => {
    const { shared, upstream } = fixture({ 'a.txt': lines('a'), 'b.txt': lines('b') });
    write(shared, 'a.txt', lines('a', 'local'));
    git(shared, 'add', 'a.txt');
    git(shared, 'commit', '-q', '-m', 'local');
    const marker = path.join(shared, '.git', 'raced').replace(/\\/g, '/');
    const other = upstream.replace(/\\/g, '/');
    hook(shared, 'pre-push', `[ -f '${marker}' ] && exit 0\n: > '${marker}'\nprintf 'b\\nlate\\n' > '${other}/b.txt'\n` +
      `git -C '${other}' commit -q -am late && git -C '${other}' push -q origin HEAD:main`);
    const result = pull(shared, '--push');
    git(shared, 'fetch', '-q');
    expect(result.status === 0 && /and was pushed/.test(result.said) && git(shared, 'rev-parse', 'origin/main') === head(shared) &&
      read(shared, 'b.txt') === crlf(lines('b', 'late')), 'a push that loses the race pulls again and pushes', result.said);
  });

  await run('unusual paths', () => {
    const odd = "sp ace/it's é [1].txt";
    const decoy = "sp ace/it's é 1.txt";
    const added = 'sp ace/[2] new.txt';
    const { shared, upstream } = fixture({ [odd]: tenWith({}), [decoy]: lines('decoy') });
    fs.writeFileSync(path.join(shared, odd), crlf(tenWith({ 1: 'line 1 here' })));
    fs.writeFileSync(path.join(shared, decoy), crlf(lines('decoy', 'staged')));
    git(shared, 'add', '--', decoy);
    const staged = indexBlob(shared, decoy);
    commitPush(upstream, { [odd]: tenWith({ 9: 'line 9 upstream' }), [added]: lines('new') }, 'second');
    const result = pull(shared);
    expect(result.status === 0 && fs.readFileSync(path.join(shared, odd), 'utf8') === crlf(tenWith({ 1: 'line 1 here', 9: 'line 9 upstream' })) &&
      read(shared, added) === crlf(lines('new')), 'paths with spaces, quotes, brackets and accents are merged and written', result.said);
    expect(indexBlob(shared, decoy) === staged, 'a staged entry whose name a bracket pattern would match stays staged');
  });

  await run('case rename', () => {
    const { shared, upstream } = fixture({ 'Foo.txt': lines('foo') });
    if (git(shared, 'config', '--bool', 'core.ignorecase') !== 'true') {
      console.log('SKIP a rename that changes only case: this filesystem tells case apart.');
      return;
    }
    git(upstream, 'mv', 'Foo.txt', 'foo.txt');
    git(upstream, 'commit', '-q', '-m', 'rename');
    git(upstream, 'push', '-q', 'origin', 'HEAD:main');
    const result = pull(shared);
    expect(result.status === 0 && fs.readdirSync(shared).includes('foo.txt') && status(shared) === '', 'a rename that changes only case renames the working file', `${result.said}\n${status(shared)}`);
  });

  await run('folder to file', () => {
    const { shared, upstream } = fixture({ 'd/b.txt': lines('b') });
    git(upstream, 'rm', '-q', 'd/b.txt');
    write(upstream, 'd', lines('now a file'));
    git(upstream, 'add', 'd');
    git(upstream, 'commit', '-q', '-m', 'file');
    git(upstream, 'push', '-q', 'origin', 'HEAD:main');
    const result = pull(shared);
    expect(result.status === 0 && fs.statSync(path.join(shared, 'd')).isFile() && read(shared, 'd') === crlf(lines('now a file')),
      'a folder the pull empties gives way to a file', result.said);
  });

  await run('no remote', () => {
    const lone = path.join(root, 'lone');
    git(root, 'init', '-q', '-b', 'main', lone);
    write(lone, 'a.txt', lines('a'));
    git(lone, 'add', 'a.txt');
    git(lone, 'commit', '-q', '-m', 'first');
    const result = pull(lone, '--push');
    expect(result.status === 0 && /^EXIT: 0 local: /m.test(result.said), 'a checkout with no remote has nothing to pull or push', result.said);
  });

  await run('two at once', async () => {
    const { shared, upstream } = fixture({ 'a.txt': lines('a'), 'm.txt': tenWith({}) });
    write(shared, 'm.txt', crlf(tenWith({ 1: 'line 1 here' })));
    const many = Object.fromEntries(Array.from({ length: 200 }, (_, index) => [`many/${index}.txt`, lines(index)]));
    commitPush(upstream, { ...many, 'm.txt': tenWith({ 9: 'line 9 upstream' }) }, 'second');
    const [one, two] = await Promise.all([pullLater(shared), pullLater(shared)]);
    expect(one.status === 0 && two.status === 0 && head(shared) === head(upstream), 'two pulls at once both end, one after the other', `${one.said}\n${two.said}`);
    expect(read(shared, 'm.txt') === crlf(tenWith({ 1: 'line 1 here', 9: 'line 9 upstream' })) && status(shared) === 'M m.txt', 'the working tree has the merge once', status(shared));
  });
}

cases().catch(error => fail(`the cases failed: ${error.stack}`)).finally(() => {
  fs.rmSync(root, { recursive: true, force: true });
  if (failures > 0) {
    console.log(`FAIL: ${failures} pull checks failed.`);
    process.exit(1);
  }
  console.log('PASS: pull checks succeeded.');
});
