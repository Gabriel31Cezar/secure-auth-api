from pathlib import Path
from PIL import Image

from app.config import settings
from app.filesearch.models import IndexedImage


def _create_user_and_get_headers(client, username: str, email: str) -> dict[str, str]:
    client.post(
        "/auth/register",
        json={
            "email": email,
            "username": username,
            "password": "StrongPassword1!",
        },
    )
    res = client.post(
        "/auth/login",
        data={"username": username, "password": "StrongPassword1!"},
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_scan_rbac_and_sandbox_protection(client, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "ALLOWED_SCAN_DIR", str(tmp_path))

    admin_headers = _create_user_and_get_headers(client, "adminscan", "adminscan@example.com")
    user_headers = _create_user_and_get_headers(client, "userscan", "userscan@example.com")

    forbidden = client.post(
        "/filesearch/scan",
        headers=user_headers,
        json={"directory": "."},
    )
    assert forbidden.status_code == 403

    traversal = client.post(
        "/filesearch/scan",
        headers=admin_headers,
        json={"directory": "../"},
    )
    assert traversal.status_code == 403

    ok_scan = client.post(
        "/filesearch/scan",
        headers=admin_headers,
        json={"directory": "."},
    )
    assert ok_scan.status_code == 202


def test_stats_duplicates_and_thumbnail(client, session, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "ALLOWED_SCAN_DIR", str(tmp_path))
    headers = _create_user_and_get_headers(client, "imgviewer", "imgviewer@example.com")

    img_file: Path = tmp_path / "sample.jpg"
    Image.new("RGB", (600, 400), color=(30, 120, 200)).save(img_file, format="JPEG")

    img1 = IndexedImage(
        file_path=str(img_file),
        file_name="sample.jpg",
        sha256="a" * 64,
        file_size=img_file.stat().st_size,
        width=600,
        height=400,
        camera_make="Canon",
        camera_model="EOS R6",
        date_taken="2026:05:10 14:30:00",
        latitude=-20.733,
        longitude=-42.029,
    )
    img2 = IndexedImage(
        file_path=str(tmp_path / "sample_copy.jpg"),
        file_name="sample_copy.jpg",
        sha256="a" * 64,
        file_size=img_file.stat().st_size,
        camera_make="Canon",
    )
    session.add_all([img1, img2])
    session.commit()
    session.refresh(img1)

    stats_res = client.get("/filesearch/stats", headers=headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_images"] == 2
    assert stats["duplicate_groups"] == 1
    assert stats["duplicate_files"] == 1
    assert stats["cameras"]["Canon"] == 2

    dup_res = client.get("/filesearch/duplicates", headers=headers)
    assert dup_res.status_code == 200
    dups = dup_res.json()
    assert len(dups) == 1
    assert dups[0]["count"] == 2

    thumb_res = client.get(f"/filesearch/thumbnail/{img1.id}", headers=headers)
    assert thumb_res.status_code == 200
    assert thumb_res.headers["content-type"] == "image/jpeg"
    assert len(thumb_res.content) > 100