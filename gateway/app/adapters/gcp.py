"""Pub/Sub adapter with explicit anonymous emulator transports, never ambient ADC locally."""

from cloud.settings import GCPSettings, encoded_record

TOPICS = ("iot.telemetry", "iot.security.events", "iot.alerts")


def make_clients(settings: GCPSettings):
    from google.cloud import pubsub_v1

    if settings.real:
        return pubsub_v1.PublisherClient(), pubsub_v1.SubscriberClient()
    import grpc
    from google.pubsub_v1.services.publisher.transports.grpc import PublisherGrpcTransport
    from google.pubsub_v1.services.subscriber.transports.grpc import SubscriberGrpcTransport

    return (
        pubsub_v1.PublisherClient(transport=PublisherGrpcTransport(channel=grpc.insecure_channel(settings.endpoint))),
        pubsub_v1.SubscriberClient(transport=SubscriberGrpcTransport(channel=grpc.insecure_channel(settings.endpoint))),
    )


class Adapter:
    def __init__(self, settings: GCPSettings | None = None):
        self.settings = settings or GCPSettings.from_env()
        self.publisher, self.subscriber = make_clients(self.settings)

    def topic(self, name: str) -> str:
        return self.publisher.topic_path(self.settings.project, name)

    def subscription(self, name: str) -> str:
        return self.subscriber.subscription_path(self.settings.project, f"{name}.demo")

    def bootstrap(self) -> None:
        from google.api_core.exceptions import AlreadyExists

        if self.settings.real:
            raise ValueError("Bootstrap is local-only; provision reviewed real-cloud infrastructure separately")
        for name in TOPICS:
            try:
                self.publisher.create_topic(request={"name": self.topic(name)}, timeout=10)
            except AlreadyExists:
                pass
            try:
                self.subscriber.create_subscription(request={
                    "name": self.subscription(name), "topic": self.topic(name),
                    "ack_deadline_seconds": 20,
                }, timeout=10)
            except AlreadyExists:
                pass

    def publish(self, topic: str, record: dict) -> None:
        payload, digest = encoded_record(record)
        self.publisher.publish(self.topic(topic), payload.encode(),
                               record_id=digest, source=str(record.get("source", "mqtt"))).result(timeout=10)

    def write_telemetry(self, record: dict) -> None:
        self.publish("iot.telemetry", record)

    def write_event(self, event: dict) -> None:
        self.publish("iot.security.events", event)
        if event.get("severity", "").upper() in {"HIGH", "CRITICAL"}:
            self.publish("iot.alerts", event)

    def close(self) -> None:
        self.publisher.stop()
        self.subscriber.close()


def build_adapter() -> Adapter:
    adapter = Adapter()
    if not adapter.settings.real:
        adapter.bootstrap()
    return adapter
