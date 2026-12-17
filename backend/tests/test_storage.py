"""Browser URLs are signed for the public S3 endpoint; the API talks to the internal one."""

import pytest
from botocore.awsrequest import AWSResponse

from app import storage

INTERNAL = "http://s3-internal:9000"
PUBLIC = "https://files.example.org"


class EmptyBody:
    def stream(self):
        yield b""


@pytest.fixture
def sent(monkeypatch):
    monkeypatch.setattr(storage.settings, "s3_endpoint_url", INTERNAL)
    monkeypatch.setattr(storage.settings, "s3_public_endpoint_url", PUBLIC)
    urls = []
    make_client = storage.boto3.client

    def respond(request, **_):
        urls.append(request.url)
        return AWSResponse(request.url, 200, {}, EmptyBody())

    def client(*args, **kwargs):
        s3 = make_client(*args, **kwargs)
        s3.meta.events.register("before-send", respond)
        return s3

    monkeypatch.setattr(storage.boto3, "client", client)
    return urls


def test_download_urls_are_signed_for_the_public_endpoint(sent):
    assert storage.presigned_url("talks/a.pdf").startswith(PUBLIC + "/")
    assert storage.presigned_url("talks/a.pdf", download_as="a.pdf").startswith(PUBLIC + "/")


def test_upload_urls_are_signed_for_the_public_endpoint(sent):
    assert storage.presigned_put("talks/a.pdf", "application/pdf", 10).startswith(PUBLIC + "/")


def test_server_side_object_calls_use_the_internal_endpoint(sent):
    storage.put_bytes("talks/a.pdf", b"%PDF", "application/pdf")
    storage.delete_object("talks/a.pdf")
    assert sent and all(url.startswith(INTERNAL + "/") for url in sent)
