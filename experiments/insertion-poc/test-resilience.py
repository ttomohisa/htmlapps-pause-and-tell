#!/usr/bin/env python3
"""Failure regressions using real short recordings and narrowly injected API faults.

Build the PoC, serve its dist directory, then run this script. No app internals
or private state are exposed: assertions use controls, playback and downloads.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright, expect


INSTRUMENT = """(() => {
  const now = performance.now.bind(performance);
  window.__clockOffset = 0;
  window.__clockFrozen = null;
  performance.now = () => window.__clockFrozen ?? (now() + window.__clockOffset);
  window.__testTracks = [];
  window.__testRecorders = [];
  window.__testEncodeFailure = false;
  Object.defineProperty(navigator.mediaDevices, 'getUserMedia', {
    configurable: true, value: async () => {
      if(window.__holdMicrophone) await new Promise(resolve => {window.__releaseMicrophone=resolve;});
      const context = new AudioContext();
      await context.resume();
      const wave = context.createOscillator();
      const gain = context.createGain();
      const destination = context.createMediaStreamDestination();
      wave.frequency.value = 800;
      gain.gain.value = .3;
      wave.connect(gain); gain.connect(destination); wave.start();
      window.__testTracks.push(...destination.stream.getTracks());
      return destination.stream;
    }
  });
  const NativeRecorder = window.MediaRecorder;
  window.MediaRecorder = class extends NativeRecorder {
    constructor(...args) {
      super(...args);
      window.__testRecorders.push(this);
    }
  };
  const encode = VideoEncoder.prototype.encode;
  VideoEncoder.prototype.encode = function(...args) {
    if (window.__testEncodeFailure) {
      window.__failedEncoding = true;
      throw new Error('Injected encoding failure');
    }
    return encode.apply(this, args);
  };
})();"""


def load(page, url, source, output_format="webm"):
    page.goto(url, wait_until='domcontentloaded')
    page.locator('#language').click()  # English gives readable diagnostic checks.
    page.locator('#sourceFile').set_input_files(str(source))
    expect(page.locator('#editor')).to_be_visible(timeout=25000)
    page.locator('#exportFormat').select_option(output_format)
    expect(page.locator('#sourceFile')).to_be_enabled(timeout=25000)


def record_note(page):
    original_format=page.locator('#exportFormat').input_value()
    expect(page.locator('#startNote')).to_be_enabled(timeout=25000)
    page.locator('#startNote').click()
    expect(page.locator('#finishNote')).to_be_visible(timeout=15000)
    expect(page.locator('#recordingClock')).to_be_visible()
    expect(page.locator('#recordingElapsed')).to_have_text(re.compile(r'^Recording \d+:\d{2}$'))
    expect(page.locator('#recordingBudget')).to_be_hidden()
    page.wait_for_timeout(1000)
    # Read both counters from the same tick, even on a busy browser.
    elapsed, remaining = page.locator('#recordingClock').evaluate(
        'node => [Number(node.dataset.elapsed), Number(node.dataset.remaining)]')
    assert elapsed>=.5 and abs(elapsed+remaining-120)<.01
    # Only the display clock is advanced; the real recorder and auto-stop timer
    # remain untouched. Restore it before the actual audio is committed.
    page.evaluate('window.__clockOffset = 110000')
    expect(page.locator('#recordingBudget')).to_contain_text('Recording stops automatically')
    page.locator('#language').click()
    expect(page.locator('#recordingBudget')).to_contain_text('録音を自動停止')
    page.locator('#language').click()
    page.evaluate("window.__clockFrozen = performance.now() - Number(document.getElementById('recordingClock').dataset.elapsed)*1000 + 26000; document.getElementById('exportFormat').value = 'mp4'")
    expect(page.locator('#recordingBudget')).to_contain_text('until the MP4 output limit')
    page.evaluate('window.__clockFrozen += 10000')
    expect(page.locator('#recordingBudget')).to_contain_text('MP4 output limit exceeded')
    assert page.evaluate('__testRecorders.at(-1).state') == 'recording'
    page.evaluate("format => { window.__clockOffset = 0; window.__clockFrozen = null; document.getElementById('exportFormat').value = format; }", original_format)
    expect(page.locator('#recordingBudget')).to_be_hidden()
    page.locator('#finishNote').click()
    expect(page.locator('#recordingClock')).to_be_hidden()
    expect(page.locator('#noteList .note-item')).to_have_count(1, timeout=25000)
    expect(page.locator('#startNote')).to_be_enabled(timeout=25000)


def note_snapshot(page):
    return {
        'items': page.locator('#noteList .note-item').all_inner_texts(),
        'summary': page.locator('#noteSummary').inner_text(),
        'audio': page.locator('#notePlayer').get_attribute('src'),
    }


def assert_recovered(page, before, preview):
    expect(page.locator('#finishNote')).to_be_hidden(timeout=12000)
    expect(page.locator('#recordingClock')).to_be_hidden()
    expect(page.locator('#startNote')).to_be_visible()
    for selector in ('#startNote', '#sourceFile', '#seek', '#playSource', '#export'):
        expect(page.locator(selector)).to_be_enabled()
    expect(page.locator('#drawCanvas')).to_be_visible()
    expect(page.locator('#drawCanvas')).to_have_attribute('aria-disabled','true')
    expect(page.locator('#drawingPanel')).to_be_hidden()
    assert page.locator('#drawCanvas').evaluate('(c)=>c.toDataURL()')==preview, 'Retained explanation drawing changed after failure'
    expect(page.locator('#selectedExplanation')).to_be_visible()
    assert note_snapshot(page) == before, 'Completed explanation changed after recording failure'
    assert page.evaluate("__testTracks.every(track => track.readyState === 'ended')"), 'Microphone remains live'
    expect(page.locator('#error')).not_to_have_text('')


def missing_recorder(page, url, source, out):
    load(page, url, source)
    expect(page.locator('#startNote')).to_be_disabled(timeout=5000)
    # A disabled button alone is insufficient: explain the missing capability.
    text = page.locator('body').inner_text()
    assert re.search(r'(MediaRecorder|recording).*(unavailable|unsupported|not supported|requires)|'
                     r'(unavailable|unsupported|not supported|requires).*record', text, re.I | re.S), text
    assert not page.evaluate('__testTracks.length'), 'Preflight requested a microphone'
    assert 'undefined' not in page.locator('#error').inner_text(), 'Raw JavaScript error shown'
    page.locator('#silentNote').check()
    expect(page.locator('#startNote')).to_be_enabled()
    page.locator('#startNote').click()
    expect(page.locator('#finishNote')).to_be_visible()
    page.wait_for_timeout(300)
    page.locator('#finishNote').click()
    expect(page.locator('#noteList .note-item')).to_have_count(1)
    expect(page.locator('#silentNotePreview')).to_be_visible()
    assert not page.evaluate('__testTracks.length'), 'Silent explanation requested microphone'



def editor_workflow(page, url, source, out):
    """One short HD clip covers the keyboard, localization and replacement boundary."""
    hd = out / 'hd.webm'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    'color=c=0x404040:size=1280x720:rate=15:duration=1', '-an', '-c:v',
                    'libvpx', '-deadline', 'realtime', '-cpu-used', '8', str(hd)], check=True)
    page.set_viewport_size({'width':1280, 'height':800})
    page.goto(url)
    labels = {
        '#noteList': ('追加した説明の一覧', 'Recorded explanation segments'),
        '#notePlayer': ('録音した説明音声', 'Recorded narration'),
        '#drawCanvas': ('動画上の描画', 'Drawing on video'),
        '[data-bk-select]': ('バージョン情報', 'Version info'),
    }
    for language in ('ja','en','ja'):
        if page.locator('html').get_attribute('lang') != language:
            page.locator('#language').click()
        expect(page.locator('#sourceFile')).to_have_accessible_name('動画を選ぶ' if language == 'ja' else 'Choose a video')
        for selector, names in labels.items():
            expect(page.locator(selector)).to_have_attribute('aria-label', names[0 if language=='ja' else 1])
    page.locator('#sourceFile').set_input_files(str(hd))
    expect(page.locator('#outputSize')).to_contain_text('1280×720')
    expect(page.locator('#sourceFile')).to_have_accessible_name('動画を変更')
    expect(page.locator('#silentNote')).to_be_enabled()

    # Only the session clock is simulated. Drive the whole edit with keys.
    page.evaluate('window.__clockFrozen = 0')
    page.locator('#silentNote').focus()
    page.keyboard.press('Space')
    page.keyboard.press('Tab')
    expect(page.locator('#startNote')).to_be_focused()
    page.keyboard.press('Enter')
    expect(page.locator('[data-draw-tool=point]')).to_be_focused()
    page.keyboard.press('Enter')
    canvas = page.locator('#drawCanvas')
    expect(canvas).to_be_focused()
    page.keyboard.press('ArrowRight')
    page.evaluate('window.__clockFrozen = 200')
    page.keyboard.press('Space')
    expect(page.locator('#drawUndo')).to_be_enabled()
    for _ in range(15):
        page.keyboard.press('Tab')
        if page.locator('#finishNote:focus').count():
            break
    expect(page.locator('#finishNote')).to_be_focused()
    page.evaluate('window.__clockFrozen = 800')
    page.keyboard.press('Enter')
    expect(page.locator('#startNote')).to_be_focused()
    page.evaluate('window.__clockFrozen = null')
    assert not page.evaluate('__testTracks.length')
    saved = note_snapshot(page)
    preview = canvas.evaluate('c => c.toDataURL()')
    original = page.locator('#sourceVideo').get_attribute('src')
    page.locator('#export').click()
    expect(page.locator('#result')).to_be_visible(timeout=60000)
    result = out / 'hd-output.webm'
    first = download(page, result)
    dimensions = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(result)], text=True)
    assert dimensions.strip() == '1280,720', dimensions
    # The yellow center of the point should be at 55%, 50% after one right step.
    rgb = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', '0.4', '-i', str(result),
        '-frames:v', '1', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])
    offset = (360 * 1280 + 704) * 3
    r, g, b = rgb[offset:offset+3]
    assert r > 175 and g > 150 and r-b > 65, (r,g,b)
    page.locator('#language').click()
    expect(page.locator('#sourceFile')).to_have_accessible_name('Change video')
    expect(page.locator('#noteSummary')).to_contain_text('1 explanation,')
    expect(page.locator('#resultInfo')).to_contain_text('1280×720')
    expect(page.locator('#resultInfo')).to_have_text(re.compile(r'.*1 inserted explanation$'))
    expect(page.locator('#exportStatus')).to_contain_text('Composition complete')
    expect(page.locator('#saveStatus')).to_contain_text('Save requested')
    page.locator('#language').click()

    for name, mime, data, phrase in [
        ('empty.mp4','video/mp4',b'', '空の動画'),
        ('text.txt','text/plain',b'text','動画ファイル'),
        ('broken.mp4','video/mp4',b'not video data','この動画を読み込めません')
    ]:
        # An error can arrive while the editor is still scrolling.
        page.evaluate("window.scrollTo(0,document.body.scrollHeight)")
        page.locator('#sourceFile').set_input_files({'name':name, 'mimeType':mime, 'buffer':data})
        error = page.locator('#error')
        expect(error).to_contain_text(phrase)
        expect(error).to_be_focused()
        page.evaluate("new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
        expect(error).to_be_in_viewport(ratio=1)
        assert error.evaluate("e => e.getBoundingClientRect().top >= document.querySelector('header').getBoundingClientRect().bottom")
        expect(page.locator('#confirmDialog')).to_be_hidden()
        assert page.locator('#sourceVideo').get_attribute('src') == original
        assert note_snapshot(page) == saved
        assert canvas.evaluate('c => c.toDataURL()') == preview
    page.locator('#language').click()
    expect(page.locator('#error')).to_contain_text('Could not load this video')
    page.locator('#language').click()
    expect(page.locator('#error')).to_contain_text('この動画を読み込めません')

    # Pass inspection with a valid file but fail the video element's first
    # decode. No confirmation or destructive change should happen in between.
    page.evaluate("""() => {
        const create = URL.createObjectURL;
        URL.createObjectURL = file => {
            URL.createObjectURL = create;
            window.__badMediaUrl = create(new Blob(['bad frame'], {type: file.type}));
            return window.__badMediaUrl;
        };
        const revoke = URL.revokeObjectURL;
        URL.revokeObjectURL = url => {
            if (url === window.__badMediaUrl) {
                window.__badMediaReleased = true;
                URL.revokeObjectURL = revoke;
            }
            revoke(url);
        };
    }""")
    page.locator('#sourceFile').set_input_files(str(hd))
    page.wait_for_function('() => window.__badMediaReleased === true', timeout=5000)
    expect(page.locator('#error')).to_contain_text('この動画を読み込めません')
    expect(page.locator('#confirmDialog')).to_be_hidden()
    assert page.locator('#sourceVideo').get_attribute('src') == original
    assert note_snapshot(page) == saved
    assert canvas.evaluate('c => c.toDataURL()') == preview

    page.set_viewport_size({'width':390,'height':844})
    page.locator('#rerecord').click()
    expect(canvas).to_be_focused()
    page.locator('#cancelNote').click()
    expect(page.locator('#rerecord')).to_be_focused()
    expect(page.locator('#captureStatus')).to_contain_text('作り直しを取り消しました')
    page.evaluate('window.__clockFrozen = 0')
    page.locator('#rerecord').click()
    page.locator('#finishNote').click()
    page.evaluate('window.__clockFrozen = null')
    expect(page.locator('#error')).to_contain_text('説明が短すぎます')
    expect(page.locator('#error')).to_be_in_viewport(ratio=1)
    expect(page.locator('#error')).not_to_contain_text('Explanation is too short')
    page.locator('#sourceFallbackFile').set_input_files(str(source))
    expect(page.locator('#confirmCancel')).to_be_focused()
    page.keyboard.press('Escape')
    expect(page.locator('#sourceFile')).to_be_enabled()
    assert note_snapshot(page) == saved
    assert canvas.evaluate('c => c.toDataURL()') == preview
    assert download(page, out / 'hd-retained.webm') == first

    page.locator('#sourceFallbackFile').set_input_files(str(source))
    page.locator('#confirmAccept').click()
    expect(page.locator('#sourceInfo')).to_contain_text(source.name)
    expect(page.locator('#noteList .note-item')).to_have_count(0)
    expect(page.locator('#result')).to_be_hidden()
    page.locator('#language').click()
    for selector in ('#error', '#exportStatus', '#saveStatus', '#resultInfo'):
        expect(page.locator(selector)).to_be_empty()


def silent_explanations(page, url, source, out, output_format='webm'):
    # Original 440Hz soundtrack must resume after silent insertions at t=0.
    audible=out/'silent-test-source-with-audio.webm'
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(source),'-f','lavfi','-i','sine=frequency=440:sample_rate=44100:duration=2','-c:v','copy','-c:a','libopus','-shortest',str(audible)],check=True)
    load(page,url,audible,output_format)
    record_note(page)
    before=note_snapshot(page)
    # All further mic requests fail: silent work must never ask for one.
    page.evaluate("Object.defineProperty(navigator.mediaDevices,'getUserMedia',{configurable:true,value:async()=>{window.__unexpectedMic=true;throw new Error('Mic must not be requested');}})")
    page.locator('#silentNote').check()
    page.locator('#rerecord').click()
    expect(page.locator('#recordingElapsed')).to_contain_text('Silent explanation')
    expect(page.locator('#silentNote')).to_be_disabled()
    page.wait_for_timeout(350)
    page.locator('#cancelNote').click()
    expect(page.locator('#finishNote')).to_be_hidden()
    expect(page.locator('#startNote')).to_be_enabled()
    assert note_snapshot(page)==before
    # Commit a silent replacement in the same slot, with an actual drawing.
    page.locator('#rerecord').click()
    canvas=page.locator('#drawCanvas')
    expect(canvas).to_be_visible()
    canvas.scroll_into_view_if_needed();box=canvas.bounding_box()
    assert box is not None, 'Active silent drawing canvas has no geometry'
    page.mouse.move(box['x']+box['width']*.2,box['y']+box['height']*.3)
    page.mouse.down();page.mouse.move(box['x']+box['width']*.6,box['y']+box['height']*.6);page.mouse.up()
    page.wait_for_timeout(700)
    page.locator('#language').click()
    expect(page.locator('#recordingElapsed')).to_contain_text('無音の説明')
    page.locator('#language').click()
    page.locator('#finishNote').click()
    expect(page.locator('#noteList .note-item')).to_have_count(1)
    expect(page.locator('#notePlayer')).to_be_hidden()
    expect(page.locator('#silentNotePreview')).to_be_visible()
    assert page.locator('#noteList').inner_text().split(' · ')[0]==before['items'][0].split(' · ')[0]
    # No MediaRecorder is needed for another silent insertion.
    page.evaluate('window.MediaRecorder=undefined')
    page.locator('#startNote').click();page.wait_for_timeout(450);page.locator('#finishNote').click()
    expect(page.locator('#noteList .note-item')).to_have_count(2)
    assert not page.evaluate('Boolean(window.__unexpectedMic)')
    assert page.evaluate('__testRecorders.length')==1
    page.locator('#export').click()
    expect(page.locator('#result')).to_be_visible(timeout=60000)
    first=download(page,out/('silent-explanations.'+output_format))
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',str(out/('silent-explanations.'+output_format)),'-map','0:a','-f','f32le','-ac','1','-ar','48000','-'])
    import array
    pcm=array.array('f');pcm.frombytes(raw)
    durations=[float(re.search(r'·\s*([0-9]+\.[0-9]+)s',v).group(1)) for v in page.locator('#noteList .note-item button:first-child').all_inner_texts()]
    silent_seconds=sum(durations)
    assert abs(len(pcm)/48000-(2+silent_seconds))<.2,'Output duration differs from insertion timeline'
    assert max(map(abs,pcm[4800:int((silent_seconds-.2)*48000)]),default=0)<.003,'Silent insertion contains original audio'
    tail=pcm[int((silent_seconds+.2)*48000):int((silent_seconds+1.7)*48000)]
    assert (sum(v*v for v in tail)/len(tail))**.5>.03,'Original soundtrack did not resume'

    saved=note_snapshot(page)
    page.locator('#rerecord').click();page.wait_for_timeout(300);page.locator('#cancelNote').click()
    assert note_snapshot(page)==saved
    assert download(page,out/('silent-retained.'+output_format))==first
    # Background interruption also keeps completed explanations and last output.
    page.locator('#rerecord').click()
    page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
    expect(page.locator('#finishNote')).to_be_hidden()
    page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false})")
    assert note_snapshot(page)==saved
    assert download(page,out/('silent-background-retained.'+output_format))==first
    page.screenshot(path=str(out/'silent-completed-en.png'),full_page=True)


def recording_failure(page, url, source, out, kind):
    load(page, url, source)
    record_note(page)
    before = note_snapshot(page)
    preview=page.locator('#drawCanvas').evaluate('(c)=>c.toDataURL()')
    page.locator('#rerecord').click()
    expect(page.locator('#finishNote')).to_be_visible()
    page.wait_for_timeout(400)
    clock=page.locator('#recordingClock')
    assert float(clock.get_attribute('data-output')) < 3, 'Rerecord budget includes old clip twice'
    page.locator('#language').click()
    expect(page.locator('#recordingElapsed')).to_contain_text('録音 ')
    expect(page.locator('#captureStatus')).to_contain_text('選択した説明を録り直し')
    expect(page.locator('#cancelNote')).to_have_text('作り直しをやめる')
    page.locator('#language').click()
    expect(page.locator('#captureStatus')).to_contain_text('Rerecording selected explanation.')
    expect(page.locator('#cancelNote')).to_have_text('Discard redo')
    assert note_snapshot(page)==before, 'Language toggle changed the retained explanation'
    assert page.evaluate('__testRecorders.at(-1).state')=='recording'
    if kind == 'unexpected_stop':
        # Actual native stop, without the app's explicit Finish operation.
        page.evaluate('__testRecorders.at(-1).stop()')
    else:
        page.evaluate("""() => {
          const event = new Event('error');
          Object.defineProperty(event, 'error', {value:new Error('Injected recorder failure')});
          __testRecorders.at(-1).dispatchEvent(event);
        }""")
    assert_recovered(page, before, preview)
    if kind == 'unexpected_stop':
        for interrupted in ['cancel', 'background']:
            page.locator('#rerecord').click()
            expect(page.locator('#finishNote')).to_be_visible()
            page.wait_for_timeout(250)
            if interrupted == 'cancel':
                page.locator('#cancelNote').click()
                expect(page.locator('#finishNote')).to_be_hidden()
                expect(page.locator('#captureStatus')).to_contain_text('cancelled')
                assert note_snapshot(page) == before
            else:
                page.evaluate("() => {Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));}")
                assert_recovered(page, before, preview)
                page.evaluate("delete document.hidden")
            assert page.evaluate('__testTracks.every(t => t.readyState === "ended")')
    if kind == 'recorder_error':
        for fault in ['decode', 'url']:
            page.locator('#rerecord').click()
            expect(page.locator('#finishNote')).to_be_visible()
            page.wait_for_timeout(350)
            page.evaluate("""fault => {
              if(fault === 'decode') {
                window.__originalDecode=AudioDecoder.prototype.decode;
                AudioDecoder.prototype.decode=function(){window.__failedNarration=fault;throw new Error('Injected narration decode failure');};
              } else {
                window.__originalCreateUrl=URL.createObjectURL;
                URL.createObjectURL=function(){window.__failedNarration=fault;throw new Error('Injected narration URL failure');};
              }
            }""",fault)
            page.locator('#finishNote').click()
            assert_recovered(page, before, preview)
            assert page.evaluate('window.__failedNarration')==fault
            expect(page.locator('#error')).to_contain_text('Could not save the explanation')
            expect(page.locator('#error')).not_to_contain_text('Injected')
            page.evaluate("""fault => {
              if(fault === 'decode')AudioDecoder.prototype.decode=__originalDecode;
              else URL.createObjectURL=__originalCreateUrl;
            }""",fault)
    # Prove retry is usable, rather than merely painting enabled controls.
    page.locator('#rerecord').click()
    expect(page.locator('#finishNote')).to_be_visible()
    page.wait_for_timeout(750)
    page.locator('#finishNote').click()
    page.wait_for_function("old => document.getElementById('notePlayer').src !== old", arg=before['audio'])
    expect(page.locator('#noteList .note-item')).to_have_count(1, timeout=25000)
    assert page.locator('#noteList .note-item').first.inner_text().split(' · ')[0] == before['items'][0].split(' · ')[0]
    assert page.evaluate("__testTracks.every(track => track.readyState === 'ended')")


def download(page, destination):
    with page.expect_download(timeout=15000) as event:
        page.locator('#save').click()
    event.value.save_as(destination)
    return hashlib.sha256(destination.read_bytes()).hexdigest()


def failed_export_preserves_result(page, url, source, out, output_format="webm"):
    if output_format == 'webm':
        # Metadata-only preflight: this 31s, 1fps synthetic input is never
        # exported, and does not add an endurance encode to routine CI.
        over_limit=out/'preflight-31s.webm'
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',
          'color=c=blue:size=96x54:rate=1:duration=31','-an','-c:v','libvpx',
          '-deadline','realtime','-cpu-used','8',str(over_limit)],check=True)
        load(page,url,over_limit)
        expect(page.locator('#durationBudget')).to_contain_text('WEBM experimental limit 600.0s')
        page.locator('#exportFormat').select_option('mp4')
        expect(page.locator('#durationBudget')).to_contain_text('31.0s / MP4 experimental limit 30.0s')
        expect(page.locator('#durationBudget')).to_contain_text('Export exceeds this limit')
        expect(page.locator('#export')).to_be_disabled()
        page.locator('#language').click()
        expect(page.locator('#durationBudget')).to_contain_text('上限を超えるため')
        assert not page.evaluate('__testTracks.length'), 'Preflight requested microphone'
        mismatched=out/'preflight-video29-audio31.webm'
        subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i',
          'color=c=blue:size=96x54:rate=1:duration=29','-f','lavfi','-i',
          'sine=frequency=440:duration=31','-c:v','libvpx','-deadline','realtime',
          '-cpu-used','8','-c:a','libopus',str(mismatched)],check=True)
        load(page,url,mismatched)
        page.locator('#exportFormat').select_option('mp4')
        expect(page.locator('#durationBudget')).to_contain_text('29.0s / MP4 experimental limit 30.0s')
        expect(page.locator('#durationBudget')).to_contain_text('About 1.0s left for explanations')
        assert page.locator('#exportBudget').evaluate('(e)=>e.hidden')
        assert not page.evaluate('__testTracks.length')
    load(page, url, source, output_format)
    expect(page.locator('#durationBudget')).to_contain_text('left for explanations')
    record_note(page)
    notes = note_snapshot(page)
    page.locator('#export').click()
    expect(page.locator('#result')).to_be_visible(timeout=100000)
    expect(page.locator('#export')).to_be_enabled(timeout=10000)
    first_url = page.locator('#resultVideo').get_attribute('src')
    first_info = page.locator('#resultInfo').inner_text()
    page.locator('#outputName').fill('my/video?.'+output_format)
    with page.expect_download(timeout=15000) as named:
        page.locator('#save').click()
    assert named.value.suggested_filename == 'my-video-.'+output_format
    expect(page.locator('#share')).to_be_visible()
    page.locator('#share').click()
    expect(page.locator('#saveStatus')).to_contain_text('Sharing cancelled')
    assert page.evaluate('(format) => __sharedFiles[0].name === `my-video-.${format}` && __sharedFiles[0].type === `video/${format}` && __sharedFiles[0].size > 2048',output_format)
    first_hash = download(page, out / ('before-failed-export.'+output_format))
    assert (out / ('before-failed-export.'+output_format)).stat().st_size > 2048
    if output_format=='webm':
        # Selecting an unavailable native MP4 path must not relabel the old WebM.
        page.evaluate('''() => {
          const original = AudioEncoder.isConfigSupported.bind(AudioEncoder);
          AudioEncoder.isConfigSupported = async config => config.codec.startsWith('mp4a')
            ? {supported:false,config} : original(config);
        }''')
        page.locator('#exportFormat').select_option('mp4')
        expect(page.locator('#capabilities')).to_contain_text('encoders unavailable')
        expect(page.locator('#export')).to_be_disabled()
        assert page.locator('#resultExtension').inner_text()=='.webm'
        assert page.locator('#resultVideo').get_attribute('src')==first_url
        assert download(page,out/'after-mp4-selection.webm')==first_hash
        page.locator('#share').click()
        assert page.evaluate('__sharedFiles[0].type === "video/webm" && __sharedFiles[0].name.endsWith(".webm")')
        page.locator('#exportFormat').select_option('webm')
        expect(page.locator('#export')).to_be_enabled()
    page.evaluate('window.__testEncodeFailure = true')
    page.locator('#export').click()
    expect(page.locator('#error')).to_contain_text('Could not export the video', timeout=30000)
    assert page.evaluate('window.__failedEncoding')
    expect(page.locator('#error')).not_to_contain_text('Injected')
    page.locator('#language').click()
    expect(page.locator('#error')).to_contain_text('動画を書き出せません')
    expect(page.locator('#exportStatus')).to_contain_text('書き出しに失敗')
    page.locator('#language').click()
    expect(page.locator('#export')).to_be_enabled(timeout=15000)
    expect(page.locator('#result')).to_be_visible()
    assert page.locator('#resultVideo').get_attribute('src') == first_url, 'Previous result URL was replaced/revoked'
    assert page.locator('#resultInfo').inner_text() == first_info
    assert note_snapshot(page) == notes, 'Failed export changed completed explanations'
    assert download(page, out / ('after-failed-export.'+output_format)) == first_hash, 'Saved result bytes changed after failure'
    assert page.locator('#resultVideo').evaluate('(v) => v.readyState >= 2 && v.videoWidth > 0'), 'Previous result no longer decodes'


    if output_format == 'webm':
        # Shared storage transaction, exercised once in the short suite, not again
        # in every native codec milestone. Never consume disk to induce a quota.
        page.evaluate("""() => {
          window.__testEncodeFailure = false;
          window.__storageFaults = [];
          const create = FileSystemFileHandle.prototype.createWritable;
          FileSystemFileHandle.prototype.createWritable = async function(...args) {
            const mode = window.__storageFault;
            if (mode === 'create') {
              __storageFaults.push(mode);
              throw new DOMException('Injected creation quota', 'QuotaExceededError');
            }
            const stream = await create.apply(this, args);
            if(window.__cancelPhase === 'opened') {
              window.__cancelPhase=null;
              document.getElementById('cancelExport').click();
            }
            if (!mode) return stream;
            const getWriter = stream.getWriter.bind(stream);
            stream.getWriter = () => {
              const writer = getWriter();
              const write = writer.write.bind(writer);
              writer.write = async chunk => {
                await write(chunk); // Real partial output, then an errored stream.
                const error = new DOMException('Injected storage '+mode,
                  mode === 'quota' ? 'QuotaExceededError' : 'UnknownError');
                __storageFaults.push(mode);
                await writer.abort(error);
                throw error;
              };
              return writer;
            };
            return stream;
          };
          window.__tempNames = async () => {
            const dir = await navigator.storage.getDirectory();
            const names = [];
            for await (const name of dir.keys())
              if (name.startsWith('pause-and-tell-temp-')) names.push(name);
            return names.sort();
          };
        }""")
        baseline = page.evaluate('__tempNames()')
        assert len(baseline) == 1, baseline
        # Cancel real partial encoding and a finalized candidate independently.
        # Neither path may publish the candidate or unlock before cleanup.
        page.evaluate("""() => {
          const encode = VideoEncoder.prototype.encode;
          VideoEncoder.prototype.encode = function(...args) {
            const result = encode.apply(this,args);
            if(window.__cancelPhase === 'frame' || window.__cancelPhase === 'reject') {
              const reject=window.__cancelPhase === 'reject';
              window.__cancelPhase=null;
              document.getElementById('cancelExport').click();
              if(reject) throw new Error('Injected failure after cancel request');
            }
            return result;
          };
          const getFile = FileSystemFileHandle.prototype.getFile;
          FileSystemFileHandle.prototype.getFile = async function(...args) {
            const file = await getFile.apply(this,args);
            if(window.__cancelPhase === 'finalized') {
              window.__cancelPhase=null;
              document.getElementById('cancelExport').click();
            }
            return file;
          };
          const remove = FileSystemDirectoryHandle.prototype.removeEntry;
          FileSystemDirectoryHandle.prototype.removeEntry = async function(...args) {
            if(window.__delayCancelCleanup) {
              window.__cleanupPending=true;
              await new Promise(resolve=>window.__releaseCleanup=resolve);
              window.__cleanupPending=false;
            }
            if(window.__deleteFault) {
              window.__deleteAttempts.push(args[0]);
              if(window.__deleteFault==='notfound') {
                await remove.apply(this,args);
                throw new DOMException('Already removed','NotFoundError');
              }
              throw new DOMException('Injected deletion failure','UnknownError');
            }
            return remove.apply(this,args);
          };
          window.__candidateCreates=0;
          const getHandle=FileSystemDirectoryHandle.prototype.getFileHandle;
          FileSystemDirectoryHandle.prototype.getFileHandle=function(name,options) {
            if(options?.create) window.__candidateCreates++;
            return getHandle.call(this,name,options);
          };
        }""")
        for phase in ['opened','frame','finalized','reject']:
            page.evaluate('(phase)=>{window.__cancelPhase=phase;window.__delayCancelCleanup=true;}',phase)
            page.locator('#export').click()
            page.wait_for_function('() => window.__cleanupPending === true')
            expect(page.locator('#export')).to_be_disabled()
            expect(page.locator('#startNote')).to_be_disabled()
            expect(page.locator('#sourceFile')).to_be_disabled()
            expect(page.locator('#cancelExport')).to_be_disabled()
            expect(page.locator('#exportStatus')).to_contain_text('Export failed' if phase=='reject' else 'Waiting for processing')
            if phase in ('frame', 'reject'):
                page.locator('#language').click()
                expect(page.locator('#exportStatus')).to_contain_text('書き出しに失敗しました' if phase=='reject' else '中止を待っています')
                page.locator('#language').click()
                expect(page.locator('#exportStatus')).to_contain_text('Export failed' if phase=='reject' else 'Waiting for processing')
            assert page.evaluate('__cancelPhase') is None
            assert page.locator('#resultVideo').get_attribute('src') == first_url
            page.evaluate('()=>{window.__delayCancelCleanup=false;window.__releaseCleanup();}')
            expect(page.locator('#export')).to_be_enabled(timeout=15000)
            expect(page.locator('#cancelExport')).to_be_hidden()
            if phase=='reject':
                expect(page.locator('#exportStatus')).to_contain_text('Export failed')
                expect(page.locator('#error')).to_contain_text('Could not export the video')
                expect(page.locator('#error')).not_to_contain_text('Injected')
            else:
                expect(page.locator('#exportStatus')).to_contain_text('Export cancelled')
                expect(page.locator('#error')).to_be_empty()
            assert page.evaluate('__tempNames()') == baseline
            assert note_snapshot(page) == notes
            assert page.locator('#resultInfo').inner_text() == first_info
            assert download(page,out/('after-cancel-'+phase+'.webm')) == first_hash
        # A rejected deletion must stay visible and owned, not accumulate new
        # outputs on retry. Only this newly failed candidate may be removed.
        page.evaluate("()=>{window.__deleteFault='reject';window.__deleteAttempts=[];window.__cancelPhase='finalized';}")
        page.locator('#export').click()
        expect(page.locator('#export')).to_be_enabled(timeout=30000)
        expect(page.locator('#cleanupWarning')).to_be_visible()
        expect(page.locator('#exportStatus')).to_contain_text('cleanup is pending')
        orphaned=page.evaluate('__tempNames()')
        assert len(orphaned)==len(baseline)+1
        orphan=next(name for name in orphaned if name not in baseline)
        creates=page.evaluate('__candidateCreates')
        for attempt in range(2):
            page.locator('#export').click()
            expect(page.locator('#error')).to_contain_text('No new export was started')
            expect(page.locator('#export')).to_be_enabled()
            assert page.evaluate('__candidateCreates')==creates
            assert page.evaluate('__tempNames()')==orphaned
        page.evaluate('window.__delayCancelCleanup=true')
        page.locator('#export').click()
        page.wait_for_function('() => window.__cleanupPending === true')
        page.locator('#cancelExport').click()
        expect(page.locator('#export')).to_be_disabled()
        page.evaluate('()=>{window.__delayCancelCleanup=false;window.__releaseCleanup();}')
        expect(page.locator('#export')).to_be_enabled()
        expect(page.locator('#exportStatus')).to_contain_text('cleanup is pending')
        assert page.evaluate('__candidateCreates')==creates
        assert set(page.evaluate('__deleteAttempts'))=={orphan}
        assert note_snapshot(page)==notes
        assert page.locator('#resultVideo').get_attribute('src')==first_url
        assert download(page,out/'after-cleanup-rejected.webm')==first_hash
        expect(page.locator('#startNote')).to_be_enabled()
        page.locator('#language').click()
        expect(page.locator('#cleanupWarning')).to_contain_text('一時ファイル')
        page.locator('#language').click()
        # Simulate a candidate already removed by another completion: NotFound
        # is success. The next short frame-cancel then returns to the baseline.
        page.evaluate("()=>{window.__deleteFault='notfound';window.__cancelPhase='frame';}")
        page.locator('#export').click()
        expect(page.locator('#exportStatus')).to_contain_text('Export cancelled',timeout=30000)
        expect(page.locator('#export')).to_be_enabled()
        expect(page.locator('#cleanupWarning')).to_be_hidden()
        assert page.evaluate('__candidateCreates')==creates+1
        assert page.evaluate('__tempNames()')==baseline
        assert not any(name in baseline for name in page.evaluate('__deleteAttempts'))
        assert download(page,out/'after-cleanup-retry.webm')==first_hash
        assert note_snapshot(page)==notes
        page.evaluate('window.__deleteFault=null')
        for mode in ['quota', 'write']:
            page.evaluate('(mode) => {window.__storageFault=mode;}', mode)
            page.locator('#export').click()
            expect(page.locator('#error')).to_contain_text('Could not export the video', timeout=30000)
            # The muxer may surface a close-on-errored-stream error instead of
            # the original quota exception; assert the actual fault was hit.
            assert page.evaluate('__storageFaults.at(-1)') == mode
            expect(page.locator('#exportStatus')).to_contain_text('Keep this page open')
            expect(page.locator('#export')).to_be_enabled(timeout=15000)
            assert page.evaluate('__tempNames()') == baseline, 'Partial temporary file leaked'
            assert note_snapshot(page) == notes
            assert page.locator('#resultVideo').get_attribute('src') == first_url
            assert page.locator('#resultInfo').inner_text() == first_info
            assert download(page, out / ('after-storage-'+mode+'.webm')) == first_hash
            page.wait_for_function("() => {const v=document.getElementById('resultVideo');return v.readyState >= 2 && v.videoWidth > 0;}")
        # Creation failure should use the already bounded RAM fallback, and
        # remove its empty temp file plus the superseded successful temp result.
        page.evaluate("window.__storageFault='create'")
        page.locator('#export').click()
        expect(page.locator('#exportStatus')).to_contain_text('Composition complete', timeout=30000)
        expect(page.locator('#export')).to_be_enabled()
        assert page.locator('#result').get_attribute('data-storage') == 'memory'
        page.wait_for_function('async () => (await __tempNames()).length === 0')
        assert note_snapshot(page) == notes
        download(page, out/'after-storage-fallback.webm')
        assert (out/'after-storage-fallback.webm').stat().st_size > 2048
        fallback_url = page.locator('#resultVideo').get_attribute('src')
        assert fallback_url != first_url
        page.wait_for_function("() => {const v=document.getElementById('resultVideo');return v.readyState >= 2 && v.videoWidth > 0;}")
        expect(page.locator('#error')).to_be_empty()
        page.evaluate("window.__storageFault=null")
        page.locator('#export').click()
        expect(page.locator('#exportStatus')).to_contain_text('Composition complete', timeout=30000)
        expect(page.locator('#export')).to_be_enabled()
        assert page.locator('#result').get_attribute('data-storage') == 'temporary-file'
        assert len(page.evaluate('__tempNames()')) == 1
        assert note_snapshot(page) == notes
        assert page.evaluate('__storageFaults') == ['quota', 'write', 'create']
        download(page, out/'after-storage-retry.webm')
        assert (out/'after-storage-retry.webm').stat().st_size > 2048
        assert page.locator('#resultVideo').get_attribute('src') != fallback_url
        page.wait_for_function("() => {const v=document.getElementById('resultVideo');return v.readyState >= 2 && v.videoWidth > 0;}")
        expect(page.locator('#error')).to_be_empty()
        current_url=page.locator('#resultVideo').get_attribute('src')
        current_hash=download(page,out/'before-rerecord.webm')
        page.evaluate("async () => {await Promise.all(['notePlayer','resultVideo','sourceVideo'].map(id=>document.getElementById(id).play()));}")
        page.wait_for_timeout(100)
        preview_times=page.evaluate("['notePlayer','resultVideo'].map(id=>document.getElementById(id).currentTime)")
        page.locator('#rerecord').click()
        expect(page.locator('#finishNote')).to_be_visible()
        assert page.evaluate("['notePlayer','resultVideo','sourceVideo'].every(id=>document.getElementById(id).paused)")
        after_times=page.evaluate("['notePlayer','resultVideo'].map(id=>document.getElementById(id).currentTime)")
        assert all(after>=before for before,after in zip(preview_times,after_times))
        page.wait_for_timeout(250)
        page.locator('#cancelNote').click()
        expect(page.locator('#finishNote')).to_be_hidden()
        assert note_snapshot(page)==notes
        assert page.locator('#resultVideo').get_attribute('src')==current_url
        assert download(page,out/'after-cancelled-rerecord.webm')==current_hash
        assert page.evaluate("['notePlayer','resultVideo','sourceVideo'].every(id=>document.getElementById(id).paused)")
        page.locator('#rerecord').click()
        expect(page.locator('#finishNote')).to_be_visible()
        page.wait_for_timeout(750)
        page.locator('#finishNote').click()
        expect(page.locator('#finishNote')).to_be_hidden()
        expect(page.locator('#result')).to_be_hidden()
        expect(page.locator('#export')).to_be_enabled()
        expect(page.locator('#noteList .note-item')).to_have_count(1)
        assert page.locator('#notePlayer').get_attribute('src')!=notes['audio']


def failed_start(page, url, source, out):
    load(page, url, source)
    page.evaluate("() => { MediaRecorder.prototype.start = function() {window.__failedStart=true;throw new Error('Injected start failure');}; }")
    page.locator('#startNote').click()
    expect(page.locator('#error')).to_contain_text('Could not start the explanation')
    assert page.evaluate('window.__failedStart')
    expect(page.locator('#error')).not_to_contain_text('Injected')
    expect(page.locator('#startNote')).to_be_enabled()
    assert page.evaluate('__testTracks.every(t => t.readyState === "ended")')
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    expect(page.locator('#sourceFile')).to_be_enabled()


def hidden_permission_resolution(page, url, source, out):
    load(page, url, source)
    page.evaluate('window.__holdMicrophone = true')
    page.locator('#startNote').click()
    page.wait_for_function('typeof __releaseMicrophone === "function"')
    page.evaluate("""() => {
      Object.defineProperty(document,'hidden',{configurable:true,value:true});
      document.dispatchEvent(new Event('visibilitychange'));
      __releaseMicrophone();
    }""")
    expect(page.locator('#error')).to_contain_text('Return to this page')
    expect(page.locator('#startNote')).to_be_enabled()
    assert page.evaluate('__testTracks.length > 0 && __testTracks.every(t => t.readyState === "ended")')
    assert page.evaluate('__testRecorders.length === 0')


def multiple_recovery(page, url, source, out):
    load(page, url, source)
    for count in (1, 2):
        page.locator('#startNote').click()
        expect(page.locator('#finishNote')).to_be_visible()
        page.wait_for_timeout(600)
        page.evaluate('__testRecorders.at(-1).stop()')
        expect(page.locator('#finishNote')).to_be_hidden(timeout=12000)
        expect(page.locator('#recoveryFiles button')).to_have_count(count)
        expect(page.locator('#noteList .note-item')).to_have_count(0)
    page.locator('#sourceFile').set_input_files(str(source))
    expect(page.locator('#confirmDialog')).to_be_visible()
    page.locator('#confirmCancel').click()
    expect(page.locator('#recoveryFiles button')).to_have_count(2)
    assert page.evaluate('__testTracks.every(t => t.readyState === "ended")')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://127.0.0.1:8765/index.html')
    parser.add_argument('--out', type=Path, default=Path('/tmp/pause-tell-resilience'))
    parser.add_argument('--chromium', default='/usr/bin/chromium')
    parser.add_argument('--case', choices=['editor_workflow', 'silent_explanations', 'missing_recorder', 'unexpected_stop', 'recorder_error', 'failed_export', 'failed_start', 'hidden_permission', 'multiple_recovery'])
    parser.add_argument("--output-format",choices=["webm","mp4"],default="webm",help="Native MP4 milestone failed-export case only")
    args = parser.parse_args()
    if args.output_format=="mp4" and args.case not in ("failed_export","silent_explanations"): parser.error("MP4 milestone requires --case failed_export")
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out / 'synthetic-source.webm'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    'testsrc2=size=160x90:rate=15:duration=2', '-an', '-c:v', 'libvpx',
                    '-deadline', 'realtime', '-cpu-used', '8', str(source)], check=True)
    cases = {
        'editor_workflow': editor_workflow,
        'silent_explanations': lambda *items: silent_explanations(*items,output_format=args.output_format),
        'missing_recorder': missing_recorder,
        'unexpected_stop': lambda *a: recording_failure(*a, kind='unexpected_stop'),
        'recorder_error': lambda *a: recording_failure(*a, kind='recorder_error'),
        'failed_export': lambda *items: failed_export_preserves_result(*items,output_format=args.output_format),
        'failed_start': failed_start,
        'hidden_permission': hidden_permission_resolution,
        'multiple_recovery': multiple_recovery,
    }
    results = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium, headless=True,
            args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required'])
        for name, test in cases.items():
            if args.case and name != args.case:
                continue
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()
            # Use one init script: Playwright does not define ordering between
            # multiple init scripts, and instrumentation needs the native class.
            injection = INSTRUMENT
            if name == 'missing_recorder':
                injection += "\nObject.defineProperty(window, 'MediaRecorder', {configurable:true, value:undefined});"
            if name == 'failed_export':
                injection += """Object.defineProperty(navigator,'canShare',{configurable:true,value:({files})=>files[0] instanceof File});
                Object.defineProperty(navigator,'share',{configurable:true,value:async ({files})=>{
                  window.__sharedFiles=files;throw new DOMException('Cancelled','AbortError');
                }});"""
            page.add_init_script(injection)
            errors = []
            page.on('pageerror', lambda error: errors.append(str(error)))
            try:
                test(page, args.url, source, args.out)
                assert not errors, {'uncaughtPageErrors': errors}
                results.append({'case': name, 'status': 'PASS'})
            except Exception as error:
                results.append({'case': name, 'status': 'FAIL', 'error': str(error),
                                'pageErrors': errors})
                page.screenshot(path=str(args.out / (name + '-failure.png')), full_page=True)
            finally:
                context.close()
            print(json.dumps(results[-1], ensure_ascii=False), flush=True)
        browser.close()
    (args.out / 'report.json').write_text(json.dumps(results, indent=2, ensure_ascii=False))
    if any(result['status'] == 'FAIL' for result in results):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
