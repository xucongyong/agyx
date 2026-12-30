import json, os, sys, traceback, urllib.request, urllib.parse, urllib.error, base64, time
BASE_API = "https://privateinference.gg"
TRUST_EXP_MS = 1798637078360  # gh2-exp-short trust expires_at

def get_token(aud):
    url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=" + urllib.parse.quote(aud, safe="")
    req = urllib.request.Request(url, headers={"Authorization": "bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"], "Accept": "application/json; api-version=2.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())["value"]

def call(method, path, token, body=None, extra_headers=None):
    data = None if body is None else json.dumps(body).encode()
    h = {"Authorization": "Bearer " + token, "User-Agent": "Mozilla/5.0 r1-probe", "Content-Type": "application/json", "Origin": BASE_API, "Referer": BASE_API + "/keys"}
    if extra_headers: h.update(extra_headers)
    req = urllib.request.Request(BASE_API + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return {"status": r.status, "body": r.read().decode("utf-8", "replace")[:1200]}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": e.read().decode("utf-8", "replace")[:1200]}
    except Exception as e:
        return {"status": 0, "body": str(e)}

res = {"repo": os.environ.get("GITHUB_REPOSITORY"), "ref": os.environ.get("GITHUB_REF"), "run_id": os.environ.get("GITHUB_RUN_ID"), "now_ms": int(time.time()*1000), "tests": {}, "errors": []}
EXACT_AUD = "https://privateinference.gg/oidc/key_-y7E9BS0s0wkt3W_"
EXP_AUD = "https://privateinference.gg/oidc/key_aeKEEN0NenNlPhTV"
nonce = "cd"*32
t = get_token(EXACT_AUD)
matrix = [
  ("GET","/v1/session",None,None),
  ("GET","/v1/requests",None,None),
  ("GET","/v1/requests/x",None,None),
  ("GET","/v1/referrals",None,None),
  ("GET","/v1/access",None,None),
  ("GET","/v1/deposits/x",None,None),
  ("GET","/v1/vault-session",None,None),
  ("GET",f"/v1/private/attestation?model=z-ai/glm-5.3-flash&nonce={nonce}",None,None),
  ("GET","/v1/models",None,None),
  ("POST","/v1/session/fund?usd=1",None,None),
  ("POST","/v1/deposits",{"asset":"zec","amount":"0.01","refund_to":"t1"+"a"*33},None),
  ("POST","/v1/session/close",None,None),
  ("POST","/v1/vault-sessions/coupons",{},None),
  ("POST","/v1/vault-sessions",{},None),
  ("POST","/v1/vault-session/key",{"limit_micros":1000000},None),
  ("POST","/v1/chat/completions",{"model":"openai/gpt-6-luna","messages":[{"role":"user","content":"hi"}],"max_tokens":1},None),
  ("POST","/v1/responses",{"model":"openai/gpt-6-luna","input":"hi"},None),
  ("PATCH","/v1/keys/key_2mOuZ1mJ3U8mpxe1",{"name":"x"},None),
  ("GET","/v1/referrals",None,{"x-pi-preview":"unfazed"}),
]
for method, path, body, hdr in matrix:
    key = f"{method} {path.split('?')[0]}" + (" +preview" if hdr else "")
    res["tests"][key] = call(method, path, t, body, hdr)
    time.sleep(0.2)
# expiry test
te = get_token(EXP_AUD)
res["exp_test"] = {"at_start_ms": int(time.time()*1000), "trust_expires_ms": TRUST_EXP_MS}
res["exp_test"]["before"] = call("GET", "/v1/keys", te)
wait_ms = TRUST_EXP_MS + 12000 - int(time.time()*1000)
if wait_ms > 0: time.sleep(wait_ms/1000.0)
res["exp_test"]["after_ms"] = int(time.time()*1000)
res["exp_test"]["after"] = call("GET", "/v1/keys", te)
res["exp_test"]["after_chat"] = call("POST", "/v1/chat/completions", te, {"model":"openai/gpt-6-luna","messages":[{"role":"user","content":"hi"}],"max_tokens":1})
with open("r1-result.json", "w") as f:
    json.dump(res, f, indent=1)
print("done")
