import os
import time
from pathlib import Path
import requests


def _get_linkedin_author_urn(token: str) -> str:
    explicit_urn = os.environ.get("LINKEDIN_AUTHOR_URN", "").strip()
    if explicit_urn:
        return explicit_urn

    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get("https://api.linkedin.com/v2/userinfo", headers=headers, timeout=20)
    if r.ok:
        sub = r.json().get("sub")
        if sub:
            return f"urn:li:person:{sub}"

    r2 = requests.get("https://api.linkedin.com/v2/me", headers=headers, timeout=20)
    if r2.ok and r2.json().get("id"):
        return f"urn:li:person:{r2.json()['id']}"

    raise RuntimeError(
        "No se pudo resolver el URN de LinkedIn. Agrega LINKEDIN_AUTHOR_URN o asegúrate de incluir el scope openid/profile."
    )


def publish_to_linkedin(post_text: str) -> str:
    token = os.environ["LINKEDIN_ACCESS_TOKEN"].strip()
    author_urn = _get_linkedin_author_urn(token)

    headers = {
        "Authorization": f"Bearer {token}",
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json",
    }
    payload = {
        "author": author_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {"text": post_text},
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
    }
    resp = requests.post(
        "https://api.linkedin.com/v2/ugcPosts",
        headers=headers,
        json=payload,
        timeout=30,
    )
    if not resp.ok:
        raise RuntimeError(f"Error LinkedIn ({resp.status_code}): {resp.text}")
    return resp.headers.get("x-restli-id", "published")


def _upload_temp_release_asset(video_path: str) -> tuple[str, int]:
    gh_token = os.environ["GITHUB_TOKEN"]
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = f"temp-reel-{int(time.time())}"
    headers = {
        "Authorization": f"Bearer {gh_token}",
        "Accept": "application/vnd.github+json",
    }
    rel_resp = requests.post(
        f"https://api.github.com/repos/{repo}/releases",
        headers=headers,
        json={"tag_name": tag, "name": tag, "prerelease": True},
        timeout=30,
    )
    rel_resp.raise_for_status()
    rel_data = rel_resp.json()
    release_id = rel_data["id"]
    upload_url = rel_data["upload_url"].split("{")[0]

    file_name = Path(video_path).name
    with open(video_path, "rb") as f:
        up_resp = requests.post(
            f"{upload_url}?name={file_name}",
            headers={**headers, "Content-Type": "video/mp4"},
            data=f.read(),
            timeout=120,
        )
    up_resp.raise_for_status()
    asset_url = up_resp.json()["browser_download_url"]
    return asset_url, release_id


def _delete_temp_release(release_id: int):
    gh_token = os.environ["GITHUB_TOKEN"]
    repo = os.environ["GITHUB_REPOSITORY"]
    headers = {
        "Authorization": f"Bearer {gh_token}",
        "Accept": "application/vnd.github+json",
    }
    requests.delete(
        f"https://api.github.com/repos/{repo}/releases/{release_id}",
        headers=headers,
        timeout=30,
    )


def publish_to_instagram_reel(video_path: str, caption: str) -> str:
    ig_user_id = os.environ["IG_USER_ID"].strip()
    token = os.environ["META_ACCESS_TOKEN"].strip()

    video_url, release_id = _upload_temp_release_asset(video_path)
    try:
        base = (
            "https://graph.instagram.com/v21.0"
            if token.startswith("IG")
            else "https://graph.facebook.com/v21.0"
        )
        create_resp = requests.post(
            f"{base}/{ig_user_id}/media",
            data={
                "media_type": "REELS",
                "video_url": video_url,
                "caption": caption,
                "share_to_feed": "true",
                "access_token": token,
            },
            timeout=30,
        )
        if not create_resp.ok:
            raise RuntimeError(
                f"Error creando contenedor IG ({create_resp.status_code}): {create_resp.text}"
            )
        creation_id = create_resp.json()["id"]

        for _ in range(30):
            status_resp = requests.get(
                f"{base}/{creation_id}",
                params={"fields": "status_code", "access_token": token},
                timeout=20,
            )
            status_code = status_resp.json().get("status_code")
            if status_code == "FINISHED":
                break
            if status_code == "ERROR":
                raise RuntimeError(
                    f"Meta reportó ERROR procesando el Reel: {status_resp.text}"
                )
            time.sleep(5)

        pub_resp = requests.post(
            f"{base}/{ig_user_id}/media_publish",
            data={"creation_id": creation_id, "access_token": token},
            timeout=30,
        )
        if not pub_resp.ok:
            raise RuntimeError(
                f"Error publicando Reel IG ({pub_resp.status_code}): {pub_resp.text}"
            )
        return pub_resp.json().get("id", "published")
    finally:
        _delete_temp_release(release_id)
