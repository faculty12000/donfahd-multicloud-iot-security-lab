terraform {
  required_version = ">= 1.10, < 2.0"
}

# The Google provider has no emulator-wide resource-manager endpoint contract.
# Record the local contract in state; use the guarded Python SDK bootstrap.
resource "terraform_data" "pubsub_contract" {
  input = {
    environment = "LOCAL-EMULATION"
    project     = "donfahd-iot-lab"
    topics      = ["iot.telemetry", "iot.security.events", "iot.alerts"]
  }
}

output "desired_local_resources" {
  value = terraform_data.pubsub_contract.output
}

output "bootstrap_command" {
  value = "python -m cloud.gcp.bootstrap"
}
