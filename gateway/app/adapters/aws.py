"""S3 JSON archive plus DynamoDB index, using the same SDK as a future AWS backend."""

from cloud.settings import AWSSettings, encoded_record


class Adapter:
    def __init__(self, settings: AWSSettings | None = None):
        import boto3
        from botocore.config import Config

        self.settings = settings or AWSSettings.from_env()
        options = {"region_name": self.settings.region, "endpoint_url": self.settings.endpoint,
                   "config": Config(connect_timeout=5, read_timeout=10,
                                    retries={"max_attempts": 2}, s3={"addressing_style": "path"})}
        if not self.settings.real:
            # Never use ~/.aws, instance metadata, or real environment credentials locally.
            options.update(aws_access_key_id="local-lab", aws_secret_access_key="local-lab")
        self.s3 = boto3.client("s3", **options)
        self.dynamo = boto3.client("dynamodb", **options)

    def bootstrap(self) -> None:
        from botocore.exceptions import ClientError

        if self.settings.real:
            raise ValueError("Bootstrap is local-only; provision reviewed real-cloud infrastructure separately")
        try:
            self.s3.head_bucket(Bucket=self.settings.bucket)
        except ClientError as exc:
            if exc.response["Error"]["Code"] not in {"404", "NoSuchBucket", "NotFound"}:
                raise
            options = {"Bucket": self.settings.bucket}
            if self.settings.region != "us-east-1":
                options["CreateBucketConfiguration"] = {"LocationConstraint": self.settings.region}
            try:
                self.s3.create_bucket(**options)
            except ClientError as create_error:
                if create_error.response["Error"]["Code"] != "BucketAlreadyOwnedByYou":
                    raise
        try:
            self.dynamo.create_table(
                TableName=self.settings.table,
                KeySchema=[{"AttributeName": "device_id", "KeyType": "HASH"},
                           {"AttributeName": "record_id", "KeyType": "RANGE"}],
                AttributeDefinitions=[{"AttributeName": "device_id", "AttributeType": "S"},
                                      {"AttributeName": "record_id", "AttributeType": "S"}],
                BillingMode="PAY_PER_REQUEST",
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ResourceInUseException":
                raise
        self.dynamo.get_waiter("table_exists").wait(
            TableName=self.settings.table, WaiterConfig={"Delay": 1, "MaxAttempts": 20})

    def _write(self, kind: str, record: dict) -> None:
        payload, digest = encoded_record(record)
        device = record.get("device_id") or "gateway"
        key = f"{kind}/{device}/{digest}.json"
        self.s3.put_object(Bucket=self.settings.bucket, Key=key, Body=payload.encode(),
                           ContentType="application/json")
        self.dynamo.put_item(TableName=self.settings.table, Item={
            "device_id": {"S": device}, "record_id": {"S": f"{kind}#{digest}"},
            "timestamp": {"S": record.get("timestamp", "")},
            "source": {"S": record.get("source", "mqtt")},
            "payload": {"S": payload}, "object_key": {"S": key},
        })

    def write_telemetry(self, record: dict) -> None:
        self._write("telemetry", record)

    def write_event(self, event: dict) -> None:
        self._write("security", event)

    def close(self) -> None:
        self.s3.close()
        self.dynamo.close()


def build_adapter() -> Adapter:
    adapter = Adapter()
    if not adapter.settings.real:
        adapter.bootstrap()
    return adapter
