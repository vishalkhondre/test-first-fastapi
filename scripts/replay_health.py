"""Replay the reviewed chapter commands in a fresh directory. Run only on trusted course source."""
import argparse
import json
from pathlib import Path
import re
import subprocess as sp
import tempfile
import time
from urllib.request import urlopen

if not __debug__:
    raise SystemExit("Replay requires Python assertions. Run without -O.")
ROOT = Path(__file__).resolve().parents[1]
content = ROOT / "content"
chapter = (content / "chapters/first-endpoint.md").read_text()
blocks = re.findall(r"```bash\n(.*?)\n```", chapter, re.S)
args = argparse.ArgumentParser()
args.add_argument("--record", action="store_true")
args.add_argument("--portable", action="store_true",
                  help="Check test outcomes across hosts without comparing path and version banners")
opts = args.parse_args()
captures = {}


def run(cmd, code=0, expected="", name=None):
    print(cmd.splitlines()[0], flush=True)
    result = sp.run(["bash", "-ec", cmd], cwd=work, text=True, stdout=sp.PIPE, stderr=sp.STDOUT)
    output = result.stdout.replace(str(work), "~/flagpost")
    if result.returncode != code or expected not in output:
        raise RuntimeError((cmd, result.returncode, output))
    if cmd == "uv run --locked pytest" and expected.endswith((" passed", " failed")):
        if not re.search(r"^=+ " + re.escape(expected) + r" in ", output, re.M):
            raise RuntimeError(output)
    if name == "red-body" and not all(token in output for token in
            ('>       assert response.json()', "'status': 'broken'", "'status': 'ok'")):
        raise RuntimeError("Wrong failure for the body experiment")
    if name:
        path = content / "outputs/first-endpoint" / (name + ".txt")
        captures[path] = f"$ {cmd}\n" + "\n".join(line.rstrip() for line in output.splitlines()) + "\n"
        def normalise(text):
            return re.sub(r"^=+ (.+?) in [0-9.]+s =+$", r"\1", text, flags=re.M)
        if opts.portable and expected not in path.read_text():
            raise RuntimeError(f"Capture omits expected result: {path}")
        if not opts.portable and not opts.record and normalise(captures[path]) != normalise(path.read_text()):
            raise RuntimeError(f"Stale capture: {path}")
    return output


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    run(blocks[0])
    run(blocks[1])
    work /= "flagpost"
    run(blocks[2], expected="Python 3.13.")
    test = work / "tests/test_health.py"
    main = work / "app/main.py"
    def tagged(path):
        return run("git show refs/tags/ch-first-endpoint:" + str(path.relative_to(work)))
    test.write_text(tagged(test))
    run(blocks[3], 2, "No module named 'app.main'", "red-no-app")
    main.write_text((content / "steps/first-endpoint-main-no-route.py").read_text())
    run(blocks[4], 1, "assert 404 == 200", "red-no-route")
    green = (content / "steps/health-before-refactor.py").read_text()
    main.write_text(green)
    run(blocks[5], 0, "1 passed", "green")
    main.write_text(green.replace('"ok"', '"broken"'))
    run(blocks[6], 1, "1 failed", "red-body")
    main.write_text(green)
    run(blocks[7], 0, "1 passed")
    main.write_text(tagged(main))
    run(blocks[8], 0, "1 passed", "refactor")
    server = sp.Popen(blocks[9].split(), cwd=work, start_new_session=True)
    try:
        import os, signal
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Uvicorn exited")
            try:
                with urlopen("http://127.0.0.1:8000/health", timeout=2) as r:
                    assert r.status == 200 and json.load(r) == {"status": "ok"}
                break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("Server not ready")
        with urlopen("http://127.0.0.1:8000/docs") as r:
            assert r.status == 200 and b"SwaggerUIBundle" in r.read()
    finally:
        if server.poll() is None:
            os.killpg(server.pid, signal.SIGINT)
            server.wait(timeout=10)
    run(blocks[10], 0, "1 passed")
    run(blocks[11], expected="8 files changed")
    run(blocks[12])
    assert not run("git status --short")
    original = work
    run(blocks[13], expected="1 passed")
    work = original / "../flagpost-recovery"
    run(blocks[14])
    with (work / "tests/test_health.py").open("a") as f:
        f.write('\n\ndef test_version():\n    response = client.get("/version")\n    assert response.status_code == 200\n    assert response.json() == {"version": "0.1.0"}\n')
    assert "1 failed, 1 passed" in run(blocks[10], 1, "assert 404 == 200")
    with (work / "app/main.py").open("a") as f:
        f.write('\n\n@app.get("/version")\ndef version():\n    return {"version": "0.1.0"}\n')
    run(blocks[10], expected="2 passed")
    run(blocks[15], expected="1 passed")
    assert not run("git status --short")
    if opts.record:
        for path, data in captures.items():
            path.write_text(data)
    print("PASS: chapter 3, server, checkpoint, recovery and branch exercise")
