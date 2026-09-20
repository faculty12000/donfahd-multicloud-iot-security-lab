# Cloud upstream verification

Checked official sources on **2026-09-19**, before writing cloud integrations. This is a compatibility record, not a claim that emulator behavior equals production.

| Component | Selected version / source | Verified installation and implications |
|---|---|---|
| LocalEmu | `localemu/localemu:1.2.0` | A versioned Docker image exists for amd64 and arm64. Current PyPI installation is `pip install localemu==1.2.0`; the old `[runtime]` extra is no longer necessary. No LocalStack subscription or token. |
| Azurite | `mcr.microsoft.com/azure-storage/azurite:3.37.0` | Image tag verified in MCR. Blob, Queue, and Table are supported; upstream labels Table preview. Storage API ceiling is `2026-06-06`. Adapter Blob/Queue requests select `2025-11-05` explicitly. |
| Pub/Sub emulator | `gcr.io/google.com/cloudsdktool/google-cloud-cli:573.0.0-emulators` | Official SDK image supplies emulator components and Java. Start with `gcloud beta emulators pubsub start --project=donfahd-iot-lab --host-port=0.0.0.0:8085`. The project ID need not exist in Google Cloud. |
| OpenTofu | `1.12.0` | Upstream switched to minimal binary images in 1.10. `infrastructure/Dockerfile` copies `/usr/local/bin/tofu` from `1.12.0-minimal` into Alpine with CA certificates; it does not try to execute a full legacy image. |

Sources: [LocalEmu README](https://github.com/localemu/localemu), [versioned image tags](https://hub.docker.com/r/localemu/localemu/tags), [LocalEmu PyPI](https://pypi.org/project/localemu/), [Azurite README](https://github.com/Azure/Azurite), [MCR tags](https://mcr.microsoft.com/v2/azure-storage/azurite/tags/list), [Pub/Sub local testing](https://docs.cloud.google.com/pubsub/docs/emulator), [Google SDK images](https://github.com/GoogleCloudPlatform/cloud-sdk-docker), [OpenTofu installation](https://opentofu.org/docs/intro/install/), [OpenTofu container guidance](https://opentofu.org/docs/intro/install/docker/).

## SDK dependencies

Current release pages were checked for [boto3 1.43.98](https://pypi.org/project/boto3/), [azure-storage-blob 12.30.2](https://pypi.org/project/azure-storage-blob/), [azure-storage-queue 12.17.0](https://pypi.org/project/azure-storage-queue/), [azure-data-tables 12.7.0](https://pypi.org/project/azure-data-tables/), and [google-cloud-pubsub 2.41.0](https://pypi.org/project/google-cloud-pubsub/). The project pins its selected SDKs in its dependency file.

## Deliberate limits

LocalEmu advertises broad AWS API coverage, including IAM, Lambda, CloudWatch, SNS/SQS, KMS, Secrets Manager, and IoT. This lab's implemented persistence path is **S3 + DynamoDB**. API existence does not prove AWS IoT Core MQTT transport, certificate policies, or production IAM equivalence. Lambda and other container-backed services require additional runtime privileges; this lab does not mount the Docker socket. LocalEmu IAM enforcement is optional and disabled here until an independent principal/bootstrap policy experiment is configured and verified. The supplied example write policy is documentation, not an assertion that the running emulator enforces it. Upstream documents differences in cross-account IAM evaluation. See [LocalEmu capabilities and caveats](https://github.com/localemu/localemu#iam-policy-enforcement).

Azurite is a Storage emulator, **not Azure IoT Hub** or Azure Resource Manager. Blob/Queue/Table success does not validate managed device identity, DPS, IoT Hub routing, or Azure RBAC. The shared gateway adapter boundary is the extension point for a future IoT Hub adapter. See [Azurite differences from Azure Storage](https://github.com/Azure/Azurite#differences-between-azurite-and-azure-storage).

Pub/Sub emulator state belongs to its running session; bootstrap recreates topics/subscriptions after restart. The emulator does not establish IAM or production transport assurance. Google explicitly warns its implementation may be incomplete or differ from the real system. Firestore remains outside Version 1. Google documents a one-year retention window for SDK images: refresh and test the pinned image before it ages out. See [emulator limitations](https://docs.cloud.google.com/pubsub/docs/emulator#known_limitations) and [SDK image retention](https://github.com/GoogleCloudPlatform/cloud-sdk-docker#package-retention-policy).

## Health checks

LocalEmu supplies `curl -sf http://localhost:4566/_localemu/health` in its Dockerfile. Its dashboard is at `/_localemu/dashboard`; `DASHBOARD_API_OPEN=1` permits Docker bridge requests, so Compose must continue publishing port 4566 only on host loopback. Azurite health should check all three listening ports; a root URL may legitimately return an authentication error. Pub/Sub health can check its local TCP port; live topic/publish/pull tests establish the stronger SDK-level contract.

Verification of the sources above is distinct from runtime verification. The project's verification report records which profiles and tests actually ran on the build host.
