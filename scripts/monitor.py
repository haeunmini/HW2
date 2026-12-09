#!/usr/bin/env python3
"""One-second fixed-image monitor using only Python's standard library."""
import argparse, datetime as dt, json, os, time, urllib.error, urllib.request, uuid

def now(): return dt.datetime.now(dt.timezone.utc)
def multipart(path):
    boundary = "----waste-monitor-" + uuid.uuid4().hex
    name = os.path.basename(path)
    data = open(path, "rb").read()
    head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
            f"filename=\"{name}\"\r\nContent-Type: image/png\r\n\r\n").encode()
    return head + data + f"\r\n--{boundary}--\r\n".encode(), boundary

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--image", required=True); p.add_argument("--log", required=True)
    p.add_argument("--stop-file", required=True); p.add_argument("--max-runtime", type=int, default=3600)
    a = p.parse_args(); deadline = time.monotonic() + a.max_runtime
    os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
    while not os.path.exists(a.stop_file) and time.monotonic() < deadline:
        started = now(); status = 0; success = False; version = ""; body = ""; error_type = ""
        try:
            payload, boundary = multipart(a.image)
            req = urllib.request.Request("http://127.0.0.1:8000/api/analyze", data=payload,
                headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as response:
                status = response.status; body = response.read().decode("utf-8", "replace")
            parsed = json.loads(body); version = str(parsed.get("version", ""))
            success = status == 200 and bool(parsed.get("category_id"))
        except urllib.error.HTTPError as exc:
            status = exc.code; error_type = type(exc).__name__; body = exc.read().decode("utf-8", "replace")
        except Exception as exc:
            error_type = type(exc).__name__; body = str(exc)
        finished = now()
        row = {"start": started.isoformat(), "end": finished.isoformat(),
               "latency_ms": round((finished-started).total_seconds()*1000, 2),
               "status": status, "success": success, "version": version,
               "error_type": error_type, "response": body}
        with open(a.log, "a", encoding="utf-8") as out: out.write(json.dumps(row, ensure_ascii=False)+"\n")
        time.sleep(max(0, 1 - (now()-finished).total_seconds()))
if __name__ == "__main__": main()
