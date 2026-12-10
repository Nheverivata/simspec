# -*- coding: utf-8 -*-
"""Create a GitHub release for the packaged zip and upload it as an asset.

The token is read from the GH_TOKEN environment variable (never from the
command line, so it does not end up in the shell history)::

    set GH_TOKEN=ghp_xxx
    D:\\SIMULIA\\Commands\\abaqus.bat python tools\\publish_release.py ^
        --tag v0.11.6 --zip dist\\simspec-0.11.6.zip --notes docs\\RELEASE_NOTES.md

Existing releases/assets are reported instead of failing, so the command is
safe to re-run after a partial failure.
"""
import argparse
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
UPLOADS = "https://uploads.github.com"
OWNER_REPO = "Nheverivata/simspec"


def _request(url, data=None, method="GET", content_type="application/json"):
    token = os.environ.get("GH_TOKEN", "").strip()
    if not token:
        raise SystemExit("GH_TOKEN is not set")
    headers = {
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "simspec-release-tool",
    }
    if data is not None:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        payload = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(payload)
        except ValueError:
            parsed = {"message": payload}
        return exc.code, parsed


def find_release(repo, tag):
    status, data = _request("%s/repos/%s/releases/tags/%s" % (API, repo, tag))
    return data if status == 200 else None


def create_release(repo, tag, name, notes):
    body = {
        "tag_name": tag,
        "target_commitish": "master",
        "name": name,
        "body": notes,
        "draft": False,
        "prerelease": False,
    }
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    status, payload = _request("%s/repos/%s/releases" % (API, repo), data=data, method="POST")
    if status in (200, 201):
        return payload
    raise SystemExit("create release failed (%s): %s"
                     % (status, payload.get("message") if isinstance(payload, dict) else payload))


def upload_asset(repo, release, zip_path):
    name = os.path.basename(zip_path)
    for asset in release.get("assets") or []:
        if asset.get("name") == name:
            return asset.get("browser_download_url"), "already there"
    with io.open(zip_path, "rb") as handle:
        blob = handle.read()
    boundary = "----simspecassetboundary"
    head = ("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
            "Content-Type: application/zip\r\n\r\n" % (boundary, name)).encode("ascii")
    tail = ("\r\n--%s--\r\n" % boundary).encode("ascii")
    body = head + blob + tail
    url = "%s/repos/%s/releases/%s/assets?name=%s" % (
        UPLOADS, repo, release["id"], urllib.parse.quote(name))
    status, payload = _request(url, data=body, method="POST",
                               content_type="multipart/form-data; boundary=" + boundary)
    if status in (200, 201):
        return payload.get("browser_download_url"), "uploaded"
    raise SystemExit("upload failed (%s): %s" % (status, payload))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=OWNER_REPO)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--zip", required=True)
    parser.add_argument("--notes", required=True)
    parser.add_argument("--name", default=None)
    args = parser.parse_args()

    with io.open(args.notes, encoding="utf-8") as handle:
        notes = handle.read()
    name = args.name or ("SimSpec " + args.tag)

    release = find_release(args.repo, args.tag)
    if release:
        print("release %s already exists: %s" % (args.tag, release.get("html_url")))
    else:
        release = create_release(args.repo, args.tag, name, notes)
        print("release created: %s" % release.get("html_url"))
    url, state = upload_asset(args.repo, release, args.zip)
    print("asset %s: %s (%s)" % (os.path.basename(args.zip), state, url))
    return 0


if __name__ == "__main__":
    sys.exit(main())
