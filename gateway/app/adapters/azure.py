"""Azure Storage data-plane adapter; Azurite does not emulate Azure IoT Hub."""

from cloud.settings import AzureSettings, encoded_record


class Adapter:
    def __init__(self, settings: AzureSettings | None = None):
        from azure.core.credentials import AzureNamedKeyCredential
        from azure.data.tables import TableServiceClient
        from azure.storage.blob import BlobServiceClient
        from azure.storage.queue import QueueServiceClient

        self.settings = settings or AzureSettings.from_env()
        credential = AzureNamedKeyCredential(self.settings.account, self.settings.key)
        options = {"credential": credential, "connection_timeout": 5, "read_timeout": 10,
                   "retry_total": 2}
        self.blob = BlobServiceClient(self.settings.blob_url, api_version="2025-11-05", **options)
        self.queues = QueueServiceClient(self.settings.queue_url, api_version="2025-11-05", **options)
        self.tables = TableServiceClient(self.settings.table_url, **options)
        self.container = self.blob.get_container_client(self.settings.container)
        self.queue = self.queues.get_queue_client(self.settings.queue)
        self.table = self.tables.get_table_client(self.settings.table)

    def bootstrap(self) -> None:
        from azure.core.exceptions import ResourceExistsError

        if self.settings.real:
            raise ValueError("Bootstrap is local-only; provision reviewed real-cloud infrastructure separately")
        for create in (self.container.create_container, self.queue.create_queue,
                       lambda: self.tables.create_table(self.settings.table)):
            try:
                create()
            except ResourceExistsError:
                pass

    def _write(self, kind: str, record: dict) -> None:
        from azure.storage.blob import ContentSettings

        payload, digest = encoded_record(record)
        device = record.get("device_id") or "gateway"
        self.container.upload_blob(f"{kind}/{device}/{digest}.json", payload.encode(),
                                   overwrite=True, content_settings=ContentSettings(content_type="application/json"))
        self.table.upsert_entity({"PartitionKey": device, "RowKey": f"{kind}-{digest}",
                                  "record_json": payload, "source": record.get("source", "mqtt")})
        if kind == "security":
            self.queue.send_message(payload)

    def write_telemetry(self, record: dict) -> None:
        self._write("telemetry", record)

    def write_event(self, event: dict) -> None:
        self._write("security", event)

    def close(self) -> None:
        for client in (self.container, self.queue, self.table, self.blob, self.queues, self.tables):
            client.close()


def build_adapter() -> Adapter:
    adapter = Adapter()
    if not adapter.settings.real:
        adapter.bootstrap()
    return adapter
