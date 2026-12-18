"""在 git 协议被阻断时，用 GitHub API 提交改动。

原理：blobs → tree(base_tree=远端 tree) → commit(parent=远端 head) → 更新 ref。
只提交命令行点名的文件，其余沿用远端内容。

用法：
    python tools/push_via_api.py <repo> <branch> <commit-message> <file1> [file2 ...]
"""

import base64
import json
import os
import subprocess
import sys


def gh(args, input_json=None):
    cmd = ["gh", "api"] + args
    if input_json is not None:
        cmd += ["--input", "-"]
    p = subprocess.run(cmd, input=json.dumps(input_json) if input_json is not None else None,
                       capture_output=True, text=True, encoding="utf-8")
    if p.returncode != 0:
        raise SystemExit(f"gh api 失败: {' '.join(cmd)}\n{p.stderr[:500]}")
    return json.loads(p.stdout) if p.stdout.strip() else {}


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    repo, branch, message = sys.argv[1], sys.argv[2], sys.argv[3]
    files = sys.argv[4:]

    ref = gh([f"repos/{repo}/git/ref/heads/{branch}"])
    parent = ref["object"]["sha"]
    head_commit = gh([f"repos/{repo}/git/commits/{parent}"])
    base_tree = head_commit["tree"]["sha"]
    print(f"远端 head={parent[:12]} tree={base_tree[:12]}")

    entries = []
    for path in files:
        if not os.path.exists(path):
            print(f"跳过（本地不存在）: {path}")
            continue
        data = open(path, "rb").read()
        blob = gh(["-X", "POST", f"repos/{repo}/git/blobs"], {
            "content": base64.b64encode(data).decode(),
            "encoding": "base64",
        })
        entries.append({"path": path.replace("\\", "/"), "mode": "100644",
                        "type": "blob", "sha": blob["sha"]})
        print(f"blob {path} -> {blob['sha'][:12]} ({len(data)} bytes)")

    if not entries:
        raise SystemExit("没有可提交的文件")

    tree = gh(["-X", "POST", f"repos/{repo}/git/trees"], {"base_tree": base_tree, "tree": entries})
    commit = gh(["-X", "POST", f"repos/{repo}/git/commits"], {
        "message": message, "tree": tree["sha"], "parents": [parent],
    })
    gh(["-X", "PATCH", f"repos/{repo}/git/refs/heads/{branch}"], {"sha": commit["sha"], "force": False})
    print(f"新提交: {commit['sha']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
