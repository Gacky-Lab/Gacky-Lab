"""Exercise the bundled HTML using playwright and an installed Chromium browser."""
import argparse
import json
import math
import random
import struct
import tempfile
import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

def save_wave(path, samples, rate):
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes(struct.pack("<%dh" % len(samples), *samples))

def check(browser, page_url, root):
    rate = 32000
    rng = random.Random(7)
    levels = [rng.uniform(.1, .9) for _ in range(60)]
    a = [int(16000 * levels[i // 3200] * math.sin(i * 2 * math.pi * 440 / rate)) for i in range(6 * rate)]
    ref, export = root / "a.wav", root / "b.wav"
    save_wave(ref, a, rate)
    save_wave(export, [0] * rate + [v // 2 for v in a], rate)
    page = browser.new_page(viewport={"width": 390, "height": 844})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(page_url + "?lang=en")
    def nav(name):
        page.locator('[data-view="%s"]' % name).click()
    def upload(element, path):
        page.locator("#" + element).set_input_files(str(path))
    nav("check")
    assert page.evaluate("new Set([...document.querySelectorAll('[id]')].map(e=>e.id)).size === document.querySelectorAll('[id]').length")
    upload("checkA", ref)
    upload("checkB", export)
    page.click("#checkRun")
    page.wait_for_selector("#hearA:enabled")
    assert abs(float(page.input_value("#posB")) - 1) < .03
    assert "-6.02" in page.inner_text("#checkStatus")
    page.click("#hearB")
    assert page.locator("#checkAudio").is_visible()
    page.click("#toMix")
    page.wait_for_selector("#save:enabled")
    assert abs(page.evaluate("state.pos")-1)<.03
    nav("score")
    upload("guideVoice", ref)
    page.click("#transcribe")
    page.wait_for_selector("#midiOut:enabled")
    rows = page.input_value("#noteRows").splitlines()
    assert rows and int(rows[0].split()[2]) == 69
    rows[0] += " ふたつ"
    page.fill("#noteRows", "\n".join(rows))
    with page.expect_download() as midi:
        page.click("#midiOut")
    data = Path(midi.value.path()).read_bytes()
    assert data.startswith(b"MThd") and "ふたつ".encode() in data
    upload("renderVoice", ref)
    page.click("#audit")
    page.wait_for_selector("#noteReport li")
    assert "0 ms / 0 st" in page.inner_text("#noteReport")
    nav("listen")
    upload("sourceListenA", ref)
    upload("sourceListenB", export)
    page.fill("#listenLen", "1")
    with page.expect_download() as packet:
        page.click("#packet")
    testfile = root / "test.html"
    packet.value.save_as(testfile)
    listener = browser.new_page()
    listener.goto(testfile.as_uri())
    assert listener.locator("#answer").is_disabled()
    listener.click("#play")
    listener.wait_for_selector("#answer:enabled")
    listener.fill("#answer", "ふたつ")
    with listener.expect_download() as response:
        listener.click("#save")
    result = root / "response.json"
    response.value.save_as(result)
    assert json.loads(result.read_bytes())["variant"] in ("A", "B")
    upload("responses", result)
    upload("responses", result)
    assert page.locator("#answers li").count() == 1
    assert "ふたつ" in page.inner_text("#answers")
    page.locator('[data-language="ja"]:visible').click()
    nav("check")
    assert page.inner_text("#checkTitle") == "書き出し照合"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # Exercise the recorder and cleanup with a fixture stream. The browser's
    # real tab picker still requires manual acceptance by a user.
    page.evaluate("""() => {
        navigator.mediaDevices.getDisplayMedia=async()=>{
            const ctx=new AudioContext(), osc=ctx.createOscillator(), dest=ctx.createMediaStreamDestination();
            osc.connect(dest); osc.start(); await ctx.resume(); window.captureFixture=dest.stream;
            return dest.stream;
        };
    }""")
    page.click("#capture")
    page.wait_for_function("document.querySelector('#capture').textContent==='録音を終了'")
    page.wait_for_function("document.querySelector('#capture').textContent!=='録音を終了'", timeout=20000)
    assert "12.0" in page.inner_text("#checkStatus")
    assert page.evaluate("captureFixture.getTracks().every(t=>t.readyState==='ended')")
    assert not errors, errors
    print("PASS: alignment, RMS, editor handoff, MIDI lyrics, render audit, blind test round trip, locale, mobile width")
    listener.close()
    page.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("browser")
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    with sync_playwright() as automation, tempfile.TemporaryDirectory() as temp:
        browser = automation.chromium.launch(executable_path=args.browser)
        check(browser, args.html.resolve().as_uri(), Path(temp))
        browser.close()
