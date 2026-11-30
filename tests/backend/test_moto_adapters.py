import json

import boto3
from civicquest import worker
from civicquest.config import settings
from civicquest.media import Storage
from moto import mock_aws


def aws_environment(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "local-testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "local-testing")
    monkeypatch.setenv("AWS_SESSION_TOKEN", "local-testing")
    monkeypatch.setenv("CQ_AWS_REGION", "ap-south-1")


@mock_aws
def test_s3_storage_keeps_originals_and_public_derivatives_in_separate_buckets(monkeypatch):
    aws_environment(monkeypatch)
    monkeypatch.setenv("CQ_STORAGE", "s3")
    monkeypatch.setenv("CQ_ORIGINAL_BUCKET", "civicquest-test-originals")
    monkeypatch.setenv("CQ_DERIVATIVE_BUCKET", "civicquest-test-derivatives")
    settings.cache_clear()
    try:
        s3 = boto3.client("s3", region_name="ap-south-1")
        for bucket in ("civicquest-test-originals", "civicquest-test-derivatives"):
            s3.create_bucket(
                Bucket=bucket,
                CreateBucketConfiguration={"LocationConstraint": "ap-south-1"},
            )

        storage = Storage()
        storage.put("original/report/evidence.jpg", b"private", "image/jpeg")
        storage.put("public/report/evidence.jpg", b"safe", "image/jpeg")
        storage.put("cards/report/share.png", b"card", "image/png")

        assert storage.get("original/report/evidence.jpg") == b"private"
        assert storage.get("public/report/evidence.jpg") == b"safe"
        assert s3.head_object(
            Bucket="civicquest-test-originals", Key="original/report/evidence.jpg"
        )["ContentType"] == "image/jpeg"
        assert s3.head_object(
            Bucket="civicquest-test-derivatives", Key="public/report/evidence.jpg"
        )["ContentType"] == "image/jpeg"
        assert s3.head_object(
            Bucket="civicquest-test-derivatives", Key="cards/report/share.png"
        )["ContentType"] == "image/png"

        storage.delete("original/report/evidence.jpg")
        assert s3.list_objects_v2(Bucket="civicquest-test-originals").get("KeyCount") == 0
    finally:
        settings.cache_clear()


@mock_aws
def test_sqs_adapter_sends_receives_and_deletes_an_event_receipt(monkeypatch):
    aws_environment(monkeypatch)
    sqs = boto3.client("sqs", region_name="ap-south-1")
    queue_url = sqs.create_queue(QueueName="civicquest")["QueueUrl"]
    monkeypatch.setenv("CQ_QUEUE_MODE", "sqs")
    monkeypatch.setenv("CQ_QUEUE_URL", queue_url)
    # An empty local endpoint selects AWS's standard endpoint, which Moto intercepts.
    monkeypatch.setenv("CQ_SQS_ENDPOINT", "")
    settings.cache_clear()
    try:
        adapter = worker.sqs()
        sent = adapter.send_message(
            QueueUrl=queue_url,
            MessageBody=json.dumps({"event_id": "synthetic-moto-event"}),
        )
        received = adapter.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=0,
        )["Messages"]
        assert len(received) == 1
        assert received[0]["MessageId"] == sent["MessageId"]
        assert json.loads(received[0]["Body"]) == {"event_id": "synthetic-moto-event"}

        adapter.delete_message(QueueUrl=queue_url, ReceiptHandle=received[0]["ReceiptHandle"])
        assert adapter.receive_message(
            QueueUrl=queue_url,
            MaxNumberOfMessages=1,
            WaitTimeSeconds=0,
        ).get("Messages", []) == []
    finally:
        settings.cache_clear()
