module "networking" {
  source = "../../../tf-mod-networking/versions/v2"

  environment   = "prod"
  address_space = "10.40.0.0/16"
  subnet_count  = 3
}

locals {
  primary_subnet_id = module.networking.private_subnet_ids[0]
  subnet_ids_csv    = join(",", module.networking.private_subnet_ids)
}

output "ui_subnet_ids" {
  description = "Subnet IDs for the Billing UI frontend"
  value       = module.networking.private_subnet_ids
}

output "primary_subnet_id" {
  description = "Primary subnet selected for the UI load balancer"
  value       = local.primary_subnet_id
}

output "subnet_ids_csv" {
  description = "Comma-separated subnet IDs for config injection"
  value       = local.subnet_ids_csv
}

output "vnet_id" {
  description = "Virtual network ID from the networking module"
  value       = module.networking.vnet_id
}
