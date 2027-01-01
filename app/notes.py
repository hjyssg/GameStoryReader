import paddle_rec
import settings
import os, json, time, queue, threading, subprocess, re, msvcrt, traceback, datetime, difflib
from pathlib import Path
import plain
os.chdir(plain.BASE)
cfg = json.loads(Path('games.json').read_text(encoding='utf-8-sig'))
game = cfg['active']
c = cfg['games'][game]
assert game not in ('.', '..') and re.fullmatch('[\\w .-]+', game) and (0 < c['width'] <= 1) and (0.55 <= c['top'] < c['nameEnd'] < c['bottom'] <= 1) and (0 < c['nameWidth'] < 1) and (c['intervalMs'] >= 65)
base = Path('logs') / game
base.mkdir(parents=True, exist_ok=True)
prefix = base / (game + '_' + time.strftime('%Y%m%d_%H%M%S'))
stop = Path('stop.flag')
off = Path('plain.off')
jobs = queue.Queue(3)
events = queue.Queue()
current_model = ''
model = '准备中'
done = threading.Event()

def log(kind, line):
    with open(str(prefix) + '_' + kind + '.txt', 'a', encoding='utf-8-sig') as f:
        f.write(line + '\n')

def worker():
    global model, current_model
    while not done.is_set():
        config = settings.read()
        if off.exists() or not settings.available(config):
            model = '已关闭' if off.exists() else '未配置'
            done.wait(0.6)
            continue
        serve(config)
        current_model = ''
        if model == '不可用':
            while not done.is_set() and (not off.exists()) and (config == settings.read()):
                done.wait(0.5)

def serve(config):
    global model, current_model
    p = None
    try:
        while not done.is_set():
            if off.exists() or settings.read() != config:
                current_model = ''
                if p and p.poll() is None:
                    p.terminate()
                    p.wait()
                p = None
                model = '已关闭'
                while not jobs.empty():
                    jobs.get()
                return
            if p is None:
                model = '加载中'
                if plain.ready():
                    raise RuntimeError('local port in use')
                p = plain.launch(config)
                for _ in range(100):
                    if done.is_set():
                        return
                    if p.poll() != None:
                        raise RuntimeError('model exited')
                    if plain.ready():
                        break
                    time.sleep(0.25)
                else:
                    raise TimeoutError()
                current_model = settings.selected(config)
                model = '就绪'
            if p.poll() != None:
                raise RuntimeError('model exited')
            try:
                t, name, s, context = jobs.get(timeout=0.35)
            except queue.Empty:
                continue
            try:
                v = plain.simplify(s, context)
                v = v.removeprefix(name + '：').strip()
                if any((k in s and k not in v for k in ('时间', '地点', '明天', '昨天', '以前', '之后', '之前', '刚才', '明年', '去年'))):
                    continue
                if v and v != s and (len(v) < max(45, len(s) * 3)) and (not off.exists()):
                    log('大白话', f'{t} [{game}] {name}：{v}')
                model = '就绪'
            except Exception:
                model = '改写失败'
                log('错误', traceback.format_exc())
    except Exception:
        model = '不可用'
        log('错误', traceback.format_exc())
    finally:
        if p and p.poll() is None:
            p.terminate()
            p.wait()

def clean(name, s):
    name = re.sub('[^\\w·]', '', name)
    name = c['aliases'].get(name, name)
    if c['requireName'] and (not re.fullmatch('[\\u4e00-\\u9fffA-Za-z·]{1,12}', name)):
        return None
    if not re.search('[\\u4e00-\\u9fff]{2}', s) or re.search(c['exclude'], s) or re.search('(?i)UID[:：]?\\d+|Lv\\.\\d+|Ctrl|Enter|Esc\\b|\\d+/\\d{3,}', s):
        return None
    for a, b in c['fix'].items():
        s = s.replace(a, b)
    s = re.sub('(?<=[。！？])\\d$', '', s).lstrip('．／，§')
    return (name, s) if s else None

def same(a, b):
    a, b = (re.sub('[^\\w]', '', x) for x in (a, b))
    if a.startswith(b) or b.startswith(a):
        return True
    n = min(len(a), len(b))
    return n >= 6 and difflib.SequenceMatcher(None, a[:n], b[:n], autojunk=False).ratio() >= 0.8

def unpack(rec, band):
    w, h, bits = band.split(",", 2)
    return rec.unpack(bits, int(w), int(h))


