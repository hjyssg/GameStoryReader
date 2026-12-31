import os, subprocess, json, urllib.request
from pathlib import Path
from settings import BASE, BACKENDS, server_path
api = 'http://127.0.0.1:18973'
http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def launch(config):
    server = server_path(config)
    model = config['model']
    env = os.environ.copy()
    if BACKENDS in Path(server).parents:
        env['PATH'] = str(BACKENDS / 'vendor/win-llama-cuda12-vendor-v2') + ';' + env['PATH']
    args = [server, '-m', model, '--host', '127.0.0.1', '--port', '18973', '-c', '1536', '-np', '1', '-t', '4', '-ngl', '99', '--reasoning', 'off', '--no-webui']
    with open(BASE / 'engine.log', 'w') as errors:
        return subprocess.Popen(args, env=env, creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL, stderr=errors)

def simplify(line, context=''):
    data = {'messages': [{'role': 'system', 'content': '把游戏台词改写成日常口语，主谓宾清楚，短句。只改最后一句，保留人名、说话视角、否定、疑问和不确定性。不要编造原因或设定。已经好懂就原样输出。明确原句里是谁知道什么、谁在做什么，保留隐含对比。比如：再次见面，是只有我一个人知道的重逢。改为：我们又见面了，但只有我知道我们以前见过。只输出改写后的中文，不加引号或说明。'}, {'role': 'user', 'content': '上文仅供参考：' + context + '\n最后一句：' + line}], 'temperature': 0, 'max_tokens': 112, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(api + '/v1/chat/completions', json.dumps(data).encode(), {'Content-Type': 'application/json'})
    with http.open(req, timeout=12) as resp:
        d = json.load(resp)
    if d['choices'][0]['finish_reason'] != 'stop':
        return ''
    return (d['choices'][0]['message']['content'] or '').strip().replace('\n', ' ')

def ready():
    try:
        with http.open(api + '/health', timeout=0.6) as r:
            return r.status == 200
    except OSError:
        return False
