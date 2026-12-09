#!/usr/bin/env python3
"""Container-local readiness probe for blue/green deployment."""
import argparse, json, sys, urllib.error, urllib.request, uuid

def post_image(path):
    boundary = "----readiness-" + uuid.uuid4().hex
    data = open(path, "rb").read()
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            'filename="monitor.jpg"\r\nContent-Type: image/jpeg\r\n\r\n').encode() \
           + data + f"\r\n--{boundary}--\r\n".encode()
    request = urllib.request.Request("http://127.0.0.1:8000/api/analyze", body,
        {"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.status, json.loads(response.read().decode("utf-8"))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", required=True)
    parser.add_argument("--expect-version", required=True)
    args = parser.parse_args()
    health = json.loads(urllib.request.urlopen("http://127.0.0.1:8000/api/health", timeout=10).read())
    status, result = post_image(args.image)
    ok = (health.get("ok") is True and health.get("model_loaded") is True
          and health.get("version") == args.expect_version
          and status == 200 and bool(result.get("category_id")))
    print(json.dumps({"ok": ok, "health": health, "analyze_status": status,
                      "analyze": result}, ensure_ascii=False))
    return 0 if ok else 1

if __name__ == "__main__": sys.exit(main())
