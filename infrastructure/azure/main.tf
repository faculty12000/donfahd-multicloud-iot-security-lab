terraform {
  required_version = ">= 1.10, < 2.0"
}

# Azurite emulates Storage data APIs, not Azure Resource Manager. This local
# desired-state manifest deliberately has no Azure provider or paid resources.
resource "terraform_data" "storage_contract" {
  input = {
    environment = "LOCAL-EMULATION"
    container   = "telemetry"
    queue       = "security-events"
    table       = "IotRecords"
    services    = ["blob", "queue", "table"]
  }
}

output "desired_local_resources" {
  value = terraform_data.storage_contract.output
}

output "bootstrap_command" {
  value = "python -m cloud.azure.bootstrap"
}
