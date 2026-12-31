#!/usr/bin/env python3
"""Codeup PR helper: list/show/create/comment/merge change requests.

Reads credentials without printing them:
  CODEUP_TOKEN   or ~/.config/codeup/token
  CODEUP_ORG_ID  or ~/.config/codeup/org_id
Repository path is derived from the current git repository's origin URL
(codeup.aliyun.com/<group>/<repo>.git) unless --repo-path is given.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DOMAIN = os.environ.get("CODEUP_DOMAIN", "openapi-rdc.aliyuncs.com")
BASE = f"https://{DOMAIN}/oapi/v1/codeup"


def _read_secret(env_name: str, file_path: Path) -> str:
    value = os.environ.get(env_name, "").strip()
    if value:
        return value
    if file_path.is_file():
        value = file_path.read_text(encoding="utf-8").strip()
        if value:
            return value
    sys.exit(f"missing credential: set {env_name} or create {file_path}")


def token() -> str:
    return _read_secret("CODEUP_TOKEN", Path.home() / ".config/codeup/token")


def org_id() -> str:
    return _read_secret("CODEUP_ORG_ID", Path.home() / ".config/codeup/org_id")


def repo_path_from_git() -> str:
    try:
        url = subprocess.check_output(
            ["git", "remote", "get-url", "origin"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        sys.exit("cannot read git origin; pass --repo-path <group/repo>")
    m = re.search(r"codeup\.aliyun\.com[:/](.+?)(?:\.git)?$", url)
    if not m:
        sys.exit(f"origin is not a Codeup URL: {url}; pass --repo-path <group/repo>")
    return m.group(1)


def request(method: str, path: str, body: dict | None = None) -> dict:
    data = None
    headers = {"x-yunxiao-token": token()}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        sys.exit(f"HTTP {e.code}: {raw[:2000]}")
    except urllib.error.URLError as e:
        sys.exit(f"request failed: {e}")


def repo_info(repo_arg: str | None, org: str) -> dict:
    repo_ref = urllib.parse.quote(repo_arg or repo_path_from_git(), safe="")
    return request("GET", f"/organizations/{org}/repositories/{repo_ref}")


def print_json(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def cmd_list(args) -> None:
    org = org_id()
    repo = repo_info(args.repo_path, org)
    data = request(
        "GET",
        f"/organizations/{org}/changeRequests?page=1&perPage=50&projectIds={repo['id']}",
    )
    items = data if isinstance(data, list) else data.get("items", data)
    for mr in items or []:
        print(
            f"!{mr.get('localId')} [{mr.get('status')}] "
            f"{mr.get('sourceBranch')} -> {mr.get('targetBranch')} | {mr.get('title')}"
        )


def cmd_show(args) -> None:
    org = org_id()
    repo = repo_info(args.repo_path, org)
    print_json(
        request(
            "GET",
            f"/organizations/{org}/repositories/{repo['id']}/changeRequests/{args.id}",
        )
    )


def cmd_create(args) -> None:
    org = org_id()
    repo = repo_info(args.repo_path, org)
    description = args.description or ""
    if args.description_file:
        description = Path(args.description_file).read_text(encoding="utf-8")
    body = {
        "sourceProjectId": repo["id"],
        "targetProjectId": repo["id"],
        "sourceBranch": args.source,
        "targetBranch": args.target,
        "title": args.title,
        "description": description,
    }
    mr = request(
        "POST",
        f"/organizations/{org}/repositories/{repo['id']}/changeRequests",
        body,
    )
    print_json(
        {
            k: mr.get(k)
            for k in ("localId", "status", "title", "sourceBranch", "targetBranch", "webUrl", "detailUrl")
        }
    )


def cmd_comment(args) -> None:
    org = org_id()
    repo = repo_info(args.repo_path, org)
    content = Path(args.content_file).read_text(encoding="utf-8") if args.content_file else args.content
    if not content:
        sys.exit("comment content is empty")
    res = request(
        "POST",
        f"/organizations/{org}/repositories/{repo['id']}/changeRequests/{args.id}/comments",
        {
            "comment_type": "GLOBAL_COMMENT",
            "content": content,
            "draft": False,
            "resolved": False,
        },
    )
    print_json(
        {k: res.get(k) for k in ("comment_biz_id", "comment_time", "comment_type", "state")}
    )


def cmd_merge(args) -> None:
    org = org_id()
    repo = repo_info(args.repo_path, org)
    res = request(
        "POST",
        f"/organizations/{org}/repositories/{repo['id']}/changeRequests/{args.id}/merge",
        {
            "mergeType": "no-fast-forward",
            "mergeMessage": args.message,
            "removeSourceBranch": args.remove_source_branch,
        },
    )
    print_json(
        {
            k: res.get(k)
            for k in ("localId", "status", "mergedRevision", "sourceBranch", "targetBranch", "webUrl")
        }
    )


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo-path", help="Codeup group/repo path (default: from git origin)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list change requests").set_defaults(func=cmd_list)

    s = sub.add_parser("show", help="show change request detail")
    s.add_argument("--id", type=int, required=True)
    s.set_defaults(func=cmd_show)

    c = sub.add_parser("create", help="create change request")
    c.add_argument("--source", required=True)
    c.add_argument("--target", required=True)
    c.add_argument("--title", required=True)
    c.add_argument("--description", default="")
    c.add_argument("--description-file")
    c.set_defaults(func=cmd_create)

    cm = sub.add_parser("comment", help="add a global report comment")
    cm.add_argument("--id", type=int, required=True)
    cm.add_argument("--content", default="")
    cm.add_argument("--content-file")
    cm.set_defaults(func=cmd_comment)

    m = sub.add_parser("merge", help="merge with no-fast-forward (normal merge)")
    m.add_argument("--id", type=int, required=True)
    m.add_argument("--message", required=True)
    m.add_argument("--remove-source-branch", action="store_true", default=False)
    m.set_defaults(func=cmd_merge)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
