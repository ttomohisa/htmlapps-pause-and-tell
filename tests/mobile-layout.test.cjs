'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..'),source=fs.readFileSync(path.join(root,'experiments/insertion-poc/index.template.html'),'utf8');
test('the active insertion entry uses the canonical exact English badge',()=>{
 assert.match(source,/<span data-ja="完全ローカル処理" data-en="Fully local processing">完全ローカル処理<\/span>/);
 assert.doesNotMatch(source,/Entirely local processing/);
 assert.match(fs.readFileSync(path.join(root,'build-standalone.ps1'),'utf8'),/\$TemplatePath = Join-Path \$insertionRoot "dist\\index.html"/);
});
test('existing compact-workflow footer hiding and release version are retained',()=>{
 assert.match(source,/@media \(max-width: 767px\), \(pointer: coarse\) and \(max-height: 600px\) \{[\s\S]*?footer \{ display: none; \}/);
 {
    const expected = source.includes('<!--BK:VERSION-->') ? '<!--BK:VERSION-->' : JSON.parse(fs.readFileSync(path.join(root,'app.config.json'),'utf8')).version;
    assert.doesNotMatch(source, /<[^>]*\b(?:class="version(?:-badge)?"|id="versionBadge")/);
    const footer = source.match(/<footer\b[^>]*data-bk-footer[\s\S]*?<\/footer>/)[0];
    const about = source.match(/<details [^>]*data-bk-about[^>]*>[\s\S]*?<dd[^>]*>([^<]*(?:<!--BK:VERSION-->)?[^<]*)<\/dd>/);
    assert.ok(footer.includes('v' + expected));
    assert.equal(about[1].replace(/^v/, ''), expected);
  }
 assert.equal(JSON.parse(fs.readFileSync(path.join(root,'app.config.json'),'utf8')).version,'1.0.3');
});

test('the phone file picker enters the same source loading path',()=>{
 assert.match(source,/id="sourceFallbackButton" class="pt-file-fallback"/);
 assert.match(source,/id="sourceFallbackFile" hidden>/);
 assert.match(source,/\.pt-file-fallback \{ display: inline-flex; \}/);
 const runtime=fs.readFileSync(path.join(root,'experiments/insertion-poc/insertion-poc.js'),'utf8');
 assert.match(runtime,/for\(const input of \[\$\('sourceFile'\),\$\('sourceFallbackFile'\)\]\)/);
 assert.match(runtime,/if\(file\)void loadSource\(file\)/);
});

test('v1.0.1 release supports the initial merge push and serializes tag creation',()=>{
 const release=fs.readFileSync(path.join(root,'.github/workflows/release-v1.0.1.yml'),'utf8');
 assert.match(release,/types: \[closed\]/);
 assert.match(release,/pull_request\.number == 5/);
 assert.match(release,/push:\s*\n\s*branches: \[main\]/);
 assert.match(release,/paths:\s*\n\s*- '\.github\/workflows\/release-v1\.0\.1\.yml'/);
 assert.match(release,/group: pause-and-tell-v1\.0\.1-release/);
 assert.match(release,/pull_request\.merge_commit_sha \|\| github\.sha/);
 assert.match(release,/gh api "repos\/\$repo\/pulls\/5"/);
 assert.match(release,/gh release create \$tag @assets/);
 assert.match(release,/SHA256SUMS\.txt/);
});