def reader():
    """Reconfigure only capture and OCR, preserving the log and language model."""
    fallback = None
    try:
        while not done.is_set():
            requested = settings.ocr_config()
            version, folder = requested
            rec = None
            if fallback != requested:
                fallback = None
            if version != "windows" and not fallback:
                try:
                    rec = paddle_rec.Recognizer(version, folder)
                except Exception:
                    log("错误", traceback.format_exc())
                    fallback = requested
            active = version if rec else "windows"
            cmd = ["powershell.exe", "-NoProfile", "-Command",
                   r"& ([scriptblock]::Create((Get-Content -Raw .\capture.ps1)))"]
            env = dict(os.environ, GSR_REC="1" if rec else "0")
            with open(str(prefix) + "_识别错误.log", "a") as err, subprocess.Popen(
                    cmd, stdout=subprocess.PIPE, stderr=err, encoding="utf-8", errors="replace",
                    env=env, creationflags=subprocess.CREATE_NO_WINDOW) as proc:
                speaker = ""
                try:
                    for line in proc.stdout:
                        if done.is_set():
                            return
                        line = line.rstrip()
                        if line.startswith("S|"):
                            if settings.ocr_config() != requested:
                                break
                            events.put(line + "|" + active + "|" + str(int(bool(fallback))))
                        elif rec and line.startswith("D|"):
                            _, name, body = line.split("|", 2)
                            try:
                                if name:
                                    speaker = unpack(rec, name)
                                events.put("D|" + speaker.replace("|", "") + "|" + unpack(rec, body))
                            except Exception:
                                log("错误", traceback.format_exc())
                                fallback = requested
                                break
                        else:
                            events.put(line)
                    else:
                        return
                finally:
                    if proc.poll() is None:
                        proc.terminate()
    except Exception:
        log("错误", traceback.format_exc())
    finally:
        events.put("END")


def run():
    lock = open('v2.lock', 'a+b')
    try:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        return
    stop.unlink(missing_ok=True)
    if not settings.read()['model']:
        off.touch()
    th = threading.Thread(target=worker, daemon=True)
    th.start()
    capture = threading.Thread(target=reader, daemon=True)
    capture.start()
    pending = None
    live_id = previous_id = ''
    previous = None
    context = ''
    stamp = 0
    count = 0
    start = time.monotonic()
    prevtime = 0

    def flush():
        nonlocal pending, previous, context, count, prevtime, previous_id, live_id
        if not pending:
            return
        t, name, s = pending
        pending = None
        if len(s) <= 4 and time.monotonic() - stamp < 0.32 and (s[-1] not in '。！？?!'):
            return
        if previous == (name, s) and time.monotonic() - prevtime < 3:
            live_id = previous_id
            return
        log('对白', f'{t} [{game}] {name}：{s}')
        previous_id = t
        previous = (name, s)
        prevtime = time.monotonic()
        count += 1
        if model in ('就绪', '加载中', '改写失败') and (not off.exists()) and (len(re.findall('[一-龥]', s)) >= 12):
            if jobs.full():
                try:
                    jobs.get_nowait()
                except queue.Empty:
                    pass
            jobs.put_nowait((t, name, s, context))
        context = (name + '：' + s)[-150:]
    try:
        while not stop.exists() and time.monotonic() - start < 14400:
            try:
                line = events.get(timeout=0.1)
            except queue.Empty:
                line = ''
            if line == 'END':
                break
            if line.startswith('S|'):
                _, mask, frames, calls, names, ocr, fallback = line.split('|')
                if int(mask) == 0:
                    live_id = ''
                obj = dict(live_id=live_id, ocr=ocr, ocr_fallback=fallback=="1", game=game, prefix=str(prefix), mask=int(mask), frames=int(frames), calls=int(calls), names=int(names), model=model, model_file=current_model, count=count)
                tmp = Path('state.tmp')
                tmp.write_text(json.dumps(obj), encoding='utf8')
                try:
                    tmp.replace('state.json')
                except PermissionError:
                    pass
            if line.startswith('D|'):
                _, n, s = line.split('|', 2)
                pair = clean(n, s)
                if not pair:
                    live_id = ''
                    continue
                n, s = pair
                t = datetime.datetime.now().strftime('%H:%M:%S.%f')[:-3]
                if pending and pending[1] == n and same(pending[2], s):
                    t = pending[0]
                    if len(s) < len(pending[2]):
                        continue
                elif pending and pending[1] == n and (len(s) <= 4) and (time.monotonic() - stamp < 0.28) and (s[-1] not in '。！？?!'):
                    continue
                else:
                    flush()
                if previous == (n, s) and time.monotonic() - prevtime < 3:
                    t = previous_id
                live_id = t
                pending = (t, n, s)
                stamp = time.monotonic()
            if pending and time.monotonic() - stamp > 0.43:
                flush()
    finally:
        flush()
        done.set()
        capture.join(5)
        th.join(14)
        stop.touch()
if __name__ == '__main__':
    try:
        run()
    except Exception:
        log('错误', traceback.format_exc())
        raise
